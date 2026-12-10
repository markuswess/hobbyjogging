"""Page builders for the long, chart-heavy dashboard tabs."""

from __future__ import annotations

from datetime import date

from ..charts import plot_recovery, plot_weight
from ..html import (
    card,
    chart,
    details,
    esc,
    link,
    page,
    section_index,
)
from ..model import RecoveryPoint, WeightPoint
from .analysis import AnalysisSection
from .compare import CompareSection
from .gear import GearSection
from .health import DataHealth, banner
from .nsa import NsaSection
from .performance import PerformanceSection

COMPARE_VIEW_JS = """
(function () {
  "use strict";

  var map = {
    "#compare-volume": "compare-view-volume",
    "#compare-time": "compare-view-time",
    "#compare-fast": "compare-view-fast",
    "#compare-efficiency": "compare-view-efficiency",
    "#compare-vo2max": "compare-view-vo2max"
  };

  document.querySelectorAll(".page-toc a").forEach(function (link) {
    link.addEventListener("click", function () {
      var radio = document.getElementById(map[link.getAttribute("href")]);

      if (radio) {
        radio.checked = true;
      }
    });
  });
})();
"""


ANALYSIS_VIEW_JS = """
(function () {
  "use strict";

  var map = {
    "#analysis-volume": "analysis-view-training",
    "#analysis-time": "analysis-view-training",
    "#analysis-load": "analysis-view-training",
    "#analysis-pace-hr": "analysis-view-trends",
    "#analysis-vo2max": "analysis-view-trends",
    "#analysis-streaks": "analysis-view-trends",
    "#analysis-elevation": "analysis-view-trends"
  };

  document.querySelectorAll(".page-toc a").forEach(function (link) {
    link.addEventListener("click", function () {
      var radio = document.getElementById(map[link.getAttribute("href")]);

      if (radio) {
        radio.checked = true;
      }
    });
  });
})();
"""


def _view_radio(
    name: str,
    value: str,
    label: str,
    *,
    checked: bool = False,
) -> str:
    mark = " checked" if checked else ""

    return (
        f'<input type="radio" name="{name}" '
        f'id="{name}-{value}"{mark}>'
        f'<label for="{name}-{value}">{esc(label)}</label>'
    )


def recovery_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    points: list[RecoveryPoint],
    report_html: str,
    start: date,
    end: date,
    baseline_points: list[RecoveryPoint] | None = None,
    periods=None,
    sickness_html: str = "",
    weight: list[WeightPoint] | None = None,
) -> str:
    if points:
        chart_html = chart(
            plot_recovery(
                points,
                output="",
                as_html=True,
                baseline_points=baseline_points,
                periods=periods,
            )
        )
    else:
        chart_html = '<p class="muted">No wellness data in this window.</p>'

    total_days = (end - start).days + 1
    completeness = (
        f"{len(points)} of {total_days} days have wellness data."
    )
    coverage_link = (
        " " + link(
            "health.html#wellness-coverage",
            "Wellness coverage details",
        )
        if len(points) < total_days
        else ""
    )

    measured_weight = [
        point for point in (weight or []) if point.weight_kg is not None
    ]

    if measured_weight:
        weight_html = chart(
            plot_weight(
                weight or [],
                "",
                as_html=True,
                start=start,
                end=end,
            )
        ) + (
            '<p class="muted">Measurements in the recovery window are shown, '
            "so long gaps stay gaps; the line is the 7-day mean over measured "
            "days. Weight is descriptive and has no readiness bands.</p>"
        )
    else:
        weight_html = '<p class="muted">No weight data.</p>'

    body = (
        section_index((
            ("recovery-report", "Report"),
            ("recovery-trends", "Trends"),
            ("recovery-weight", "Weight"),
            ("recovery-sickness", "Sickness"),
            ("recovery-completeness", "Completeness"),
        ))
        + card(
            None,
            f'<div class="report">{report_html}</div>',
            anchor="recovery-report",
            aria_label="Recovery report",
        )
        + card(
            "Recovery trends",
            chart_html,
            anchor="recovery-trends",
        )
        + card(
            "Body weight",
            weight_html,
            anchor="recovery-weight",
        )
        + card(
            None,
            details(
                "Sickness and illness periods",
                f'<div class="report">{sickness_html}</div>',
            ),
            anchor="recovery-sickness",
            aria_label="Sickness and illness periods",
        )
        + card(
            "Data completeness",
            f'<p class="muted">{esc(completeness)}{coverage_link}</p>'
            + details(
                "Show the readiness notes",
                '<p class="muted">Daily values are points; lines are 7-day '
                "calendar-day averages. Missing values are skipped.</p>"
                '<p class="muted">Bands compare a robust 365-day baseline '
                "(median centre, 1.4826 \u00d7 MAD spread) computed at the "
                "end of this window: HRV is green at or above the centre, "
                "amber within one spread below, red below that; resting HR "
                "is mirrored; sleep is green 7\u20139 h, amber 6\u20137 h "
                "or 9\u201310 h, red outside.</p>",
            ),
            anchor="recovery-completeness",
        )
    )

    return page(
        title=f"Recovery and Health · {start} → {end}",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="recovery",
        plotly=True,
    )


def nsa_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    section: NsaSection,
    start: date,
    end: date,
) -> str:
    """Render the NSA tab: the EWMA report, the subT chart, and the report."""
    body = (
        section_index((
            ("nsa-ewma", "EWMA report"),
            ("nsa-chart", "subT intervals"),
            ("nsa-report", "subT report"),
        ))
        + card(
            None,
            f'<div class="report">{section.ewma_report_html}</div>',
            anchor="nsa-ewma",
            aria_label="subT EWMA report",
        )
        + card(
            "subT and LT1 intervals",
            section.subt_html,
            anchor="nsa-chart",
        )
        + card(
            None,
            details(
                "subT report",
                f'<div class="report">{section.subt_report_html}</div>',
            ),
            anchor="nsa-report",
            aria_label="subT report",
        )
    )

    return page(
        title=f"NSA · {start} → {end}",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="nsa",
        plotly=True,
    )


def compare_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    section: CompareSection,
) -> str:
    """Render the compare tab: switchable charts plus the year/month reports."""
    charts = (
        ("volume", "Volume", section.volume_html),
        ("time", "Time", section.time_html),
        ("fast", "Z3+Z4", section.fast_html),
        ("efficiency", "Efficiency", section.efficiency_html),
        ("vo2max", "VO2max", section.vo2max_html),
    )
    switcher = (
        '<div class="compare-switcher view-switcher">'
        + _view_radio("compare-view", "all", "All")
        + "".join(
            _view_radio(
                "compare-view",
                value,
                label,
                checked=value == "volume",
            )
            for value, label, _html in charts
        )
        + '<div class="compare-charts">'
        + "".join(
            f'<div class="compare-panel compare-{value}">'
            + card(
                None,
                html,
                anchor=f"compare-{value}",
                aria_label=f"{_label} chart",
            )
            + "</div>"
            for value, _label, html in charts
        )
        + "</div></div>"
    )
    body = (
        section_index((
            ("compare-volume", "Volume"),
            ("compare-time", "Time"),
            ("compare-fast", "Z3+Z4"),
            ("compare-efficiency", "Efficiency"),
            ("compare-vo2max", "VO2max"),
            ("compare-threshold", "Threshold"),
            ("compare-pace-hr", "Pace vs HR"),
            ("compare-years", "Year table"),
            ("compare-months", "Month table"),
        ))
        + switcher
        + card(
            None,
            section.threshold_html,
            anchor="compare-threshold",
            aria_label="Threshold chart",
        )
        + card(
            None,
            section.pace_hr_html,
            anchor="compare-pace-hr",
            aria_label="Pace vs heart rate chart",
        )
        + card(
            None,
            details(
                "Year comparison table",
                f'<div class="report">{section.years_report_html}</div>',
            ),
            anchor="compare-years",
            aria_label="Year comparison table",
        )
        + card(
            None,
            details(
                "Month comparison table",
                f'<div class="report">{section.months_report_html}</div>',
            ),
            anchor="compare-months",
            aria_label="Month comparison table",
        )
        + f"<script>{COMPARE_VIEW_JS}</script>"
    )

    return page(
        title="Compare",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="compare",
        plotly=True,
    )


def analysis_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    section: AnalysisSection,
    start: date,
    end: date,
) -> str:
    """Render the analysis tab: a Training view and a Trends view."""
    training = (
        card(
            "Weekly running volume",
            section.volume_html,
            anchor="analysis-volume",
        )
        + card(
            "Weekly running time by pace zone",
            section.time_html,
            anchor="analysis-time",
        )
        + card(
            "Training load and session RPE",
            section.load_html,
            anchor="analysis-load",
        )
    )
    trends = (
        card(
            "Pace vs heart rate",
            section.pace_hr_html,
            anchor="analysis-pace-hr",
        )
        + card(
            "VO2max methods",
            section.vo2max_html,
            anchor="analysis-vo2max",
        )
        + card(
            "Running streaks",
            section.streaks_html,
            anchor="analysis-streaks",
        )
        + card(
            "Elevation and routes",
            section.elevation_html,
            anchor="analysis-elevation",
        )
    )
    body = (
        section_index((
            ("analysis-volume", "Volume"),
            ("analysis-time", "Time by zone"),
            ("analysis-load", "Load and RPE"),
            ("analysis-pace-hr", "Pace vs HR"),
            ("analysis-vo2max", "VO2max"),
            ("analysis-streaks", "Streaks"),
            ("analysis-elevation", "Elevation"),
        ))
        + '<div class="analysis-switcher view-switcher">'
        + _view_radio(
            "analysis-view",
            "training",
            "Training",
            checked=True,
        )
        + _view_radio("analysis-view", "trends", "Trends")
        + '<div class="analysis-charts">'
        + '<div class="analysis-panel analysis-training">'
        + training
        + "</div>"
        + '<div class="analysis-panel analysis-trends">'
        + trends
        + "</div>"
        + "</div></div>"
        + f"<script>{ANALYSIS_VIEW_JS}</script>"
    )

    return page(
        title=f"Analysis · {start} → {end}",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="analysis",
        plotly=True,
    )


def performance_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    section: PerformanceSection,
) -> str:
    """Render race results, personal bests, upcoming races, and the fit."""
    body = (
        section_index((
            ("performance-upcoming", "Upcoming"),
            ("performance-results", "Results"),
            ("performance-pbs", "PBs"),
            ("performance-progression", "PB progression"),
            ("performance-races", "Race chart"),
            ("performance-prediction", "Prediction"),
        ))
        + card(
            None,
            section.summary_html,
            aria_label="Race summary",
        )
        + card(
            "Upcoming races",
            section.upcoming_html,
            anchor="performance-upcoming",
        )
        + card("Results", section.results_html, anchor="performance-results")
        + card(
            "Personal bests",
            section.pbs_html,
            anchor="performance-pbs",
        )
        + card(
            "PB progression",
            section.pb_html,
            anchor="performance-progression",
        )
        + card(
            "Race performance",
            section.chart_html,
            anchor="performance-races",
        )
        + card(
            "Race prediction",
            section.equivalent_html,
            anchor="performance-prediction",
        )
    )

    return page(
        title="Performance",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="performance",
        plotly=True,
    )


def gear_page(
    *,
    generated_at: str,
    health: DataHealth,
    include_review: bool,
    demo_label: str | None = None,
    section: GearSection,
) -> str:
    """Render gear mileage, coverage, and retirement candidates."""
    body = (
        section_index((
            ("gear-mileage", "Mileage"),
            ("gear-items", "Gear"),
            ("gear-coverage", "Coverage"),
            ("gear-devices", "Devices"),
            ("gear-retirement", "Retirement"),
        ))
        + card(
            None,
            section.summary_html,
            aria_label="Gear summary",
        )
        + card(
            "Mileage",
            section.chart_html,
            anchor="gear-mileage",
        )
        + card("Gear", section.table_html, anchor="gear-items")
        + card("Coverage", section.coverage_html, anchor="gear-coverage")
        + card("Devices", section.devices_html, anchor="gear-devices")
        + card(
            "Retirement candidates",
            section.candidates_html,
            anchor="gear-retirement",
        )
    )

    return page(
        title="Gear",
        body=body,
        generated_at=generated_at,
        health_html=banner(
            health,
            include_review=include_review,
        ),
        demo_label=demo_label,
        active="gear",
        plotly=True,
    )


