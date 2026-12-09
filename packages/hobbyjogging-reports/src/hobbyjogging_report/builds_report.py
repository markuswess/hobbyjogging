"""Marathon build comparison: the table shared by the report and the tab."""

from __future__ import annotations

from datetime import date, timedelta

from hobbyjogging_core.datasource import DataSource

from .analysis import (
    MARATHON_WEEKS,
    MarathonBuild,
    official_by_activity,
    marathon_builds,
    race_results,
)
from .command_support import activity_start
from .format import fmt_clock, fmt_time, table_text
from .review import exclude_review, review_note

CELL_NOTE = (
    "Each cell: volume (km) · time · fast (Z3+Z4) · quality sessions; "
    "* marks planned values from the event calendar."
)
SESSIONS_NOTE = (
    "Long runs and quality sessions inside the build; planned sessions "
    "come from the event calendar."
)
NO_BUILDS = "No marathon results or upcoming marathon."
SESSION_HEADERS = ["Date", "Session", "Kind", "km", "Time"]


def build_title(build: MarathonBuild) -> str:
    """The heading shared by the report, the chart and the tab."""
    outcome = "planned" if build.planned else fmt_clock(build.result_s)

    return f"{table_text(build.name)} {build.date} ({outcome})"


def source_marathon_builds(
    source: DataSource,
    *,
    today: date | None = None,
    weeks: int = MARATHON_WEEKS,
    include_review: bool = False,
) -> tuple[list[MarathonBuild], int]:
    """The one build pipeline behind the report, the chart and the tab."""
    if weeks <= 0:
        raise ValueError("--weeks must be positive")

    today = today or date.today()
    activities, excluded = exclude_review(
        source.activities(activity_start(source, today), today),
        include_review=include_review,
    )
    results = race_results(
        activities,
        official_by_activity(source.race_results()),
    )
    events = source.events(
        today - timedelta(days=7 * weeks),
        today + timedelta(days=366),
    )
    builds = marathon_builds(
        activities,
        results,
        events,
        today,
        weeks=weeks,
        zone_config=source.zone_config,
    )

    return builds, excluded


def session_rows(build: MarathonBuild) -> list[list[str]]:
    """One row per key session, shared by the report and the tab."""
    return [
        [
            session.date.isoformat(),
            table_text(session.name),
            table_text(session.kind.replace("_", " ") or "-"),
            (
                "-"
                if session.distance_m is None
                else f"{session.distance_m / 1000:.1f}"
            ),
            "-" if session.time_s is None else fmt_time(session.time_s),
        ]
        for session in build.key_sessions
    ]


def _display_values(week):
    """The four numbers to show for one week, or ``None`` when empty."""
    if week.planned:
        return (
            week.planned_distance_km,
            week.planned_time_s,
            week.planned_fast_s,
            week.planned_quality,
        )

    if not week.has_data:
        return None

    return (
        week.distance_km,
        week.time_s,
        week.fast_s,
        week.quality,
    )


def _cell(values, *, planned: bool) -> str:
    if values is None:
        return "-"

    distance, time_s, fast_s, quality = values
    parts = [
        "-" if distance is None else f"{distance:.0f}",
        "-" if time_s is None else fmt_time(time_s),
        "-" if fast_s is None else fmt_time(fast_s),
        "-" if quality is None else str(quality),
    ]

    return " · ".join(parts) + (" *" if planned else "")


def _week_cell(week) -> str:
    return _cell(_display_values(week), planned=week.planned)


def _total_cell(build: MarathonBuild) -> str:
    weeks = [
        (week, values)
        for week in build.weeks
        if (values := _display_values(week)) is not None
    ]

    if not weeks:
        return "-"

    total = [
        sum(values[index] for _, values in weeks if values[index] is not None)
        if any(values[index] is not None for _, values in weeks)
        else None
        for index in range(4)
    ]
    planned = any(week.planned for week, _ in weeks)

    return _cell(tuple(total), planned=planned)


def marathon_builds_table(
    builds: list[MarathonBuild],
) -> tuple[list[str], list[list[str]]]:
    """Headers and rows for the build matrix, weeks newest last."""
    headers = ["Week", *(build_title(build) for build in builds)]

    if not builds:
        return headers, []

    rows = []

    for index, week in enumerate(builds[0].weeks):
        rows.append(
            [week.label]
            + [_week_cell(build.weeks[index]) for build in builds]
        )

    rows.append(["Total"] + [_total_cell(build) for build in builds])

    return headers, rows


def marathon_builds_report(
    source: DataSource,
    *,
    today: date | None = None,
    weeks: int = MARATHON_WEEKS,
    include_review: bool = False,
) -> str:
    """Render the marathon build comparison as Markdown."""
    builds, excluded = source_marathon_builds(
        source,
        today=today,
        weeks=weeks,
        include_review=include_review,
    )
    headers, rows = marathon_builds_table(builds)

    lines = [
        "# Marathon builds",
        f"{weeks}-week blocks ending on each marathon",
    ]

    note = review_note(excluded)
    if note:
        lines.append(f"\n> {note}")

    if not rows:
        lines.extend(["", f"- {NO_BUILDS}"])
        return "\n".join(lines)

    lines.extend(["", CELL_NOTE, ""])
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("|---|" + "|".join("---:" for _ in headers[1:]) + "|")
    lines.extend(
        "| " + " | ".join(row) + " |"
        for row in rows
    )

    for build in builds:
        lines.extend(["", f"## {build_title(build)}", "", SESSIONS_NOTE, ""])
        sessions = session_rows(build)

        if not sessions:
            lines.append("- No long or quality sessions in the log.")
            continue

        lines.append("| " + " | ".join(SESSION_HEADERS) + " |")
        lines.append("|---|---|---|---:|--:|")
        lines.extend(
            "| " + " | ".join(row) + " |"
            for row in sessions
        )

    return "\n".join(lines)
