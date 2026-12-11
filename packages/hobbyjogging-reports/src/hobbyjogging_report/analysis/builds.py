"""Marathon builds: the weeks of training that lead into each marathon."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field, replace
from datetime import date, timedelta

from hobbyjogging_core.classify import classify
from hobbyjogging_core.model import Activity, Event

from .common import RUN_TYPES, week_start
from .load import distance_averages
from .zones import normalized_zone_times
from .planned import (
    match_planned_events,
    weekly_planned_distance,
    weekly_planned_time,
)
from .races import RaceResult
from .zones import weekly_planned_time_by_zone

MARATHON_BUCKET = "M"
MARATHON_WEEKS = 18
MARATHON_MIN_M = 40_000.0
MARATHON_MAX_M = 44_500.0


@dataclass(frozen=True)
class BuildWeek:
    """One week of a build, labelled by its distance to the race week.

    Actual values come from the log; ``planned_*`` values come from the event
    calendar. ``planned`` marks a future week whose display uses the plan
    only; ``current`` marks the week in progress, where ``planned_*`` holds
    the remaining runs and the display adds them to the logged values.
    ``zone_times``/``planned_zone_times`` hold the four pace zones, and the
    ``ewma_*`` fields hold the full-history distance averages in km/week.
    """

    label: str
    week_start: date
    distance_km: float = 0.0
    time_s: float = 0.0
    fast_s: float = 0.0
    quality: int = 0
    has_data: bool = False
    planned: bool = False
    current: bool = False
    zone_times: list[float] = field(default_factory=list)
    planned_distance_km: float | None = None
    planned_time_s: float | None = None
    planned_fast_s: float | None = None
    planned_quality: int | None = None
    planned_zone_times: list[float] | None = None
    ewma_7: float | None = None
    ewma_42: float | None = None
    ewma_182: float | None = None


@dataclass(frozen=True)
class BuildSession:
    """One key long or quality session inside a build."""

    date: date
    name: str
    kind: str = ""
    distance_m: float | None = None
    time_s: float | None = None
    planned: bool = False


@dataclass(frozen=True)
class MarathonBuild:
    """One marathon and its leading weeks, oldest build first."""

    name: str
    date: date
    result_s: float | None
    planned: bool
    weeks: list[BuildWeek]
    key_sessions: list[BuildSession] = field(default_factory=list)


def _quality_session(activity: Activity) -> bool:
    """A quality session, with race support/warm-ups left out."""
    category = classify(activity)

    return bool(category.quality and category.kind != "race-support")


def _week_starts(race_date: date, weeks: int) -> list[date]:
    race_week = week_start(race_date)
    first = race_week - timedelta(days=7 * (weeks - 1))

    return [first + timedelta(days=7 * index) for index in range(weeks)]


def _actual_weeks(
    activities: list[Activity],
    week_starts: list[date],
    zone_config=None,
) -> list[BuildWeek]:
    buckets: dict[date, list[Activity]] = {
        start: [] for start in week_starts
    }

    for activity in activities:
        if activity.type not in RUN_TYPES:
            continue

        bucket = buckets.get(week_start(activity.date))

        if bucket is not None:
            bucket.append(activity)

    weeks = []

    for index, start in enumerate(week_starts):
        chunk = buckets[start]
        zone_times = [0.0] * 4

        for activity in chunk:
            for zone_index, seconds in enumerate(
                normalized_zone_times(
                    activity,
                    4,
                    zone_config=zone_config,
                )
            ):
                zone_times[zone_index] += seconds

        weeks.append(
            BuildWeek(
                label=f"T-{len(week_starts) - 1 - index}",
                week_start=start,
                distance_km=sum(
                    activity.distance_m or 0 for activity in chunk
                ) / 1000,
                time_s=sum(
                    activity.duration_s or 0 for activity in chunk
                ),
                fast_s=sum(zone_times[2:4]),
                quality=sum(
                    1 for activity in chunk if _quality_session(activity)
                ),
                has_data=bool(chunk),
                zone_times=zone_times,
            )
        )

    return weeks


def _planned_maps(
    events: list[Event],
    first: date,
    last: date,
) -> tuple[
    dict[date, float],
    dict[date, float],
    dict[date, float],
    dict[date, list[float]],
    dict[date, int],
]:
    distance = dict(weekly_planned_distance(events, first, last))
    time = dict(weekly_planned_time(events, first, last))
    zone_times = {
        week.week: list(week.zones)
        for week in weekly_planned_time_by_zone(
            events,
            first,
            last,
            kind="pace",
        )
    }
    zones = {
        week: sum(values[2:4])
        for week, values in zone_times.items()
    }
    quality: dict[date, int] = defaultdict(int)

    for event in events:
        if (
            event.type in RUN_TYPES
            and event.quality
            and first <= event.date <= last
        ):
            quality[week_start(event.date)] += 1

    return distance, time, zones, zone_times, quality


def _with_plan(
    weeks: list[BuildWeek],
    events: list[Event],
    today: date,
    activities: list[Activity] | None = None,
) -> list[BuildWeek]:
    """Use planned values on future weeks and the rest of the current week.

    Today still belongs to the remaining plan unless an activity already
    matches the planned session.
    """
    distance, time, zones, zone_times, quality = _planned_maps(
        events,
        weeks[0].week_start,
        weeks[-1].week_start + timedelta(days=6),
    )
    planned_weeks = (
        set(distance)
        | set(time)
        | set(zones)
        | set(zone_times)
        | set(quality)
    )
    current_week = week_start(today)
    current_events = [
        event
        for event in events
        if current_week <= event.date <= current_week + timedelta(days=6)
    ]
    matched = match_planned_events(activities or [], current_events)
    remaining = [
        event
        for event in events
        if event.date > today
        or (event.date == today and event.id not in matched)
    ]
    c_distance, c_time, c_zones, c_zone_times, c_quality = _planned_maps(
        remaining,
        current_week,
        current_week + timedelta(days=6),
    )
    current_planned = (
        set(c_distance)
        | set(c_time)
        | set(c_zones)
        | set(c_zone_times)
        | set(c_quality)
    )

    def _replace(week: BuildWeek) -> BuildWeek:
        if week.week_start > today and week.week_start in planned_weeks:
            return replace(
                week,
                planned=True,
                planned_distance_km=distance.get(week.week_start),
                planned_time_s=time.get(week.week_start),
                planned_fast_s=zones.get(week.week_start),
                planned_quality=quality.get(week.week_start, 0),
                planned_zone_times=zone_times.get(week.week_start),
            )

        if week.week_start == current_week and current_week in current_planned:
            return replace(
                week,
                current=True,
                planned_distance_km=c_distance.get(week.week_start),
                planned_time_s=c_time.get(week.week_start),
                planned_fast_s=c_zones.get(week.week_start),
                planned_quality=c_quality.get(week.week_start, 0),
                planned_zone_times=c_zone_times.get(week.week_start),
            )

        return week

    return [_replace(week) for week in weeks]


def _with_averages(
    builds: list[MarathonBuild],
    activities: list[Activity],
    events: list[Event],
    today: date,
) -> list[MarathonBuild]:
    """Attach the full-history distance EWMAs at each build week start."""
    if not builds:
        return builds

    starts = [
        week.week_start
        for build in builds
        for week in build.weeks
    ]
    start = min(starts)
    end = max(starts) + timedelta(days=6)
    points = distance_averages(
        activities,
        start,
        end,
        events=events,
        projected_end=end,
        projection_start=today,
        today=today,
    )
    by_day = {point.date: point for point in points}
    result = []

    for build in builds:
        weeks = []

        for week in build.weeks:
            point = by_day.get(week.week_start)

            if point is None:
                weeks.append(week)
                continue

            weeks.append(
                replace(
                    week,
                    ewma_7=point.fatigue * 7,
                    ewma_42=point.fitness * 7,
                    ewma_182=point.base * 7,
                )
            )

        result.append(replace(build, weeks=weeks))

    return result


def _key_sessions(
    activities: list[Activity],
    events: list[Event],
    start: date,
    end: date,
    today: date,
    *,
    include_plan: bool,
) -> list[BuildSession]:
    """Long-run/quality sessions inside one build, including future plans."""
    found = []

    for activity in activities:
        if not (start <= activity.date <= end):
            continue

        category = classify(activity)

        if category.quality and category.kind != "race-support":
            found.append(
                BuildSession(
                    date=activity.date,
                    name=activity.name or "Run",
                    kind=category.kind,
                    distance_m=activity.distance_m or None,
                    time_s=activity.duration_s or None,
                )
            )

    if include_plan:
        for event in events:
            if not (start <= event.date <= end) or event.date <= today:
                continue
            if event.type not in RUN_TYPES or not event.quality:
                continue

            found.append(
                BuildSession(
                    date=event.date,
                    name=event.name or "Planned session",
                    kind=_event_kind(event),
                    distance_m=event.distance_m,
                    time_s=event.duration_s,
                    planned=True,
                )
            )

    return sorted(found, key=lambda session: (session.date, session.name))


def _event_kind(event: Event) -> str:
    """A short label for a planned session from its methods or targets."""
    candidates = [*event.workout_methods, *event.workout_targets]

    return candidates[0] if candidates else "planned"


def build_metric_series(
    build: MarathonBuild,
    metric: str = "volume",
) -> tuple[
    list[tuple[str, float]],
    list[tuple[str, float]],
]:
    """Weekly actual and planned values for one metric.

    ``volume`` is kilometres per week, ``time`` is hours per week and
    ``fast`` is hours in Z3+Z4 per week. Planned weeks without a value for
    the metric are skipped rather than plotted as zero.
    """
    if metric == "time":
        actual_value = lambda week: week.time_s / 3600
        planned_value = lambda week: (
            None if week.planned_time_s is None
            else week.planned_time_s / 3600
        )
    elif metric == "volume":
        actual_value = lambda week: week.distance_km
        planned_value = lambda week: week.planned_distance_km
    elif metric == "fast":
        actual_value = lambda week: week.fast_s / 3600
        planned_value = lambda week: (
            None if week.planned_fast_s is None
            else week.planned_fast_s / 3600
        )
    else:
        raise ValueError(f"unknown build metric: {metric}")

    actual = [
        (week.label, actual_value(week))
        for week in build.weeks
        if week.has_data
    ]
    planned = [
        (week.label, value)
        for week in build.weeks
        if (week.planned or week.current)
        and (value := planned_value(week)) is not None
    ]

    return actual, planned


def build_cumulative_series(
    build: MarathonBuild,
    metric: str = "volume",
) -> tuple[
    list[tuple[str, float]],
    list[tuple[str, float]],
]:
    """Running totals over the build, one point per week.

    Missing weeks hold the total flat instead of leaving a gap, and the
    planned total starts from the last actual point so the two lines join.
    """
    if metric == "time":
        actual_value = lambda week: week.time_s / 3600
        planned_value = lambda week: (
            None if week.planned_time_s is None
            else week.planned_time_s / 3600
        )
    elif metric == "volume":
        actual_value = lambda week: week.distance_km
        planned_value = lambda week: week.planned_distance_km
    elif metric == "fast":
        actual_value = lambda week: week.fast_s / 3600
        planned_value = lambda week: (
            None if week.planned_fast_s is None
            else week.planned_fast_s / 3600
        )
    else:
        raise ValueError(f"unknown build metric: {metric}")

    reach = max(
        (
            index
            for index, week in enumerate(build.weeks)
            if week.has_data or week.planned or week.current
        ),
        default=-1,
    )
    actual: list[tuple[str, float]] = []
    planned: list[tuple[str, float]] = []
    total = 0.0
    plan_started = False

    for index, week in enumerate(build.weeks):
        if week.planned:
            value = planned_value(week)

            if value is None:
                continue

            if not plan_started:
                if actual:
                    planned.append(actual[-1])
                plan_started = True

            total += value
            planned.append((week.label, total))
            continue

        if plan_started or index > reach:
            continue

        if week.has_data:
            total += actual_value(week)

        actual.append((week.label, total))

        if week.current:
            value = planned_value(week)

            if value is None:
                continue

            if not plan_started:
                planned.append(actual[-1])
                plan_started = True

            total += value
            planned.append((week.label, total))

    return actual, planned


def build_volume_series(
    build: MarathonBuild,
) -> tuple[
    list[tuple[str, float]],
    list[tuple[str, float]],
]:
    """Weekly actual and planned volume in km."""
    return build_metric_series(build, "volume")


def _is_marathon_event(event: Event) -> bool:
    methods = {method.strip().lower() for method in event.workout_methods}
    targets = {target.strip().lower() for target in event.workout_targets}

    return (
        event.type in RUN_TYPES
        and "race" in methods | targets
        and event.distance_m is not None
        and MARATHON_MIN_M <= event.distance_m <= MARATHON_MAX_M
    )


def _next_marathon(events: list[Event], today: date) -> Event | None:
    upcoming = [
        event
        for event in events
        if event.date > today and _is_marathon_event(event)
    ]

    return min(upcoming, key=lambda event: event.date, default=None)


def marathon_builds(
    activities: list[Activity],
    results: list[RaceResult],
    events: list[Event],
    today: date,
    *,
    weeks: int = MARATHON_WEEKS,
    zone_config=None,
) -> list[MarathonBuild]:
    """One build per marathon result, plus the next planned marathon.

    Completed builds hold actual training only. The upcoming build shows
    actual values for weeks that have started and planned values (from the
    event calendar) for future weeks that carry a plan.
    """
    if weeks <= 0:
        raise ValueError("weeks must be positive")

    builds = []

    for result in sorted(
        (
            result
            for result in results
            if result.bucket == MARATHON_BUCKET
        ),
        key=lambda result: result.activity.date,
    ):
        name = (
            result.official_name
            or result.activity.name.strip()
            or "Marathon"
        )
        builds.append(
            MarathonBuild(
                name=name,
                date=result.activity.date,
                result_s=result.time_s,
                planned=False,
                weeks=_actual_weeks(
                    activities,
                    _week_starts(result.activity.date, weeks),
                    zone_config,
                ),
                key_sessions=_key_sessions(
                    activities,
                    events,
                    _week_starts(result.activity.date, weeks)[0],
                    result.activity.date,
                    today,
                    include_plan=False,
                ),
            )
        )

    upcoming = _next_marathon(events, today)

    if upcoming is not None:
        name = (upcoming.name or "").strip() or "Marathon"
        starts = _week_starts(upcoming.date, weeks)
        builds.append(
            MarathonBuild(
                name=name,
                date=upcoming.date,
                result_s=None,
                planned=True,
                weeks=_with_plan(
                    _actual_weeks(activities, starts, zone_config),
                    events,
                    today,
                    activities,
                ),
                key_sessions=_key_sessions(
                    activities,
                    events,
                    starts[0],
                    upcoming.date,
                    today,
                    include_plan=True,
                ),
            )
        )

    return _with_averages(builds, activities, events, today)
