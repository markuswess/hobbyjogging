"""Non-interactive triage decisions shared by the CLI and a future UI.

One function per decision: the caller does the prompting, the confirmation and
the printing, and this module performs the write and returns what happened.
Field edits go through :func:`editing.apply_manual_edit`; every other decision
appends an ``edit_log`` row here, so the browser and the CLI leave the same
audit trail.
"""

from __future__ import annotations

from dataclasses import dataclass

from hobbyjogging_core import TrainingWriter

from .causes import item_context
from .create_activity import create_activity
from .editing import EditApplication, apply_manual_edit
from .quality import CONSISTENCY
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
