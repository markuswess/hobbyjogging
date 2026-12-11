"""HTML page builders for the static dashboard."""

from __future__ import annotations

import os
from datetime import date

from hobbyjogging_core.model import Activity, Event, ReviewItem

from ..analysis import RUN_TYPES, YearCoverage, climb_per_km
from ..format import (
    activity_display_name,
    fmt_clock,
    fmt_time,
    format_feel,
    format_methods,
    format_targets,
    pace,
    sport_label,
)
from ..charts import plot_overview
from ..html import (
    card,
    chart,
    details,
    esc,
    glance_grid,
    link,
    page,
    section_index,
    stat_grid,
    table,
    view_radio,
)
from ..model import Vo2maxPoint
from ..planned import match_planned_events
from .paths import (
    activity_filename,
    activity_href,
    event_filename,
    event_href,
)
from .builds import BuildCard, BuildsSection
from .docs import DocsSection
from .gear import GearItemPage
from .lab import LabSection
from .health import DataHealth, banner
from .tab_pages import (
    analysis_page,
    compare_page,
    gear_page,
    nsa_page,
    performance_page,
    recovery_page,
)
from ..zone_groups import ZoneGroupSeries

ACTIVITIES_FILTER_JS = """
(function () {
  "use strict";

  var table = document.querySelector(".activities-table");

  if (!table) {
    return;
  }

  var rows = Array.prototype.slice.call(
    table.querySelectorAll("tbody tr")
  );
  var search = document.getElementById("activities-search");
  var sport = document.getElementById("activities-sport");
  var status = document.getElementById("activities-status");
  var shown = document.getElementById("activities-shown");
  var toggle = document.getElementById("table-activities");

  function apply() {
    var term = search ? search.value.trim().toLowerCase() : "";
    var wantedSport = sport ? sport.value : "";
    var wantedStatus = status ? status.value : "";
    var visible = 0;

    rows.forEach(function (row) {
      var cells = row.querySelectorAll("td");
      var text = row.textContent.toLowerCase();
      var rowSport = cells.length > 2 ? cells[2].textContent.trim() : "";
      var rowStatus = cells.length > 1 ? cells[1].textContent.trim() : "";
      var match = (!term || text.indexOf(term) !== -1)
        && (!wantedSport || rowSport === wantedSport)
        && (!wantedStatus || rowStatus === wantedStatus);
      row.hidden = !match;

      if (match) {
        visible += 1;
      }
    });

    if (toggle && (term || wantedSport || wantedStatus)) {
      toggle.checked = true;
    }

    if (shown) {
      shown.textContent = visible + " of " + rows.length + " rows";
    }
  }

  [search, sport, status].forEach(function (element) {
    if (element) {
      element.addEventListener("input", apply);
    }
  });

  apply();
})();
"""


def _km_cell(distance_m: float) -> str:
    return f"{distance_m / 1000:,.1f}" if distance_m else "-"


def _pace_cell(activity: Activity) -> str:
    return pace(activity) if activity.type in RUN_TYPES else "-"


def _climb_cell(activity: Activity) -> str:
    climb = climb_per_km(activity)
    return "-" if climb is None else f"{climb:.0f}"


def _hr(value: float | None) -> str:
    return "-" if value is None else f"{value:.0f}"


def _event_load(event) -> str:
    return "-" if event.training_load is None else f"{event.training_load:.0f}"


def overview_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    end: date,
    overview_html: str,
    summary_stats: list[tuple[str, str, str]],
    daily_html: str,
    weekly_html: str,
    volume_bars: list[tuple[date, float, float, float]],
    planned_bars: list[tuple[date, float, float, float]],
    volume_series: ZoneGroupSeries,
    chart_start: date,
    chart_end: date,
    vo2max_points: list[Vo2maxPoint],
) -> str:
    future_days = (chart_end - end).days

    volume_html = chart(
        plot_overview(
            volume_bars,
            planned_bars,
            volume_series,
            output="",
            start=chart_start,
            end=chart_end,
            today=end,
            vo2max_points=vo2max_points,
            title="",
            as_html=True,
        )
    )
    volume_days = (end - chart_start).days + 1
    range_text = (
        f"the last {volume_days} days and next {future_days} days"
        if future_days
        else f"the last {volume_days} days"
    )
    volume_html += (
        f'<p class="muted">Running minutes over {range_text}, stacked '
        "hard → easy → unzoned; lines are 7/42/182-day EWMAs for hard and "
        "total running, plus the effective VO2max 42-day (black) and "
        "182-day (grey) lines on the right axis. Planned workouts appear as "
        "hatched bars on days without a recorded run; lighter line segments "
        "are projected.</p>"
    )

    body = (
        card("At a glance", glance_grid(summary_stats))
        + card(
            None,
            details(
                "Weekly averages",
                f'<div class="report">{overview_html}</div>',
            ),
            aria_label="Weekly averages",
        )
        + card("Overview", volume_html)
        + card(
            None,
            f'<div class="report">{weekly_html}</div>',
            aria_label="Weekly comparison",
        )
        + card(
            None,
            details(
                "Daily training report",
                f'<div class="report">{daily_html}</div>',
            ),
            aria_label="Daily training report",
        )
        + f'<p>{link("activities.html", "All activities →")}</p>'
    )

    return page(
        title="Training overview",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="overview",
        plotly=True,
    )


def activities_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    activities: list[Activity],
    excluded: int,
    events: list[Event] | None = None,
    today: date | None = None,
) -> str:
    """Completed activities plus the planned sessions that have no match."""
    today = today or date.today()
    rows: list[tuple[date, list[str]]] = []
    matched = match_planned_events(activities, events or [])

    for activity in activities:
        href = activity_href(activity.id)
        name = activity_display_name(activity)
        rows.append((
            activity.date,
            [
                link(href, str(activity.date)),
                "done",
                esc(sport_label(activity)),
                link(href, name),
                esc(format_methods(activity)),
                esc(format_targets(activity)),
                esc(fmt_clock(activity.duration_s)),
                esc(_km_cell(activity.distance_m)),
                esc(_climb_cell(activity)),
                esc(_pace_cell(activity)),
                esc(_hr(activity.avg_hr)),
                esc(_event_load(activity)),
                esc(format_feel(activity.feel)),
            ],
        ))

    for event in events or []:
        if event.id in matched:
            continue

        href = event_href(event.id) if event.id else None
        date_cell = str(event.date)
        name_cell = event.name or sport_label(event)

        rows.append((
            event.date,
            [
                link(href, date_cell) if href else esc(date_cell),
                "missed" if event.date < today else "planned",
                esc(sport_label(event)),
                link(href, name_cell) if href else esc(name_cell),
                esc(format_methods(event)),
                esc(format_targets(event)),
                esc(fmt_clock(event.duration_s)) if event.duration_s else "-",
                esc(_km_cell(event.distance_m)),
                "-",
                "-",
                "-",
                esc(_event_load(event)),
                "-",
            ],
        ))

    rows.sort(key=lambda row: row[0], reverse=True)

    table_html = table(
        ["Date", "Status", "Sport", "Name", "Methods", "Targets", "Time",
         "Distance", "Climb", "Pace", "Avg HR", "Load", "Feel"],
        [row for _day, row in rows],
        numeric=(6, 7, 8, 9, 10, 11),
        empty="No activities found.",
        collapse="activities",
    )
    sports = sorted({
        sport_label(activity)
        for activity in activities
        if activity.type
    } | {
        sport_label(event)
        for event in events or []
        if event.type
    })
    sport_options = "".join(
        f'<option value="{esc(sport)}">{esc(sport)}</option>'
        for sport in sports
    )
    controls = (
        '<div class="table-controls">'
        '<label>Search <input type="search" id="activities-search" '
        'placeholder="Name, date, sport"></label>'
        '<label>Sport <select id="activities-sport">'
        '<option value="">All sports</option>'
        f"{sport_options}</select></label>"
        '<label>Status <select id="activities-status">'
        '<option value="">All statuses</option>'
        '<option value="done">done</option>'
        '<option value="planned">planned</option>'
        '<option value="missed">missed</option>'
        "</select></label>"
        '<span class="shown" id="activities-shown"></span>'
        "</div>"
    )
    body = (
        controls
        + '<input type="checkbox" id="activities-columns" '
        'class="columns-toggle">'
        '<label for="activities-columns" class="columns-toggle-label">'
        '<span class="more">Show more columns</span>'
        '<span class="less">Show fewer columns</span>'
        "</label>"
        f'<div class="activities-table">{table_html}</div>'
    )

    if excluded:
        body += (
            f'<p class="muted">{excluded} activities are hidden by import '
            f'review. {link("health.html", "Details")}</p>'
        )

    body += f'<p>{link("index.html", "← Overview")}</p>'
    body += f"<script>{ACTIVITIES_FILTER_JS}</script>"

    return page(
        title="Activities",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="activities",
    )


def activity_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    activity: Activity,
    report_html: str,
) -> str:
    """Render one activity as the same session report the CLI prints."""
    body = (
        '<p>'
        + link("../activities.html", "← All activities")
        + " · "
        + link("../analysis.html#analysis-pace-hr", "Analysis")
        + " · "
        + link("../compare.html#compare-volume", "Compare")
        + "</p>"
        + card(None, f'<div class="report">{report_html}</div>')
    )

    return page(
        title=f"Session {activity.date}",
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


def event_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    event: Event,
    report_html: str,
) -> str:
    """Render one planned event as a short page."""
    body = (
        f'<p>{link("../activities.html", "← All activities")}</p>'
        + card(None, f'<div class="report">{report_html}</div>')
    )

    return page(
        title=f"Planned {event.date}",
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


def _review_activity_cell(
    item: ReviewItem,
    detail_ids: set[str],
) -> str:
    """Link the item's activity and any review candidates that have pages."""
    parts: list[str] = []
    seen: set[str] = set()

    def add(activity_id: str, label: str) -> None:
        if not activity_id or activity_id in seen:
            return

        seen.add(activity_id)
        parts.append(
            link(activity_href(activity_id), label)
            if activity_id in detail_ids
            else esc(label)
        )

    label = " ".join(
        part
        for part in (
            str(item.activity_date) if item.activity_date else "",
            item.activity_name or item.sport,
        )
        if part
    ) or "-"

    if item.activity_id:
        add(item.activity_id, label)

    candidates = item.context.get("candidates")

    if isinstance(candidates, list):
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue

            activity_id = candidate.get("activity_id")

            if not activity_id:
                continue

            text = " ".join(
                str(part)
                for part in (
                    candidate.get("date") or "",
                    candidate.get("name") or candidate.get("sport") or "",
                )
                if part
            ) or str(activity_id)
            add(str(activity_id), text)

    return "<br>".join(parts) or esc("-")


def _brush_url() -> str:
    """The localhost brush URL shown on the Data Health tab."""
    explicit = os.environ.get("HOBBYJOGGING_BRUSH_URL", "").strip()
    if explicit:
        return explicit
    port = os.environ.get("HOBBYJOGGING_BRUSH_PORT", "").strip() or "8765"
    return f"http://127.0.0.1:{port}/"


def health_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    detail_ids: set[str],
    review_items: list[ReviewItem],
    coverage: list[YearCoverage] | None = None,
) -> str:
    stats = [
        ("Activities in window", str(health.activities), ""),
        ("Open review items", str(len(review_items)), ""),
        ("Hidden by review", str(health.review_hidden), ""),
        ("Missing load", str(health.activities_without_load), ""),
        ("Runs without pace zones", str(health.runs_without_pace_zones), ""),
        ("Runs without HR zones", str(health.runs_without_hr_zones), ""),
        ("Runs without HR", str(health.runs_without_hr), ""),
        ("Runs without distance", str(health.runs_without_distance), ""),
    ]

    queue_rows = []

    for item in review_items:
        queue_rows.append([
            esc(item.severity),
            esc(item.category.replace("_", " ")),
            esc(item.detail or "-"),
            _review_activity_cell(item, detail_ids),
            esc(item.reported_at[:10] if item.reported_at else "-"),
        ])

    queue_html = table(
        ["Severity", "Category", "Detail", "Activity", "Reported"],
        queue_rows,
        empty="The review queue is empty.",
        collapse="review-queue",
    )

    review_rows = []

    for activity in health.review_flagged:
        name = activity_display_name(activity)
        status = "included" if include_review else "hidden"
        name_html = (
            link(activity_href(activity.id), name)
            if include_review and activity.id in detail_ids
            else esc(name)
        )
        review_rows.append([
            esc(activity.date),
            esc(sport_label(activity)),
            name_html,
            esc(status),
        ])

    review_html = table(
        ["Date", "Sport", "Name", "Status"],
        review_rows,
        empty="No activities with open review items in this window.",
        collapse="review-flagged",
    )

    missing_rows = [
        ["Activities without load", str(health.activities_without_load)],
        ["Runs without pace zones", str(health.runs_without_pace_zones)],
        ["Runs without HR zones", str(health.runs_without_hr_zones)],
        ["Runs without average HR", str(health.runs_without_hr)],
        ["Runs without distance", str(health.runs_without_distance)],
    ]
    missing_html = table(
        ["Check", "Count"],
        missing_rows,
        numeric=(1,),
    )
    total_days = max((health.end - health.start).days + 1, 1)
    wellness_html = table(
        ["Check", "Days", "Share"],
        [
            [
                "Wellness days",
                str(health.wellness_days),
                f"{health.wellness_days / total_days:.0%}",
            ],
            [
                "Resting HR",
                str(health.resting_hr_days),
                f"{health.resting_hr_days / total_days:.0%}",
            ],
            [
                "Weight",
                str(health.weight_days),
                f"{health.weight_days / total_days:.0%}",
            ],
        ],
        numeric=(1, 2),
    ) + (
        '<p class="muted">Stored wellness records, resting-HR values and '
        "weight measurements in this window; the Recovery tab covers the "
        "last two years.</p>"
    )

    brush_html = ""
    if demo_label is None:
        brush_html = card(
            "Review brush",
            f'<p><a href="{esc(_brush_url())}" target="_blank" '
            'rel="noopener">Open the local review brush</a> — the queue, '
            "provenance and batch decisions on <code>127.0.0.1</code>.</p>"
            '<p class="muted">Start it with <code>./brush.sh start</code>; '
            "the link works while it is running.</p>",
        )

    coverage_html = ""

    if coverage:
        coverage_html = card(
            "Data coverage",
            table(
                ["Year", "Activities", "Weather", "Max HR"],
                [
                    [
                        str(row.year),
                        str(row.activities),
                        f"{row.weather} ({row.weather_share:.0%})",
                        f"{row.max_hr} ({row.max_hr_share:.0%})",
                    ]
                    for row in coverage
                ],
                numeric=(1, 2, 3,),
                collapse="health-coverage",
                rows_visible=10,
            )
            + '<p class="muted">Activities with stored ambient weather or a '
            "session max HR, by year.</p>",
        )

    body = (
        stat_grid(stats)
        + brush_html
        + card("Review queue", queue_html)
        + card("Activities with open review items", review_html)
        + card("Missing data", missing_html)
        + card(
            "Wellness coverage",
            wellness_html,
            anchor="wellness-coverage",
        )
        + coverage_html
    )

    return page(
        title=f"Data Health · {health.start} → {health.end}",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="health",
    )


BUILDS_VIEW_JS = """
(function () {
  "use strict";

  var map = {
    "#builds-mileage": "builds-view-mileage",
    "#builds-time": "builds-view-time",
    "#builds-fast": "builds-view-fast"
  };

  var frame = null;

  function resizeVisible() {
    if (!window.Plotly) {
      return;
    }

    document.querySelectorAll(".builds-panel").forEach(function (panel) {
      if (panel.offsetParent === null) {
        return;
      }

      panel.querySelectorAll(".js-plotly-plot").forEach(function (plot) {
        window.Plotly.Plots.resize(plot);
      });
    });
  }

  function scheduleResize() {
    if (frame !== null) {
      return;
    }

    frame = window.requestAnimationFrame(function () {
      frame = null;
      resizeVisible();
    });
  }

  document.querySelectorAll(".builds-switcher input").forEach(function (input) {
    input.addEventListener("change", scheduleResize);
  });

  document.querySelectorAll(".page-toc a").forEach(function (link) {
    link.addEventListener("click", function () {
      var radio = document.getElementById(map[link.getAttribute("href")]);

      if (radio) {
        radio.checked = true;
        scheduleResize();
      }
    });
  });
})();
"""


def builds_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    section: BuildsSection,
) -> str:
    """Render the build comparison matrix and the switchable comparison plots."""
    charts = (
        ("mileage", "Mileage", section.volume_html),
        ("time", "Time", section.time_html),
        ("fast", "Fast", section.fast_html),
    )
    body = (
        section_index((
            ("builds-comparison", "Comparison"),
            ("builds-mileage", "Mileage"),
            ("builds-time", "Time"),
            ("builds-fast", "Fast"),
        ))
        + card(
            "Comparison",
            section.summary_html,
            anchor="builds-comparison",
        )
        + '<div class="builds-switcher view-switcher">'
        + view_radio(
            "builds-view",
            "mileage",
            "Mileage",
            checked=True,
        )
        + view_radio("builds-view", "time", "Time")
        + view_radio("builds-view", "fast", "Fast")
        + view_radio("builds-view", "all", "All")
        + '<div class="builds-charts">'
        + "".join(
            f'<div class="builds-panel builds-{value}">'
            + card(
                label,
                html,
                anchor=f"builds-{value}",
            )
            + "</div>"
            for value, label, html in charts
        )
        + "</div></div>"
        + f"<script>{BUILDS_VIEW_JS}</script>"
    )

    return page(
        title="Marathon builds",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="builds",
        plotly=True,
    )


def build_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    build: BuildCard,
) -> str:
    """Render one marathon build's card."""
    body = (
        f'<p>{link("../builds.html", "← Marathon builds")}</p>'
        + card(None, build.body_html)
    )

    return page(
        title=build.title,
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            root="../",
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="builds",
        root="../",
        plotly=True,
    )


def race_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    report_html: str,
) -> str:
    """Render one race-day report."""
    body = (
        f'<p>{link("../performance.html", "← Performance")}</p>'
        + card(None, f'<div class="report">{report_html}</div>')
    )

    return page(
        title="Race",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            root="../",
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="performance",
        root="../",
    )


def gear_item_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    item: GearItemPage,
    demo_label: str | None = None,
) -> str:
    """Render one gear item's page beside the Gear tab."""
    return page(
        title=item.label,
        body=item.body_html,
        generated_at=generated_at,
        health_html=banner(
            health,
            root="../",
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="gear",
        root="../",
        plotly=True,
    )


def lab_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    section: LabSection,
) -> str:
    """Render the experiments notebook, scripts, and metric registry."""
    body = (
        card(None, f'<div class="report">{section.intro_html}</div>')
        + card(None, f'<div class="report">{section.readme_html}</div>')
    )

    if not section.demo:
        body += (
            card("Experiment scripts", section.scripts_html)
            + card(
                "Metrics",
                f'<div class="report">{section.metrics_html}</div>',
            )
        )

    return page(
        title="Lab",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="lab",
    )


def docs_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    section: DocsSection,
) -> str:
    """Render the package README."""
    body = (
        card(None, f'<div class="report">{section.intro_html}</div>')
        + card("Reports guide", f'<div class="report">{section.readme_html}</div>')
    )

    return page(
        title="Docs",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="docs",
    )


