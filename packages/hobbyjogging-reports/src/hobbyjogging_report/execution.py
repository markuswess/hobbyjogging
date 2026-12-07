"""Execution-adjusted race times, built from each result's stored detail."""

from __future__ import annotations

from hobbyjogging_core.datasource import DataSource

from .analysis import EXECUTION_LONG_KM, execution_adjusted_time


def execution_adjusted_times(
    source: DataSource,
    results,
) -> dict[str, float]:
    """Adjusted HM/M race times keyed by activity id.

    The model only uses splits, GAP and temperature for long races; a race
    without them is left out and the caller keeps its actual time.
    """
    adjusted = {}

    for result in results:
        if result.distance_m / 1000.0 < EXECUTION_LONG_KM:
            continue

        activity = result.activity
        value = execution_adjusted_time(
            activity,
            source.activity_laps(activity.id),
            source.activity_test_splits(activity.id),
            source.activity_metrics(activity.id),
            source.activity_weather(activity.id),
            distance_m=result.distance_m,
            time_s=result.time_s,
        )

        if value is not None:
            adjusted[activity.id] = value

    return adjusted
