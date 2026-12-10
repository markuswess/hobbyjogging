"""Yearly and monthly comparison report."""

from __future__ import annotations

from datetime import date

from hobbyjogging_core.datasource import DataSource

from .analysis import (
    COMPARE_MODES,
    STEADY_BAND_LABEL,
    compare_period_end,
    compare_periods,
)
from .command_support import resting_hr_lookup
from .format import fmt_time, format_pace
from .review import exclude_review, review_note


def _time_cell(seconds: float) -> str:
    return fmt_time(seconds)


def _km_cell(distance_m: float) -> str:
    if not distance_m:
        return "-"
    return f"{distance_m / 1000:,.1f}"


def _pace_cell(seconds: float | None) -> str:
    if seconds is None:
        return "-"
    return f"{format_pace(seconds)}/km"


def _hr_cell(value: float | None) -> str:
    return "-" if value is None else f"{value:.0f}"


def _efficiency_cell(value: float | None) -> str:
    return "-" if value is None else f"{value:.2f}"


def _vo2max_cell(value: float | None) -> str:
    return "-" if value is None else f"{value:.1f}"


def _all_years_start(source: DataSource, end: date) -> date:
    """First Jan 1 covered by the source, falling back to 2000."""
    getter = getattr(source, "earliest_activity_date", None)
    first = getter() if callable(getter) else None

    if first is None:
        first = date(2000, 1, 1)

    return min(date(first.year, 1, 1), end)


def _bracket(actual: str, actual_value, planned_value, formatter) -> str:
    """Append the planned total in brackets when it adds something."""
    if planned_value is None or planned_value == actual_value:
        return actual

    return f"{actual} ({formatter(planned_value)})"


def compare_report(
    mode: str,
    start: date | None,
    end: date,
    source: DataSource,
    *,
    today: date | None = None,
    include_review: bool = False,
) -> str:
    """Render a compact year, month or week comparison table.

    ``start`` may be ``None`` for the default ``years`` view, which starts at
    the first year present in the source. Future periods use the event
    calendar, and the current period puts its expected total in brackets
    after the actual values.
    """
    if mode not in COMPARE_MODES:
        raise ValueError(f"unknown compare mode: {mode}")

    today = today or date.today()

    if start is None:
        start = _all_years_start(source, end)

    if start > end:
        raise ValueError("start must not be after end")

    activities, excluded = exclude_review(
        source.activities(start, end),
        include_review=include_review,
    )
    events = source.events(
        start,
        max(end, compare_period_end(today, mode)),
    )
    periods = compare_periods(
        activities,
        mode,
        start,
        end,
        resting_hr_baseline=resting_hr_lookup(
            source,
            start,
            end,
            fallback=None,
        ),
        events=events,
        today=today,
    )
    title = {
        "years": "Training Comparison by Year",
        "months": "Training Comparison by Month",
        "weeks": "Training Comparison by Week",
    }[mode]

    lines = [
        f"# {title}",
        f"{start} → {end}",
    ]

    note = review_note(excluded)
    if note:
        lines.append(f"\n> {note}")

    has_plan = any(
        period.planned or period.planned_time_s is not None
        for period in periods
    )

    if not activities and not has_plan:
        lines.append("\n- No activities in this range")
        return "\n".join(lines)

    headers = [
        "Period",
        "Runs",
        "Cross",
        "Run time",
        "Cross time",
        "Run km",
        "Avg pace",
        "Avg HR",
        "Garmin VO2max avg",
        f"Steady efficiency ({STEADY_BAND_LABEL})",
    ]

    lines.extend([
        "",
        "| " + " | ".join(headers) + " |",
        "|---|" + "|".join("---:" for _ in headers[1:]) + "|",
    ])

    # Newest period first; the chart series stay chronological.
    for period in reversed(periods):
        label = period.label

        if period.planned:
            label += " *"
        elif period.current:
            label += " (current)"

        runs = str(period.runs)
        cross = str(period.cross_sessions)
        run_time = _time_cell(period.run_time_s)
        cross_time = _time_cell(period.cross_time_s)
        run_km = _km_cell(period.run_distance_m)

        if period.current:
            runs = _bracket(
                runs,
                period.runs,
                period.planned_runs,
                lambda value: f"{int(value)}",
            )
            cross = _bracket(
                cross,
                period.cross_sessions,
                period.planned_cross_sessions,
                lambda value: f"{int(value)}",
            )
            run_time = _bracket(
                run_time,
                period.run_time_s,
                period.planned_time_s,
                _time_cell,
            )
            cross_time = _bracket(
                cross_time,
                period.cross_time_s,
                period.planned_cross_time_s,
                _time_cell,
            )
            run_km = _bracket(
                run_km,
                period.run_distance_m,
                period.planned_distance_m,
                _km_cell,
            )

        cells = [
            label,
            runs,
            cross,
            run_time,
            cross_time,
            run_km,
            _pace_cell(period.pace_s_per_km),
            _hr_cell(period.avg_hr),
            _vo2max_cell(period.vo2max_garmin),
            _efficiency_cell(period.efficiency),
        ]
        lines.append("| " + " | ".join(cells) + " |")

    return "\n".join(lines)
