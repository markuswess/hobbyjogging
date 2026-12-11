"""Marathon build charts: weekly volume and time."""

from __future__ import annotations

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from ..analysis import (
    MarathonBuild,
    build_cumulative_series,
    build_metric_series,
)
from ..builds_report import build_title, recent_first
from ..model import TimeZoneWeek
from ..style import LINE_STYLES, LINE_WIDTHS
from .common import (
    AVERAGE_COLORS,
    COMPARE_COLORS,
    VOLUME_BAR_COLOR,
    _base_layout,
    _crosshair,
    _fade,
    _legend_below,
    _render,
    _require_data,
)
from .time import plot_time

BUILD_METRICS = {
    "volume": ("cumulative km", "Cumulative mileage by build"),
    "time": ("cumulative hours", "Cumulative time by build"),
    "fast": (
        "cumulative Z3+Z4 hours",
        "Cumulative fast running by build",
    ),
}
PLANNED_COLOR = "#9aa5b1"


def plot_build_comparison(
    builds: list[MarathonBuild],
    output: str,
    *,
    metric: str = "volume",
    title: str | None = None,
    as_html: bool = False,
) -> str:
    """One cumulative line per build over the shared T-17 … T-0 labels."""
    _require_data(*(build.weeks for build in builds))

    if metric not in BUILD_METRICS:
        raise ValueError(f"unknown build metric: {metric}")

    builds = recent_first(builds)
    ylabel, default_title = BUILD_METRICS[metric]
    labels = [week.label for week in builds[0].weeks]
    figure = go.Figure()
    columns = min(max(len(builds), 1), 4)
    legend_rows = (len(builds) + columns - 1) // columns

    # Oldest first so the newest line draws on top; the colour and legend
    # order stay newest-first.
    for index in reversed(range(len(builds))):
        build = builds[index]
        color = COMPARE_COLORS[index % len(COMPARE_COLORS)]
        actual, planned = build_cumulative_series(build, metric)
        figure.add_trace(
            go.Scatter(
                x=[label for label, _value in actual],
                y=[value for _label, value in actual],
                mode="lines+markers",
                name=build_title(build),
                legendrank=index + 1,
                line={"color": color, "width": 2},
                marker={"color": color, "size": 6},
                hovertemplate="%{y:.1f}<extra></extra>",
            )
        )

        if planned:
            figure.add_trace(
                go.Scatter(
                    x=[label for label, _value in planned],
                    y=[value for _label, value in planned],
                    mode="lines+markers",
                    name=f"{build.name} plan",
                    showlegend=False,
                    line={"color": color, "width": 2, "dash": "dash"},
                    marker={
                        "color": color,
                        "size": 7,
                        "symbol": "circle-open",
                    },
                    hovertemplate="planned %{y:.1f}<extra></extra>",
                )
            )

    figure.update_xaxes(
        categoryorder="array",
        categoryarray=labels,
        range=[-0.5, len(labels) - 0.5],
    )
    figure.update_yaxes(rangemode="tozero")
    _base_layout(
        figure,
        title=title or default_title,
        xlabel="week to race",
        ylabel=ylabel,
    )
    figure.update_layout(
        legend=_legend_below(font_size=10, columns=columns),
        height=700 + max(0, legend_rows - 2) * 18,
        margin={
            "l": 60,
            "r": 30,
            "t": 60,
            "b": 70 + legend_rows * 20,
        },
    )
    _crosshair(figure)

    return _render(
        figure,
        output,
        as_html=as_html,
        width=1800,
        height=850,
    )


def plot_marathon_builds(
    builds: list[MarathonBuild],
    output: str,
    *,
    title: str = "Marathon build",
    as_html: bool = False,
) -> str:
    """One panel per build: weekly km bars, plan and distance EWMAs."""
    _require_data(*(build.weeks for build in builds))
    figure = make_subplots(
        rows=len(builds),
        cols=1,
        shared_xaxes=False,
        vertical_spacing=0.06,
        subplot_titles=[build_title(build) for build in builds],
    )

    for row, build in enumerate(builds, start=1):
        actual, planned = build_metric_series(build, "volume")
        actual_by_label = dict(actual)
        current = {
            week.label for week in build.weeks if week.current
        }
        figure.add_trace(
            go.Bar(
                x=[label for label, _value in actual],
                y=[value for _label, value in actual],
                name="actual km",
                marker_color=VOLUME_BAR_COLOR,
                showlegend=row == 1,
                hovertemplate="%{x}: %{y:.0f} km<extra></extra>",
            ),
            row=row,
            col=1,
        )

        if planned:
            figure.add_trace(
                go.Bar(
                    x=[label for label, _value in planned],
                    y=[value for _label, value in planned],
                    # The current week's logged bar already carries the done
                    # part; stack only the remaining plan on top of it.
                    base=[
                        actual_by_label.get(label, 0.0)
                        if label in current
                        else 0.0
                        for label, _value in planned
                    ],
                    name="planned km",
                    marker={
                        "color": _fade(VOLUME_BAR_COLOR, 0.45),
                        "line": {"color": PLANNED_COLOR, "width": 0.6},
                        "pattern": {
                            "shape": "/",
                            "fgcolor": PLANNED_COLOR,
                            "solidity": 0.45,
                        },
                    },
                    showlegend=row == 1,
                    hovertemplate=(
                        "%{x}: planned %{y:.0f} km<extra></extra>"
                    ),
                ),
                row=row,
                col=1,
            )

        for attribute, days, color in (
            ("ewma_182", 182, AVERAGE_COLORS["base"]),
            ("ewma_42", 42, AVERAGE_COLORS["fitness"]),
            ("ewma_7", 7, AVERAGE_COLORS["fatigue"]),
        ):
            xs = []
            ys = []

            for week in build.weeks:
                value = getattr(week, attribute)

                if value is None:
                    continue

                xs.append(week.label)
                ys.append(value)

            if not ys:
                continue

            figure.add_trace(
                go.Scatter(
                    x=xs,
                    y=ys,
                    mode="lines",
                    name=f"{days}d avg (weekly)",
                    showlegend=row == 1,
                    line={
                        "color": color,
                        "width": LINE_WIDTHS[days],
                        "dash": LINE_STYLES[days],
                    },
                    hovertemplate="%{x}: %{y:.1f} km<extra></extra>",
                ),
                row=row,
                col=1,
            )

    height = max(420, 300 * len(builds) + 160)
    _base_layout(
        figure,
        title=title,
        xlabel="week to race",
        ylabel="km / week",
    )
    legend = _legend_below()
    legend["y"] = -0.15
    figure.update_layout(
        height=height + 20,
        margin={"l": 60, "r": 30, "t": 60, "b": 140},
        legend=legend,
    )
    _crosshair(figure)

    return _render(
        figure,
        output,
        as_html=as_html,
        width=1500,
        height=height,
    )


def plot_build_zones(
    build: MarathonBuild,
    output: str,
    *,
    as_html: bool = False,
) -> str:
    """Weekly time in pace zones for one build, actual plus planned weeks."""
    actual = []
    planned = []

    for week in build.weeks:
        zones = list(week.zone_times)

        if week.has_data and any(zones):
            actual.append(
                TimeZoneWeek(
                    week=week.week_start,
                    zones=zones,
                    unzoned=max(week.time_s - sum(zones), 0.0),
                )
            )

        planned_zones = week.planned_zone_times

        if (
            (week.planned or week.current)
            and planned_zones
            and any(planned_zones)
        ):
            planned.append(
                TimeZoneWeek(
                    week=week.week_start,
                    zones=list(planned_zones),
                    unzoned=max(
                        (week.planned_time_s or 0.0)
                        - sum(planned_zones),
                        0.0,
                    ),
                )
            )

    if not actual:
        return '<p class="muted">No pace-zone data for this build.</p>'

    return plot_time(
        actual,
        output,
        planned_zone_weeks=planned,
        title="",
        as_html=as_html,
    )
