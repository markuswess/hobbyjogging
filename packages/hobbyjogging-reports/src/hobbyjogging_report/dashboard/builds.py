"""Dashboard Marathon builds tab: comparison plots and per-build pages."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from hobbyjogging_core.datasource import DataSource

from ..analysis import MARATHON_WEEKS, MarathonBuild
from ..builds_report import (
    CELL_NOTE,
    NO_BUILDS,
    SESSIONS_NOTE,
    SESSION_HEADERS,
    build_title,
    build_week_table,
    marathon_builds_table,
    recent_first,
    session_rows,
    source_marathon_builds,
)
from ..charts import (
    plot_build_comparison,
    plot_build_zones,
    plot_marathon_builds,
)
from ..html import TABLE_COLLAPSE_ROWS, esc, table
from .paths import build_href


@dataclass(frozen=True)
class BuildCard:
    """One build's volume and zone charts, weekly table and key sessions."""

    title: str
    href: str
    body_html: str


@dataclass(frozen=True)
class BuildsSection:
    """Rendered comparison matrix, two comparison charts and build cards."""

    summary_html: str
    volume_html: str
    time_html: str
    fast_html: str
    cards: tuple[BuildCard, ...]


def build_card_href(build: MarathonBuild) -> str:
    """The dashboard link to one build, keyed by its race date."""
    return build_href(build.date.isoformat())


def _table(
    headers: list[str],
    rows: list[list[str]],
    *,
    numeric=(),
    header_links=None,
    collapse: str | None = None,
    rows_visible: int = TABLE_COLLAPSE_ROWS,
    columns_visible: int | None = None,
    column_key: str | None = None,
    current_rows: set[int] | None = None,
) -> str:
    return table(
        headers,
        [[esc(cell) for cell in row] for row in rows],
        numeric=numeric,
        header_links=header_links,
        collapse=collapse,
        rows_visible=rows_visible,
        columns_visible=columns_visible,
        column_key=column_key,
        current_rows=current_rows,
    )


def _build_card(build: MarathonBuild) -> BuildCard:
    chart_html = plot_marathon_builds([build], "", as_html=True)
    zone_html = plot_build_zones(build, "", as_html=True)
    headers, rows = build_week_table(build)
    sessions = session_rows(build)
    sessions_html = (
        _table(
            SESSION_HEADERS,
            sessions,
            numeric=(3, 4),
            collapse=f"build-sessions-{build.date.isoformat()}",
            rows_visible=10,
        )
        if sessions
        else '<p class="muted">No long or quality sessions in the log.</p>'
    )

    return BuildCard(
        title=build_title(build),
        href=build_card_href(build),
        body_html=(
            chart_html
            + '<h3>Weekly time by pace zone</h3>'
            + zone_html
            + _table(
                headers,
                rows,
                numeric=(1, 2),
                collapse=f"build-{build.date.isoformat()}",
                rows_visible=10,
                current_rows={
                    index
                    for index, week in enumerate(build.weeks)
                    if week.current
                },
            )
            + f'<p class="muted">{esc(CELL_NOTE)}</p>'
            + '<h3>Key sessions</h3>'
            + f'<p class="muted">{esc(SESSIONS_NOTE)}</p>'
            + sessions_html
        ),
    )


def build_builds_section(
    source: DataSource,
    *,
    today: date,
    include_review: bool = False,
    weeks: int = MARATHON_WEEKS,
) -> BuildsSection:
    """Build the comparison matrix, two charts and one card per build."""
    builds, _excluded = source_marathon_builds(
        source,
        today=today,
        weeks=weeks,
        include_review=include_review,
    )
    headers, rows = marathon_builds_table(builds)

    if rows:
        current_rows = {
            index
            for index, _week in enumerate(builds[0].weeks)
            if any(build.weeks[index].current for build in builds)
        }
        summary_html = _table(
            headers,
            rows,
            numeric=tuple(range(1, len(headers))),
            header_links={
                index: build_card_href(build)
                for index, build in enumerate(recent_first(builds), start=1)
            },
            columns_visible=4,
            column_key="builds",
            current_rows=current_rows,
        ) + f'<p class="muted">{esc(CELL_NOTE)}</p>'
    else:
        summary_html = f'<p class="muted">{esc(NO_BUILDS)}</p>'

    if builds:
        volume_html = (
            plot_build_comparison(
                builds,
                "",
                metric="volume",
                as_html=True,
            )
            + '<p class="muted">Cumulative total at each week, one line per '
            "build; dashed open markers are planned weeks from the event "
            "calendar.</p>"
        )
        time_html = (
            plot_build_comparison(
                builds,
                "",
                metric="time",
                as_html=True,
            )
            + '<p class="muted">Cumulative total at each week, one line per '
            "build; dashed open markers are planned weeks from the event "
            "calendar.</p>"
        )
        fast_html = (
            plot_build_comparison(
                builds,
                "",
                metric="fast",
                as_html=True,
            )
            + '<p class="muted">Cumulative Z3+Z4 time at each week, one line '
            "per build; dashed open markers are planned weeks from the event "
            "calendar.</p>"
        )
    else:
        volume_html = time_html = fast_html = (
            f'<p class="muted">{esc(NO_BUILDS)}</p>'
        )

    return BuildsSection(
        summary_html=summary_html,
        volume_html=volume_html,
        time_html=time_html,
        fast_html=fast_html,
        cards=tuple(_build_card(build) for build in builds),
    )
