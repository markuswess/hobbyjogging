"""Intervals.icu importer."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime, timezone

from hobbyjogging_core import TrainingWriter
from hobbyjogging_core.import_rules import CONFLICT_FIELDS
from hobbyjogging_core.model import Interval
from hobbyjogging_core.sports import canonical_sport

from .client import IntervalsApi, IntervalsClient
from .devices import resolve_provider_device
from .intervals_common import (
    SOURCE,
    checksum,
    date_prefix,
    number,
    payload_json,
    stable_id,
)
from .intervals_events import (
    EventSyncSummary,
    IntervalsEventSync,
    event_methods,
)
from .intervals_gear import IntervalsGear
from .matching import ActivityMatcher, MatchCandidate, linked_activity
from .metrics import derive_metrics
from .quality import (
    record_ambiguous_match,
    record_field_conflicts,
    record_quality_findings,
    resolve_agreed_field_conflicts,
)

__all__ = [
    "EventSyncSummary",
    "ImportSummary",
    "IntervalsImporter",
    "event_methods",
    "is_empty_interval",
]


@dataclass
class ImportSummary:
    run_id: int
    plan_end: date | None = None
    activities_seen: int = 0
    activities_imported: int = 0
    activities_skipped: int = 0
    wellness_seen: int = 0
    wellness_imported: int = 0
    events_seen: int = 0
    events_imported: int = 0
    events_removed: int = 0
    events_revived: int = 0
    intervals_imported: int = 0
    gear_linked: int = 0
    gear_created: int = 0
    gear_ambiguous: int = 0
    gear_skipped: int = 0
    gear_errors: list[str] = field(default_factory=list)
    ambiguous_matches: list[tuple[str, list[MatchCandidate]]] = field(
        default_factory=list
    )
    review_recorded: int = 0

    @property
    def records_seen(self) -> int:
        return self.activities_seen + self.wellness_seen + self.events_seen

    @property
    def records_imported(self) -> int:
        return self.activities_imported + self.wellness_imported + self.events_imported


@dataclass
class IntervalsImporter:
    """Import activities, wellness, events, and intervals from Intervals.icu."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        client: IntervalsApi | None = None,
    ):
        self.connection = connection
        self.client = client or IntervalsClient()
        self.writer = TrainingWriter(connection)
        self.matcher = ActivityMatcher(connection)
        self.event_sync = IntervalsEventSync(
            connection,
            self.writer,
            self.client,
        )
        self.gear = IntervalsGear(
            connection,
            self.writer,
            self.client,
        )

    def sync_events(
        self,
        start: date,
        end: date,
        *,
        dry_run: bool = False,
        plan_days: int | None = None,
    ) -> EventSyncSummary:
        """Reconcile planned events with the current Intervals calendar."""
        return self.event_sync.sync(
            start,
            end,
            dry_run=dry_run,
            plan_days=plan_days,
        )

    def import_range(
        self,
        start: date,
        end: date,
        *,
        include_intervals: bool = True,
        plan_end: date | None = None,
    ) -> ImportSummary:
        """Import activities/wellness through ``end`` and events through
        ``plan_end``.

        Planned workouts live in the calendar ahead of today, so they use a
        separate horizon. ``plan_end`` defaults to ``end`` and is clamped to
        at least ``end`` so the event range always contains the activity
        range.
        """
        if plan_end is None or plan_end < end:
            plan_end = end

        summary = ImportSummary(
            plan_end=plan_end,
            run_id=self.writer.start_import_run(
                SOURCE,
                {
                    "start": start.isoformat(),
                    "end": end.isoformat(),
                    "plan_end": plan_end.isoformat(),
                    "include_intervals": include_intervals,
                },
            ),
        )

        try:
            activities = list(self.client.activities(start, end) or [])
            wellness = list(self.client.wellness(start, end) or [])
            events = list(self.client.events(start, plan_end) or [])
            interval_payloads = self._fetch_intervals(
                activities,
                include_intervals,
            )
            gear_index = self.gear.index(activities, summary)

            summary.activities_seen = len(activities)
            summary.wellness_seen = len(wellness)
            summary.events_seen = len(events)

            with self.connection:
                for raw in activities:
                    interval_count = self._import_activity(
                        raw,
                        summary,
                        interval_payloads.get(_activity_external_id(raw)),
                        gear_index=gear_index,
                    )
                    if interval_count is None:
                        summary.activities_skipped += 1
                    else:
                        summary.activities_imported += 1
                        summary.intervals_imported += interval_count

                for raw in wellness:
                    if self._import_wellness(raw, summary.run_id):
                        summary.wellness_imported += 1

                event_summary = self.event_sync.sync_payloads(
                    events,
                    start,
                    plan_end,
                    summary.run_id,
                )
                summary.events_imported = (
                    event_summary.new
                    + event_summary.updated
                    + event_summary.unchanged
                    + event_summary.revived
                )
                summary.events_removed = event_summary.removed
                summary.events_revived = event_summary.revived

            self.writer.finish_import_run(
                summary.run_id,
                "success",
                records_seen=summary.records_seen,
                records_imported=summary.records_imported,
                records_skipped=summary.activities_skipped,
            )
            return summary

        except Exception as exc:
            self.connection.rollback()
            self.writer.finish_import_run(
                summary.run_id,
                "failed",
                records_seen=summary.records_seen,
                records_imported=summary.records_imported,
                records_skipped=summary.activities_skipped,
                error=str(exc),
            )
            raise

    def import_activity(
        self,
        external_id: str,
        *,
        force: bool = False,
        include_intervals: bool = False,
    ) -> ImportSummary:
        """Re-import one Intervals activity by its external id.

        ``force=True`` lets Intervals take ownership of non-manual fields
        even when another source currently owns them. This is the human
        trust decision used by triage; a normal range import never sets it.
        """
        summary = ImportSummary(
            run_id=self.writer.start_import_run(
                SOURCE,
                {
                    "activity": external_id,
                    "force": force,
                    "include_intervals": include_intervals,
                },
            )
        )

        try:
            raw = self.client.activity(external_id)
            interval_payload = (
                list(raw.get("icu_intervals") or [])
                if include_intervals
                else None
            )
            summary.activities_seen = 1

            with self.connection:
                interval_count = self._import_activity(
                    raw,
                    summary,
                    interval_payload,
                    force=force,
                    gear_index=self.gear.index([raw], summary),
                )

            if interval_count is None:
                summary.activities_skipped += 1
            else:
                summary.activities_imported += 1
                summary.intervals_imported += interval_count

            self.writer.finish_import_run(
                summary.run_id,
                "success",
                records_seen=summary.records_seen,
                records_imported=summary.records_imported,
                records_skipped=summary.activities_skipped,
            )
            return summary

        except Exception as exc:
            self.connection.rollback()
            self.writer.finish_import_run(
                summary.run_id,
                "failed",
                records_seen=summary.records_seen,
                records_imported=summary.records_imported,
                records_skipped=summary.activities_skipped,
                error=str(exc),
            )
            raise

    def _fetch_intervals(
        self,
        activities: list[dict],
        include_intervals: bool,
    ) -> dict[str, list[dict] | None]:
        if not include_intervals:
            return {}

        result: dict[str, list[dict] | None] = {}
        for raw in activities:
            external_id = _activity_external_id(raw)
            if external_id is None:
                continue
            if self.writer.is_source_record_excluded(
                source=SOURCE,
                record_type="activity",
                external_id=external_id,
            ):
                continue
            result[external_id] = list(
                self.client.activity_intervals(external_id) or []
            )
        return result

    def _import_activity(
        self,
        raw: dict,
        summary: ImportSummary,
        interval_payload: list[dict] | None,
        *,
        force: bool = False,
        gear_index: dict[str, dict] | None = None,
    ) -> int | None:
        external_id = _activity_external_id(raw)
        if external_id is None:
            return None
        if external_id in {id for id, _ in summary.ambiguous_matches}:
            return None
        if self.writer.is_source_record_excluded(
            source=SOURCE,
            record_type="activity",
            external_id=external_id,
        ):
            return None

        payload = payload_json(raw)
        source_record_id = self.writer.upsert_source_record(
            source=SOURCE,
            record_type="activity",
            external_id=external_id,
            checksum=checksum(payload),
            payload_json=payload,
            import_run_id=summary.run_id,
        )
        activity_id, match_method, confidence = self._resolve_activity(
            raw,
            summary,
            external_id,
            source_record_id,
        )
        if activity_id is None:
            return None

        values = _activity_values(raw)
        device_id = (
            None
            if _fit_backed(self.connection, activity_id)
            else resolve_provider_device(
                self.connection,
                self.writer,
                raw.get("device_name"),
            )
        )
        if device_id is not None:
            values["device_id"] = device_id
        conflicts = self.writer.upsert_activity(
            activity_id,
            values,
            source=SOURCE,
            source_record_id=source_record_id,
            force=force,
        )
        summary.review_recorded += record_field_conflicts(
            self.writer,
            activity_id=activity_id,
            source_record_id=source_record_id,
            import_run_id=summary.run_id,
            conflicts=conflicts,
        )
        resolve_agreed_field_conflicts(
            self.writer,
            activity_id=activity_id,
            fields=(
                (set(values) & CONFLICT_FIELDS)
                - {conflict.field_name for conflict in conflicts}
            ),
        )
        self._replace_tags(
            activity_id,
            raw.get("tags"),
            source_record_id=source_record_id,
        )
        self.writer.upsert_activity_weather(
            activity_id,
            source=SOURCE,
            source_record_id=source_record_id,
            temp_c=(
                number(raw.get("average_weather_temp"))
                if raw.get("has_weather")
                else None
            ),
        )
        self.writer.upsert_activity_metrics(
            activity_id,
            source=SOURCE,
            source_record_id=source_record_id,
            **derive_metrics(SOURCE, raw, str(values.get("sport") or "")),
        )
        self.writer.link_activity_source(
            activity_id,
            source_record_id,
            match_method=match_method,
            confidence=confidence,
        )
        if gear_index:
            self.gear.link(
                activity_id,
                raw.get("gear"),
                gear_index,
                summary,
            )
        self.writer.set_activity_zone_times(
            activity_id,
            "pace",
            _number_list(raw.get("pace_zone_times")),
        )
        self.writer.set_activity_zone_times(
            activity_id,
            "hr",
            _number_list(raw.get("icu_hr_zone_times")),
        )

        summary.review_recorded += record_quality_findings(
            self.writer,
            activity_id=activity_id,
            source_record_id=source_record_id,
            import_run_id=summary.run_id,
            sport=str(values.get("sport") or ""),
            duration_s=float(values.get("duration_s") or 0),
            elapsed_s=float(values.get("elapsed_s") or 0),
            distance_m=float(values.get("distance_m") or 0),
            moving_s=(
                float(values["moving_s"])
                if values.get("moving_s") is not None
                else None
            ),
            local_date=values.get("local_date"),
            started_at_utc=values.get("started_at_utc"),
            tz_offset_min=values.get("tz_offset_min"),
        )

        if interval_payload is None:
            return 0

        interval_payload_json = payload_json(interval_payload)
        interval_source_id = self.writer.upsert_source_record(
            source=SOURCE,
            record_type="intervals",
            external_id=external_id,
            checksum=checksum(interval_payload_json),
            payload_json=interval_payload_json,
            import_run_id=summary.run_id,
        )
        intervals = [
            interval
            for interval in (
                _to_interval(item) for item in interval_payload
            )
            if not is_empty_interval(interval)
        ]
        self.writer.replace_activity_intervals(
            activity_id,
            intervals,
            source_record_id=interval_source_id,
            source=SOURCE,
        )
        return len(intervals)

    def _replace_tags(
        self,
        activity_id: str,
        value: object,
        *,
        source_record_id: int,
    ) -> None:
        """Replace this source's tags, leaving every other set alone.

        Intervals always sends the ``tags`` list (empty when untagged), so an
        emptied list clears the source's own tags; manual, sheet and Runalyze
        tags are different rows and survive. A re-import with the same set
        writes nothing.
        """
        wanted = _tag_list(value)
        existing = {
            row["tag"]
            for row in self.connection.execute(
                "SELECT tag FROM activity_tags "
                "WHERE activity_id = ? AND source = ? AND is_manual = 0",
                (activity_id, SOURCE),
            )
        }
        if existing == set(wanted):
            return
        self.writer.replace_activity_tags(
            activity_id,
            wanted,
            source=SOURCE,
            source_record_id=source_record_id,
        )

    def _resolve_activity(
        self,
        raw: dict,
        summary: ImportSummary,
        external_id: str,
        source_record_id: int,
    ) -> tuple[str | None, str, float | None]:
        existing_link = linked_activity(self.connection, source_record_id)

        if existing_link is not None:
            activity_id = existing_link["activity_id"]
            if self.writer.is_activity_excluded(activity_id):
                return None
            return (
                activity_id,
                existing_link["match_method"] or "external_id",
                existing_link["confidence"],
            )

        matches = self.matcher.find(
            started_at_utc=str(raw.get("start_date") or ""),
            source=SOURCE,
            elapsed_s=number(raw.get("elapsed_time")) or 0.0,
            duration_s=number(raw.get("moving_time")) or 0.0,
        )

        if len(matches) > 1:
            summary.ambiguous_matches.append((external_id, matches))
            summary.review_recorded += record_ambiguous_match(
                self.writer,
                source_record_id=source_record_id,
                external_id=external_id,
                candidates=matches,
                import_run_id=summary.run_id,
            )
            return None, "", None

        if matches:
            match = matches[0]
            return match.activity_id, match.match_method, match.confidence

        return stable_id("activity", external_id), "created", None

    def _import_wellness(self, raw: dict, run_id: int) -> bool:
        value = raw.get("id") or raw.get("date")
        local_date = date_prefix(value)
        if local_date is None:
            return False

        payload = payload_json(raw)
        source_record_id = self.writer.upsert_source_record(
            source=SOURCE,
            record_type="wellness",
            external_id=local_date,
            checksum=checksum(payload),
            payload_json=payload,
            import_run_id=run_id,
        )
        self.writer.upsert_wellness(
            local_date=local_date,
            source_record_id=source_record_id,
            hrv=number(raw.get("hrv")),
            resting_hr=number(raw.get("restingHR")),
            sleep_s=number(raw.get("sleepSecs")),
            sleep_score=number(raw.get("sleepScore")),
            sleep_quality=number(raw.get("sleepQuality")),
            spo2=number(raw.get("spO2")),
            weight_kg=number(raw.get("weight")),
            steps=_int(raw.get("steps")),
            floors_climbed=_int(raw.get("floorsClimbed")),
            ctl=number(raw.get("ctl")),
            atl=number(raw.get("atl")),
        )
        return True

def _activity_external_id(raw: dict) -> str | None:
    value = raw.get("id")
    return str(value) if value is not None else None


def _fit_backed(connection: sqlite3.Connection, activity_id: str) -> bool:
    """True when FIT already supplies this activity's recorder.

    A provider name fills ``device_id`` only when the activity has no FIT
    source; otherwise the FIT serial is the identity and a provider row would
    be a duplicate nobody references.
    """
    row = connection.execute(
        """
        SELECT 1
        FROM activity_sources als
        JOIN source_records sr ON sr.id = als.source_record_id
        WHERE als.activity_id = ? AND sr.source = 'fit'
        LIMIT 1
        """,
        (activity_id,),
    ).fetchone()
    return row is not None


def _activity_values(raw: dict) -> dict[str, object]:
    local_date = date_prefix(
        raw.get("start_date_local") or raw.get("start_date")
    )
    if local_date is None:
        raise ValueError(f"Activity has no usable date: {raw.get('id')}")

    values: dict[str, object] = {
        "local_date": local_date,
        "sport": canonical_sport(raw.get("type")),
        "name": str(raw.get("name") or ""),
        "description": str(raw.get("description") or ""),
        # Garmin records timer/recording time. Intervals' recording time is
        # the equivalent; moving_time is only a fallback for old payloads.
        "duration_s": (
            number(raw.get("icu_recording_time"))
            or number(raw.get("moving_time"))
            or 0.0
        ),
        "elapsed_s": number(raw.get("elapsed_time")) or 0.0,
        "distance_m": number(raw.get("distance")) or 0.0,
    }

    optional = {
        "started_at_utc": raw.get("start_date"),
        "tz_offset_min": _tz_offset_min(raw),
        "sub_sport": raw.get("sub_type"),
        "moving_s": number(raw.get("moving_time")),
        "avg_hr": number(raw.get("average_heartrate")),
        "max_hr": number(raw.get("max_heartrate")),
        "elevation_gain_m": number(raw.get("total_elevation_gain")),
        "elevation_loss_m": number(raw.get("total_elevation_loss")),
        "training_load": number(raw.get("icu_training_load")),
        "rpe": number(raw.get("icu_rpe")),
        "feel": _int(raw.get("feel")),
        "intensity": _fraction(raw.get("icu_intensity")),
    }
    values.update(
        {
            key: value
            for key, value in optional.items()
            if value is not None
        }
    )
    return values


def _to_interval(raw: dict) -> Interval:
    return Interval(
        group_id=raw.get("group_id"),
        type=str(raw.get("type") or ""),
        start_time=str(raw.get("start_time") or ""),
        duration_s=number(raw.get("moving_time")) or 0.0,
        distance_m=number(raw.get("distance")) or 0.0,
        avg_hr=number(raw.get("average_heartrate")),
        max_hr=number(raw.get("max_heartrate")),
    )


def is_empty_interval(interval: Interval) -> bool:
    """True for the 1 s / 0 m artifact Intervals appends to an activity.

    Intervals adds a trailing ``RECOVERY`` interval with one second and no
    distance. It carries no training information; the raw payload keeps it as
    provenance, but the stored interval set drops it. Genuine short segments
    (2 s or more, or any distance) survive.
    """
    return (
        (interval.duration_s or 0) <= 1
        and (interval.distance_m or 0) < 1
    )


def _fraction(value: object) -> float | None:
    result = number(value)
    if result is None:
        return None
    return result / 100 if result > 1 else result


def _int(value: object) -> int | None:
    result = number(value)
    return int(result) if result is not None else None


def _number_list(value: object) -> list[float]:
    if not isinstance(value, list):
        return []
    return [float(item) for item in value if item is not None]


def _tag_list(value: object) -> list[str]:
    """Intervals activity tags: a list of strings, empty when untagged."""
    if not isinstance(value, list):
        return []
    tags: list[str] = []
    for item in value:
        text = str(item or "").strip()
        if text and text not in tags:
            tags.append(text)
    return tags


def _tz_offset_min(raw: dict) -> int | None:
    start = raw.get("start_date")
    local = raw.get("start_date_local")
    if not isinstance(start, str) or not isinstance(local, str):
        return None

    try:
        utc = datetime.fromisoformat(start.replace("Z", "+00:00"))
        local_time = datetime.fromisoformat(local)
    except ValueError:
        return None

    if utc.tzinfo is not None:
        utc = utc.astimezone(timezone.utc).replace(tzinfo=None)
    if local_time.tzinfo is not None:
        local_time = local_time.replace(tzinfo=None)

    return int((local_time - utc).total_seconds() / 60)
