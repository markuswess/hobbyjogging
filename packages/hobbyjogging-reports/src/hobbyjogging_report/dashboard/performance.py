"""Dashboard Performance tab: results, PBs, upcoming races, and trend."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from urllib.parse import quote

from hobbyjogging_core.datasource import DataSource

from ..analysis import (
    TRAIL_BUCKET,
    bucket_label,
    equivalent_times,
    fit_riegel,
    official_by_activity,
    pb_progressions,
    personal_bests,
    prediction_series,
    race_prediction,
    race_results,
    race_vdot,
    upcoming_races,
)
from ..charts import plot_pb_progressions, plot_races
from ..command_support import activity_start
from ..format import (
    activity_display_name,
    fmt_clock,
    format_pace,
    format_place,
    format_vdot,
)
from ..execution import execution_adjusted_times
from ..html import details, esc, link, table
from ..prediction_table import prediction_rows, upcoming_prediction
from ..review import exclude_review
from .paths import build_href


@dataclass(frozen=True)
class PerformanceSection:
    """Rendered performance cards for the dashboard."""

    summary_html: str
    upcoming_html: str
    results_html: str
    pbs_html: str
    pb_html: str
    chart_html: str
    equivalent_html: str
    race_ids: tuple[str, ...] = ()


def race_href(activity_id: str) -> str:
    return f"race/{quote(str(activity_id), safe='')}.html"


def _pace(value: float | None) -> str:
    return "-" if value is None else f"{format_pace(value)}/km"


def _distance(value: float | None) -> str:
    return "-" if not value else f"{value / 1000:.2f} km"


def _time(value: float | None) -> str:
    return "-" if not value else fmt_clock(value)


VDOT_BUCKETS = frozenset({"5k", "10k", "HM", "M"})


def _measured(value: str, *, official: bool) -> str:
    """Italicise a measured value; an official value stays plain."""
    return value if official else f"<em>{value}</em>"


def _pb_vdot(result) -> str:
    """PB VDOT for a standard road bucket; Trail and Other stay blank."""
    if result.bucket not in VDOT_BUCKETS:
        return "-"
    return format_vdot(race_vdot(result.distance_m, result.time_s))


def _prediction_block(
    prediction,
    pbs,
    *,
    adjusted: bool = False,
) -> str:
    """One actual or execution-adjusted prediction table."""
    rows = []

    for row in prediction_rows(prediction, pbs):
        if row.time_target:
            distance = f"{row.distance_km:.1f} km"
            band = (
                f"{row.range_km[0]:.1f}–{row.range_km[1]:.1f} km"
            )
        else:
            distance = row.label
            band = f"{_time(row.range_s[0])}–{_time(row.range_s[1])}"

        rows.append(
            [
                distance,
                _time(row.predicted_s),
                _pace(row.predicted_s / row.distance_km),
                band,
                _time(row.pb_s) if row.pb_s is not None else "-",
                (
                    f"{format_vdot(row.predicted_vdot)} / "
                    f"{format_vdot(row.pb_vdot)}"
                ),
            ]
        )

    heading = (
        "Execution-adjusted HM/M history"
        if adjusted
        else "Actual history"
    )
    note = (
        " Current potential, not expected pacing; trail, ultra, relay and "
        "hill races are excluded."
        if not adjusted
        else " 5k/10k stay actual; trail, ultra, relay and hill races are "
        "excluded."
    )

    return (
        f"<p><strong>{heading}</strong>: exponent {prediction.exponent:.3f} "
        f"({prediction.tau_days}-day kernel), 10k anchor "
        f"{_time(prediction.anchor_10k_s)} (range "
        f"{_time(prediction.best_10k_s)}–"
        f"{_time(prediction.last_10k_s)}).{note}</p>"
    ) + table(
        [
            "Distance",
            "Predicted",
            "Pace",
            "Range",
            "PB",
            "VDOT (pred / PB)",
        ],
        rows,
        numeric=(1, 2, 3, 4, 5),
    )


def build_performance_section(
    source: DataSource,
    *,
    today: date,
    include_review: bool = False,
    future_days: int = 180,
) -> PerformanceSection:
    """Build race results, personal bests, upcoming races, and the charts."""
    start = activity_start(source, today)
    activities, excluded = exclude_review(
        source.activities(start, today),
        include_review=include_review,
    )
    results = race_results(
        activities,
        official_by_activity(source.race_results()),
    )
    upcoming = upcoming_races(
        source.events(today, today + timedelta(days=future_days)),
        today,
        days=future_days,
    )
    fit = fit_riegel(results)
    pbs = personal_bests(results)
    progressions = pb_progressions(results)
    prediction = race_prediction(results)
    adjusted_times = execution_adjusted_times(source, results)
    adjusted_prediction = (
        race_prediction(results, adjusted_times=adjusted_times)
        if adjusted_times
        else None
    )
    model_series = prediction_series(results, today=today)
    adjusted_series = (
        prediction_series(
            results,
            today=today,
            adjusted_times=adjusted_times,
        )
        if adjusted_times
        else {}
    )
    predictions = (
        equivalent_times(results, fit)
        if prediction is None
        else []
    )

    summary = (
        f"<p>{len(results)} races, {len(pbs)} distance buckets, "
        f"{len(upcoming)} upcoming.</p>"
    )
    if excluded:
        summary += (
            f'<p class="muted">{excluded} activities are hidden by import '
            "review.</p>"
        )

    def _upcoming_row(event) -> list[str]:
        predicted = upcoming_prediction(
            event,
            prediction,
            fit,
            results,
        )
        km = (event.distance_m or 0) / 1000.0

        return [
            esc(event.date),
            str((event.date - today).days),
            esc(event.name or "-"),
            _distance(event.distance_m),
            _time(predicted) if predicted is not None else "-",
            _pace(predicted / km) if predicted is not None and km else "-",
            (
                "-"
                if event.training_load is None
                else f"{event.training_load:.0f}"
            ),
        ]

    upcoming_html = table(
        [
            "Date",
            "Days",
            "Race",
            "Distance",
            "Prediction",
            "Pace",
            "Load",
        ],
        [_upcoming_row(event) for event in upcoming],
        numeric=(1, 3, 4, 5, 6),
        empty="No upcoming races.",
    )

    results_html = table(
        [
            "Date",
            "Session",
            "Race",
            "Bucket",
            "Distance",
            "Time",
            "Pace",
            "Place",
            "AG",
            "Build",
        ],
        [
            [
                f'<a href="{race_href(result.activity.id)}">'
                f"{esc(result.activity.date)}</a>",
                f'<a href="{race_href(result.activity.id)}">'
                f"{esc(activity_display_name(result.activity))}</a>",
                esc(result.official_name or "-"),
                esc(result.bucket),
                _measured(
                    _distance(result.distance_m),
                    official=result.official_used,
                ),
                _measured(
                    _time(result.time_s),
                    official=result.official_used,
                ),
                _pace(result.pace_s_per_km),
                format_place(
                    result.place_overall,
                    result.participants_overall,
                ),
                format_place(
                    result.place_ageclass,
                    result.participants_ageclass,
                ),
                (
                    link(
                        build_href(result.activity.date.isoformat()),
                        "Build",
                    )
                    if result.bucket == "M"
                    else "-"
                ),
            ]
            for result in results
        ],
        numeric=(4, 5, 6, 7, 8),
        empty="No race results.",
        collapse="races",
        rows_visible=10,
    )

    if any(not result.official_used for result in results):
        results_html += (
            '<p class="muted">Values in italics are measured, not official; '
            "the rest use the official race result.</p>"
        )

    pbs_html = table(
        [
            "Bucket",
            "Date",
            "Session",
            "Race",
            "Distance",
            "Time",
            "Pace",
            "VDOT",
        ],
        [
            [
                esc(bucket_label(result.bucket)),
                f'<a href="{race_href(result.activity.id)}">'
                f"{esc(result.activity.date)}</a>",
                f'<a href="{race_href(result.activity.id)}">'
                f"{esc(activity_display_name(result.activity))}</a>",
                esc(result.official_name or "-"),
                _measured(
                    _distance(result.distance_m),
                    official=result.official_used,
                ),
                _measured(
                    _time(result.time_s),
                    official=result.official_used,
                ),
                _pace(result.pace_s_per_km),
                _pb_vdot(result),
            ]
            for result in pbs
        ],
        numeric=(4, 5, 6, 7),
        empty="No personal bests yet.",
        collapse="pbs",
        rows_visible=10,
    )

    if any(not result.official_used for result in pbs):
        pbs_html += (
            '<p class="muted">Values in italics are measured, not '
            "official.</p>"
        )

    road_results = [
        result
        for result in results
        if result.bucket != TRAIL_BUCKET
    ]

    chart_html = (
        plot_races(
            road_results,
            fit,
            "",
            as_html=True,
            prediction=prediction,
            adjusted_prediction=adjusted_prediction,
            adjusted_times=adjusted_times,
        )
        if road_results
        else '<p class="muted">No road races to plot.</p>'
    )
    pb_html = (
        plot_pb_progressions(
            progressions,
            "",
            as_html=True,
            prediction_series=model_series,
            adjusted_series=adjusted_series,
            adjusted_times=adjusted_times,
        )
        if progressions
        else '<p class="muted">No PB progression yet.</p>'
    )

    equivalent_html = ""

    if prediction is not None:
        equivalent_html = _prediction_block(prediction, pbs)

        if adjusted_prediction is not None:
            equivalent_html += details(
                "Show the execution-adjusted prediction",
                _prediction_block(
                    adjusted_prediction,
                    pbs,
                    adjusted=True,
                ),
            )

        equivalent_html += (
            '<p class="muted">The range is the best-to-last 10k equivalent '
            "scaled to each distance; the point is its geometric "
            "midpoint.</p>"
        )
    elif predictions:
        equivalent_html = (
            (
                f"<p>Riegel exponent {fit.exponent:.2f} "
                f"(R² = {fit.r2:.2f}, n={fit.points} road races). "
                "Trail results are excluded from the fit and the "
                "predictions.</p>"
            )
            if fit
            else ""
        ) + table(
            ["Distance", "Predicted", "Pace", "PB", "PB pace"],
            [
                [
                    row.label,
                    _time(row.predicted_s),
                    _pace(row.predicted_pace_s_per_km),
                    _time(row.pb_s),
                    _pace(row.pb_pace_s_per_km),
                ]
                for row in predictions
            ],
            numeric=(1, 2, 3, 4),
        ) + (
            '<p class="muted">PB paces use the official distance where a '
            "race result provides one, otherwise the measured activity "
            "distance.</p>"
        )
    else:
        equivalent_html = (
            '<p class="muted">Not enough races for a Riegel estimate.</p>'
        )

    return PerformanceSection(
        summary_html=summary,
        upcoming_html=upcoming_html,
        results_html=results_html,
        pbs_html=pbs_html,
        pb_html=pb_html,
        chart_html=chart_html,
        equivalent_html=equivalent_html,
        race_ids=tuple(result.activity.id for result in results),
    )
