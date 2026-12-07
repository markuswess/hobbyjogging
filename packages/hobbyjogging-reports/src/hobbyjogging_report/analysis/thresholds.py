"""Athlete threshold snapshots and official race paces."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from hobbyjogging_core.model import AthleteThreshold, RaceResult

from .common import pace_s_per_km
from .races import riegel_pace_at_duration

RUN_THRESHOLD_SPORT = "run"


@dataclass(frozen=True)
class ThresholdPoint:
    """One dated run threshold snapshot in chart units."""

    date: date
    lthr: float | None
    max_hr: float | None
    pace_s_per_km: float | None


@dataclass(frozen=True)
class RacePacePoint:
    """One official race result's pace, for the threshold chart.

    ``pace_60_s_per_km`` is the Riegel-scaled pace for a 60-minute effort,
    so the chart can show the race pace and its longer-effort equivalent.
    """

    date: date
    pace_s_per_km: float
    name: str
    distance_m: float
    pace_60_s_per_km: float | None = None


def running_thresholds(
    thresholds: list[AthleteThreshold],
) -> list[ThresholdPoint]:
    """Run threshold snapshots, oldest first, with pace in s/km."""
    points = [
        ThresholdPoint(
            date=snapshot.effective_from,
            lthr=snapshot.lthr,
            max_hr=snapshot.max_hr,
            pace_s_per_km=(
                1000.0 / snapshot.threshold_pace_mps
                if snapshot.threshold_pace_mps
                else None
            ),
        )
        for snapshot in thresholds
        if snapshot.sport == RUN_THRESHOLD_SPORT
    ]
    return sorted(points, key=lambda point: point.date)


def threshold_at(
    thresholds: list[ThresholdPoint],
    day: date,
) -> ThresholdPoint | None:
    """The latest run threshold snapshot in effect on ``day``."""
    latest = None

    for point in thresholds:
        if point.date > day:
            break
        latest = point

    return latest


def race_pace_points(
    results: list[RaceResult],
    *,
    trail_activity_ids: set[str] | None = None,
    adjusted_times: Mapping[str, float] | None = None,
) -> list[RacePacePoint]:
    """Official race results with a usable distance and time.

    ``trail_activity_ids`` are the activities stored as ``trail_run``; their
    official results are left off the threshold chart because a trail pace is
    not a road race-pace marker. ``adjusted_times`` replaces the time of an
    HM/M result with its execution-adjusted one.
    """
    points = []
    trail_ids = trail_activity_ids or set()

    for result in results:
        if result.activity_id in trail_ids:
            continue
        if result.date is None or not result.official_distance_m:
            continue
        if not result.official_time_s:
            continue

        time_s = result.official_time_s

        if (
            adjusted_times is not None
            and result.official_distance_m >= 15000.0
        ):
            time_s = adjusted_times.get(result.activity_id, time_s)

        pace = pace_s_per_km(time_s, result.official_distance_m)

        if pace is None:
            continue

        points.append(
            RacePacePoint(
                date=result.date,
                pace_s_per_km=pace,
                name=result.name or "Race",
                distance_m=result.official_distance_m,
                pace_60_s_per_km=riegel_pace_at_duration(
                    result.official_distance_m,
                    time_s,
                ),
            )
        )

    return sorted(points, key=lambda point: point.date)
