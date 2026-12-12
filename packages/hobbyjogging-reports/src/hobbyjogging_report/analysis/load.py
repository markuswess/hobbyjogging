"""Training-load and running-distance series with EWMA trends."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from hobbyjogging_core.model import Activity, Event

from .averages import (
    DEFAULT_AVERAGE_WINDOWS,
    _average_rows,
    _extend_series,
    _measured_end,
    _series_cutoff,
    average_warmup_days,
)
from .common import RUN_TYPES, week_start
from ..model import AverageWindows, DistancePoint, LoadPoint
from .planned import daily_planned_distance, daily_planned_load_split
from ..series import daily_sums


def weekly_run_distance(activities: list[Activity]) -> list[tuple[date, float]]:
    """Run distance (km) per week, oldest first."""
    totals: dict[date, float] = defaultdict(float)

    for a in activities:
        if a.type in RUN_TYPES:
            totals[week_start(a.date)] += a.distance_m

    return [(week, totals[week] / 1000) for week in sorted(totals)]


def daily_training_load(
    activities: list[Activity],
    start: date,
    end: date,
) -> list[tuple[date, float]]:
    """Sum training load per day, filling rest days with zero."""
    by_day: dict[date, float] = {}

    for activity in activities:
        if not (start <= activity.date <= end):
            continue

        by_day[activity.date] = (
            by_day.get(activity.date, 0.0)
            + (activity.training_load or 0.0)
        )

    return daily_sums(by_day, start, end)


def daily_run_load(
    activities: list[Activity],
    start: date,
    end: date,
) -> list[tuple[date, float]]:
    """Sum running training load per day, filling rest days with zero."""
    by_day: dict[date, float] = {}

    for activity in activities:
        if not (start <= activity.date <= end):
            continue

        if activity.type not in RUN_TYPES:
            continue

        by_day[activity.date] = (
            by_day.get(activity.date, 0.0)
            + (activity.training_load or 0.0)
        )

    return daily_sums(by_day, start, end)


def daily_run_distance(
    activities: list[Activity],
    start: date,
    end: date,
) -> list[tuple[date, float]]:
    """Sum running distance (km) per day, filling rest days with zero."""
    by_day: dict[date, float] = {}

    for activity in activities:
        if not (start <= activity.date <= end):
            continue

        if activity.type not in RUN_TYPES:
            continue

        by_day[activity.date] = (
            by_day.get(activity.date, 0.0)
            + activity.distance_m / 1000
        )

    return daily_sums(by_day, start, end)


def load_metrics(
    activities: list[Activity],
    start: date,
    end: date,
    *,
    windows: AverageWindows | None = None,
    warmup_days: int | None = None,
    events: list[Event] | None = None,
    projected_end: date | None = None,
    projection_start: date | None = None,
    today: date | None = None,
) -> list[LoadPoint]:
    """Return daily load with base, fitness, and fatigue EWMAs.

    ``load`` is running load; other sports ride along as ``cross_load``
    context. The averages are computed from running load only, because cross
    load does not transfer to running fitness (see experiments/README.md).
    ``activities`` must include the warm-up range before ``start`` so the
    long average does not begin at zero mid-report. When ``events`` and
    ``projected_end`` are given, the averages continue through planned
    running load; those points are marked ``projected``.
    """
    windows = windows or DEFAULT_AVERAGE_WINDOWS

    if warmup_days is None:
        warmup_days = average_warmup_days(windows)

    projection_start = projection_start or end
    projected = (
        events is not None
        and projected_end is not None
        and projected_end > projection_start
    )
    cutoff = _series_cutoff(
        end,
        projection_start,
        projected,
        today,
    )
    measured_end = _measured_end(activities, cutoff, today)
    planned_start = measured_end + timedelta(days=1)

    warm_start = start - timedelta(days=warmup_days)
    series = daily_run_load(activities, warm_start, measured_end)
    total_by_day = dict(
        daily_training_load(activities, warm_start, measured_end)
    )
    cross = [
        (day, max(0.0, total_by_day.get(day, 0.0) - value))
        for day, value in series
    ]

    if projected:
        projection_start = planned_start
        planned_run, planned_cross = daily_planned_load_split(
            events,
            planned_start,
            projected_end,
        )

        if planned_start == today and (
            dict(planned_run).get(today, 0.0)
            + dict(planned_cross).get(today, 0.0)
            <= 0
        ):
            planned_start += timedelta(days=1)
            projection_start = planned_start

        series = _extend_series(
            series,
            planned_run,
            projected_end,
            start=planned_start,
        )
        cross = _extend_series(
            cross,
            planned_cross,
            projected_end,
            start=planned_start,
        )
    else:
        projection_start = None

    cross_by_day = dict(cross)

    rows = _average_rows(
        series,
        start,
        windows,
        projected_start=projection_start,
    )

    return [
        LoadPoint(
            date=day,
            load=value,
            base=base,
            fitness=fitness,
            fatigue=fatigue,
            projected=projected_value,
            cross_load=cross_by_day.get(day, 0.0),
        )
        for day, value, base, fitness, fatigue, projected_value in rows
    ]


def distance_averages(
    activities: list[Activity],
    start: date,
    end: date,
    *,
    windows: AverageWindows | None = None,
    warmup_days: int | None = None,
    events: list[Event] | None = None,
    projected_end: date | None = None,
    projection_start: date | None = None,
    today: date | None = None,
) -> list[DistancePoint]:
    """Return daily running distance with its three EWMAs.

    ``activities`` must include the warm-up range before ``start``. When
    ``events`` and ``projected_end`` are given, the averages continue
    through planned distance; those points are marked ``projected``.
    """
    windows = windows or DEFAULT_AVERAGE_WINDOWS

    if warmup_days is None:
        warmup_days = average_warmup_days(windows)

    projection_start = projection_start or end
    projected = (
        events is not None
        and projected_end is not None
        and projected_end > projection_start
    )
    cutoff = _series_cutoff(
        end,
        projection_start,
        projected,
        today,
    )
    measured_end = _measured_end(activities, cutoff, today)
    planned_start = measured_end + timedelta(days=1)

    warm_start = start - timedelta(days=warmup_days)
    series = daily_run_distance(activities, warm_start, measured_end)

    if projected:
        projection_start = planned_start
        series = _extend_series(
            series,
            daily_planned_distance(
                events,
                planned_start,
                projected_end,
            ),
            projected_end,
            start=planned_start,
            today=today,
        )
    else:
        projection_start = None

    rows = _average_rows(
        series,
        start,
        windows,
        projected_start=projection_start,
    )

    return [
        DistancePoint(
            date=day,
            distance_km=value,
            base=base,
            fitness=fitness,
            fatigue=fatigue,
            projected=projected_value,
        )
        for day, value, base, fitness, fatigue, projected_value in rows
    ]
