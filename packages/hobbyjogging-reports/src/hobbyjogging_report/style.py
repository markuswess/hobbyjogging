"""Shared plot tokens for dashboard charts."""

from __future__ import annotations

# Bars
EASY_COLOR = "#7a9cb0"
HARD_COLOR = "#ff6b6b"
UNZONED_COLOR = "#7f8b96"
EASY_PLANNED_COLOR = "rgba(122, 156, 176, 0.45)"
HARD_PLANNED_COLOR = "rgba(255, 107, 107, 0.45)"
UNZONED_PLANNED_COLOR = "rgba(127, 139, 150, 0.6)"
EASY_EDGE = "#0077b6"
HARD_EDGE = "#d00000"
UNZONED_EDGE = "#969696"
LOAD_EDGE_COLOR = "#7f8b96"

# Gear categories
EQUIPMENT_CATEGORY_COLORS = {
    "shoe": "#1f77b4",
    "bike": "#2ca02c",
    "other": "#9467bd",
}

# Averages
EASY_LINE_COLORS = {
    7: "#48cae4",
    42: "#0077b6",
    182: "#023e8a",
}
TOTAL_LINE_COLORS = EASY_LINE_COLORS
HARD_LINE_COLORS = {
    7: "#e63946",
    42: "#d00000",
    182: "#7f1d1d",
}
LINE_STYLES = {7: "solid", 42: "dash", 182: "dashdot"}
LINE_WIDTHS = {7: 2.0, 42: 2.2, 182: 2.6}
RPE_LINE_COLORS = {
    7: "#2ca02c",
    42: "#1b7837",
    182: "#00441b",
}

# Training-period bands, drawn behind the data.
SEASON_BAND_COLOR = "rgba(46, 139, 87, 0.07)"
SEASON_START_COLOR = "rgba(46, 139, 87, 0.35)"
ILLNESS_BAND_COLOR = "rgba(220, 53, 69, 0.08)"
PERIOD_LABEL_COLOR = "#6b7280"

# Planned / projected overlays
PLANNED_FILL_ALPHA = 0.45
PLANNED_HATCH = "//"
PLANNED_PATTERN = "/"
PROJECTED_OPACITY = 0.55

# Axis ceilings follow the bulk of the plotted values, not the peak: the top
# ``AXIS_TAIL`` share is dropped before the axis rounds up to its step, so one
# ultra cannot flatten a year of training. Values above it are drawn clipped
# and marked.
AXIS_TAIL = 0.05
AXIS_HEADROOM = 1.1
VOLUME_Y_STEP = 20.0
VOLUME_Y_MIN = 20.0
TIME_Y_STEP = 1.0
TIME_Y_MIN = 2.0
# Mirrors the time axis's 2-hour ticks, so 2 h and 120 min share a line.
HARD_MINUTES_STEP = 120.0
# Weekly load is the sum of seven-ish daily loads, so its step is coarser
# than a daily chart's.
LOAD_WEEK_Y_STEP = 100.0
LOAD_WEEK_Y_MIN = 200.0
MINUTES_Y_STEP = 15.0
MINUTES_Y_MIN = 45.0
RPE_AXIS_MIN = 6.0  # the RPE overlay gets its own scale, fitted to the chart
SUBT_PACE_RANGE = (260.0, 195.0)  # 4:20 .. 3:15 min/km, slow at the bottom
SUBT_HR_RANGE = (140.0, 180.0)
CLIPPED_COLOR = "#7f7f7f"
SPIKE_COLOR = "#7f7f7f"

# Recovery readiness bands (background fills and legend markers).
RECOVERY_BAND_COLORS = {
    "normal": "rgba(46, 139, 87, 0.10)",
    "watch": "rgba(255, 193, 7, 0.16)",
    "alert": "rgba(220, 53, 69, 0.10)",
}
RECOVERY_BAND_MARKERS = {
    "normal": "#2e8b57",
    "watch": "#ffc107",
    "alert": "#dc3545",
}
