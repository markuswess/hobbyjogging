"""Headline stats for the Overview tab."""

from __future__ import annotations

from datetime import date, timedelta

from hobbyjogging_core.model import Activity, Event

from ..analysis import (
    daily_planned_load,
    daily_run_load,
    week_start,
    weekly_planned_distance,
    weekly_planned_time,
    weekly_run_distance,
    weekly_time_by_zone,
)
from ..format import fmt_time
from ..model import RecoveryPoint, WeightPoint


def _latest(points, *attributes):
    for point in reversed(points):
        for attribute in attributes:
            value = getattr(point, attribute)

            if value is not None:
                return value

    return None


def overview_glance(
    activities: list[Activity],
    events: list[Event],
    recovery: list[RecoveryPoint],
    weight: list[WeightPoint],
    today: date,
    *,
    zone_config=None,
) -> list[tuple[str, str, str]]:
    """This/next week and recovery headline values as stat cards."""
    current = week_start(today)
    next_week = current + timedelta(days=7)
    next_end = next_week + timedelta(days=6)

    distance = sum(
        value
        for week, value in weekly_run_distance(activities)
        if week == current
    )
    week_time = weekly_time_by_zone(
        activities,
        current,
        today,
        zone_count=4,
        zone_config=zone_config,
    )
    time_s = sum(
        sum(week.zones) + week.unzoned
        for week in week_time
    )
    hard_s = sum(
        sum(week.zones[2:4])
        for week in week_time
    )
    load = sum(
        value
        for _day, value in daily_run_load(activities, current, today)
    )

    planned_km = sum(
        value
        for _week, value in weekly_planned_distance(
            events,
            next_week,
            next_end,
        )
    )
    planned_time = sum(
        value
        for _week, value in weekly_planned_time(
            events,
            next_week,
            next_end,
        )
    )
    planned_load = sum(
        value
        for _day, value in daily_planned_load(
            events,
            next_week,
            next_end,
        )
    )

    resting_hr = _latest(recovery, "resting_hr_avg", "resting_hr")
    body_weight = _latest(weight, "average_kg", "weight_kg")

    return [
        ("This week · km", f"{distance:.0f} km", ""),
        ("This week · time", fmt_time(time_s), ""),
        ("This week · hard", fmt_time(hard_s), ""),
        ("This week · load", f"{load:.0f}", ""),
        ("Next week · km", f"{planned_km:.0f} km", ""),
        ("Next week · time", fmt_time(planned_time), ""),
        ("Next week · load", f"{planned_load:.0f}", ""),
        (
            "Resting HR · 7d",
            "-" if resting_hr is None else f"{resting_hr:.0f} bpm",
            "",
        ),
        (
            "Weight · 7d",
            "-" if body_weight is None else f"{body_weight:.1f} kg",
            "",
        ),
    ]
