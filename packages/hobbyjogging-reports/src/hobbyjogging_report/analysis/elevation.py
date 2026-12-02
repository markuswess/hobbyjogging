"""Climb, grade-adjusted pace and trail and route evidence."""

from __future__ import annotations

from dataclasses import dataclass

from hobbyjogging_core.model import Activity, Lap, Route

from .common import RUN_TYPES, activity_sort_key

TRAIL_M_PER_KM = 40.0
ROUTE_MIN_SESSIONS = 3

# ACSM's running equation is VO2 = 3.5 + 0.2 · v + 0.9 · v · grade. Holding
# the oxygen cost fixed, the equivalent flat distance is
# ``d + (0.9 / 0.2) · gain = d + 4.5 · gain``. The stored data has per-lap
# gain, not an altitude stream, so this is deliberately coarse.
GRADE_COST = 4.5
MAX_GRADE = 0.30


def climb_per_km(activity: Activity) -> float | None:
    """Stored climb in metres per kilometre, or ``None`` without a gain."""
    if not activity.distance_m or activity.elevation_gain_m is None:
        return None

    return activity.elevation_gain_m / (activity.distance_m / 1000.0)


def lap_gap_pace(laps: list[Lap]) -> float | None:
    """Coarse grade-adjusted pace from per-lap gain, in seconds per km.

    Each lap contributes ``distance + GRADE_COST · gain`` equivalent flat
    metres; gain is capped at ``MAX_GRADE`` of the lap so a barometer spike
    cannot dominate. Returns ``None`` when no lap measured a climb, because
    a flat series would only restate the actual pace.
    """
    time_s = 0.0
    flat_m = 0.0
    measured = False

    for lap in laps:
        if lap.distance_m <= 0 or lap.duration_s <= 0:
            continue

        gain = lap.elevation_gain_m or 0.0
        if gain > 0:
            measured = True
            grade = min(gain / lap.distance_m, MAX_GRADE)
            flat_m += lap.distance_m * (1.0 + GRADE_COST * grade)
        else:
            flat_m += lap.distance_m

        time_s += lap.duration_s

    if not measured or time_s <= 0 or flat_m <= 0:
        return None

    return time_s / flat_m * 1000.0


@dataclass(frozen=True)
class TrailSuggestion:
    """A run that climbs like a trail but is not stored as one."""

    activity: Activity
    m_per_km: float


def trail_suggestions(
    activities: list[Activity],
    *,
    threshold: float = TRAIL_M_PER_KM,
) -> list[TrailSuggestion]:
    """Runs at or above ``threshold`` climb per km, newest first.

    A stored ``trail_run`` is already classified and is not repeated. The
    check uses the stored activity gain, so a run without it produces no
    evidence (the maintenance audit can fall back to lap gain).
    """
    suggestions = []

    for activity in activities:
        if activity.type not in RUN_TYPES or activity.type == "trail_run":
            continue

        climb = climb_per_km(activity)

        if climb is not None and climb >= threshold:
            suggestions.append(TrailSuggestion(activity, climb))

    return sorted(
        suggestions,
        key=lambda suggestion: activity_sort_key(suggestion.activity),
        reverse=True,
    )


@dataclass(frozen=True)
class ClimbSummary:
    """Stored climb coverage over a set of runs."""

    runs: int
    measured: int
    distance_m: float
    gain_m: float

    @property
    def m_per_km(self) -> float | None:
        if not self.distance_m:
            return None
        return self.gain_m / (self.distance_m / 1000.0)


def climb_summary(activities: list[Activity]) -> ClimbSummary:
    """Count runs and sum the stored climb over the measured ones."""
    runs = [
        activity
        for activity in activities
        if activity.type in RUN_TYPES and activity.distance_m > 0
    ]
    measured = [
        activity
        for activity in runs
        if activity.elevation_gain_m is not None
    ]

    return ClimbSummary(
        runs=len(runs),
        measured=len(measured),
        distance_m=sum(activity.distance_m for activity in measured),
        gain_m=sum(activity.elevation_gain_m or 0.0 for activity in measured),
    )


@dataclass(frozen=True)
class RouteDifficulty:
    """Climb evidence for one route, over its measured run sessions."""

    route: Route
    sessions: int
    measured_sessions: int
    distance_m: float
    gain_m: float

    @property
    def name(self) -> str:
        return self.route.name or self.route.external_ref or self.route.id

    @property
    def avg_km(self) -> float:
        if not self.measured_sessions:
            return 0.0
        return self.distance_m / self.measured_sessions / 1000.0

    @property
    def m_per_km(self) -> float:
        if not self.distance_m:
            return 0.0
        return self.gain_m / (self.distance_m / 1000.0)


def route_difficulty(
    activities: list[Activity],
    *,
    min_sessions: int = ROUTE_MIN_SESSIONS,
) -> list[RouteDifficulty]:
    """Routes ranked by stored climb per km, highest first.

    Only run activities count. A route needs ``min_sessions`` run sessions
    with a stored gain, so one summit outing cannot define a route.
    """
    rows: dict[str, dict] = {}

    for activity in activities:
        if activity.type not in RUN_TYPES or activity.distance_m <= 0:
            continue

        for route in activity.routes:
            row = rows.setdefault(
                route.id,
                {
                    "route": route,
                    "sessions": 0,
                    "measured": 0,
                    "distance_m": 0.0,
                    "gain_m": 0.0,
                },
            )
            row["sessions"] += 1

            if activity.elevation_gain_m is None:
                continue

            row["measured"] += 1
            row["distance_m"] += activity.distance_m
            row["gain_m"] += activity.elevation_gain_m

    stats = [
        RouteDifficulty(
            route=row["route"],
            sessions=row["sessions"],
            measured_sessions=row["measured"],
            distance_m=row["distance_m"],
            gain_m=row["gain_m"],
        )
        for row in rows.values()
        if row["measured"] >= min_sessions
    ]

    return sorted(
        stats,
        key=lambda stat: (-stat.m_per_km, stat.name.lower()),
    )
