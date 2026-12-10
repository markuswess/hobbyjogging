"""Small, dependency-free HTML building blocks for the dashboard."""

from __future__ import annotations

import re
from dataclasses import dataclass
from html import escape

import markdown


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
) -> str:
    """Render a table.

    ``collapse`` is a unique key for a log-style table. Past ``rows_visible``
    rows the extras are hidden behind a CSS-only checkbox toggle, while every
    row stays in the HTML so the browser's find and the row links keep
    working. Cell values are treated as HTML; callers escape user data with
    :func:`esc`. ``header_links`` makes the header at an index a link to the
    given href.
    """
    if not rows:
        return (
            f'<p class="muted">{esc(empty)}</p>'
            if empty is not None
            else ""
        )

    numeric_set = set(numeric)
    collapsed = collapse is not None and len(rows) > rows_visible
    def _header(index: int, header: str) -> str:
        label = esc(header)

        if header_links and index in header_links:
            label = f'<a href="{esc(header_links[index])}">{label}</a>'

        return (
            f'<th class="num">{label}</th>'
            if index in numeric_set
            else f"<th>{label}</th>"
        )

    head = "".join(
        _header(index, header)
        for index, header in enumerate(headers)
    )
    body = "".join(
        (
            '<tr class="extra-row">'
            if collapsed and index >= rows_visible
            else "<tr>"
        )
        + "".join(
            f'<td class="num">{cell}</td>'
            if index in numeric_set
            else f"<td>{cell}</td>"
            for index, cell in enumerate(row)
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
        f"<span>On this page</span>{links}</nav>"
    )


def chart(body: str) -> str:
    return f'<div class="chart">{body}</div>'


CSS = """
:root { color-scheme: light; --header-height: 50px; }
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
  line-height: 1.45;
  background: #f6f7f9;
  color: #1f2933;
}
.skip-link {
  position: absolute;
  top: -100px;
  left: 8px;
  z-index: 100;
  padding: 8px 12px;
  border-radius: 6px;
  background: #fff;
  color: #1769aa;
  font-weight: 600;
}
.skip-link:focus { top: 8px; }
main:focus { outline: none; }
a:focus-visible,
summary:focus-visible {
  outline: 2px solid #1769aa;
  outline-offset: 2px;
}
header a:focus-visible { outline-color: #fff; }
header {
  position: sticky;
  top: 0;
  z-index: 30;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  background: #1f2933;
  color: #fff;
  padding: 14px 24px;
}
header .brand { font-weight: 650; margin-right: 22px; }
nav a {
  color: #cbd2d9;
  text-decoration: none;
  margin-right: 16px;
}
nav a.active, nav a:hover { color: #fff; }
header .repo {
  color: #cbd2d9;
  text-decoration: none;
  font-size: 0.9rem;
  white-space: nowrap;
}
header .repo:hover { color: #fff; }
main { max-width: 1180px; margin: 0 auto; padding: 24px; }
.demo-banner {
  margin-bottom: 16px;
  padding: 10px 14px;
  border: 1px solid #e0a800;
  border-radius: 6px;
  background: #fff3cd;
  color: #664d03;
  font-weight: 600;
}
h1 { margin: 0 0 18px; font-size: 1.7rem; }
h2 { margin: 0 0 12px; font-size: 1.2rem; }
h3 { margin: 18px 0 8px; font-size: 1rem; }
a { color: #1769aa; }
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(165px, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}
.grid.cols-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
@media (max-width: 720px) {
  .grid.cols-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.card {
  background: #fff;
  border: 1px solid #e4e7eb;
  border-radius: 10px;
  padding: 16px;
  margin-bottom: 18px;
  scroll-margin-top: calc(var(--header-height, 50px) + 56px);
}
.stat-value { font-size: 1.55rem; font-weight: 650; }
.glance-note { color: #616e7c; font-size: 0.8rem; }
.progress {
  height: 4px;
  margin-top: 8px;
  border-radius: 2px;
  background: #e4e7eb;
  overflow: hidden;
}
.progress span { display: block; height: 100%; background: #1769aa; }
.muted { color: #616e7c; font-size: 0.9rem; }
.banner {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 12px;
  border-radius: 8px;
  padding: 11px 14px;
  margin-bottom: 18px;
  font-size: 0.95rem;
}
.banner.ok { background: #e3f9e5; color: #1b5e20; }
.banner.warn { background: #fff4e5; color: #8a4b00; }
.banner.bad { background: #ffe3e3; color: #8a1f1f; }
.banner a { font-weight: 600; }
.table-wrap { overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  background: #fff;
  font-size: 0.92rem;
}
th, td {
  padding: 8px 10px;
  border-bottom: 1px solid #e4e7eb;
  text-align: left;
  vertical-align: top;
}
th { background: #eef1f4; font-weight: 600; }
th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }
.table-toggle {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  border: 0;
  clip-path: inset(50%);
  overflow: hidden;
}
.table-toggle:not(:checked) ~ .table-wrap tbody tr.extra-row {
  display: none;
}
.table-toggle:checked ~ .table-more .more { display: none; }
.table-toggle:not(:checked) ~ .table-more .less { display: none; }
.table-more { margin: 6px 0 0; font-size: 0.9rem; }
.table-more label {
  cursor: pointer;
  color: #1769aa;
  text-decoration: underline;
}
.table-toggle:focus-visible ~ .table-more label {
  outline: 2px solid #1769aa;
  outline-offset: 2px;
}
.columns-toggle {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  border: 0;
  clip-path: inset(50%);
  overflow: hidden;
}
.columns-toggle-label {
  display: inline-block;
  margin: 0 0 8px;
  color: #1769aa;
  cursor: pointer;
  font-size: 0.9rem;
  text-decoration: underline;
}
.columns-toggle:focus-visible ~ .columns-toggle-label {
  outline: 2px solid #1769aa;
  outline-offset: 2px;
}
.columns-toggle:not(:checked) ~ .activities-table th:nth-child(5),
.columns-toggle:not(:checked) ~ .activities-table td:nth-child(5),
.columns-toggle:not(:checked) ~ .activities-table th:nth-child(6),
.columns-toggle:not(:checked) ~ .activities-table td:nth-child(6),
.columns-toggle:not(:checked) ~ .activities-table th:nth-child(9),
.columns-toggle:not(:checked) ~ .activities-table td:nth-child(9),
.columns-toggle:not(:checked) ~ .activities-table th:nth-child(13),
.columns-toggle:not(:checked) ~ .activities-table td:nth-child(13) {
  display: none;
}
.columns-toggle:checked ~ .columns-toggle-label .more { display: none; }
.columns-toggle:not(:checked) ~ .columns-toggle-label .less { display: none; }
.table-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  gap: 10px 16px;
  margin: 0 0 12px;
}
.table-controls label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: #616e7c;
  font-size: 0.85rem;
}
.table-controls input,
.table-controls select {
  padding: 5px 8px;
  border: 1px solid #cbd2d9;
  border-radius: 6px;
  background: #fff;
  color: #1f2933;
  font: inherit;
}
.table-controls input[type="search"] { min-width: 220px; }
.table-controls .shown {
  align-self: center;
  color: #616e7c;
  font-size: 0.85rem;
}
.compare-switcher > input {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  border: 0;
  clip-path: inset(50%);
  overflow: hidden;
}
.compare-switcher > label {
  display: inline-block;
  margin: 0 6px 10px 0;
  padding: 5px 10px;
  border: 1px solid #cbd2d9;
  border-radius: 999px;
  background: #fff;
  color: #1f2933;
  cursor: pointer;
  font-size: 0.85rem;
}
.compare-switcher > input:checked + label {
  border-color: #1f2933;
  background: #1f2933;
  color: #fff;
}
.compare-switcher > input:focus-visible + label {
  outline: 2px solid #1769aa;
  outline-offset: 2px;
}
.compare-charts .compare-panel { display: none; }
#compare-view-all:checked ~ .compare-charts .compare-panel { display: block; }
#compare-view-volume:checked ~ .compare-charts .compare-volume { display: block; }
#compare-view-time:checked ~ .compare-charts .compare-time { display: block; }
#compare-view-fast:checked ~ .compare-charts .compare-fast { display: block; }
#compare-view-efficiency:checked ~ .compare-charts .compare-efficiency { display: block; }
#compare-view-vo2max:checked ~ .compare-charts .compare-vo2max { display: block; }
@media print {
  .table-toggle:not(:checked) ~ .table-wrap tbody tr.extra-row {
    display: table-row;
  }
  .table-more { display: none; }
}
.chart {
  background: #fff;
  border: 1px solid #e4e7eb;
  border-radius: 10px;
  padding: 8px;
  margin-bottom: 18px;
}
pre.description {
  white-space: pre-wrap;
  background: #f8f9fa;
  border: 1px solid #e4e7eb;
  border-radius: 8px;
  padding: 12px;
  overflow-x: auto;
}
.report h1, .report h2, .report h3, .report h4 {
  margin: 16px 0 8px;
  line-height: 1.25;
}
.report h2 { font-size: 1.3rem; }
.report h3 { font-size: 1.1rem; }
.report h4 { font-size: 1rem; }
.report p { margin: 8px 0; }
.report ul, .report ol { margin: 8px 0 8px 22px; }
.report blockquote {
  margin: 12px 0;
  padding: 8px 12px;
  border-left: 3px solid #cbd2d9;
  background: #f8f9fa;
  color: #616e7c;
}
.report pre {
  white-space: pre-wrap;
  background: #f8f9fa;
  border: 1px solid #e4e7eb;
  border-radius: 8px;
  padding: 12px;
  overflow-x: auto;
}
.report code { font-size: 0.9em; }
.report table { margin: 10px 0; }
.toc { margin: 8px 0 0; }
.toc h3 { margin-top: 14px; }
.toc ul { columns: 2; margin: 6px 0 0 20px; padding: 0; }
.toc li { break-inside: avoid; margin: 3px 0; }
.page-toc {
  position: sticky;
  top: var(--header-height, 50px);
  z-index: 20;
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 14px;
  margin: 0 0 18px;
  padding: 8px 0;
  background: #f6f7f9;
  border-bottom: 1px solid #e4e7eb;
  font-size: 0.88rem;
}
.page-toc span { color: #616e7c; font-weight: 600; }
.page-toc a { color: #1769aa; text-decoration: none; }
.page-toc a:hover { text-decoration: underline; }
details.fold { margin: 8px 0; }
details.fold summary {
  cursor: pointer;
  color: #1769aa;
  font-weight: 600;
  padding: 4px 0;
}
details.fold summary:hover { text-decoration: underline; }
.split { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
@media (max-width: 800px) { .split { grid-template-columns: 1fr; } }
footer {
  color: #616e7c;
  font-size: 0.85rem;
  margin-top: 30px;
  padding-top: 14px;
  border-top: 1px solid #e4e7eb;
}
"""

NAV = (
    ("overview", "index.html", "Overview"),
    ("analysis", "analysis.html", "Analysis"),
    ("nsa", "nsa.html", "NSA"),
    ("recovery", "recovery.html", "Recovery and Health"),
    ("compare", "compare.html", "Compare"),
    ("performance", "performance.html", "Performance"),
    ("builds", "builds.html", "Builds"),
    ("gear", "gear.html", "Gear"),
    ("activities", "activities.html", "Activities"),
    ("docs", "docs.html", "Docs"),
    ("lab", "lab.html", "Lab"),
    ("health", "health.html", "Data Health"),
)


REPO_URL = "https://github.com/markuswess/hobbyjogging"

# Stacked figures have one x axis per panel, so a Plotly spike stops at the
# panel edge. Follow the hover with a paper-height line instead, and switch
# the per-axis x spikes off so the guide crosses every panel.
STICKY_JS = """
(function () {
  "use strict";

  var header = document.querySelector("header");

  if (!header) {
    return;
  }

  function measure() {
    document.documentElement.style.setProperty(
      "--header-height",
      header.offsetHeight + "px"
    );
  }

  measure();
  window.addEventListener("resize", measure);

  if (window.ResizeObserver) {
    new ResizeObserver(measure).observe(header);
  }
})();
"""


CROSSHAIR_JS = """
(function () {
  "use strict";

  function attach(plot) {
    if (plot.__stackCrosshair || !plot.layout || !plot.layout.xaxis2) {
      return;
    }

    plot.__stackCrosshair = true;
    plot.style.position = "relative";

    // One dotted line over the whole plot area. It is a plain positioned
    // element, so moving it never redraws the Plotly figure.
    var guide = document.createElement("div");
    guide.className = "stack-crosshair";
    guide.style.position = "absolute";
    guide.style.top = "0";
    guide.style.left = "0";
    guide.style.width = "0";
    guide.style.borderLeft = "1px dotted #7f7f7f";
    guide.style.pointerEvents = "none";
    guide.style.display = "none";
    guide.style.zIndex = "5";
    plot.appendChild(guide);

    // The per-axis x spikes stop at the panel edge and would duplicate the
    // guide; the y spike inside the hovered panel stays useful.
    var spikes = {};
    Object.keys(plot.layout).forEach(function (key) {
      if (/^xaxis[0-9]*$/.test(key)) {
        spikes[key + ".showspikes"] = false;
      }
    });
    Plotly.relayout(plot, spikes);

    var frame = null;
    var pending = null;

    function place(event) {
      var size = plot._fullLayout && plot._fullLayout._size;
      var mouse = event && event.event;

      if (!size || !mouse || mouse.clientX === undefined) {
        return;
      }

      var rect = plot.getBoundingClientRect();
      var left = mouse.clientX - rect.left;
      left = Math.max(size.l, Math.min(size.l + size.w, left));

      guide.style.top = size.t + "px";
      guide.style.height = size.h + "px";
      guide.style.transform = "translateX(" + left + "px)";
      guide.style.display = "block";
    }

    plot.on("plotly_hover", function (event) {
      pending = event;

      if (frame !== null) {
        return;
      }

      frame = window.requestAnimationFrame(function () {
        frame = null;

        if (pending) {
          place(pending);
        }

        pending = null;
      });
    });

    function hide() {
      guide.style.display = "none";
    }

    plot.on("plotly_unhover", hide);
    plot.addEventListener("mouseleave", hide);
  }

  function init() {
    var plots = document.querySelectorAll(".js-plotly-plot");

    for (var i = 0; i < plots.length; i += 1) {
      attach(plots[i]);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
"""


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
    nav = "".join(
        (
            f'<a href="{root}{href}" class="active" '
            f'aria-current="page">{esc(label)}</a>'
            if key == active
            else f'<a href="{root}{href}">{esc(label)}</a>'
        )
        for key, href, label in NAV
    )
    plotly_script = (
        f'<script src="{root}plotly.min.js"></script>' if plotly else ""
    )
    crosshair_script = (
        f"<script>{CROSSHAIR_JS}</script>" if plotly else ""
    )
    sticky_script = f"<script>{STICKY_JS}</script>"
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
<style>{CSS}</style>
{plotly_script}
</head>
<body>
<a class="skip-link" href="#main-content">Skip to content</a>
<header>
  <nav><span class="brand">hobbyjogging</span>{nav}</nav>
  <a class="repo" href="{REPO_URL}" target="_blank" rel="noopener">GitHub ↗</a>
</header>
<main id="main-content" tabindex="-1">
{demo_banner}
{health_html}
<h1>{esc(title)}</h1>
{body}
{crosshair_script}
{sticky_script}
<footer>Generated {esc(generated_at)}</footer>
</main>
</body>
</html>
"""
