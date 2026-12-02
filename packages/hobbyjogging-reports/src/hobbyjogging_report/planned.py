"""Planned workouts: the forward table and one event's page report."""

from __future__ import annotations

from datetime import date, timedelta

from hobbyjogging_core.datasource import DataSource
from hobbyjogging_core.model import Activity, Event

from .analysis import event_zone_time
from .format import (
    fmt_clock,
    fmt_time,
    format_event,
    sport_label,
    table_text,
)
from .review import exclude_review


def match_planned_events(
    activities: list[Activity],
    events: list[Event],
) -> dict[str, Activity]:
    """Match events to activities by date and sport, one activity per event.

    Reports do not read ``event_activity_links`` yet, so the dashboard and the
    ``event`` report share this rule; exact links would supersede it.
    """
    pools: dict[tuple[date, str], list[Activity]] = {}

    for activity in activities:
        pools.setdefault((activity.date, activity.type), []).append(activity)

    matches: dict[str, Activity] = {}

    for event in events:
        pool = pools.get((event.date, event.type))

        if pool:
            matches[event.id] = pool.pop(0)

    return matches


def _distance_cell(distance_m: float | None) -> str:
    if not distance_m:
        return "-"
    return f"{distance_m / 1000:.1f} km"


def _load_cell(load: float | None) -> str:
    return "-" if load is None else f"{load:.0f}"


def _zone_cell(event) -> str:
    """Planned time in zones 3 and 4 for the event's own zone kind."""
    seconds = event_zone_time(event, (3, 4))

    if seconds is None:
        return "-"

    return fmt_clock(seconds) if seconds else "0:00"


def planned_report(
    start: date,
    end: date,
    source: DataSource,
    *,
    today: date | None = None,
) -> str:
    """Render a compact table of planned sessions in a forward range.

    The report always starts tomorrow, even when ``start`` is today or in the
    past. Events without a sport type (illness or travel notes) are skipped.
    """
    today = today or date.today()
    start = max(start, today + timedelta(days=1))

    events = sorted(
        (
            event
            for event in source.events(start, end)
            if event.type
        ),
        key=lambda event: (event.date, event.name),
    )

    lines = [
        "# Planned Workouts",
        f"{start} to {end}",
    ]

    if not events:
        lines.append("\n- No planned sessions")
        return "\n".join(lines)

    lines.extend([
        "",
        "| Date | Day | Workout | Sport | Distance | Time | Z3+4 | Load |",
        "|---|---|---|---|---:|---:|---:|---:|",
    ])

    for event in events:
        lines.append(
            f"| {event.date} | {event.date:%a} | "
            f"{table_text(event.name) or '-'} | {sport_label(event)} | "
            f"{_distance_cell(event.distance_m)} | "
            f"{fmt_clock(event.duration_s)} | "
            f"{_zone_cell(event)} | "
            f"{_load_cell(event.training_load)} |"
        )

    if any(event.zone_times for event in events):
        lines.extend([
            "",
            "Z3+4 uses each event's planned zone kind "
            "(pace, HR, or power).",
        ])

    lines.extend(_summary_lines(events, start, end))

    return "\n".join(lines)


def _no_event_report(message: str) -> str:
    return "\n".join(["# Planned Workout", "", f"- {message}."])


def event_report(
    selector: str,
    source: DataSource,
    *,
    include_review: bool = False,
) -> str:
    """Render one planned event, or a day's events, as the event page does.

    The selector is an event id or a ``YYYY-MM-DD`` date. A date may carry
    several planned sessions, so all of that day's typed events are rendered;
    untyped notes (travel, illness) are skipped as in ``planned_report``.
    """
    text = str(selector).strip()

    try:
        day = date.fromisoformat(text)
    except ValueError:
        day = None

    if day is not None:
        events = [
            event
            for event in source.events(day, day)
            if event.type
        ]
    else:
        events = [
            event
            for event in source.events(date.min, date.max)
            if event.type and event.id == text
        ]
        if not events:
            return _no_event_report(
                f"No planned workout matches `{text}`"
            )
        day = events[0].date

    if not events:
        return _no_event_report(f"No planned workout on {day}")

    events.sort(key=lambda event: (event.date, event.name))
    activities, _ = exclude_review(
        source.activities(day, day),
        include_review=include_review,
    )
    matches = match_planned_events(activities, events)
    title = "Planned Workout" if len(events) == 1 else "Planned Workouts"
    lines = [f"# {title} {day}"]

    for event in events:
        lines.extend(
            format_event(
                event,
                matched=matches.get(event.id),
            )
        )

    return "\n".join(lines)


def _summary_lines(events, start: date, end: date) -> list[str]:
    """Weekly-average planned totals for the report range."""
    range_days = max((end - start).days + 1, 1)
    weekly_factor = 7 / range_days

    total_s = sum(event.duration_s or 0 for event in events)
    zone_values = [event_zone_time(event, (3, 4)) for event in events]
    has_zone_data = any(value is not None for value in zone_values)
    zone_s = sum(value or 0 for value in zone_values)

    lines = [
        "",
        "## Summary",
        f"- Total time: {fmt_time(total_s * weekly_factor)} / 7 days",
        "- Z3+4 time: "
        + (
            f"{fmt_time(zone_s * weekly_factor)} / 7 days"
            if has_zone_data
            else "- / 7 days"
        ),
    ]

    if range_days != 7:
        unit = "day" if range_days == 1 else "days"
        lines.append(f"\nAveraged over {range_days} {unit}.")

    return lines
