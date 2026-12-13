"""Race, PB progression and Riegel charts."""

from __future__ import annotations

import math
from collections.abc import Mapping

import plotly.graph_objects as go

from ..analysis import (
    PREDICTION_DISTANCES,
    TRAIL_BUCKET,
    PbProgression,
    PredictionPoint,
    RacePrediction,
    RaceResult,
    pace_s_per_km,
    riegel_reference,
    riegel_time,
)
from ..format import fmt_clock, format_pace
from ..links import race_href

from .common import (
    PB_COLORS,
    _crosshair,
    _legend_below,
    _render,
    _require_data,
)


def _pace_ticks(low: float, high: float) -> tuple[list[float], list[str]]:
    """Pace ticks in seconds/km with ``M:SS`` labels."""
    span = max(high - low, 10.0)
    steps = (5, 10, 15, 30, 60, 120)
    step = next(
        (candidate for candidate in steps if span / candidate <= 8),
        steps[-1],
    )
    start = int(low // step) * step
    end = int(math.ceil(high / step)) * step
    values = list(range(start, end + step, step))

    return values, [format_pace(value) for value in values]


def _tint(color: str, alpha: float) -> str:
    """A translucent version of a ``#rrggbb`` colour for a band."""
    value = color.lstrip("#")

    if len(value) != 6:
        return color

    return (
        f"rgba({int(value[0:2], 16)},{int(value[2:4], 16)},"
        f"{int(value[4:6], 16)},{alpha})"
    )


def _race_title(result: RaceResult) -> str:
    """The session title plus the official race title when it differs."""
    title = result.activity.name or result.bucket
    official = result.official_name

    if official and official != result.activity.name:
        return f"{title}<br>{official}"

    return title


def plot_pb_progressions(
    progressions: list[PbProgression],
    output: str,
    title: str = "PB progression",
    as_html: bool = False,
    *,
    prediction_series: (
        dict[str, list[PredictionPoint]] | None
    ) = None,
    adjusted_series: (
        dict[str, list[PredictionPoint]] | None
    ) = None,
    adjusted_times: Mapping[str, float] | None = None,
) -> str:
    """PB improvements in pace, one connected line per standard bucket.

    ``prediction_series`` and ``adjusted_series`` add the actual and
    execution-adjusted race models as dotted/dashed lines per bucket, using
    the model after each race date. ``adjusted_times`` adds the corrected
    race results as faint dots.
    """
    _require_data(progressions)
    bucket_km = {
        label: km
        for label, km in PREDICTION_DISTANCES
        if label in PB_COLORS
    }
    model_rows = []

    for label, series, dash, alpha in (
        ("actual", prediction_series, "dot", 0.12),
        ("adjusted", adjusted_series, "dash", 0.07),
    ):
        for bucket, points in (series or {}).items():
            km = bucket_km.get(bucket)

            if not km:
                continue

            paces = []

            for point in points:
                anchor = pace_s_per_km(point.anchor_s, km * 1000.0)
                best = pace_s_per_km(point.best_s, km * 1000.0)
                last = pace_s_per_km(point.last_s, km * 1000.0)

                if anchor is None or best is None or last is None:
                    continue

                paces.append((point.date, anchor, best, last))

            if paces:
                model_rows.append((bucket, paces, label, dash, alpha))

    pb_paces = [
        pace
        for progression in progressions
        for step in progression.steps
        if (
            pace := pace_s_per_km(
                step.time_s,
                step.distance_m,
            )
        )
        is not None
    ]
    others = [
        (step, pace, progression.bucket)
        for progression in progressions
        for step in progression.others
        if (
            pace := pace_s_per_km(
                step.time_s,
                step.distance_m,
            )
        )
        is not None
    ]
    adjusted = (
        [
            (step, pace, progression.bucket)
            for progression in progressions
            for step in (*progression.steps, *progression.others)
            if (
                adjusted_s := adjusted_times.get(step.activity.id)
            )
            is not None
            and (
                pace := pace_s_per_km(
                    adjusted_s,
                    step.distance_m,
                )
            )
            is not None
        ]
        if adjusted_times
        else []
    )
    axis_paces = pb_paces + [
        pace
        for _bucket, paces, _label, _dash, _alpha in model_rows
        for _day, anchor, best, last in paces
        for pace in (anchor, best, last)
    ] + [pace for _step, pace, _bucket in adjusted]
    # The axis follows the PB and model lines; a slow race above them is
    # marked rather than allowed to flatten the progression.
    pad = max((max(axis_paces) - min(axis_paces)) * 0.05, 3.0)
    top = max(axis_paces) + pad
    tickvals, ticktext = _pace_ticks(min(axis_paces), top)
    visible = [row for row in others if row[1] <= top]
    above = [row for row in others if row[1] > top]
    figure = go.Figure()

    if adjusted:
        figure.add_trace(
            go.Scatter(
                x=[step.activity.date for step, _pace, _bucket in adjusted],
                y=[pace for _step, pace, _bucket in adjusted],
                mode="markers",
                name="adjusted races",
                showlegend=False,
                marker={
                    "symbol": "circle",
                    "size": 6,
                    "opacity": 0.35,
                    "color": [
                        PB_COLORS[bucket]
                        for _step, _pace, bucket in adjusted
                    ],
                },
                text=[
                    f"{step.activity.date} {_race_title(step)}"
                    f"<br>adjusted {format_pace(pace)}/km"
                    f" (actual "
                    f"{format_pace(pace_s_per_km(step.time_s, step.distance_m))}"
                    f"/km)<br>click to open"
                    for step, pace, _bucket in adjusted
                ],
                customdata=[
                    race_href(step.activity.id)
                    for step, _pace, _bucket in adjusted
                ],
                hoverinfo="text",
            )
        )

    for bucket, paces, _label, _dash, alpha in model_rows:
        color = PB_COLORS[bucket]
        x = [day for day, _anchor, _best, _last in paces]
        figure.add_trace(
            go.Scatter(
                x=x,
                y=[best for _day, _anchor, best, _last in paces],
                mode="lines",
                line={"width": 0},
                showlegend=False,
                hoverinfo="skip",
            )
        )
        figure.add_trace(
            go.Scatter(
                x=x,
                y=[last for _day, _anchor, _best, last in paces],
                mode="lines",
                line={"width": 0},
                fill="tonexty",
                fillcolor=_tint(color, alpha),
                showlegend=False,
                hoverinfo="skip",
            )
        )

    if visible:
        figure.add_trace(
            go.Scatter(
                x=[step.activity.date for step, _pace, _bucket in visible],
                y=[pace for _step, pace, _bucket in visible],
                mode="markers",
                name="non-PB races",
                marker={
                    "symbol": "circle-open",
                    "size": 6,
                    "color": [
                        PB_COLORS[bucket]
                        for _step, _pace, bucket in visible
                    ],
                },
                text=[
                    f"{step.activity.date} {_race_title(step)}"
                    f"<br>{step.distance_m / 1000:.2f} km, "
                    f"{fmt_clock(step.time_s)}"
                    f" · {format_pace(pace)}/km"
                    f"<br>click to open"
                    for step, pace, bucket in visible
                ],
                customdata=[
                    race_href(step.activity.id)
                    for step, _pace, _bucket in visible
                ],
                hoverinfo="text",
            )
        )

    if above:
        figure.add_trace(
            go.Scatter(
                x=[step.activity.date for step, _pace, _bucket in above],
                y=[top * 0.98] * len(above),
                mode="markers",
                name=f"{len(above)} races above the axis",
                marker={
                    "symbol": "triangle-up",
                    "size": 9,
                    "color": [
                        PB_COLORS[bucket]
                        for _step, _pace, bucket in above
                    ],
                },
                hovertext=[
                    f"{step.activity.date} {_race_title(step)}"
                    f"<br>{format_pace(pace)}/km, above the axis"
                    f"<br>click to open"
                    for step, pace, bucket in above
                ],
                customdata=[
                    race_href(step.activity.id)
                    for step, _pace, _bucket in above
                ],
                hoverinfo="text",
            )
        )

    for progression in progressions:
        steps = progression.steps
        color = PB_COLORS[progression.bucket]
        step_paces = [
            pace_s_per_km(
                step.time_s,
                step.distance_m,
            )
            for step in steps
        ]
        figure.add_trace(
            go.Scatter(
                x=[step.activity.date for step in steps],
                y=step_paces,
                mode="lines+markers",
                name=progression.bucket,
                line={"width": 2, "color": color},
                marker={"size": 7, "color": color},
                text=[
                    (
                        f"{step.activity.date} "
                        f"{_race_title(step)}"
                        f"<br>{step.distance_m / 1000:.2f} km, "
                        f"{fmt_clock(step.time_s)}"
                        f" · {format_pace(pace)}/km"
                        f"<br>click to open"
                    )
                    for step, pace in zip(steps, step_paces)
                ],
                customdata=[
                    race_href(step.activity.id) for step in steps
                ],
                hoverinfo="text",
            )
        )
        last = steps[-1]
        figure.add_annotation(
            x=last.activity.date,
            y=step_paces[-1],
            text=(
                f"{progression.bucket} "
                f"{format_pace(step_paces[-1])}/km"
            ),
            showarrow=False,
            xanchor="left",
            yanchor="bottom",
            font={"size": 10, "color": color},
        )

    for bucket, paces, label, dash, _alpha in model_rows:
        color = PB_COLORS[bucket]
        figure.add_trace(
            go.Scatter(
                x=[day for day, _anchor, _best, _last in paces],
                y=[anchor for _day, anchor, _best, _last in paces],
                mode="lines",
                name=f"{bucket} {label}",
                line={"width": 2, "color": color, "dash": dash},
                text=[
                    f"{day} {label} {format_pace(anchor)}/km"
                    f" (band {format_pace(best)}–{format_pace(last)})"
                    for day, anchor, best, last in paces
                ],
                hoverinfo="text",
            )
        )

    figure.update_xaxes(title_text="date")
    figure.update_yaxes(
        title_text="pace (min/km)",
        range=[min(axis_paces) - pad, top],
        tickvals=tickvals,
        ticktext=ticktext,
    )
    figure.update_layout(
        template="plotly_white",
        title=title,
        height=700,
        margin={"l": 70, "r": 100, "t": 70, "b": 100},
        legend=_legend_below(),
        hovermode="closest",
    )
    _crosshair(figure)

    return _render(
        figure,
        output,
        as_html=as_html,
        width=1800,
        height=1200,
    )


def plot_races(
    results: list[RaceResult],
    fit,
    output: str,
    title: str = "Race performance",
    as_html: bool = False,
    *,
    prediction: RacePrediction | None = None,
    adjusted_prediction: RacePrediction | None = None,
    adjusted_times: Mapping[str, float] | None = None,
) -> str:
    """Log-log race distance/time scatter with the race models or Riegel fit."""
    points = [
        result for result in results
        if result.bucket != TRAIL_BUCKET
        and result.distance_m
        and result.time_s
    ]
    _require_data(points)
    years = [point.activity.date.year for point in points]
    year_min = min(years)
    year_max = max(years)
    colorscale = [[0.0, "#1f77b4"], [1.0, "#d62728"]]
    figure = go.Figure()

    if adjusted_times:
        corrected = [
            result
            for result in points
            if result.activity.id in adjusted_times
        ]

        if corrected:
            figure.add_trace(
                go.Scatter(
                    x=[result.distance_m / 1000 for result in corrected],
                    y=[
                        adjusted_times[result.activity.id] / 60.0
                        for result in corrected
                    ],
                    mode="markers",
                    name="corrected races",
                    marker={
                        "symbol": "diamond-open",
                        "size": 9,
                        "color": [
                            result.activity.date.year
                            for result in corrected
                        ],
                        "colorscale": colorscale,
                        "cmin": year_min,
                        "cmax": year_max,
                        "showscale": False,
                    },
                    text=[
                        f"{result.activity.date} "
                        f"{_race_title(result)}"
                        f"<br>actual {fmt_clock(result.time_s)} → "
                        f"corrected "
                        f"{fmt_clock(adjusted_times[result.activity.id])}"
                        f"<br>click to open"
                        for result in corrected
                    ],
                    customdata=[
                        race_href(result.activity.id)
                        for result in corrected
                    ],
                    hoverinfo="text",
                )
            )

    if (prediction is not None or adjusted_prediction is not None) and points:
        low = min(point.distance_m for point in points) / 1000.0
        high = max(point.distance_m for point in points) / 1000.0

        def add_model(
            model: RacePrediction,
            label: str,
            color: str,
            fill: str,
            dash: str,
            annotation_y: float,
        ) -> None:
            best = [
                model.best_10k_s * (km / 10.0) ** model.exponent / 60.0
                for km in (low, high)
            ]
            last = [
                model.last_10k_s * (km / 10.0) ** model.exponent / 60.0
                for km in (low, high)
            ]
            anchor = [model.predicted_s(km) / 60.0 for km in (low, high)]
            figure.add_trace(
                go.Scatter(
                    x=[low, high],
                    y=best,
                    mode="lines",
                    line={"width": 0},
                    showlegend=False,
                    hoverinfo="skip",
                )
            )
            figure.add_trace(
                go.Scatter(
                    x=[low, high],
                    y=last,
                    mode="lines",
                    name=f"{label} band",
                    line={"width": 0},
                    fill="tonexty",
                    fillcolor=fill,
                    hoverinfo="skip",
                )
            )
            figure.add_trace(
                go.Scatter(
                    x=[low, high],
                    y=anchor,
                    mode="lines",
                    name=label,
                    line={"color": color, "width": 2, "dash": dash},
                    hoverinfo="skip",
                )
            )
            figure.add_annotation(
                text=(
                    f"{label}: time ∝ distance^{model.exponent:.3f} · "
                    f"{model.races} road races"
                    f"<br>10k anchor {fmt_clock(model.anchor_10k_s)} "
                    f"(range {fmt_clock(model.best_10k_s)}–"
                    f"{fmt_clock(model.last_10k_s)})"
                ),
                xref="paper",
                yref="paper",
                x=0.01,
                y=annotation_y,
                xanchor="left",
                yanchor="top",
                showarrow=False,
                font={"size": 11},
            )

        if prediction is not None:
            add_model(
                prediction,
                "actual prediction",
                "#111111",
                "rgba(76,120,168,0.14)",
                "dash",
                0.99,
            )

        if adjusted_prediction is not None:
            add_model(
                adjusted_prediction,
                "adjusted prediction",
                "#e45756",
                "rgba(228,87,86,0.14)",
                "dot",
                0.90 if prediction is not None else 0.99,
            )

    elif fit is not None and points:
        reference = riegel_reference(results)
        low = min(point.distance_m for point in points)
        high = max(point.distance_m for point in points)

        # One line: the one the equivalent-time table uses, anchored on the
        # reference race rather than a free fit that can miss every point.
        if reference is not None:
            race = reference.activity
            figure.add_trace(
                go.Scatter(
                    x=[low / 1000, high / 1000],
                    y=[
                        riegel_time(reference, fit, low) / 60,
                        riegel_time(reference, fit, high) / 60,
                    ],
                    mode="lines",
                    name=f"Riegel from {race.date}",
                    line={"color": "#111111", "width": 2, "dash": "dash"},
                    hoverinfo="skip",
                )
            )
            figure.add_trace(
                go.Scatter(
                    x=[reference.distance_m / 1000],
                    y=[reference.time_s / 60],
                    mode="markers",
                    name="reference race",
                    marker={
                        "symbol": "circle-open",
                        "size": 17,
                        "line": {"color": "#111111", "width": 2},
                    },
                    text=[
                        f"{race.date} {_race_title(reference)}"
                        f"<br>{reference.distance_m / 1000:.2f} km, "
                        f"{fmt_clock(reference.time_s)}"
                        f"<br>click to open"
                    ],
                    customdata=[race_href(reference.activity.id)],
                    hoverinfo="text",
                )
            )
            figure.add_annotation(
                text=(
                    f"time ∝ distance^{fit.exponent:.2f} · "
                    f"n={fit.points} road races"
                    f"<br>through the {reference.bucket} on {race.date}"
                ),
                xref="paper",
                yref="paper",
                x=0.01,
                y=0.99,
                xanchor="left",
                yanchor="top",
                showarrow=False,
                font={"size": 11},
            )

    figure.add_trace(
        go.Scatter(
            x=[point.distance_m / 1000 for point in points],
            y=[point.time_s / 60 for point in points],
            mode="markers",
            name="races",
            marker={
                "color": years,
                "colorscale": colorscale,
                "cmin": year_min,
                "cmax": year_max,
                "size": 8,
                "opacity": 0.85,
                "showscale": True,
                "colorbar": {"title": {"text": "year"}},
            },
            text=[
                f"{point.activity.date} "
                f"{_race_title(point)}"
                f"<br>{point.distance_m / 1000:.2f} km, "
                f"{fmt_clock(point.time_s)}"
                f"<br>click to open"
                for point in points
            ],
            customdata=[
                race_href(point.activity.id) for point in points
            ],
            hoverinfo="text",
        )
    )

    figure.update_xaxes(title_text="distance (km)", type="log")
    figure.update_yaxes(title_text="time (min)", type="log")
    figure.update_layout(
        template="plotly_white",
        title=title,
        height=700,
        margin={"l": 60, "r": 30, "t": 70, "b": 100},
        legend=_legend_below(),
        # The rest of the compare tab is x-unified; match it so a year can be
        # read across the same month here too.
        hovermode="x unified",
    )
    _crosshair(figure)

    return _render(
        figure,
        output,
        as_html=as_html,
        width=1650,
        height=1100,
    )
