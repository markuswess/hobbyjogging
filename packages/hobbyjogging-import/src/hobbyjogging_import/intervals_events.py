"""Reconcile Intervals.icu's planned events with the canonical calendar.

Intervals is authoritative for events: fields are replaced (including NULLs),
events that disappeared in the window are soft-excluded, and reappearing
events are revived. Events from other sources are never touched.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date

from hobbyjogging_core import EventZoneTime, TrainingWriter
from hobbyjogging_core.sports import canonical_sport

from .client import IntervalsApi
from .event_zones import current_zone_times, event_zone_data
from .intervals_common import (
    SOURCE,
    checksum,
    date_prefix,
    number,
    payload_json,
    stable_id,
)

RACE_CATEGORIES = {"RACE_A", "RACE_B", "RACE_C"}


@dataclass
class EventSyncSummary:
    """Results of reconciling planned events with the Intervals calendar."""

    run_id: int | None = None
    dry_run: bool = False
    start: date | None = None
    end: date | None = None
    fetched: int = 0
    new: int = 0
    updated: int = 0
    unchanged: int = 0
    removed: int = 0
    revived: int = 0
    skipped: int = 0


class IntervalsEventSync:
    """Reconcile planned events with the current Intervals calendar."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        writer: TrainingWriter,
        client: IntervalsApi,
    ):
        self.connection = connection
        self.writer = writer
        self.client = client

    def sync(
        self,
        start: date,
        end: date,
        *,
        dry_run: bool = False,
        plan_days: int | None = None,
    ) -> EventSyncSummary:
        if start > end:
            raise ValueError("start must not be after end")

        summary = EventSyncSummary(
            dry_run=dry_run,
            start=start,
            end=end,
        )

        if not dry_run:
            summary.run_id = self.writer.start_import_run(
                SOURCE,
                {
                    "events_sync": True,
                    "start": start.isoformat(),
                    "end": end.isoformat(),
                    "plan_days": plan_days,
                },
            )

        try:
            events = list(self.client.events(start, end) or [])
            summary.fetched = len(events)

            if dry_run:
                counts = self.sync_payloads(
                    events,
                    start,
                    end,
                    None,
                    dry_run=True,
                )
            else:
                with self.connection:
                    counts = self.sync_payloads(
                        events,
                        start,
                        end,
                        summary.run_id,
                    )

            summary.new = counts.new
            summary.updated = counts.updated
            summary.unchanged = counts.unchanged
            summary.removed = counts.removed
            summary.revived = counts.revived
            summary.skipped = counts.skipped

            if summary.run_id is not None:
                self.writer.finish_import_run(
                    summary.run_id,
                    "success",
                    records_seen=summary.fetched,
                    records_imported=(
                        summary.new + summary.updated + summary.revived
                    ),
                    records_skipped=(
                        summary.unchanged + summary.skipped
                    ),
                )
            return summary

        except Exception as exc:
            if summary.run_id is not None:
                self.connection.rollback()
                self.writer.finish_import_run(
                    summary.run_id,
                    "failed",
                    records_seen=summary.fetched,
                    records_imported=(
                        summary.new + summary.updated + summary.revived
                    ),
                    records_skipped=(
                        summary.unchanged + summary.skipped
                    ),
                    error=str(exc),
                )
            raise

    def sync_payloads(
        self,
        events: list[dict],
        start: date,
        end: date,
        run_id: int | None,
        *,
        dry_run: bool = False,
    ) -> EventSyncSummary:
        summary = EventSyncSummary(
            dry_run=dry_run,
            start=start,
            end=end,
            fetched=len(events),
        )

        rows = self.connection.execute(
            """
            SELECT e.id, e.local_date, e.name, e.type, e.description,
                   e.duration_s, e.distance_m, e.training_load,
                   e.zone_kind, e.excluded_at, sr.external_id
            FROM events e
            JOIN source_records sr ON sr.id = e.source_record_id
            WHERE sr.source = ? AND sr.record_type = 'event'
              AND e.local_date BETWEEN ? AND ?
            """,
            (SOURCE, start.isoformat(), end.isoformat()),
        ).fetchall()
        existing = {
            str(row["external_id"]): row
            for row in rows
        }
        existing_zones = current_zone_times(
            self.connection,
            [row["id"] for row in rows],
        )

        fetched_ids: set[str] = set()

        for raw in events:
            external_id = _event_external_id(raw)
            fetched_ids.add(external_id)
            values = _event_values(raw)
            if values is None:
                summary.skipped += 1
                continue

            kind, zones = event_zone_data(raw, str(values["type"]))
            row = existing.get(external_id)
            if row is None:
                summary.new += 1
            elif row["excluded_at"]:
                summary.revived += 1
            elif _event_changed(
                row,
                values,
                kind=kind,
                zones=zones,
                existing_zones=existing_zones.get(row["id"], {}),
            ):
                summary.updated += 1
            else:
                summary.unchanged += 1

            if dry_run:
                continue

            payload = payload_json(raw)
            source_record_id = self.writer.upsert_source_record(
                source=SOURCE,
                record_type="event",
                external_id=external_id,
                checksum=checksum(payload),
                payload_json=payload,
                import_run_id=run_id,
            )
            self.writer.upsert_event(
                event_id=values["event_id"],
                local_date=values["local_date"],
                name=values["name"],
                type=values["type"],
                description=values["description"],
                duration_s=values["duration_s"],
                distance_m=values["distance_m"],
                training_load=values["training_load"],
                source_record_id=source_record_id,
            )
            self.writer.set_event_zone_times(
                values["event_id"],
                kind,
                zones,
            )
            self.writer.replace_event_workout_methods(
                values["event_id"],
                event_methods(raw),
                source=SOURCE,
                source_record_id=source_record_id,
            )

        for external_id, row in existing.items():
            if external_id in fetched_ids or row["excluded_at"]:
                continue
            if dry_run:
                summary.removed += 1
            elif self.writer.exclude_event(row["id"]):
                summary.removed += 1

        return summary


def _event_external_id(raw: dict) -> str:
    value = raw.get("id")
    if value is not None:
        return str(value)
    return checksum(payload_json(raw))


def event_methods(raw: dict) -> list[str]:
    """Map Intervals' race categories onto the canonical ``race`` method.

    Public because the maintenance backfill re-derives the method set for
    events that predate the mapping.
    """
    category = str(raw.get("category") or "").upper()
    return ["race"] if category in RACE_CATEGORIES else []


def _event_values(raw: dict) -> dict[str, object] | None:
    local_date = date_prefix(
        raw.get("start_date_local") or raw.get("date")
    )
    if local_date is None:
        return None

    external_id = _event_external_id(raw)
    duration = number(raw.get("moving_time"))
    if duration is None:
        duration = number(raw.get("duration"))

    return {
        "event_id": stable_id("event", external_id),
        "local_date": local_date,
        "name": str(raw.get("name") or ""),
        "type": canonical_sport(raw.get("type")),
        "description": str(raw.get("description") or ""),
        "duration_s": duration,
        "distance_m": number(raw.get("distance")),
        "training_load": number(raw.get("icu_training_load")),
    }


def _event_changed(
    row,
    values: dict[str, object],
    *,
    kind: str,
    zones: list[EventZoneTime],
    existing_zones: dict[str, float],
) -> bool:
    return (
        row["local_date"] != values["local_date"]
        or row["name"] != values["name"]
        or row["type"] != values["type"]
        or row["description"] != values["description"]
        or row["duration_s"] != values["duration_s"]
        or row["distance_m"] != values["distance_m"]
        or row["training_load"] != values["training_load"]
        or row["zone_kind"] != kind
        or existing_zones
        != {zone.zone_label: float(zone.seconds) for zone in zones}
    )
