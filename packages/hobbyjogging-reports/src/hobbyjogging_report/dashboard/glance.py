"""Headline stats for the Overview tab."""

from __future__ import annotations

from datetime import date, timedelta

from hobbyjogging_core.model import Activity, Event

from ..analysis import (
    daily_planned_load_split,
    daily_run_load,
    event_zone_seconds,
    match_planned_events,
    week_start,
    weekly_planned_distance,
    weekly_planned_time,
    weekly_run_distance,
    weekly_time_by_zone,
)
from ..format import fmt_time
from ..html import GlanceStat
from ..model import RecoveryPoint, WeightPoint


def _latest(points, *attributes):
    for point in reversed(points):
        for attribute in attributes:
            value = getattr(point, attribute)

            if value is not None:
                return value

    return None


def _event_hard(event: Event) -> float:
    zones = event_zone_seconds(event, 4)

    return sum(zones[2:4]) if zones is not None else 0.0


def _range_label(start: date, end: date) -> str:
    if start.month == end.month:
        return f"{start:%b} {start.day}–{end.day}"

    return f"{start:%b} {start.day}–{end:%b} {end.day}"


def _ratio(done: float, expected: float) -> float | None:
    return done / expected if expected else None


def overview_glance(
    activities: list[Activity],
    events: list[Event],
    recovery: list[RecoveryPoint],
    weight: list[WeightPoint],
    today: date,
    *,
    zone_config=None,
) -> list[GlanceStat]:
    """This/next week and recovery headline values as glance cards."""
    current = week_start(today)
    current_end = current + timedelta(days=6)
    next_week = current + timedelta(days=7)
    next_end = next_week + timedelta(days=6)
    today_events = [event for event in events if event.date == today]
    matched = match_planned_events(activities, today_events)
    remaining = [
        event
        for event in events
        if event.date > today
        or (event.date == today and event.id not in matched)
    ]

    done_km = sum(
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
    done_time_s = sum(
        sum(week.zones) + week.unzoned
        for week in week_time
    )
    done_hard_s = sum(
        sum(week.zones[2:4])
        for week in week_time
    )
    done_load = sum(
        value
        for _day, value in daily_run_load(activities, current, today)
    )

    current_run, _current_cross = daily_planned_load_split(
        remaining,
        current,
        current_end,
    )
    expected_km = done_km + sum(
        value
        for _week, value in weekly_planned_distance(
            remaining,
            current,
            current_end,
        )
    )
    expected_time_s = done_time_s + sum(
        value
        for _week, value in weekly_planned_time(
            remaining,
            current,
            current_end,
        )
    )
    expected_hard_s = done_hard_s + sum(
        _event_hard(event)
        for event in remaining
        if current <= event.date <= current_end
    )
    expected_load = done_load + sum(
        value
        for _day, value in current_run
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
    planned_hard = sum(
        _event_hard(event)
        for event in events
        if next_week <= event.date <= next_end
    )
    planned_run, _planned_cross = daily_planned_load_split(
        events,
        next_week,
        next_end,
    )
    planned_load = sum(value for _day, value in planned_run)

    resting_hr = _latest(recovery, "resting_hr_avg", "resting_hr")
    hrv = _latest(recovery, "hrv_avg", "hrv")
    sleep_s = _latest(recovery, "sleep_avg", "sleep_s")
    body_weight = _latest(weight, "average_kg", "weight_kg")

    this_note = _range_label(current, current_end)
    next_note = _range_label(next_week, next_end)

    return [
        GlanceStat(
            "This week · km",
            f"{done_km:.0f}/{expected_km:.0f} km",
            note=this_note,
            href="analysis.html#analysis-volume",
            progress=_ratio(done_km, expected_km),
        ),
        GlanceStat(
            "This week · time",
            f"{fmt_time(done_time_s)}/{fmt_time(expected_time_s)}",
            note=this_note,
            href="analysis.html#analysis-time",
            progress=_ratio(done_time_s, expected_time_s),
        ),
        GlanceStat(
            "This week · hard",
            f"{fmt_time(done_hard_s)}/{fmt_time(expected_hard_s)}",
            note=this_note,
            href="analysis.html#analysis-time",
            progress=_ratio(done_hard_s, expected_hard_s),
        ),
        GlanceStat(
            "This week · load",
            f"{done_load:.0f}/{expected_load:.0f}",
            note=this_note,
            href="analysis.html#analysis-load",
            progress=_ratio(done_load, expected_load),
        ),
        GlanceStat(
            "Next week · km",
            f"{planned_km:.0f} km",
            note=next_note,
            href="analysis.html#analysis-volume",
        ),
        GlanceStat(
            "Next week · time",
            fmt_time(planned_time),
            note=next_note,
            href="analysis.html#analysis-time",
        ),
        GlanceStat(
            "Next week · hard",
            fmt_time(planned_hard),
            note=next_note,
            href="analysis.html#analysis-time",
        ),
        GlanceStat(
            "Next week · load",
            f"{planned_load:.0f}",
            note=next_note,
            href="analysis.html#analysis-load",
        ),
        GlanceStat(
            "Resting HR · 7d",
            "-" if resting_hr is None else f"{resting_hr:.0f} bpm",
            note="7-day average",
            href="recovery.html#recovery-trends",
        ),
        GlanceStat(
            "HRV · 7d",
            "-" if hrv is None else f"{hrv:.0f} ms",
            note="7-day average",
            href="recovery.html#recovery-trends",
        ),
        GlanceStat(
            "Sleep · 7d",
            "-" if sleep_s is None else fmt_time(sleep_s),
            note="7-day average",
            href="recovery.html#recovery-trends",
        ),
        GlanceStat(
            "Weight · 7d",
            "-" if body_weight is None else f"{body_weight:.1f} kg",
            note="7-day average",
            href="recovery.html#recovery-weight",
        ),
    ]
