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


def race_pace_pair(
    source: DataSource,
    activities,
    official,
    trail_activity_ids: set[str],
):
    """Actual and execution-adjusted threshold race-pace points."""
    from .analysis import (
        official_by_activity,
        race_pace_points,
        race_results,
    )

    results = race_results(
        activities,
        official_by_activity(official),
    )
    adjusted = execution_adjusted_times(source, results)
    actual = race_pace_points(
        official,
        trail_activity_ids=trail_activity_ids,
    )
    corrected = race_pace_points(
        [
            result
            for result in official
            if result.activity_id in adjusted
        ],
        trail_activity_ids=trail_activity_ids,
        adjusted_times=adjusted,
    )

    return actual, corrected
