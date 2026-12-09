"""The queue, the item lookup and the action dispatch for the brush."""

from __future__ import annotations

import json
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
    resolve_item,
    trust_intervals,
)
from ..causes import item_cause, item_context
from ..quality import CONFLICT, CONSISTENCY, CREATE_ACTIVITY

SYNC_WINDOW_HOURS = 12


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
        with self._writer() as writer:
            items = writer.review_items(status="open")
            return [
                item for item in items if _matches(item, filters)
            ]

    def item(self, item_id: int):
        with self._writer() as writer:
            return writer.review_item(item_id)

    def act(self, item_id: int, action: str, form: dict[str, str]) -> str:
        with self._writer() as writer:
            item = writer.review_item(item_id)
            if item is None or item["status"] != "open":
                raise NotFound(f"review item {item_id} is not open")

            note = str(form.get("note") or "").strip()
            result = _dispatch(writer, item, action, form, note)
            writer.connection.commit()
            return _message(action, result, item)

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
