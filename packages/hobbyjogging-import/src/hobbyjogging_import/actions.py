"""Non-interactive triage decisions shared by the CLI and a future UI.

One function per decision: the caller does the prompting, the confirmation and
the printing, and this module performs the write and returns what happened.
Field edits go through :func:`editing.apply_manual_edit`; every other decision
appends an ``edit_log`` row here, so the browser and the CLI leave the same
audit trail.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from hobbyjogging_core import TrainingWriter

from .causes import item_context
from .create_activity import create_activity
from .editing import EditApplication, apply_manual_edit
from .history import record_changes
from .quality import (
    CONFLICT,
    CONSISTENCY,
    refresh_activity_quality,
)
from .runalyze_import import apply_stored_enrichment

RUNALYZE_SOURCE = "runalyze"


@dataclass(frozen=True)
class ActionResult:
    """What one decision did, for the CLI or the HTTP handler to report."""

    action: str
    item_id: int | None = None
    activity_id: str | None = None
    resolved_items: int = 0
    application: EditApplication | None = None
    enriched: tuple[int, int, int] | None = None


@dataclass(frozen=True)
class TrustResult:
    """The outcome of trusting one source: what changed and what is left."""

    external_id: str
    activity_id: str
    changed: list[tuple[str, object, object, str]]
    owned: int
    resolved: int
    remaining: int
    findings: list


def resolve_item(
    writer: TrainingWriter,
    item,
    *,
    note: str = "triage: resolved",
) -> ActionResult:
    """Close a review item as resolved."""
    return _set_status(writer, item, "resolved", note)


def ignore_item(
    writer: TrainingWriter,
    item,
    *,
    note: str = "triage: ignored",
) -> ActionResult:
    """Close a review item as ignored."""
    return _set_status(writer, item, "ignored", note)


def reopen_item(
    writer: TrainingWriter,
    item,
    *,
    note: str = "triage: reopened",
) -> ActionResult:
    """Return a resolved or ignored item to the open queue."""
    if item["status"] == "open":
        raise ValueError("review item is already open")
    return _set_status(writer, item, "open", note)


def exclude_activity(
    writer: TrainingWriter,
    activity_id: str,
    *,
    item_id: int | None = None,
    note: str = "triage: excluded",
) -> ActionResult:
    """Durably soft-delete an activity and close its open items."""
    resolved = writer.exclude_activity(activity_id, resolve_note=note)
    writer.record_edit_log(
        entity_kind="activity",
        entity_id=activity_id,
        field="excluded_at",
        old=None,
        new="excluded",
        source="triage",
        note=note,
    )
    return ActionResult(
        "excluded",
        item_id=item_id,
        activity_id=activity_id,
        resolved_items=resolved,
    )


def link_candidate(
    writer: TrainingWriter,
    item,
    activity_id: str,
    *,
    note: str = "triage: linked candidate",
) -> ActionResult:
    """Resolve an ambiguous-match item by linking its source record."""
    writer.resolve_review_match(item["id"], activity_id, note=note)

    enriched = None
    if (
        item["record_source"] == RUNALYZE_SOURCE
        and item["record_type"] == "activity"
        and item["source_record_id"] is not None
    ):
        enriched = apply_stored_enrichment(
            writer.connection,
            item["source_record_id"],
        )

    writer.record_edit_log(
        entity_kind="review_item",
        entity_id=str(item["id"]),
        field="link",
        old=item_context(item).get("external_id"),
        new=activity_id,
        source="triage",
        note=note,
    )
    return ActionResult(
        "linked",
        item_id=item["id"],
        activity_id=activity_id,
        enriched=enriched,
    )


def create_from_item(writer: TrainingWriter, item) -> ActionResult:
    """Create the activity a ``create_activity`` item stored and resolve it."""
    context = item_context(item)
    values = context.get("values") or {}
    source = context.get("source") or ""
    record_id = context.get("source_record_id") or item["source_record_id"]
    if not source or not values or record_id is None:
        raise ValueError("the item has no stored values")

    activity_id = create_activity(
        writer,
        source=source,
        values=values,
        source_record_id=record_id,
    )
    writer.set_review_status(
        item["id"],
        "resolved",
        note=f"triage: created {activity_id}",
    )
    writer.record_edit_log(
        entity_kind="activity",
        entity_id=activity_id,
        field="created",
        old=None,
        new=source,
        source="triage",
        note=f"triage: created from review item #{item['id']}",
    )
    return ActionResult("created", item_id=item["id"], activity_id=activity_id)


def pick_value(
    writer: TrainingWriter,
    item,
    field: str,
    value: object,
    *,
    note: str = "triage: picked value",
) -> ActionResult:
    """Field conflict: make one source's value the manual value."""
    application = apply_manual_edit(
        writer,
        activity_id=item["activity_id"],
        field=field,
        value=value,
        resolve_item_id=item["id"],
        note=note,
        source="triage",
    )
    return ActionResult(
        "picked_value",
        item_id=item["id"],
        activity_id=item["activity_id"],
        application=application,
    )


def accept_suggestion(
    writer: TrainingWriter,
    item,
    *,
    note: str = "triage: accepted evidence suggestion",
) -> ActionResult:
    """Accept a consistency item's suggested sport as a manual value."""
    if item["category"] != CONSISTENCY:
        raise ValueError("this item has no suggestion")
    if not item["activity_id"]:
        raise ValueError("this item has no linked activity")

    suggested = str(item_context(item).get("suggested") or "")
    if not suggested:
        raise ValueError("no suggested value in this item")

    application = apply_manual_edit(
        writer,
        activity_id=item["activity_id"],
        field="sport",
        value=suggested,
        resolve_item_id=item["id"],
        note=note,
        source="triage",
    )
    return ActionResult(
        "accepted",
        item_id=item["id"],
        activity_id=item["activity_id"],
        application=application,
    )


def _set_status(
    writer: TrainingWriter,
    item,
    status: str,
    note: str,
) -> ActionResult:
    writer.set_review_status(item["id"], status, note=note)
    writer.record_edit_log(
        entity_kind="review_item",
        entity_id=str(item["id"]),
        field="status",
        old=item["status"],
        new=status,
        source="triage",
        note=note,
    )
    return ActionResult(status, item_id=item["id"])


def classify_workout(
    writer: TrainingWriter,
    item,
    methods: list[str],
    targets: list[str],
    *,
    note: str = "triage: classification decision",
) -> ActionResult:
    """Write a manual workout set for the item's activity and resolve it."""
    activity_id = item["activity_id"]
    if not activity_id:
        raise ValueError("this item has no linked activity")

    old = {
        "methods": _stored_set(writer, activity_id, "methods"),
        "targets": _stored_set(writer, activity_id, "targets"),
    }
    writer.set_manual_activity_workout_methods(activity_id, methods)
    writer.set_manual_activity_workout_targets(activity_id, targets)
    new = {
        "methods": _stored_set(writer, activity_id, "methods"),
        "targets": _stored_set(writer, activity_id, "targets"),
    }
    record_changes(
        writer,
        entity_kind="activity",
        entity_id=activity_id,
        old=old,
        new=new,
        source="triage",
        note=note,
    )
    writer.set_review_status(item["id"], "resolved", note=note)
    return ActionResult("classified", item_id=item["id"], activity_id=activity_id)


def trust_intervals(
    writer: TrainingWriter,
    item,
    *,
    reimport=None,
    note: str = "triage: trusted Intervals",
) -> TrustResult:
    """Re-import the linked Intervals activity and take ownership of it.

    The forced ownership is recorded as a manual owner patch per field, so a
    rebuild keeps the decision, and the open conflicts it settles are closed.
    """
    from .intervals import IntervalsImporter
    from .links import intervals_activity_id

    activity_id = item["activity_id"]
    if not activity_id:
        raise ValueError("this item has no linked activity")

    external_id = intervals_activity_id(writer.connection, activity_id)
    if external_id is None:
        raise ValueError("no Intervals activity linked to this item")

    before = _field_sources(writer.connection, activity_id)
    importer = reimport or (
        lambda activity: IntervalsImporter(writer.connection).import_activity(
            external_id,
            force=True,
        )
    )
    summary = importer(activity_id)
    if getattr(summary, "activities_imported", 1) == 0:
        raise ValueError("Intervals did not import an activity")

    after = _field_sources(writer.connection, activity_id)
    for field, (source, _value, is_manual) in after.items():
        if source != "intervals" or is_manual:
            continue
        writer.set_manual_owner(activity_id, field, "intervals")
        previous = before.get(field)
        writer.record_edit_log(
            entity_kind="activity",
            entity_id=activity_id,
            field=f"owner:{field}",
            old=previous[0] if previous is not None else None,
            new="intervals",
            source="triage",
            note=note,
        )

    changed = []
    owned = 0
    for field in sorted(after):
        old_entry = before.get(field)
        new_entry = after[field]
        old_value = _decode_field_value(old_entry)
        new_value = _decode_field_value(new_entry)
        if old_value != new_value:
            changed.append((field, old_value, new_value, new_entry[0]))
        if old_entry is None or old_entry[0] != new_entry[0]:
            owned += 1

    resolved, remaining = _resolve_intervals_conflicts(
        writer,
        activity_id,
        {
            field
            for field, (source, _value, _manual) in after.items()
            if source == "intervals"
        },
        note=note,
    )
    findings = refresh_activity_quality(
        writer,
        activity_id=activity_id,
        resolve_note=note,
    )
    return TrustResult(
        external_id=external_id,
        activity_id=activity_id,
        changed=changed,
        owned=owned,
        resolved=resolved,
        remaining=remaining,
        findings=findings,
    )


def _stored_set(writer: TrainingWriter, activity_id: str, kind: str) -> list[str]:
    if kind == "methods":
        table, column = "activity_workout_methods", "method"
    else:
        table, column = "activity_workout_targets", "target"
    return [
        row[column]
        for row in writer.connection.execute(
            f"SELECT {column} FROM {table} "
            "WHERE activity_id = ? ORDER BY rowid",
            (activity_id,),
        )
    ]


def _field_sources(
    connection,
    activity_id: str,
) -> dict[str, tuple[str, str | None, bool]]:
    rows = connection.execute(
        """
        SELECT field_name, source, value_json, is_manual
        FROM activity_field_sources WHERE activity_id = ?
        ORDER BY field_name
        """,
        (activity_id,),
    ).fetchall()
    return {
        row["field_name"]: (
            row["source"],
            row["value_json"],
            bool(row["is_manual"]),
        )
        for row in rows
    }


def _resolve_intervals_conflicts(
    writer: TrainingWriter,
    activity_id: str,
    intervals_fields: set[str],
    *,
    note: str,
) -> tuple[int, int]:
    resolved = 0
    remaining = 0
    for conflict in writer.review_items(category=CONFLICT, status="open"):
        if conflict["activity_id"] != activity_id:
            continue

        try:
            context = json.loads(conflict["context_json"] or "{}")
        except ValueError:
            context = {}

        if context.get("field") not in intervals_fields:
            remaining += 1
            continue

        writer.set_review_status(conflict["id"], "resolved", note=note)
        resolved += 1
    return resolved, remaining


def _decode_field_value(entry) -> object:
    if entry is None:
        return None
    _source, value_json, _is_manual = entry
    if value_json is None:
        return None
    try:
        return json.loads(value_json)
    except (TypeError, ValueError):
        return value_json
