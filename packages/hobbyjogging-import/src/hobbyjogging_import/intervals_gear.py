"""Resolve Intervals.icu gear ids to equipment and link them to activities.

An activity payload carries only the gear id (``name``, ``primary`` and
``distance`` are null for performance), so the athlete's gear list names it.
A name that matches an existing equipment row only adds a source link — the
row is never rewritten — and an unknown name creates
``intervals:gear:<id>``. Ambiguity opens a non-hiding ``ambiguous_equipment``
item; the gear is never guessed.
"""

from __future__ import annotations

import sqlite3
from typing import TYPE_CHECKING

from hobbyjogging_core import TrainingWriter

from .client import IntervalsApi
from .intervals_common import SOURCE, checksum, payload_json
from .quality import AMBIGUOUS_EQUIPMENT, review_fingerprint

if TYPE_CHECKING:
    from .intervals import ImportSummary

GEAR_RECORD_TYPE = "gear"
GEAR_EXTERNAL_PREFIX = "intervals:"
GEAR_EQUIPMENT_PREFIX = "intervals:gear:"


class IntervalsGear:
    """Resolve the gear ids on an import through the athlete's gear list."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        writer: TrainingWriter,
        client: IntervalsApi,
    ):
        self.connection = connection
        self.writer = writer
        self.client = client

    def index(
        self,
        raws: list[dict],
        summary: ImportSummary,
    ) -> dict[str, dict]:
        """Resolve the gear ids on these activities through one gear call.

        The list is fetched once when at least one row carries an id, and it is
        optional: a failure is a warning and the import continues.
        """
        needed = set()
        for raw in raws:
            if not isinstance(raw, dict):
                continue
            gear = raw.get("gear")
            if isinstance(gear, dict) and gear.get("id"):
                needed.add(str(gear["id"]).strip())
        if not needed:
            return {}

        try:
            rows = self.client.gear()
        except Exception as exc:
            summary.gear_errors.append(str(exc))
            return {}

        return {
            str(row["id"]).strip(): row
            for row in rows or []
            if isinstance(row, dict) and row.get("id")
        }

    def link(
        self,
        activity_id: str,
        value: object,
        gear_index: dict[str, dict],
        summary: ImportSummary,
    ) -> None:
        """Create or match the activity's gear and link it to the activity."""
        if not isinstance(value, dict):
            return
        gear_id = str(value.get("id") or "").strip()
        if not gear_id:
            return

        gear = gear_index.get(gear_id)
        name = str((gear or {}).get("name") or "").strip()
        if gear is None or not name:
            summary.gear_skipped += 1
            return

        external_id = f"{GEAR_EXTERNAL_PREFIX}{gear_id}"
        candidates = self._equipment_matches(name)
        if len(candidates) > 1:
            self._record_ambiguous(external_id, name, candidates, summary)
            return

        if candidates:
            equipment_id = candidates[0]
            source_record_id = self._link_source(
                equipment_id,
                gear_id,
                gear,
                summary,
            )
        else:
            equipment_id = f"{GEAR_EQUIPMENT_PREFIX}{gear_id}"
            source_record_id = self._gear_source_record(
                gear_id,
                gear,
                summary,
            )
            self.writer.upsert_equipment(
                equipment_id,
                type=_equipment_type(gear.get("type")),
                name=name,
                source_record_id=source_record_id,
            )
            summary.gear_created += 1

        self._link_activity(
            activity_id,
            equipment_id,
            source_record_id,
            summary,
        )

    def _equipment_matches(self, name: str) -> list[str]:
        """Equipment rows this gear name identifies, exactly.

        The name is compared collapsed and case-folded against the row's name
        and its brand + model label, the same two labels the other gear
        importers use.
        """
        key = _equipment_key(name)
        matches: list[str] = []
        if not key:
            return matches

        for row in self.connection.execute(
            "SELECT id, name, brand, model FROM equipment ORDER BY id"
        ):
            labels = {
                _equipment_key(row["name"]),
                _equipment_key(f"{row['brand']} {row['model']}"),
            }
            if key in labels and row["id"] not in matches:
                matches.append(row["id"])
        return matches

    def _gear_source_record(
        self,
        gear_id: str,
        gear: dict,
        summary: ImportSummary,
    ) -> int:
        payload = payload_json(
            {
                key: gear.get(key)
                for key in ("id", "type", "name", "distance", "retired")
            }
        )
        return self.writer.upsert_source_record(
            source=SOURCE,
            record_type=GEAR_RECORD_TYPE,
            external_id=f"{GEAR_EXTERNAL_PREFIX}{gear_id}",
            checksum=checksum(payload),
            payload_json=payload,
            import_run_id=summary.run_id,
        )

    def _link_source(
        self,
        equipment_id: str,
        gear_id: str,
        gear: dict,
        summary: ImportSummary,
    ) -> int:
        source_record_id = self._gear_source_record(gear_id, gear, summary)
        self.writer.link_equipment_source(equipment_id, source_record_id)
        return source_record_id

    def _link_activity(
        self,
        activity_id: str,
        equipment_id: str,
        source_record_id: int,
        summary: ImportSummary,
    ) -> None:
        """Fill the primary slot, then a secondary one if it is taken.

        A manual link or another import source keeps the primary slot; the
        Intervals gear becomes secondary there and never replaces it.
        """
        existing = self.connection.execute(
            "SELECT equipment_id FROM activity_equipment "
            "WHERE activity_id = ? AND role = 'primary'",
            (activity_id,),
        ).fetchone()
        if existing is not None and existing["equipment_id"] == equipment_id:
            return

        written = self.writer.link_activity_equipment(
            activity_id,
            equipment_id,
            source=SOURCE,
            source_record_id=source_record_id,
            role="primary",
        )
        if not written:
            written = self.writer.link_activity_equipment(
                activity_id,
                equipment_id,
                source=SOURCE,
                source_record_id=source_record_id,
                role="secondary",
            )
        if written:
            summary.gear_linked += 1

    def _record_ambiguous(
        self,
        external_id: str,
        name: str,
        candidates: list[str],
        summary: ImportSummary,
    ) -> None:
        summary.gear_ambiguous += 1
        fingerprint = review_fingerprint(
            [
                AMBIGUOUS_EQUIPMENT,
                GEAR_RECORD_TYPE,
                external_id,
                sorted(candidates),
            ]
        )
        _, created = self.writer.record_review_item(
            category=AMBIGUOUS_EQUIPMENT,
            detail=f'gear "{name}" matches {len(candidates)} equipment rows',
            context={
                "rule": AMBIGUOUS_EQUIPMENT,
                "gear_external_id": external_id,
                "gear_name": name,
                "candidates": candidates,
            },
            severity="info",
            fingerprint=fingerprint,
            import_run_id=summary.run_id,
        )
        summary.review_recorded += int(created)


def _equipment_type(value: object) -> str:
    """Intervals gear type to the canonical equipment type."""
    text = str(value or "").strip().casefold()
    if text == "bike":
        return "bike"
    if text in ("shoe", "shoes"):
        return "shoe"
    return "other"


def _equipment_key(value: object) -> str:
    """Collapsed, case-folded label for an equipment name match."""
    return " ".join(str(value or "").split()).casefold()
