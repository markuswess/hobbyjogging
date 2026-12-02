"""Elevation, trail evidence and route difficulty report."""

from __future__ import annotations

from datetime import date

from hobbyjogging_core.datasource import DataSource

from .analysis import (
    ROUTE_MIN_SESSIONS,
    TRAIL_M_PER_KM,
    climb_summary,
    route_difficulty,
    trail_suggestions,
)
from .command_support import activity_start
from .format import activity_display_name, sport_label, table_text
from .review import exclude_review, review_note


def _km(value: float) -> str:
    return f"{value / 1000:.1f}"


def elevation_report(
    source: DataSource,
    *,
    include_review: bool = False,
    today: date | None = None,
) -> str:
    """Render all-history climb, trail suggestions and route difficulty."""
    today = today or date.today()
    activities, excluded = exclude_review(
        source.activities(activity_start(source, today), today),
        include_review=include_review,
    )
    summary = climb_summary(activities)
    lines = ["# Elevation and routes", f"Through {today}"]

    note = review_note(excluded)

    if note:
        lines.append(f"\n> {note}")

    lines.extend(["\n## Summary"])

    if summary.measured:
        lines.extend(
            [
                f"- Runs with stored climb: {summary.measured} "
                f"of {summary.runs}",
                f"- Measured distance: {summary.distance_m / 1000:,.0f} km",
                f"- Climb: {summary.gain_m:,.0f} m",
                f"- Overall climb: {summary.m_per_km:.1f} m/km",
            ]
        )
    else:
        unit = "run" if summary.runs == 1 else "runs"
        lines.append(f"- No stored climb on {summary.runs} {unit}")

    suggestions = trail_suggestions(activities)
    lines.extend(
        [
            "\n## Trail suggestions",
            f"Runs that are not `trail_run` but climb at least "
            f"{TRAIL_M_PER_KM:.0f} m/km, newest first. Stored gain only.",
        ]
    )

    if suggestions:
        lines.extend(
            [
                "",
                "| Date | Sport | Name | km | m/km |",
                "|---|---|---|---:|---:|",
            ]
        )
        for suggestion in suggestions:
            activity = suggestion.activity
            lines.append(
                f"| {activity.date} | {sport_label(activity)} | "
                f"{table_text(activity_display_name(activity))} | "
                f"{_km(activity.distance_m)} | "
                f"{suggestion.m_per_km:.0f} |"
            )
    else:
        lines.append("\n- No trail suggestions.")

    routes = route_difficulty(activities)
    lines.extend(
        [
            "\n## Route difficulty",
            f"Run routes with at least {ROUTE_MIN_SESSIONS} sessions that "
            "stored climb, highest climb per km first.",
        ]
    )

    if routes:
        lines.extend(
            [
                "",
                "| Route | Sessions | Avg km | Climb | m/km |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for route in routes:
            sessions = (
                str(route.measured_sessions)
                if route.measured_sessions == route.sessions
                else f"{route.measured_sessions}/{route.sessions}"
            )
            lines.append(
                f"| {table_text(route.name)} | {sessions} | "
                f"{route.avg_km:.1f} | {route.gain_m:.0f} m | "
                f"{route.m_per_km:.0f} |"
            )
    else:
        lines.append(
            f"\n- No run route has {ROUTE_MIN_SESSIONS} measured sessions."
        )

    return "\n".join(lines)
