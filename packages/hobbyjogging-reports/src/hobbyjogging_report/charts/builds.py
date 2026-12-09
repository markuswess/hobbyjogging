"""Marathon build charts: weekly volume against the plan."""

from __future__ import annotations

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from ..analysis import MarathonBuild, build_volume_series
from ..builds_report import build_title
from .common import (
    VOLUME_BAR_COLOR,
    _base_layout,
    _crosshair,
    _fade,
    _render,
    _require_data,
)


def plot_marathon_builds(
    builds: list[MarathonBuild],
    output: str,
    *,
    title: str = "Marathon builds",
    as_html: bool = False,
) -> str:
    """One panel per build, actual weekly km against the planned weeks."""
    _require_data(*(build.weeks for build in builds))
    figure = make_subplots(
        rows=len(builds),
        cols=1,
        shared_xaxes=False,
        vertical_spacing=0.06,
        subplot_titles=[build_title(build) for build in builds],
    )

    for row, build in enumerate(builds, start=1):
        actual, planned = build_volume_series(build)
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
                    name="planned km",
                    marker={
                        "color": _fade(VOLUME_BAR_COLOR, 0.45),
                        "line": {"color": "#9aa5b1", "width": 0.6},
                        "pattern": {
                            "shape": "/",
                            "fgcolor": "#9aa5b1",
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

    height = max(420, 300 * len(builds) + 160)
    figure.update_layout(height=height)
    _base_layout(
        figure,
        title=title,
        xlabel="week to race",
        ylabel="km / week",
    )
    _crosshair(figure)

    return _render(
        figure,
        output,
        as_html=as_html,
        width=1500,
        height=height,
    )
