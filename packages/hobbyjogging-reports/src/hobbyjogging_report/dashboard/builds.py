"""Dashboard Marathon builds tab: one card per build."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from hobbyjogging_core.datasource import DataSource

from ..analysis import MARATHON_WEEKS
from ..builds_report import (
    CELL_NOTE,
    NO_BUILDS,
    SESSIONS_NOTE,
    SESSION_HEADERS,
    build_title,
    marathon_builds_table,
    session_rows,
    source_marathon_builds,
)
from ..charts import plot_marathon_builds
from ..html import esc, table


@dataclass(frozen=True)
class BuildCard:
    """One build's chart and key sessions."""

    title: str
    body_html: str


@dataclass(frozen=True)
class BuildsSection:
    """Rendered comparison table and one card per build."""

    summary_html: str
    cards: tuple[BuildCard, ...]


def _table(headers: list[str], rows: list[list[str]], numeric=()) -> str:
    return table(
        headers,
        [[esc(cell) for cell in row] for row in rows],
        numeric=numeric,
    )


def build_builds_section(
    source: DataSource,
    *,
    today: date,
    include_review: bool = False,
    weeks: int = MARATHON_WEEKS,
) -> BuildsSection:
    """Build the comparison table and one card per marathon build."""
    builds, _excluded = source_marathon_builds(
        source,
        today=today,
        weeks=weeks,
        include_review=include_review,
    )
    headers, rows = marathon_builds_table(builds)

    if rows:
        summary_html = _table(
            headers,
            rows,
            numeric=tuple(range(1, len(headers))),
        ) + f'<p class="muted">{esc(CELL_NOTE)}</p>'
    else:
        summary_html = f'<p class="muted">{esc(NO_BUILDS)}</p>'

    cards = []

    for build in builds:
        chart_html = plot_marathon_builds([build], "", as_html=True)
        sessions = session_rows(build)
        sessions_html = (
            _table(SESSION_HEADERS, sessions, numeric=(3, 4))
            if sessions
            else '<p class="muted">No long or quality sessions in the '
            'log.</p>'
        )
        cards.append(
            BuildCard(
                title=build_title(build),
                body_html=(
                    chart_html
                    + f'<p class="muted">{esc(SESSIONS_NOTE)}</p>'
                    + sessions_html
                ),
            )
        )

    return BuildsSection(summary_html=summary_html, cards=tuple(cards))
