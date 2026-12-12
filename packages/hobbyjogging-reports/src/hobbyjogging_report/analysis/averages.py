"""EWMA and rolling-average helpers shared by load, distance, and time."""

from __future__ import annotations

from datetime import date, timedelta

from ..model import AverageWindows
from ..series import alpha_from_time_constant, daily_sums, ewma
from .common import RUN_TYPES

DEFAULT_AVERAGE_WINDOWS = AverageWindows()
AVERAGE_WARMUP_FACTOR = 5


def average_warmup_days(windows: AverageWindows | None = None) -> int:
    """Days of history needed before a load chart's display range."""
    windows = windows or DEFAULT_AVERAGE_WINDOWS
    return AVERAGE_WARMUP_FACTOR * max(
        windows.base,
        windows.fitness,
        windows.fatigue,
    )


def _ewma_columns(
    series: list[tuple[date, float]],
    windows: AverageWindows,
) -> tuple[list[float], list[float], list[float]]:
    """Return the base, fitness, and fatigue EWMA columns."""
    values = [value for _, value in series]

    return (
        ewma(values, alpha_from_time_constant(windows.base)),
        ewma(values, alpha_from_time_constant(windows.fitness)),
        ewma(values, alpha_from_time_constant(windows.fatigue)),
    )


def _average_rows(
    series: list[tuple[date, float]],
    start: date,
    windows: AverageWindows,
    *,
    projected_start: date | None = None,
) -> list[tuple[date, float, float, float, float, bool]]:
    """Return ``(date, value, base, fitness, fatigue, projected)`` rows."""
    base, fitness, fatigue = _ewma_columns(series, windows)

    return [
        (
            day,
            value,
            base_value,
            fitness_value,
            fatigue_value,
            projected_start is not None and day >= projected_start,
        )
        for (day, value), base_value, fitness_value, fatigue_value in zip(
            series,
            base,
            fitness,
            fatigue,
        )
        if day >= start
    ]


def _series_cutoff(
    end: date,
    projection_start: date,
    projected: bool,
    today: date | None,
) -> date:
    """The report day a measured series ends on, before the run check."""
    if projected:
        return projection_start
    if today is None:
        return end
    return min(end, today)


def _measured_end(
    activities,
    cutoff: date,
    today: date | None,
) -> date:
    """End a measured series at yesterday when today has no run yet.

    A day without a run is a real zero once it is in the past; only the
    current day is incomplete and must not update the averages. The weekly
    bars still cover the current day.
    """
    if today is not None and cutoff == today:
        if not any(
            activity.type in RUN_TYPES and activity.date == cutoff
            for activity in activities
        ):
            return cutoff - timedelta(days=1)

    return cutoff


def _extend_series(
    series: list[tuple[date, float]],
    planned: list[tuple[date, float]],
    projected_end: date,
    *,
    start: date | None = None,
    today: date | None = None,
) -> list[tuple[date, float]]:
    """Continue a daily series with planned values, zero-filling rest days.

    ``start`` is the first projected day; without it the planned list's first
    date is used. Passing it keeps an incomplete current day out of the
    projection even when the plan is empty. A start on ``today`` with no
    planned value moves to tomorrow, so an unplanned current day is neither a
    point nor a zero.
    """
    planned_by_day = dict(planned)

    if start is not None:
        next_day = start

        if (
            today is not None
            and next_day == today
            and planned_by_day.get(today, 0.0) <= 0
        ):
            next_day = today + timedelta(days=1)
    elif planned_by_day:
        next_day = min(planned_by_day)
    else:
        next_day = series[-1][0] + timedelta(days=1)

    return series + daily_sums(planned_by_day, next_day, projected_end)
