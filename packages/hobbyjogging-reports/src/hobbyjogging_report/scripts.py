"""Inline JavaScript for the dashboard pages.

Kept apart from the CSS in :mod:`hobbyjogging_report.assets` and the markup
builders in :mod:`hobbyjogging_report.html`.
"""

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

# Highlight the section currently in view in the sticky "On this page" strip.
TOC_JS = """
(function () {
  "use strict";

  var toc = document.querySelector(".page-toc");

  if (!toc) {
    return;
  }

  var links = [];
  var sections = [];

  toc.querySelectorAll('a[href^="#"]').forEach(function (link) {
    var id = link.getAttribute("href").slice(1);

    if (!id || id === "main-content") {
      return;
    }

    var section = document.getElementById(id);

    if (!section) {
      return;
    }

    links.push(link);
    sections.push(section);
  });

  if (!sections.length) {
    return;
  }

  var current = null;

  function setActive(link) {
    if (link === current) {
      return;
    }

    links.forEach(function (item) {
      item.classList.remove("active");
      item.removeAttribute("aria-current");
    });

    if (link) {
      link.classList.add("active");
      link.setAttribute("aria-current", "location");

      var tocRect = toc.getBoundingClientRect();
      var linkRect = link.getBoundingClientRect();

      if (linkRect.left < tocRect.left) {
        toc.scrollLeft -= tocRect.left - linkRect.left + 8;
      } else if (linkRect.right > tocRect.right) {
        toc.scrollLeft += linkRect.right - tocRect.right + 8;
      }
    }

    current = link;
  }

  function update() {
    var header = document.querySelector("header");
    var limit = (header ? header.offsetHeight : 0)
      + toc.offsetHeight + 24;
    var active = null;

    for (var i = 0; i < sections.length; i += 1) {
      if (sections[i].offsetParent === null) {
        continue;
      }

      if (sections[i].getBoundingClientRect().top <= limit) {
        active = links[i];
      } else if (active) {
        break;
      }
    }

    if (!active) {
      for (var j = 0; j < sections.length; j += 1) {
        if (sections[j].offsetParent !== null) {
          active = links[j];
          break;
        }
      }
    }

    setActive(active);
  }

  var frame = null;

  function schedule() {
    if (frame !== null) {
      return;
    }

    frame = window.requestAnimationFrame(function () {
      frame = null;
      update();
    });
  }

  toc.addEventListener("click", function (event) {
    var target = event.target;

    if (!target || !target.closest) {
      return;
    }

    var link = target.closest("a[href^='#']");

    if (link && !link.classList.contains("toc-top")) {
      setActive(link);
    }
  });

  window.addEventListener("scroll", schedule, {passive: true});
  window.addEventListener("resize", schedule);
  document.addEventListener("change", schedule);
  document.addEventListener("toggle", schedule, true);
  update();
})();
"""

# Hide dense period labels and widen the legend columns on narrow screens.
RESPONSIVE_JS = """
(function () {
  "use strict";

  var NARROW = 640;
  var frame = null;

  function setup(plot) {
    if (plot.__responsive) {
      return;
    }

    var legend = plot.layout && plot.layout.legend;

    plot.__responsive = {
      entrywidth: legend && legend.entrywidth !== undefined
        ? legend.entrywidth
        : 0,
      entrywidthmode: legend && legend.entrywidthmode
        ? legend.entrywidthmode
        : "fraction",
      fontsize: legend && legend.font && legend.font.size
        ? legend.font.size
        : null,
      hasLegend: !!legend,
      narrow: null
    };
  }

  function update() {
    var narrow = window.innerWidth < NARROW;
    var plots = document.querySelectorAll(".js-plotly-plot");

    for (var i = 0; i < plots.length; i += 1) {
      var plot = plots[i];

      setup(plot);

      if (plot.__responsive.narrow === narrow) {
        continue;
      }

      if (!narrow && plot.__responsive.narrow === null) {
        plot.__responsive.narrow = narrow;
        continue;
      }

      var update = {};
      var changed = false;
      var annotations = plot.layout && plot.layout.annotations;

      if (annotations) {
        var next = JSON.parse(JSON.stringify(annotations));
        var labels = false;

        for (var j = 0; j < next.length; j += 1) {
          if (next[j].name === "period-label") {
            next[j].visible = !narrow;
            labels = true;
          }
        }

        if (labels) {
          update["annotations"] = next;
          changed = true;
        }
      }

      if (plot.__responsive.hasLegend) {
        update["legend.entrywidth"] = narrow
          ? 0.5
          : plot.__responsive.entrywidth;
        update["legend.entrywidthmode"] = narrow
          ? "fraction"
          : plot.__responsive.entrywidthmode;

        if (plot.__responsive.fontsize) {
          update["legend.font.size"] = narrow
            ? 9
            : plot.__responsive.fontsize;
        }

        changed = true;
      }

      plot.__responsive.narrow = narrow;

      if (changed && window.Plotly) {
        window.Plotly.relayout(plot, update);
      }
    }
  }

  function schedule() {
    if (frame !== null) {
      return;
    }

    frame = window.requestAnimationFrame(function () {
      frame = null;
      update();
    });
  }

  window.addEventListener("resize", schedule);
  update();
})();
"""

# One click handler for every chart whose points carry a customdata href.
CHART_LINKS_JS = """
(function () {
  "use strict";

  var root = document.body.getAttribute("data-root") || "";

  function target(points) {
    for (var i = 0; i < points.length; i += 1) {
      var data = points[i].customdata;

      if (Array.isArray(data)) {
        data = data[0];
      }

      if (typeof data === "string" && data) {
        if (
          data.indexOf("activity/") === 0
          || data.indexOf("race/") === 0
        ) {
          return data;
        }
      }
    }

    return null;
  }

  function attach(plot) {
    if (plot.__chartLinks) {
      return;
    }

    plot.__chartLinks = true;
    plot.on("plotly_click", function (event) {
      var href = target(event.points || []);

      if (!href) {
        return;
      }

      var native = event.event || {};
      var url = root + href;

      if (native.ctrlKey || native.metaKey || native.button === 1) {
        window.open(url, "_blank", "noopener");
      } else {
        window.location.href = url;
      }
    });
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

# Stacked figures have one x axis per panel, so a Plotly spike stops at the
# panel edge. Follow the hover with a paper-height line instead, and switch
# the per-axis x spikes off so the guide crosses every panel.
STICKY_JS = """(function () {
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
