"""All-activities archive pages for the dashboard."""

from __future__ import annotations

from collections import defaultdict

from hobbyjogging_core.model import Activity

from ..format import (
    activity_display_name,
    fmt_clock,
    fmt_time,
    sport_label,
)
from ..html import card, esc, link, page, table
from ..links import activity_href
from .health import DataHealth, banner


def _cell_distance(activity: Activity) -> str:
    return f"{activity.distance_m / 1000:,.1f}" if activity.distance_m else "-"


def _year_rows(activities: list[Activity]) -> list[list[str]]:
    totals: dict[int, list[float]] = defaultdict(lambda: [0, 0.0, 0.0])

    for activity in activities:
        row = totals[activity.date.year]
        row[0] += 1
        row[1] += activity.distance_m or 0.0
        row[2] += activity.duration_s or 0.0

    return [
        [
            link(f"{year}.html", str(year)),
            str(int(values[0])),
            f"{values[1] / 1000:,.0f}",
            fmt_time(values[2]),
        ]
        for year, values in sorted(totals.items(), reverse=True)
    ]


def activity_archive_pages(
    activities: list[Activity],
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
) -> dict[str, str]:
    """Render the archive index and one compact page per calendar year."""
    years = sorted({activity.date.year for activity in activities}, reverse=True)
    total_km = sum(activity.distance_m or 0.0 for activity in activities) / 1000
    years_table = table(
        ["Year", "Activities", "km", "Time"],
        _year_rows(activities),
        numeric=(1, 2, 3),
        empty="No activities.",
    )
    body = (
        f'<p class="muted">{link("../activities.html", "← Activities")}</p>'
        + card(
            "By year",
            f"<p>{len(activities):,} activities across "
            f"{len(years)} years, {total_km:,.0f} km.</p>"
            f'<div class="report">{years_table}</div>',
        )
    )
    pages = {
        "activities/archive.html": page(
            title="All activities",
            body=body,
            generated_at=generated_at,
            health_html=banner(
                health,
                root="../",
                include_review=include_review,
            ),
            demo_label=demo_label,
            active="activities",
            root="../",
        )
    }
    by_year: dict[int, list[Activity]] = defaultdict(list)

    for activity in activities:
        by_year[activity.date.year].append(activity)

    for year in years:
        rows = [
            [
                link(f"../{activity_href(activity.id)}", str(activity.date)),
                esc(sport_label(activity)),
                link(
                    f"../{activity_href(activity.id)}",
                    activity_display_name(activity),
                ),
                _cell_distance(activity),
                fmt_clock(activity.duration_s),
            ]
            for activity in sorted(
                by_year[year],
                key=lambda item: (item.date, item.id),
                reverse=True,
            )
        ]
        year_body = (
            f'<p class="muted">{link("archive.html", "← All activities")}'
            f' · {link("../activities.html", "Activities")}</p>'
            + card(
                f"Activities {year}",
                f"<p>{len(rows)} activities.</p>"
                + table(
                    ["Date", "Sport", "Name", "km", "Time"],
                    rows,
                    numeric=(3, 4),
                    empty="No activities.",
                ),
            )
        )
        pages[f"activities/{year}.html"] = page(
            title=f"All activities · {year}",
            body=year_body,
            generated_at=generated_at,
            health_html=banner(
                health,
                root="../",
                include_review=include_review,
            ),
            demo_label=demo_label,
            active="activities",
            root="../",
        )

    return pages
