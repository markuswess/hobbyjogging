"""Small, dependency-free HTML building blocks for the dashboard."""

from __future__ import annotations

import re
from dataclasses import dataclass
from html import escape

import markdown

from .assets import CSS, MORE_NAV, NAV, REPO_URL
from .scripts import (
    CHART_LINKS_JS,
    CROSSHAIR_JS,
    NAV_JS,
    RESPONSIVE_JS,
    STICKY_JS,
    THEME_JS,
    THEME_PREPAINT_JS,
    TOC_JS,
)


def esc(value) -> str:
    """Escape text for use in HTML text or attribute context."""
    return escape(str(value), quote=True)


def markdown_to_html(text: str, *, demote: int = 0) -> str:
    """Render a Markdown report fragment for embedding in a page.

    ``demote`` shifts headings down so report titles fit under the page's own
    heading. Fenced code and tables use the same extensions as the reports.
    """
    rendered = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "sane_lists"],
    )

    if demote:
        for level in range(6 - demote, 0, -1):
            rendered = rendered.replace(
                f"<h{level}>",
                f"<h{level + demote}>",
            ).replace(
                f"</h{level}>",
                f"</h{level + demote}>",
            )

    return rendered


def link(href: str, text: str) -> str:
    return f'<a href="{esc(href)}">{esc(text)}</a>'


TABLE_COLLAPSE_ROWS = 20


def table(
    headers: list[str],
    rows: list[list[str]],
    *,
    numeric: tuple[int, ...] = (),
    empty: str | None = None,
    collapse: str | None = None,
    header_links: dict[int, str] | None = None,
    rows_visible: int = TABLE_COLLAPSE_ROWS,
    columns_visible: int | None = None,
    column_key: str | None = None,
    current_rows: set[int] | None = None,
) -> str:
    """Render a table.

    ``collapse`` is a unique key for a log-style table. Past ``rows_visible``
    rows the extras are hidden behind a CSS-only checkbox toggle, while every
    row stays in the HTML so the browser's find and the row links keep
    working. ``columns_visible`` does the same for columns; pass
    ``column_key`` to keep the toggle id unique. ``current_rows`` marks those
    row indexes with the ``current-row`` class, so the current period stands
    out. Cell values are treated as
    HTML; callers escape user data with :func:`esc`. ``header_links`` makes
    the header at an index a link to the given href.
    """
    if not rows:
        return (
            f'<p class="muted">{esc(empty)}</p>'
            if empty is not None
            else ""
        )

    numeric_set = set(numeric)
    collapsed = collapse is not None and len(rows) > rows_visible
    column_collapsed = (
        columns_visible is not None
        and len(headers) > columns_visible
    )

    if collapsed and column_collapsed:
        raise ValueError("a table cannot collapse rows and columns at once")

    def _classes(index: int) -> str:
        classes = []

        if index in numeric_set:
            classes.append("num")

        if column_collapsed and index >= columns_visible:
            classes.append("extra-column")

        return f' class="{" ".join(classes)}"' if classes else ""

    def _header(index: int, header: str) -> str:
        label = esc(header)

        if header_links and index in header_links:
            label = f'<a href="{esc(header_links[index])}">{label}</a>'

        return f"<th{_classes(index)}>{label}</th>"

    head = "".join(
        _header(index, header)
        for index, header in enumerate(headers)
    )
    def _row_class(index: int) -> str:
        classes = []

        if collapsed and index >= rows_visible:
            classes.append("extra-row")

        if current_rows and index in current_rows:
            classes.append("current-row")

        return f' class="{" ".join(classes)}"' if classes else ""

    body = "".join(
        f"<tr{_row_class(index)}>"
        + "".join(
            f"<td{_classes(cell_index)}>{cell}</td>"
            for cell_index, cell in enumerate(row)
        )
        + "</tr>"
        for index, row in enumerate(rows)
    )

    rendered = (
        '<div class="table-wrap"><table>'
        f"<thead><tr>{head}</tr></thead>"
        f"<tbody>{body}</tbody>"
        "</table></div>"
    )

    if column_collapsed:
        toggle_id = f"columns-{column_key or 'columns'}"

        return (
            f'<input type="checkbox" id="{esc(toggle_id)}" '
            'class="column-toggle">'
            + rendered
            + '<p class="table-more">'
            '<span class="muted more">'
            f"Showing the first {columns_visible} of {len(headers)} columns. "
            "</span>"
            f'<label for="{esc(toggle_id)}">'
            f'<span class="more">Show all {len(headers)} columns</span>'
            '<span class="less">Show fewer</span>'
            "</label></p>"
        )

    if not collapsed:
        return rendered

    toggle_id = f"table-{collapse}"

    return (
        f'<input type="checkbox" id="{esc(toggle_id)}" class="table-toggle">'
        + rendered
        + '<p class="table-more">'
        '<span class="muted more">'
        f"Showing the first {rows_visible} of {len(rows)} rows. "
        "</span>"
        f'<label for="{esc(toggle_id)}">'
        f'<span class="more">Show all {len(rows)} rows</span>'
        '<span class="less">Show fewer</span>'
        "</label></p>"
    )


_TABLE_BLOCK = re.compile(r"<table>(.*?)</table>", re.DOTALL)
_TABLE_ROW = re.compile(r"<tr>(.*?)</tr>", re.DOTALL)
_TABLE_CELL = re.compile(r"<t([hd])([^>]*)>(.*?)</t[hd]>", re.DOTALL)


def collapse_tables(
    html: str,
    *,
    prefix: str,
    rows_visible: int = TABLE_COLLAPSE_ROWS,
) -> str:
    """Give long rendered tables the dashboard's collapsible treatment.

    Markdown tables cannot collapse, so a rendered table is parsed back into
    headers and rows and re-rendered through :func:`table`. Tables at or below
    ``rows_visible`` are returned unchanged. ``prefix`` keeps the toggle ids
    unique on a page.
    """
    count = 0

    def replace(match: re.Match) -> str:
        nonlocal count
        rows = _TABLE_ROW.findall(match.group(1))

        if len(rows) < 2:
            return match.group(0)

        header = _TABLE_CELL.findall(rows[0])
        body = [
            [
                cell
                for _kind, _attrs, cell in _TABLE_CELL.findall(row)
            ]
            for row in rows[1:]
        ]

        if len(body) <= rows_visible:
            return match.group(0)

        count += 1
        numeric = tuple(
            index
            for index, (_kind, attrs, _cell) in enumerate(header)
            if "text-align: right" in attrs
        )

        return table(
            [cell for _kind, _attrs, cell in header],
            body,
            numeric=numeric,
            collapse=f"{prefix}-{count}",
            rows_visible=rows_visible,
        )

    return _TABLE_BLOCK.sub(replace, html)


def stat_grid(stats, *, columns: int | None = None) -> str:
    """Render ``(label, value_html, delta)`` triples as cards."""
    class_name = "grid" + (f" cols-{columns}" if columns else "")
    cards = []

    for label, value, delta in stats:
        delta_html = (
            f'<div class="muted">{esc(delta)}</div>'
            if delta
            else ""
        )
        cards.append(
            '<div class="card">'
            f'<div class="muted">{esc(label)}</div>'
            f'<div class="stat-value">{value}</div>'
            f"{delta_html}"
            "</div>"
        )

    return f'<div class="{class_name}">' + "".join(cards) + "</div>"


@dataclass(frozen=True)
class GlanceStat:
    """One Overview glance card."""

    label: str
    value: str
    note: str = ""
    href: str | None = None
    progress: float | None = None


def glance_grid(stats: list[GlanceStat]) -> str:
    """Render the glance cards in one four-column grid."""
    cards = []

    for stat in stats:
        value = esc(stat.value)

        if stat.href:
            value = (
                f'<a href="{esc(stat.href)}">{value}</a>'
            )

        note = (
            f'<div class="glance-note">{esc(stat.note)}</div>'
            if stat.note
            else ""
        )
        bar = ""

        if stat.progress is not None:
            percent = max(0, min(100, round(stat.progress * 100)))
            bar = (
                '<div class="progress">'
                f'<span style="width: {percent}%"></span>'
                "</div>"
            )

        cards.append(
            '<div class="card">'
            f'<div class="muted">{esc(stat.label)}</div>'
            f"{note}"
            f'<div class="stat-value">{value}</div>'
            f"{bar}"
            "</div>"
        )

    return '<div class="grid cols-4">' + "".join(cards) + "</div>"


def card(
    title: str | None,
    body: str,
    *,
    anchor: str | None = None,
    aria_label: str | None = None,
) -> str:
    heading = f"<h2>{esc(title)}</h2>" if title else ""
    id_attr = f' id="{esc(anchor)}"' if anchor else ""
    label = (
        f' aria-label="{esc(aria_label)}"'
        if aria_label
        else ""
    )

    return (
        f'<section class="card"{id_attr}{label}>'
        f"{heading}{body}</section>"
    )


def details(summary: str, body: str, *, open: bool = False) -> str:
    """A folded secondary block; the summary stays visible."""
    opened = " open" if open else ""

    return (
        f'<details class="fold"{opened}>'
        f"<summary>{esc(summary)}</summary>{body}</details>"
    )


def section_index(items: tuple[tuple[str, str], ...]) -> str:
    """A compact, sticky jump list for a long tab."""
    links = "".join(
        f'<a href="#{esc(anchor)}">{esc(label)}</a>'
        for anchor, label in items
    )

    return (
        '<nav class="page-toc" aria-label="On this page">'
        f'<span>On this page</span>{links}'
        '<a class="toc-top" href="#main-content">Top</a></nav>'
    )


def mark_current_rows(html: str) -> str:
    """Mark Markdown table rows whose label contains ``(current)``."""
    def replace(match: re.Match) -> str:
        attrs = match.group(1)
        body = match.group(2)

        if "(current)" not in body:
            return match.group(0)

        if 'class="' in attrs:
            attrs = attrs.replace('class="', 'class="current-row ', 1)
        else:
            attrs += ' class="current-row"'

        return f"<tr{attrs}>{body}</tr>"

    return re.sub(r"<tr([^>]*)>(.*?)</tr>", replace, html, flags=re.DOTALL)


def view_radio(
    name: str,
    value: str,
    label: str,
    *,
    checked: bool = False,
) -> str:
    """One radio/label pair for a CSS-only view switch."""
    mark = " checked" if checked else ""

    return (
        f'<input type="radio" name="{esc(name)}" '
        f'id="{esc(name)}-{esc(value)}"{mark}>'
        f'<label for="{esc(name)}-{esc(value)}">{esc(label)}</label>'
    )


def chart(body: str) -> str:
    return f'<div class="chart">{body}</div>'


def page(
    *,
    title: str,
    body: str,
    generated_at: str,
    health_html: str,
    active: str,
    root: str = "",
    plotly: bool = False,
    demo_label: str | None = None,
) -> str:
    """Render a complete dashboard page.

    ``root`` is the relative prefix to the site root (``../`` on detail
    pages). User-provided text must already be escaped by the caller.
    """
    def nav_link(key: str, href: str, label: str) -> str:
        if key == active:
            return (
                f'<a href="{root}{href}" class="active" '
                f'aria-current="page">{esc(label)}</a>'
            )

        return f'<a href="{root}{href}">{esc(label)}</a>'

    more_class = "nav-more active" if active in MORE_NAV else "nav-more"
    nav = (
        "".join(
            nav_link(key, href, label)
            for key, href, label in NAV
            if key not in MORE_NAV
        )
        + f'<details class="{more_class}">'
        + "<summary>More</summary>"
        + '<div class="nav-more-menu">'
        + "".join(
            nav_link(key, href, label)
            for key, href, label in NAV
            if key in MORE_NAV
        )
        + "</div></details>"
    )
    plotly_script = (
        f'<script src="{root}plotly.min.js"></script>' if plotly else ""
    )
    crosshair_script = (
        f"<script>{CROSSHAIR_JS}</script>" if plotly else ""
    )
    chart_links_script = (
        f"<script>{CHART_LINKS_JS}</script>" if plotly else ""
    )
    sticky_script = f"<script>{STICKY_JS}</script>"
    nav_script = f"<script>{NAV_JS}</script>"
    toc_script = f"<script>{TOC_JS}</script>"
    responsive_script = f"<script>{RESPONSIVE_JS}</script>"
    theme_script = f"<script>{THEME_JS}</script>"
    demo_banner = (
        f'<div class="demo-banner">{esc(demo_label)}</div>'
        if demo_label
        else ""
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · hobbyjogging</title>
<script>{THEME_PREPAINT_JS}</script>
<style>{CSS}</style>
{plotly_script}
</head>
<body data-root="{esc(root)}">
<a class="skip-link" href="#main-content">Skip to content</a>
<header>
  <nav><span class="brand">hobbyjogging</span>{nav}</nav>
  <div class="header-actions">
    <button type="button" class="theme-toggle" id="theme-toggle"
      title="Theme: Auto. Switch to dark."
      aria-label="Theme: Auto. Switch to dark.">Auto</button>
    <a class="repo" href="{REPO_URL}" target="_blank" rel="noopener">GitHub ↗</a>
  </div>
</header>
<main id="main-content" tabindex="-1">
{demo_banner}
{health_html}
<h1>{esc(title)}</h1>
{body}
{crosshair_script}
{chart_links_script}
{sticky_script}
{nav_script}
{toc_script}
{responsive_script}
{theme_script}
<footer>Generated {esc(generated_at)}</footer>
</main>
</body>
</html>
"""
