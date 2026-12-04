"""Canonical data-quality review rules and shared review recording.

The rule set operates on canonical values only (sport, duration, elapsed,
distance) so every source importer can run it, and future backfill scans can
re-apply it to existing activities without knowing where the data came from.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from hobbyjogging_core import TrainingWriter
from hobbyjogging_core.import_rules import (
    NUMERIC_TOLERANCES,
    START_TOLERANCE_S,
)
from hobbyjogging_core.sports import (
    NO_DISTANCE_SPORTS,
    PACE_SPORTS,
    RIDE_SPORTS,
)

from .causes import cause_severity, classify_conflict
from .values import format_field

# Implied whole-activity pace sanity windows, in seconds per kilometer.
# Running and cycling have very different plausible ranges. Cycling rides a
# wide style range (MTB climbs, pushing the bike), so only absurd mismatches
# between distance and duration get flagged.
MIN_RUN_PACE_S_PER_KM = 120.0  # 2:00 /km
MAX_RUN_PACE_S_PER_KM = 600.0  # 10:00 /km
MIN_RIDE_PACE_S_PER_KM = 36.0  # ~100 km/h
MAX_RIDE_PACE_S_PER_KM = 900.0  # 15:00 /km walking pace

# Moving time may legitimately be shorter than recording time (stops, auto
# pause). Flag only a large gap: more than 25% or 10 minutes, whichever is
# greater.
MOVING_TIME_MISMATCH_RATIO = 0.25
MOVING_TIME_MISMATCH_FLOOR_S = 600.0
MOVING_EXCEEDS_RECORDING_S = 60.0

# A recorded local offset must be a real UTC offset. The west/east extremes
# are UTC-12:00 and UTC+14:00.
MIN_TZ_OFFSET_MIN = -12 * 60
MAX_TZ_OFFSET_MIN = 14 * 60

AMBIGUOUS_MATCH = "ambiguous_match"
AMBIGUOUS_EQUIPMENT = "ambiguous_equipment"
CREATE_ACTIVITY = "create_activity"
CONSISTENCY = "consistency"
QUALITY = "quality"
MANUAL_FLAG = "manual_flag"
CONFLICT = "field_conflict"
PERIOD_CANDIDATE = "period_candidate"
DUPLICATE = "duplicate"
WORKOUT_CLASSIFICATION = "workout_classification"

# Every category the CLI accepts, in menu order.
REVIEW_CATEGORIES = (
    AMBIGUOUS_MATCH,
    AMBIGUOUS_EQUIPMENT,
    CREATE_ACTIVITY,
    CONSISTENCY,
    CONFLICT,
    PERIOD_CANDIDATE,
    QUALITY,
    DUPLICATE,
    MANUAL_FLAG,
    WORKOUT_CLASSIFICATION,
)


@dataclass
class PruneSummary:
    checked: int = 0
    resolved: int = 0
    kept: int = 0


@dataclass(frozen=True)
class Finding:
    """One detected review-worthy property of an activity."""

    rule: str
    detail: str
    context: dict
    severity: str = "warn"


def quality_findings(
    *,
    sport: str,
    duration_s: float,
    elapsed_s: float,
    distance_m: float,
    moving_s: float | None = None,
    local_date: str | None = None,
    started_at_utc: str | None = None,
    tz_offset_min: int | None = None,
) -> list[Finding]:
    """Apply the canonical quality rule set to one activity's values."""
    findings: list[Finding] = []

    if duration_s == 0:
        findings.append(
            Finding(
                rule="zero_duration",
                detail=(
                    f"duration is 0 s while elapsed is {elapsed_s:.0f} s"
                    if elapsed_s > 0
                    else "no timing data: duration is 0 s"
                ),
                context={"duration_s": duration_s, "elapsed_s": elapsed_s},
            )
        )

    if moving_s is not None and moving_s > 0 and duration_s > 0:
        difference = duration_s - moving_s
        tolerance = max(
            MOVING_TIME_MISMATCH_FLOOR_S,
            MOVING_TIME_MISMATCH_RATIO * duration_s,
        )
        if moving_s > duration_s + MOVING_EXCEEDS_RECORDING_S:
            findings.append(
                Finding(
                    rule="moving_time_mismatch",
                    detail=(
                        "moving time "
                        f"{format_field('duration_s', moving_s)} exceeds "
                        "recording time "
                        f"{format_field('duration_s', duration_s)}"
                    ),
                    context={
                        "duration_s": duration_s,
                        "moving_s": moving_s,
                        "difference_s": round(difference, 1),
                        "ratio": round(moving_s / duration_s, 3),
                    },
                )
            )
        elif difference > tolerance:
            findings.append(
                Finding(
                    rule="moving_time_mismatch",
                    detail=(
                        "moving time "
                        f"{format_field('duration_s', moving_s)} differs from "
                        "recording time "
                        f"{format_field('duration_s', duration_s)} by "
                        f"{format_field('duration_s', difference)} "
                        f"({moving_s / duration_s:.0%} of recording)"
                    ),
                    context={
                        "duration_s": duration_s,
                        "moving_s": moving_s,
                        "difference_s": round(difference, 1),
                        "ratio": round(moving_s / duration_s, 3),
                    },
                )
            )

    pace_sport = (
        sport in PACE_SPORTS and sport not in NO_DISTANCE_SPORTS
    )
    distance_required = pace_sport
    pace_s_per_km = None

    if pace_sport and duration_s > 0 and distance_m > 0:
        pace_s_per_km = duration_s / (distance_m / 1000)

    if distance_m == 0 and distance_required:
        findings.append(
            Finding(
                rule="zero_distance",
                detail="distance is 0 m where distance is expected",
                context={"distance_m": distance_m, "sport": sport},
            )
        )

    if pace_s_per_km is not None:
        if sport in RIDE_SPORTS:
            window = (MIN_RIDE_PACE_S_PER_KM, MAX_RIDE_PACE_S_PER_KM)
        else:
            window = (MIN_RUN_PACE_S_PER_KM, MAX_RUN_PACE_S_PER_KM)

        if not (window[0] <= pace_s_per_km <= window[1]):
            findings.append(
                Finding(
                    rule="implied_pace",
                    detail=(
                        "implied pace "
                        f"{_format_pace(pace_s_per_km)} /km is outside "
                        "the plausible "
                        f"{_format_pace(window[0])}-{_format_pace(window[1])}"
                        " /km window"
                    ),
                    context={
                        "pace_s_per_km": round(pace_s_per_km, 1),
                        "duration_s": duration_s,
                        "distance_m": distance_m,
                        "sport": sport,
                    },
                )
            )

    findings.extend(
        _timezone_findings(
            local_date=local_date,
            started_at_utc=started_at_utc,
            tz_offset_min=tz_offset_min,
        )
    )

    return findings


def _timezone_findings(
    *,
    local_date: str | None,
    started_at_utc: str | None,
    tz_offset_min: int | None,
) -> list[Finding]:
    """Check that the UTC start plus the recorded offset lands on the day.

    The date stays owner-tracked: a disagreement opens a review item instead
    of rewriting anything. A missing start or offset is not evidence, so it
    stays quiet.
    """
    if not started_at_utc or tz_offset_min is None:
        return []

    moment = _parse_utc(started_at_utc)
    if moment is None:
        return [
            Finding(
                rule="started_at_invalid",
                detail=(
                    f"started_at_utc {started_at_utc!r} is not an ISO "
                    "timestamp"
                ),
                context={"started_at_utc": str(started_at_utc)},
            )
        ]

    # A normalised stamp keeps the fingerprint stable between an import (which
    # may hold a pretty-printed timestamp) and a later scan of the stored row.
    timestamp = moment.isoformat()

    try:
        offset: int | None = int(tz_offset_min)
    except (TypeError, ValueError):
        offset = None

    if offset is None or not (
        MIN_TZ_OFFSET_MIN <= offset <= MAX_TZ_OFFSET_MIN
    ):
        return [
            Finding(
                rule="tz_offset_out_of_range",
                detail=(
                    f"tz offset {tz_offset_min} min is outside the plausible "
                    f"{MIN_TZ_OFFSET_MIN}..{MAX_TZ_OFFSET_MIN} min range"
                ),
                context={
                    "started_at_utc": timestamp,
                    "tz_offset_min": tz_offset_min,
                    "min_offset_min": MIN_TZ_OFFSET_MIN,
                    "max_offset_min": MAX_TZ_OFFSET_MIN,
                },
            )
        ]

    if not local_date:
        return []

    computed = (moment + timedelta(minutes=offset)).date()
    recorded = str(local_date)[:10]
    if computed.isoformat() == recorded:
        return []

    return [
        Finding(
            rule="local_date_mismatch",
            detail=(
                "started_at_utc + tz_offset_min is "
                f"{computed.isoformat()}, not local_date {recorded}"
            ),
            context={
                "started_at_utc": timestamp,
                "tz_offset_min": offset,
                "local_date": recorded,
                "computed_local_date": computed.isoformat(),
            },
        )
    ]


def _parse_utc(value: str) -> datetime | None:
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def record_quality_findings(
    writer: TrainingWriter,
    *,
    activity_id: str | None,
    source_record_id: int | None,
    import_run_id: int | None,
    sport: str,
    duration_s: float,
    elapsed_s: float,
    distance_m: float,
    moving_s: float | None = None,
    local_date: str | None = None,
    started_at_utc: str | None = None,
    tz_offset_min: int | None = None,
) -> int:
    """Run the quality rules and record findings as review items.

    Returns the number of newly inserted review items; known fingerprints
    stay untouched.
    """
    recorded = 0

    for finding in quality_findings(
        sport=sport,
        duration_s=duration_s,
        elapsed_s=elapsed_s,
        distance_m=distance_m,
        moving_s=moving_s,
        local_date=local_date,
        started_at_utc=started_at_utc,
        tz_offset_min=tz_offset_min,
    ):
        # The source record stays on the item for provenance, but it must not
        # be part of the identity: an import and a later `review scan` detect
        # the same canonical finding and must share one fingerprint.
        scope = [finding.rule, activity_id, finding.context]
        _, created = writer.record_review_item(
            category=QUALITY,
            detail=finding.detail,
            context={**finding.context, "rule": finding.rule},
            severity=finding.severity,
            fingerprint=review_fingerprint(scope),
            activity_id=activity_id,
            source_record_id=source_record_id,
            import_run_id=import_run_id,
        )
        recorded += created

    return recorded


def record_ambiguous_match(
    writer: TrainingWriter,
    *,
    source_record_id: int,
    external_id: str,
    candidates: list,
    import_run_id: int | None,
    reason: str = "",
) -> int:
    """Persist an ambiguous match as an open review item.

    `candidates` is a list of MatchCandidate objects (or objects with
    activity_id, match_method, and confidence attributes). A ``reason`` marks
    a temporal match that failed the distance check, so the item explains why
    a single candidate is still not a link.
    """
    context = {
        "external_id": external_id,
        "candidates": [
            {
                "activity_id": candidate.activity_id,
                "match_method": candidate.match_method,
                "confidence": candidate.confidence,
            }
            for candidate in candidates
        ],
    }
    if reason:
        context["reason"] = reason

    if reason:
        noun = "candidate" if len(candidates) == 1 else "candidates"
        detail = (
            f"{reason.replace('_', ' ')}: "
            f"{len(candidates)} {noun} "
            f"({', '.join(c.activity_id for c in candidates)})"
        )
    else:
        detail = (
            "ambiguous match: "
            f"{len(candidates)} candidate activities "
            f"({', '.join(c.activity_id for c in candidates)})"
        )

    _, created = writer.record_review_item(
        category=AMBIGUOUS_MATCH,
        detail=detail,
        context=context,
        severity="warn",
        fingerprint=review_fingerprint(
            [AMBIGUOUS_MATCH, source_record_id, external_id]
            + sorted(c.activity_id for c in candidates)
        ),
        source_record_id=source_record_id,
        import_run_id=import_run_id,
    )
    return int(created)


def refresh_activity_quality(
    writer: TrainingWriter,
    *,
    activity_id: str,
    resolve_item_id: int | None = None,
    resolve_note: str = "manual edit",
) -> list[Finding]:
    """Re-evaluate the quality rules after a manual edit.

    Resolves the triggering review item and every open quality item whose
    fingerprint no longer matches the current values (fixed or superseded),
    then records fresh findings for the new values. Returns the current
    findings so callers can report ``quality: ok`` or what remains.
    """
    row = writer.connection.execute(
        """
        SELECT sport, duration_s, elapsed_s, distance_m, moving_s,
               local_date, started_at_utc, tz_offset_min
        FROM activities WHERE id = ?
        """,
        (activity_id,),
    ).fetchone()

    if row is None:
        raise ValueError(f"unknown activity: {activity_id}")

    sport = row["sport"] or ""
    duration_s = row["duration_s"] or 0
    elapsed_s = row["elapsed_s"] or 0
    distance_m = row["distance_m"] or 0
    moving_s = row["moving_s"]
    local_date = row["local_date"]
    started_at_utc = row["started_at_utc"]
    tz_offset_min = row["tz_offset_min"]

    findings = quality_findings(
        sport=sport,
        duration_s=duration_s,
        elapsed_s=elapsed_s,
        distance_m=distance_m,
        moving_s=moving_s,
        local_date=local_date,
        started_at_utc=started_at_utc,
        tz_offset_min=tz_offset_min,
    )
    current_fingerprints = {
        review_fingerprint([finding.rule, activity_id, finding.context])
        for finding in findings
    }

    if resolve_item_id is not None:
        item = writer.review_item(resolve_item_id)
        if item is not None and item["status"] == "open":
            writer.set_review_status(
                resolve_item_id,
                "resolved",
                note=resolve_note,
            )

    for item in writer.review_items(category=QUALITY, status="open"):
        if item["activity_id"] != activity_id:
            continue
        if (
            item["id"] != resolve_item_id
            and item["fingerprint"] in current_fingerprints
        ):
            continue
        writer.set_review_status(item["id"], "resolved", note=resolve_note)

    record_quality_findings(
        writer,
        activity_id=activity_id,
        source_record_id=None,
        import_run_id=None,
        sport=sport,
        duration_s=duration_s,
        elapsed_s=elapsed_s,
        distance_m=distance_m,
        moving_s=moving_s,
        local_date=local_date,
        started_at_utc=started_at_utc,
        tz_offset_min=tz_offset_min,
    )

    return findings


def record_manual_flag(
    writer: TrainingWriter,
    *,
    activity_id: str,
    category: str,
    detail: str,
    severity: str,
) -> int:
    """Flag an activity manually; re-flagging the same content is a no-op."""
    _, created = writer.record_review_item(
        category=category,
        detail=detail,
        severity=severity,
        fingerprint=review_fingerprint([category, activity_id, detail]),
        activity_id=activity_id,
    )
    return int(created)


def record_field_conflicts(
    writer: TrainingWriter,
    *,
    activity_id: str,
    source_record_id: int | None,
    import_run_id: int | None,
    conflicts: list,
) -> int:
    """Record cross-source field disagreements as review items.

    One item per differing field. Re-recording an identical conflict is a
    no-op (fingerprint over sources and normalized values); when the values
    involved change, older open conflict items for the same activity+field
    are superseded so only the current state stays open.
    """
    recorded = 0

    for conflict in conflicts:
        cause, cause_note = classify_conflict(
            writer.connection,
            activity_id=activity_id,
            field_name=conflict.field_name,
            current_source=conflict.current_source,
            current_value=conflict.current_value,
            incoming_source=conflict.incoming_source,
            incoming_value=conflict.incoming_value,
            incoming_source_record_id=(
                conflict.source_record_id or source_record_id
            ),
        )
        context = {
            "rule": "field_conflict",
            "field": conflict.field_name,
            "current": {
                "source": conflict.current_source,
                "value": conflict.current_value,
            },
            "incoming": {
                "source": conflict.incoming_source,
                "value": conflict.incoming_value,
            },
            "cause": cause,
            "cause_note": cause_note,
        }
        fingerprint = review_fingerprint(
            [
                CONFLICT,
                activity_id,
                conflict.field_name,
                conflict.current_source,
                conflict.incoming_source,
                _conflict_signature(
                    conflict.field_name, conflict.current_value
                ),
                _conflict_signature(
                    conflict.field_name, conflict.incoming_value
                ),
            ]
        )

        # Leave an unchanged conflict untouched; supersede older ones whose
        # values no longer match the current disagreement.
        for item in writer.review_items(category=CONFLICT, status="open"):
            if (
                item["activity_id"] == activity_id
                and item["fingerprint"] != fingerprint
                and json.loads(item["context_json"] or "{}").get("field")
                == conflict.field_name
            ):
                writer.set_review_status(
                    item["id"],
                    "resolved",
                    note="superseded: field conflict changed",
                )

        detail = (
            f"{conflict.field_name} differs: {conflict.current_source} has "
            f"{format_field(conflict.field_name, conflict.current_value)}, "
            f"{conflict.incoming_source} reports "
            f"{format_field(conflict.field_name, conflict.incoming_value)}"
        )
        _, created = writer.record_review_item(
            category=CONFLICT,
            detail=detail,
            context=context,
            severity=cause_severity(cause),
            fingerprint=fingerprint,
            activity_id=activity_id,
            source_record_id=source_record_id,
            import_run_id=import_run_id,
        )
        recorded += created

    return recorded


def prune_field_conflicts(
    writer: TrainingWriter,
    *,
    dry_run: bool = False,
) -> PruneSummary:
    """Resolve open field conflicts whose recorded values now agree.

    The comparison uses the same tolerances as the writer. This is the
    manual/one-off twin of the automatic cleanup performed after an import.
    """
    summary = PruneSummary()

    for item in writer.review_items(
        category=CONFLICT,
        status="open",
    ):
        summary.checked += 1
        try:
            context = json.loads(item["context_json"] or "{}")
        except ValueError:
            summary.kept += 1
            continue

        field = context.get("field")
        current = (context.get("current") or {}).get("value")
        incoming = (context.get("incoming") or {}).get("value")

        if not field or not _conflict_values_agree(
            field,
            current,
            incoming,
        ):
            summary.kept += 1
            continue

        summary.resolved += 1
        if not dry_run:
            writer.set_review_status(
                item["id"],
                "resolved",
                note=f"pruned: {field} values agree",
            )

    if not dry_run:
        writer.connection.commit()

    return summary


def resolve_agreed_field_conflicts(
    writer: TrainingWriter,
    *,
    activity_id: str,
    fields: set[str],
    note: str = "reimport: values agree",
) -> int:
    """Resolve old conflicts for fields that no longer conflict on import."""
    if not fields:
        return 0

    rows = writer.connection.execute(
        """
        SELECT id, context_json FROM review_items
        WHERE category = ? AND status = 'open' AND activity_id = ?
        """,
        (CONFLICT, activity_id),
    ).fetchall()

    resolved = 0
    for item in rows:
        try:
            context = json.loads(item["context_json"] or "{}")
        except ValueError:
            continue
        if context.get("field") not in fields:
            continue

        writer.set_review_status(item["id"], "resolved", note=note)
        resolved += 1
    return resolved


def _conflict_values_agree(
    field_name: str,
    current: object,
    incoming: object,
) -> bool:
    if current is None or incoming is None:
        return False

    if field_name == "started_at_utc":
        try:
            difference = abs(
                (_timestamp(current) - _timestamp(incoming)).total_seconds()
            )
        except (TypeError, ValueError):
            return current == incoming
        return difference <= START_TOLERANCE_S

    if (
        field_name in NUMERIC_TOLERANCES
        and isinstance(current, (int, float))
        and isinstance(incoming, (int, float))
    ):
        relative, absolute = NUMERIC_TOLERANCES[field_name]
        tolerance = max(absolute, relative * abs(float(current)))
        return abs(float(current) - float(incoming)) <= tolerance

    return current == incoming


def _timestamp(value: object) -> datetime:
    moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _conflict_signature(field_name: str, value: object) -> object:
    """Normalize a value so repeated imports produce stable fingerprints."""
    if isinstance(value, (int, float)):
        if field_name in ("duration_s", "elapsed_s", "distance_m"):
            return round(float(value), 1)
        return round(float(value), 2)
    return value


def review_fingerprint(parts: list) -> str:
    """Stable content hash for idempotent review-item detection."""
    payload = json.dumps(
        parts,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _format_pace(pace_s_per_km: float) -> str:
    minutes = int(pace_s_per_km // 60)
    seconds = int(round(pace_s_per_km % 60))
    if seconds == 60:
        minutes += 1
        seconds = 0
    return f"{minutes}:{seconds:02d}"
