"""The queue, the item lookup and the action dispatch for the brush."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

from hobbyjogging_core import TrainingWriter, open_database

from ..actions import (
    accept_suggestion,
    classify_workout,
    create_from_item,
    exclude_activity,
    ignore_item,
    link_candidate,
    pick_value,
    reopen_item,
    resolve_item,
    trust_intervals,
)
from ..causes import item_cause, item_context
from ..links import source_links
from ..quality import CONFLICT, CONSISTENCY, CREATE_ACTIVITY

SYNC_WINDOW_HOURS = 12
MAX_BATCH = 200

BATCH_ACTIONS = ("resolve", "ignore", "accept", "exclude")
REVIEW_STATUSES = ("open", "resolved", "ignored", "all")


@dataclass(frozen=True)
class BatchResult:
    """How a confirmed batch ended, and where its manifest lives."""

    applied: int
    failed: int
    skipped: int
    manifest: Path


class NotFound(LookupError):
    """The page or item does not exist."""


class ActionError(ValueError):
    """The submitted form cannot be applied."""


class Brush:
    """One request's worth of database work around the action service."""

    def __init__(self, database: str | Path):
        self.database = Path(database)

    def connection(self):
        return open_database(self.database)

    def queue(self, filters: dict[str, str]) -> list:
        status = str(filters.get("status") or "open").strip().lower()
        if status not in REVIEW_STATUSES:
            status = "open"
        with self._writer() as writer:
            items = writer.review_items(status=status)
            return [
                item for item in items if _matches(item, filters)
            ]

    def item(self, item_id: int):
        with self._writer() as writer:
            return writer.review_item(item_id)

    def links(self, item) -> list[tuple[str, str]]:
        with self._writer() as writer:
            return source_links(writer.connection, item)

    def act(self, item_id: int, action: str, form: dict[str, str]) -> str:
        with self._writer() as writer:
            item = writer.review_item(item_id)
            if item is None:
                raise NotFound(f"review item {item_id}")
            if action == "reopen":
                if item["status"] == "open":
                    raise ActionError("review item is already open")
            elif item["status"] != "open":
                raise NotFound(f"review item {item_id} is not open")

            note = str(form.get("note") or "").strip()
            result = _dispatch(writer, item, action, form, note)
            writer.connection.commit()
            return _message(action, result, item)

    def batch_preview(
        self,
        action: str,
        ids: list[int],
    ) -> list[dict]:
        """What a batch would do to each selected item, without writing."""
        action = _batch_action(action)
        rows = []
        with self._writer() as writer:
            for item_id in ids:
                item = writer.review_item(item_id)
                if item is None or item["status"] != "open":
                    rows.append(
                        {
                            "item_id": item_id,
                            "category": "",
                            "local_date": "",
                            "activity_id": "",
                            "activity_name": "",
                            "applies": False,
                            "detail": "not open",
                        }
                    )
                    continue
                applies, detail = _batch_eligibility(item, action)
                rows.append(
                    {
                        "item_id": item_id,
                        "category": item["category"],
                        "local_date": item["local_date"] or "",
                        "activity_id": item["activity_id"] or "",
                        "activity_name": item["activity_name"] or "",
                        "applies": applies,
                        "detail": detail,
                    }
                )
        return rows

    def batch_apply(
        self,
        action: str,
        ids: list[int],
        note: str = "",
    ) -> BatchResult:
        """Apply a confirmed batch and write its manifest next to the DB."""
        action = _batch_action(action)
        note = note or f"brush: batch {action}"
        applied = failed = skipped = 0
        entries = []

        with self._writer() as writer:
            for item_id in ids:
                item = writer.review_item(item_id)
                if item is None or item["status"] != "open":
                    skipped += 1
                    entries.append(
                        {
                            "item_id": item_id,
                            "status": "skipped",
                            "detail": "not open",
                        }
                    )
                    continue

                applies, detail = _batch_eligibility(item, action)
                if not applies:
                    skipped += 1
                    entries.append(
                        {
                            "item_id": item_id,
                            "activity_id": item["activity_id"],
                            "status": "skipped",
                            "detail": detail,
                        }
                    )
                    continue

                try:
                    result = _apply_batch_action(writer, item, action, note)
                except ValueError as exc:
                    failed += 1
                    entries.append(
                        {
                            "item_id": item_id,
                            "activity_id": item["activity_id"],
                            "status": "failed",
                            "detail": str(exc),
                        }
                    )
                    continue

                applied += 1
                entries.append(
                    {
                        "item_id": item_id,
                        "activity_id": result.activity_id,
                        "status": "applied",
                        "detail": detail,
                    }
                )

            writer.connection.commit()

        manifest = _write_manifest(
            self.database,
            {
                "created_at": time.strftime(
                    "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
                ),
                "database": str(self.database),
                "action": action,
                "note": note,
                "counts": {
                    "applied": applied,
                    "failed": failed,
                    "skipped": skipped,
                },
                "items": entries,
            },
        )
        return BatchResult(applied, failed, skipped, manifest)

    def dossier(self, activity_id: str) -> dict | None:
        """Everything known about one activity: owners, sources, history."""
        with self._writer() as writer:
            conn = writer.connection
            activity = conn.execute(
                "SELECT * FROM activities WHERE id = ?",
                (activity_id,),
            ).fetchone()
            if activity is None:
                return None

            return {
                "activity": activity,
                "owners": conn.execute(
                    "SELECT field_name, source, value_json, is_manual "
                    "FROM activity_field_sources WHERE activity_id = ? "
                    "ORDER BY field_name",
                    (activity_id,),
                ).fetchall(),
                "manual": conn.execute(
                    "SELECT field_name, value_json, owner_source "
                    "FROM activity_manual_fields WHERE activity_id = ? "
                    "ORDER BY field_name",
                    (activity_id,),
                ).fetchall(),
                "sources": conn.execute(
                    """
                    SELECT sr.source, sr.record_type, sr.external_id,
                           sr.fetched_at, sr.payload_json,
                           als.match_method, als.confidence
                    FROM activity_sources als
                    JOIN source_records sr ON sr.id = als.source_record_id
                    WHERE als.activity_id = ?
                    ORDER BY als.is_primary DESC, sr.source
                    """,
                    (activity_id,),
                ).fetchall(),
                "tags": conn.execute(
                    "SELECT tag, source, is_manual FROM activity_tags "
                    "WHERE activity_id = ? ORDER BY source, tag",
                    (activity_id,),
                ).fetchall(),
                "gear": conn.execute(
                    """
                    SELECT e.id, e.name, e.type, ae.role, ae.source
                    FROM activity_equipment ae
                    JOIN equipment e ON e.id = ae.equipment_id
                    WHERE ae.activity_id = ?
                    ORDER BY ae.role, e.name
                    """,
                    (activity_id,),
                ).fetchall(),
                "race": conn.execute(
                    "SELECT * FROM race_results "
                    "WHERE activity_id = ? AND excluded_at IS NULL",
                    (activity_id,),
                ).fetchone(),
                "items": conn.execute(
                    "SELECT id, category, status, severity, detail "
                    "FROM review_items WHERE activity_id = ? "
                    "ORDER BY status, id",
                    (activity_id,),
                ).fetchall(),
                "edits": conn.execute(
                    "SELECT field, old_json, new_json, source, note, "
                    "created_at FROM edit_log "
                    "WHERE entity_kind = 'activity' AND entity_id = ? "
                    "ORDER BY id DESC LIMIT 20",
                    (activity_id,),
                ).fetchall(),
            }

    def health(self) -> dict:
        """Coverage gaps and queue load, with a few examples per gap."""
        gaps = (
            ("no start", "started_at_utc IS NULL OR started_at_utc = ''"),
            ("no duration", "duration_s IS NULL OR duration_s <= 0"),
            ("no distance", "distance_m IS NULL OR distance_m <= 0"),
            ("no device", "device_id IS NULL"),
            (
                "no gear",
                "NOT EXISTS (SELECT 1 FROM activity_equipment ae "
                "WHERE ae.activity_id = a.id)",
            ),
            (
                "no weather",
                "NOT EXISTS (SELECT 1 FROM activity_weather w "
                "WHERE w.activity_id = a.id)",
            ),
            (
                "no tags",
                "NOT EXISTS (SELECT 1 FROM activity_tags t "
                "WHERE t.activity_id = a.id)",
            ),
        )
        with self._writer() as writer:
            conn = writer.connection
            total = conn.execute(
                "SELECT COUNT(*) AS n FROM activities "
                "WHERE excluded_at IS NULL"
            ).fetchone()["n"]
            sections = []
            for title, condition in gaps:
                count = conn.execute(
                    "SELECT COUNT(*) AS n FROM activities a "
                    f"WHERE a.excluded_at IS NULL AND ({condition})"
                ).fetchone()["n"]
                examples = conn.execute(
                    "SELECT id, local_date, name FROM activities a "
                    f"WHERE a.excluded_at IS NULL AND ({condition}) "
                    "ORDER BY local_date DESC LIMIT 8"
                ).fetchall()
                sections.append(
                    {"title": title, "count": count, "examples": examples}
                )

            queue = conn.execute(
                "SELECT category, COUNT(*) AS n FROM review_items "
                "WHERE status = 'open' GROUP BY category ORDER BY n DESC"
            ).fetchall()
            freshness = conn.execute(
                """
                SELECT source, MAX(finished_at) AS last_finished
                FROM import_runs GROUP BY source ORDER BY source
                """
            ).fetchall()
            return {
                "total": total,
                "sections": sections,
                "queue": queue,
                "freshness": freshness,
            }

    def sync_running(self) -> bool:
        with self._writer() as writer:
            row = writer.connection.execute(
                """
                SELECT COUNT(*) AS n FROM import_runs
                WHERE finished_at IS NULL
                  AND started_at >= datetime('now', ?)
                """,
                (f"-{SYNC_WINDOW_HOURS} hours",),
            ).fetchone()
            return bool(row["n"])

    def _writer(self):
        return _Connection(self.database)


class _Connection:
    """A connection per request, opened and closed around one unit of work."""

    def __init__(self, database: Path):
        self.database = database
        self.connection = None
        self.writer = None

    def __enter__(self) -> TrainingWriter:
        self.connection = open_database(self.database)
        self.writer = TrainingWriter(self.connection)
        return self.writer

    def __exit__(self, exc_type, exc, tb) -> bool:
        if self.connection is not None:
            if exc_type is not None:
                self.connection.rollback()
            self.connection.close()
        return False


def _batch_action(action: str) -> str:
    action = str(action or "").strip()
    if action not in BATCH_ACTIONS:
        raise ActionError(f"unknown batch action: {action or '(none)'}")
    return action


def _batch_eligibility(item, action: str) -> tuple[bool, str]:
    if action in ("resolve", "ignore"):
        return True, action
    if action == "accept":
        suggested = str(item_context(item).get("suggested") or "")
        if item["category"] != CONSISTENCY or not suggested:
            return False, "no suggestion"
        return True, f"accept {suggested}"
    activity_id = item["activity_id"]
    if not activity_id:
        return False, "no activity"
    return True, f"exclude {activity_id}"


def _apply_batch_action(writer, item, action: str, note: str):
    if action == "resolve":
        return resolve_item(writer, item, note=note)
    if action == "ignore":
        return ignore_item(writer, item, note=note)
    if action == "accept":
        return accept_suggestion(writer, item, note=note)
    return exclude_activity(
        writer,
        item["activity_id"],
        item_id=item["id"],
        note=note,
    )


def _write_manifest(database: Path, manifest: dict) -> Path:
    directory = Path(database).parent / "brush-manifests"
    directory.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
    path = directory / f"{stamp}-{manifest['action']}.json"
    path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path


def _matches(item, filters: dict[str, str]) -> bool:
    category = filters.get("category") or ""
    if category and item["category"] != category:
        return False
    source = filters.get("source") or ""
    if source and item["record_source"] != source:
        return False
    sport = filters.get("sport") or ""
    if sport and item["sport"] != sport:
        return False
    year = filters.get("year") or ""
    if year and not str(item["local_date"] or "").startswith(year):
        return False
    cause = filters.get("cause") or ""
    if cause and item_cause(item) != cause:
        return False
    query = (filters.get("q") or "").strip().casefold()
    if query:
        haystack = " ".join(
            str(value or "")
            for value in (
                item["detail"],
                item["activity_name"],
                item["local_date"],
            )
        ).casefold()
        if query not in haystack:
            return False
    return True


def _dispatch(writer, item, action, form, note):
    if action == "reopen":
        return reopen_item(writer, item, note=note or "brush: reopened")
    if action == "resolve":
        return resolve_item(writer, item, note=note or "brush: resolved")
    if action == "ignore":
        return ignore_item(writer, item, note=note or "brush: ignored")
    if action == "exclude":
        activity_id = str(form.get("activity_id") or item["activity_id"] or "")
        if not activity_id:
            raise ActionError("the item has no activity to exclude")
        return exclude_activity(
            writer,
            activity_id,
            item_id=item["id"],
            note=note or "brush: excluded",
        )
    if action == "accept":
        if item["category"] != CONSISTENCY:
            raise ActionError("this item has no suggestion")
        return accept_suggestion(
            writer,
            item,
            note=note or "brush: accepted suggestion",
        )
    if action == "pick":
        if item["category"] != CONFLICT:
            raise ActionError("this item is not a field conflict")
        field = str(form.get("field") or "")
        choice = str(form.get("choice") or "")
        context = item_context(item)
        side = context.get(choice) or {}
        if not field or choice not in ("current", "incoming"):
            raise ActionError("pick needs a field and a side")
        return pick_value(
            writer,
            item,
            field,
            side.get("value"),
            note=note or f"brush: picked {choice} value",
        )
    if action == "link":
        activity_id = str(form.get("activity_id") or "")
        if not activity_id:
            raise ActionError("link needs a candidate activity")
        return link_candidate(
            writer,
            item,
            activity_id,
            note=note or "brush: linked candidate",
        )
    if action == "trust":
        return trust_intervals(
            writer,
            item,
            note=note or "brush: trusted Intervals",
        )
    if action == "classify":
        methods = _tokens(form.get("methods"))
        targets = _tokens(form.get("targets"))
        return classify_workout(
            writer,
            item,
            methods,
            targets,
            note=note or "brush: classification",
        )
    if action == "create" and item["category"] == CREATE_ACTIVITY:
        return create_from_item(writer, item)
    raise ActionError(f"unknown action: {action}")


def _tokens(value: object) -> list[str]:
    text = str(value or "").replace(",", " ")
    return [token for token in text.split() if token]


def _message(action: str, result, item) -> str:
    if action == "exclude":
        return (
            f"excluded {result.activity_id}; "
            f"{result.resolved_items} item(s) resolved"
        )
    if action == "link":
        return f"linked to {result.activity_id}"
    if action == "create":
        return f"created {result.activity_id}"
    if action == "trust":
        return (
            f"trusted Intervals; {len(result.changed)} field(s) changed, "
            f"{result.resolved} conflict(s) resolved"
        )
    if action in ("pick", "accept"):
        return f"{action}ed #{item['id']}: {result.application.describe()}"
    labels = {"resolve": "resolved", "ignore": "ignored",
              "classify": "classified"}
    return f"{labels.get(action, action)} #{item['id']}"


def _context_text(item) -> str:
    return json.dumps(item_context(item), indent=2, ensure_ascii=False)
