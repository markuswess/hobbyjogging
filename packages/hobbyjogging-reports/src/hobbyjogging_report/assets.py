"""Static CSS and JavaScript for the dashboard pages.

Kept apart from the markup builders in :mod:`hobbyjogging_report.html` so the
page chrome, the theme and the chart hooks stay one readable block.
"""

CSS = """
:root {
  color-scheme: light;
  --header-height: 50px;
  --bg: #f6f7f9;
  --surface: #fff;
  --surface-muted: #f8f9fa;
  --surface-header: #eef1f4;
  --text: #1f2933;
  --text-muted: #616e7c;
  --border: #e4e7eb;
  --border-strong: #cbd2d9;
  --link: #1769aa;
  --header-bg: #1f2933;
  --header-text: #fff;
  --header-muted: #cbd2d9;
  --ok-bg: #e3f9e5;
  --ok-text: #1b5e20;
  --warn-bg: #fff4e5;
  --warn-text: #8a4b00;
  --bad-bg: #ffe3e3;
  --bad-text: #8a1f1f;
  --notice-bg: #fff3cd;
  --notice-text: #664d03;
  --notice-border: #e0a800;
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --bg: #0d1117;
  --surface: #161b22;
  --surface-muted: #1b2027;
  --surface-header: #1e242c;
  --text: #d5dde5;
  --text-muted: #8b98a5;
  --border: #2a313a;
  --border-strong: #3a434e;
  --link: #6f9cc2;
  --header-bg: #0b0f14;
  --header-text: #dfe6ed;
  --header-muted: #95a1ad;
  --ok-bg: #12261a;
  --ok-text: #7ee787;
  --warn-bg: #2a1e08;
  --warn-text: #e3b341;
  --bad-bg: #2d1214;
  --bad-text: #ff7b72;
  --notice-bg: #2a220a;
  --notice-text: #e3b341;
  --notice-border: #9e6a03;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
  line-height: 1.45;
  background: var(--bg);
  color: var(--text);
}
.skip-link {
  position: absolute;
  top: -100px;
  left: 8px;
  z-index: 100;
  padding: 8px 12px;
  border-radius: 6px;
  background: var(--surface);
  color: var(--link);
  font-weight: 600;
}
.skip-link:focus { top: 8px; }
main:focus { outline: none; }
a:focus-visible,
summary:focus-visible {
  outline: 2px solid var(--link);
  outline-offset: 2px;
}
header a:focus-visible { outline-color: var(--header-text); }
header {
  position: sticky;
  top: 0;
  z-index: 30;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  background: var(--header-bg);
  color: var(--header-text);
  padding: 14px 24px;
}
header .brand { font-weight: 650; margin-right: 22px; }
nav a {
  color: var(--header-muted);
  text-decoration: none;
  margin-right: 16px;
}
nav a.active, nav a:hover { color: var(--header-text); }
header .repo {
  color: var(--header-muted);
  text-decoration: none;
  font-size: 0.9rem;
  white-space: nowrap;
}
header .repo:hover { color: var(--header-text); }
.nav-more {
  position: relative;
  display: inline-block;
}
.nav-more summary {
  color: var(--header-muted);
  cursor: pointer;
  list-style: none;
  margin-right: 16px;
}
.nav-more summary::-webkit-details-marker { display: none; }
.nav-more[open] summary,
.nav-more.active summary { color: var(--header-text); }
.nav-more-menu {
  position: absolute;
  top: calc(100% + 10px);
  right: 0;
  z-index: 40;
  min-width: 160px;
  padding: 6px 0;
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  background: var(--header-bg);
  box-shadow: 0 10px 24px rgba(0, 0, 0, 0.25);
}
.nav-more-menu a {
  display: block;
  margin: 0;
  padding: 6px 14px;
  color: var(--header-text);
}
.nav-more-menu a:hover {
  background: var(--surface-header);
  color: var(--header-text);
}
.theme-toggle {
  padding: 4px 10px;
  border: 1px solid var(--border-strong);
  border-radius: 999px;
  background: transparent;
  color: var(--header-muted);
  cursor: pointer;
  font: inherit;
  font-size: 0.82rem;
  white-space: nowrap;
}
.theme-toggle:hover {
  border-color: var(--header-text);
  color: var(--header-text);
}
.theme-toggle:focus-visible {
  outline: 2px solid var(--header-text);
  outline-offset: 2px;
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 14px;
}
main { max-width: 1180px; margin: 0 auto; padding: 24px; }
.demo-banner {
  margin-bottom: 16px;
  padding: 10px 14px;
  border: 1px solid var(--notice-border);
  border-radius: 6px;
  background: var(--notice-bg);
  color: var(--notice-text);
  font-weight: 600;
}
h1 { margin: 0 0 18px; font-size: 1.7rem; }
h2 { margin: 0 0 12px; font-size: 1.2rem; }
h3 { margin: 18px 0 8px; font-size: 1rem; }
a { color: var(--link); }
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
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 16px;
  margin-bottom: 18px;
  scroll-margin-top: calc(var(--header-height, 50px) + 56px);
}
.stat-value { font-size: 1.55rem; font-weight: 650; }
.glance-note { color: var(--text-muted); font-size: 0.8rem; }
.progress {
  height: 4px;
  margin-top: 8px;
  border-radius: 2px;
  background: var(--border);
  overflow: hidden;
}
.progress span { display: block; height: 100%; background: var(--link); }
.muted { color: var(--text-muted); font-size: 0.9rem; }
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
.banner.ok { background: var(--ok-bg); color: var(--ok-text); }
.banner.warn { background: var(--warn-bg); color: var(--warn-text); }
.banner.bad { background: var(--bad-bg); color: var(--bad-text); }
.banner a { font-weight: 600; }
.table-wrap { overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  background: var(--surface);
  font-size: 0.92rem;
}
th, td {
  padding: 8px 10px;
  border-bottom: 1px solid var(--border);
  text-align: left;
  vertical-align: top;
}
th { background: var(--surface-header); font-weight: 600; }
th:first-child,
td:first-child {
  position: sticky;
  left: 0;
  z-index: 1;
  box-shadow: 1px 0 0 var(--border);
}
th:first-child { background: var(--surface-header); }
td:first-child { background: var(--surface); }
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
  color: var(--link);
  text-decoration: underline;
}
.table-toggle:focus-visible ~ .table-more label {
  outline: 2px solid var(--link);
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
  color: var(--link);
  cursor: pointer;
  font-size: 0.9rem;
  text-decoration: underline;
}
.columns-toggle:focus-visible ~ .columns-toggle-label {
  outline: 2px solid var(--link);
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
  color: var(--text-muted);
  font-size: 0.85rem;
}
.table-controls input,
.table-controls select {
  padding: 5px 8px;
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  background: var(--surface);
  color: var(--text);
  font: inherit;
}
.table-controls input[type="search"] { min-width: 220px; }
.table-controls .shown {
  align-self: center;
  color: var(--text-muted);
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
  border: 1px solid var(--border-strong);
  border-radius: 999px;
  background: var(--surface);
  color: var(--text);
  cursor: pointer;
  font-size: 0.85rem;
}
.compare-switcher > input:checked + label {
  border-color: var(--text);
  background: var(--text);
  color: var(--surface);
}
.compare-switcher > input:focus-visible + label {
  outline: 2px solid var(--link);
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
  :root[data-theme="dark"] {
    color-scheme: light;
    --bg: #fff;
    --surface: #fff;
    --surface-muted: #f8f9fa;
    --surface-header: #eef1f4;
    --text: #1f2933;
    --text-muted: #616e7c;
    --border: #e4e7eb;
    --border-strong: #cbd2d9;
    --link: #1769aa;
    --header-bg: #1f2933;
    --header-text: #fff;
    --header-muted: #cbd2d9;
    --ok-bg: #e3f9e5;
    --ok-text: #1b5e20;
    --warn-bg: #fff4e5;
    --warn-text: #8a4b00;
    --bad-bg: #ffe3e3;
    --bad-text: #8a1f1f;
    --notice-bg: #fff3cd;
    --notice-text: #664d03;
    --notice-border: #e0a800;
  }
  .table-toggle:not(:checked) ~ .table-wrap tbody tr.extra-row {
    display: table-row;
  }
  .table-more { display: none; }
  th:first-child,
  td:first-child {
    position: static;
    box-shadow: none;
  }
}
.chart {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 8px;
  margin-bottom: 18px;
}
pre.description {
  white-space: pre-wrap;
  background: var(--surface-muted);
  border: 1px solid var(--border);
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
  border-left: 3px solid var(--border-strong);
  background: var(--surface-muted);
  color: var(--text-muted);
}
.report pre {
  white-space: pre-wrap;
  background: var(--surface-muted);
  border: 1px solid var(--border);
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
  background: var(--bg);
  border-bottom: 1px solid var(--border);
  font-size: 0.88rem;
}
.page-toc span { color: var(--text-muted); font-weight: 600; }
.page-toc a { color: var(--link); text-decoration: none; }
.page-toc a:hover { text-decoration: underline; }
details.fold { margin: 8px 0; }
details.fold summary {
  cursor: pointer;
  color: var(--link);
  font-weight: 600;
  padding: 4px 0;
}
details.fold summary:hover { text-decoration: underline; }
.split { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
@media (max-width: 800px) { .split { grid-template-columns: 1fr; } }
footer {
  color: var(--text-muted);
  font-size: 0.85rem;
  margin-top: 30px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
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

# Secondary pages that sit behind the header's "More" menu.
MORE_NAV = ("docs", "lab", "health")


REPO_URL = "https://github.com/markuswess/hobbyjogging"

# Runs in <head> before the stylesheet so the first paint already uses the
# stored or system theme instead of flashing light.
THEME_PREPAINT_JS = """
(function () {
  "use strict";

  var stored = null;

  try {
    stored = window.localStorage.getItem("hobbyjogging-theme-preference");
  } catch (error) {
    stored = null;
  }

  var preference = stored === "light" || stored === "dark"
    ? stored
    : "auto";
  var resolved = preference;

  if (preference === "auto") {
    resolved = window.matchMedia
      && window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }

  document.documentElement.setAttribute("data-theme", resolved);
  document.documentElement.setAttribute(
    "data-theme-preference",
    preference
  );
})();
"""

# The toggle, the stored choice, and the Plotly relayout that keeps charts on
# the page palette. Light is also forced for printing.
THEME_JS = """
(function () {
  "use strict";

  var root = document.documentElement;
  var button = document.getElementById("theme-toggle");
  var media = window.matchMedia
    ? window.matchMedia("(prefers-color-scheme: dark)")
    : null;

  var chartTheme = {
    light: {
      "paper_bgcolor": "#ffffff",
      "plot_bgcolor": "#ffffff",
      "font.color": "#1f2933",
      "title.font.color": "#1f2933",
      "legend.font.color": "#1f2933",
      "xaxis.gridcolor": "#e4e7eb",
      "yaxis.gridcolor": "#e4e7eb",
      "xaxis.zerolinecolor": "#e4e7eb",
      "yaxis.zerolinecolor": "#e4e7eb",
      "xaxis.linecolor": "#cbd2d9",
      "yaxis.linecolor": "#cbd2d9",
      "yaxis2.gridcolor": "#e4e7eb",
      "yaxis2.zerolinecolor": "#e4e7eb",
      "yaxis2.linecolor": "#cbd2d9",
      "hoverlabel.bgcolor": "#ffffff",
      "hoverlabel.bordercolor": "#cbd2d9",
      "hoverlabel.font.color": "#1f2933"
    },
    dark: {
      "paper_bgcolor": "#161b22",
      "plot_bgcolor": "#161b22",
      "font.color": "#d5dde5",
      "title.font.color": "#d5dde5",
      "legend.font.color": "#d5dde5",
      "xaxis.gridcolor": "#2a313a",
      "yaxis.gridcolor": "#2a313a",
      "xaxis.zerolinecolor": "#2a313a",
      "yaxis.zerolinecolor": "#2a313a",
      "xaxis.linecolor": "#3a434e",
      "yaxis.linecolor": "#3a434e",
      "yaxis2.gridcolor": "#2a313a",
      "yaxis2.zerolinecolor": "#2a313a",
      "yaxis2.linecolor": "#3a434e",
      "hoverlabel.bgcolor": "#1e242c",
      "hoverlabel.bordercolor": "#3a434e",
      "hoverlabel.font.color": "#d5dde5"
    }
  };

  var haloTheme = {
    light: "rgba(255, 255, 255, 0.45)",
    dark: "rgba(22, 27, 34, 0.65)"
  };

  function theme() {
    return root.getAttribute("data-theme") === "dark" ? "dark" : "light";
  }

  function preference() {
    var value = root.getAttribute("data-theme-preference");

    return value === "light" || value === "dark" ? value : "auto";
  }

  function resolve(value) {
    if (value === "light" || value === "dark") {
      return value;
    }

    return media && media.matches ? "dark" : "light";
  }

  function next(value) {
    if (value === "auto") {
      return resolve(value) === "dark" ? "light" : "dark";
    }

    return value === "light" ? "dark" : "auto";
  }

  function remember(value) {
    try {
      if (value === "auto") {
        window.localStorage.removeItem("hobbyjogging-theme-preference");
      } else {
        window.localStorage.setItem("hobbyjogging-theme-preference", value);
      }
    } catch (error) {
      return;
    }
  }

  function label(value) {
    if (!button) {
      return;
    }

    var shown = value === "auto"
      ? "Auto"
      : (value === "dark" ? "Dark" : "Light");

    button.textContent = shown;
    button.setAttribute(
      "aria-label",
      "Theme: " + shown + ". Switch to " + next(value) + "."
    );
    button.title = "Theme: " + shown + ". Switch to " + next(value) + ".";
  }

  function charts(value) {
    if (!window.Plotly) {
      return;
    }

    var plots = document.querySelectorAll(".js-plotly-plot");

    for (var i = 0; i < plots.length; i += 1) {
      var plot = plots[i];
      var data = plot.data || [];
      var halos = [];

      window.Plotly.relayout(plot, chartTheme[value]);

      for (var j = 0; j < data.length; j += 1) {
        if (data[j].meta === "halo") {
          halos.push(j);
        }
      }

      if (halos.length) {
        window.Plotly.restyle(
          plot,
          {"line.color": haloTheme[value]},
          halos
        );
      }
    }
  }

  function apply(value, persist) {
    root.setAttribute("data-theme", resolve(value));
    root.setAttribute("data-theme-preference", value);
    label(value);
    charts(theme());

    if (persist) {
      remember(value);
    }
  }

  if (button) {
    button.addEventListener("click", function () {
      apply(next(preference()), true);
    });
  }

  if (media) {
    media.addEventListener("change", function () {
      if (preference() === "auto") {
        apply("auto", false);
      }
    });
  }

  window.addEventListener("beforeprint", function () {
    charts("light");
  });
  window.addEventListener("afterprint", function () {
    charts(theme());
  });

  label(preference());
  charts(theme());
})();
"""

# Close the header's "More" menu on an outside click or Escape.
NAV_JS = """
(function () {
  "use strict";

  var more = document.querySelector(".nav-more");

  if (!more) {
    return;
  }

  document.addEventListener("click", function (event) {
    if (more.open && !more.contains(event.target)) {
      more.open = false;
    }
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && more.open) {
      more.open = false;

      var summary = more.querySelector("summary");

      if (summary) {
        summary.focus();
      }
    }
  });
})();
"""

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
