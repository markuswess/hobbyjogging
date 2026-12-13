# Next up: reports package

Updated 2026-12-13.

Current focus: root item 45's readability baseline is in (charts split by
family, 34 dead analysis exports removed, a 1,000-line budget), and root
item 55's athlete-2 bugs are fixed; 10 is parked, 12 is behind the lab gate,
14 is an open idea; 25 builds every activity page with a fragment cache.
Route grouping and the platform-actions checklist moved to the lab queue
(2026-12-11).

## Done

- **Today's plan in the analysis projections.** With no run today, the
  volume/time/load/zone EWMAs now start their projection at today's planned
  session instead of tomorrow; if today has no plan either, they skip today
  rather than adding a zero. The dashboard's current-week planned bars also
  start at `end` instead of `end + 1`, so they match the CLI.

- **Build page zones and EWMAs.** Every build page now has a weekly
  time-by-zone chart and 7/42/182-day distance EWMA lines on the volume
  chart. The zone stacks match the Analysis weekly totals, and a zone-less
  build still renders the volume chart with a short note.

- **Compare pace/HR legend groups.** A year in the Compare pace-vs-heart-rate
  legend now toggles its points, dashed efficiency line and halo together;
  older years start as `legendonly` across all three.

- **Current-row highlight.** The current week, month and year comparison
  rows, the current build week, the current streak and today's activity rows
  are shaded and bold, so the live period stands out in every table.

- **Builds table columns.** The marathon-build comparison shows every week
  row and collapses the build columns instead: Week plus the three newest
  builds are visible, with a “Show all N columns” toggle.

- **Build legend wrap.** The build comparison charts put their legend in up
  to four columns below the plot and grow the bottom margin with the rows, so
  many builds no longer overlap the chart. The per-build chart keeps its
  computed height.

- **Compare Z3+Z4 share.** The Compare switch adds a “Z3+Z4 %” view: the
  smoothed Z3+Z4 hours divided by the smoothed total running hours, with the
  same panel resize. The page index now points at the whole switcher as
  “Comparison charts” instead of listing each plot.

- **Builds submenu and plot switch.** Builds now has a sticky Comparison /
  Build charts index and a Mileage / Time / Fast / All switch. Only
  the chosen plot is visible, and it resizes when shown.

- **Season bands on time.** The running-time chart now shades seasons across
  its time, share and zone panels; the volume and load charts keep theirs.
  Season labels are vertical so long labels no longer collide.

- **Compare panel resize.** Showing a different Compare chart now calls
  `Plotly.Plots.resize` on the visible panel, so a chart rendered while hidden
  matches the width of the first one. The page-index links use the same hook.

- **Dashboard phone-width pass.** On narrow screens the header nav and sticky
  page index scroll horizontally, the index follows the active link into
  view, the glance drops to one column, filters stack, tables tighten and
  keep their frozen first column, dense chart period labels hide, and chart
  legends reflow to two columns. Checked at 390 px across Overview, Analysis
  and Activities.

- **Analysis one list again.** The Training/Trends switch is gone; Analysis is
  one long list of volume, time by zone, load/RPE, pace/HR, VO2max and
  streaks. The elevation/routes card is off the dashboard for now; the
  matching CLI report is unchanged.

- **Dashboard readability pass 14.** The weekly comparison, gear-coverage and
  Data Health coverage tables preview 10
  rows before the same toggle. Wide tables freeze their first column while
  scrolling sideways. The sticky page index marks the section in view and
  adds a “Top” link. The NSA subT report folds behind a summary, and Data
  Health, Lab and Docs move into a header “More” menu so the primary tabs stay
  on one row.

- **Glance recovery cards.** The Overview at-a-glance strip adds the 7-day
  HRV average and 7-day sleep time next to resting HR and weight, all linked
  to the Recovery trends.

- **Dashboard dark mode.** The header button shows the current theme choice —
  **Auto**, **Light** or **Dark** — and cycles through them. Auto is the
  default and follows `prefers-color-scheme`; a manual choice is stored, and
  Auto clears it again. A pre-paint script sets `data-theme` so the first
  paint does not flash. The page chrome runs on CSS variables with a muted
  dark palette (soft blue links, off-white text, low-contrast borders), the
  overview, weekly-time and load bars use muted blue, gray and warm-gray
  fills, every Plotly chart is relaid out to the matching
  paper/plot/font/grid colours, the average, RPE and VO2max lines get soft
  theme-aware halos instead of bright white ones, and
  printing forces the light palette. The page CSS and scripts moved to
  `assets.py` so `html.py` stays inside the file budget. The CLI reports are
  unchanged.

- **Dashboard readability pass 13.** Race results, personal bests and every
  gear table show 10 rows before the same “Show all” toggle, matching the NSA
  subT tables. Pages gain a “Skip to content” link, `aria-current` on the
  active tab, visible focus rings and labels on the chart and table cards.

- **Dashboard readability pass 12.** The Compare switcher now covers only
  the year-EWMA charts (Volume by default, plus Time, Z3+Z4, Efficiency,
  VO2max and All); the threshold and pace-vs-heart-rate charts remain on the
  page below it as always-visible cards.

- **Dashboard readability pass 11.** The Overview glance cards link to
  Analysis and Recovery, carry the week dates, and show done/planned progress
  bars; the weekly-averages report folds behind a disclosure. Activities adds
  a search box plus sport/status filters that hide rows client-side while
  keeping every row and link. Compare gains a chart switcher (Volume by
  default, All for the full stack) synced with the page index.

- **Dashboard readability pass 10.** Data Health adds a wellness coverage
  card: stored wellness days, resting-HR days and weight days with their
  share of the tab's window. The Recovery completeness link now targets that
  card (`health.html#wellness-coverage`) instead of the page top.

- **Dashboard readability pass 9.** The Overview glance now shows this
  week's done/planned totals for km, time, Z3+Z4 and running load, and the
  same four planned metrics for next week (including Z3+Z4); the two weeks
  share a four-column grid so the matching boxes line up vertically. The NSA
  subT report shows five rows per table by default, with the rest behind the
  existing toggle.

- **Dashboard readability pass 8.** Overview opens with an “At a glance”
  strip: this week’s km, time, Z3+Z4 time and running load; next week’s planned
  km, time and load; and the latest 7-day resting HR and weight. The detailed
  weekly report and chart follow below.

- **Dashboard readability pass 7.** Cross-links now connect the tabs: a
  marathon result links to its build page, an activity page links back to
  Analysis (pace/HR) and Compare, and a recovery wellness gap links to Data
  Health.

- **Dashboard readability pass 6.** The global health banner is now one
  status line (hidden review activities plus the number of missing-data
  checks) with a “Details → Data Health” link; the full per-check counts and
  review queue stay on the Data Health tab.

- **Dashboard readability pass 5.** Single-panel charts settle at 700–750 px
  and the multi-panel time/subT charts at 1100 px, with a smaller legend
  font. The Activities table opens with the core columns and a CSS-only
  “Show more columns” switch reveals methods, targets, climb and feel while
  every row and link stays in the HTML.

- **Dashboard readability pass 4.** The tab bar is sticky, and Analysis,
  Compare, Recovery, Performance, Gear and NSA open with a sticky “On this
  page” strip below it, anchored to their cards. Secondary blocks now fold
  behind a summary: the Overview
  daily report, the Compare year/month tables, Recovery sickness and
  readiness notes, the Performance execution-adjusted prediction table, and
  the gear item activity/co-used tables.

- **Dashboard readability pass 3.** Builds add a cumulative Z3+Z4 line per
  build, keep the established colours, draw newer builds on top and keep the
  legend newest-first (`charts.sh builds --metric fast`). Compare adds the
  same era-correct Z3+Z4 EWMA: actual years plus a dashed projection where
  the event calendar carries zone times (`compare-chart --metric fast`). The
  per-activity fast seconds are shared through `activity_fast_s`.

- **Dashboard readability pass 2.** Upcoming races show the current finish
  prediction and `/km` pace in the Performance tab and the `races` report;
  PB progression adds faint corrected-race dots; the race chart drops trail
  races, colours corrected points with the same year scale and draws actual
  results last/on top; the prediction tables add 7k and a 60-minute distance
  target (shared `prediction_table.py`); and the VO2max methods chart moves
  from Performance to Analysis.

- **Dashboard readability pass 1.** Reordered the tabs to Overview · Analysis
  · NSA · Recovery and Health · Compare · Performance · Builds · Gear ·
  Activities · Docs · Lab · Data Health; the activities log starts at 42 rows;
  gear bars share one thickness; body weight uses the recovery window (also
  the `weight` chart's default range). The overview hover lists only the
  minute-rounded averages and its VO2max line stops at today; NSA pace hovers
  use `M:SS/km` and omit max HR; the analysis time hover uses `h:mm`; the
  compare EWMA and VO2max hovers carry the exact source date.

- **Weekly comparison on Overview.** `compare weeks` adds a week mode next to
  the year/month tables: recent weeks plus the coming plan, with future weeks
  taken from the event calendar and the current week showing its actual
  values with the expected total (logged plus the remaining plan, today
  included until matched) in brackets after them. The same bracket rule now
  covers the current month and year rows, and extending a month/year range
  into the future shows those periods as planned. The Overview tab embeds the
  weekly Markdown table; `compare_periods` carries the planned/current flags,
  `compare_period_end` widens the event lookup to the current period, and
  `weekly_compare_range` fixes the default 12 past + 4 future weeks.

- **Marathon build tab.** The Performance table is now a dedicated Builds tab:
  the comparison matrix (newest and planned builds first), one cumulative
  mileage and one cumulative time plot with a line per build (planned weeks
  as dashed open markers), and a clickable build column that opens
  `build/<date>.html` with that build's weekly chart, actual-vs-planned week
  table and key long-run/quality sessions. The week containing today adds
  its remaining planned runs to the logged values in the table and both
  plots; today still counts until a matching activity is logged.
  `source_marathon_builds` is the one pipeline behind the tab,
  `reports.sh marathon-builds`, `reports.sh marathon-build <date>`, and
  `charts.sh builds` (`--metric time`, `--build <date>`); `BuildSession`,
  `build_cumulative_series`, `build_metric_series` and `build_week_table`
  keep the pages, charts and reports on one derivation.

- **Era-correct zone times.** `DatabaseSource.zone_config()` now delegates to
  `TrainingRepository.zone_config()`, and `normalized_zone_times()` maps an
  activity's stored zone times through its own config when that config has
  more zones than the report (5/7 → 4). Matching counts keep their labels; a
  missing config keeps the old pad/fold fallback. The wiring reaches the time
  chart, zone EWMAs, overview easy/hard bars, weekly zone tables, marathon
  build fast time, period report Z3+4, and planned-vs-actual race zones.

- **Resting-HR fallback without wellness data.** Session reports, the daily
  compact line and the `eff` column now use the documented 55 bpm default when
  the wellness table has no resting HR at all, and mark it `(estimated)`.
  Period, overview, compare, pace/HR and subT aggregates explicitly pass no
  fallback and stay measured-only. `DEFAULT_RESTING_HR` lives in
  `defaults.py`; `resting_hr_lookup` keeps the fallback optional for callers
  that must stay measured.

- **Actual and execution-adjusted race charts.** The Performance race chart
  now draws both the actual and adjusted model lines and best-to-last bands;
  the PB progression draws actual (dotted) and adjusted (dashed) midpoint
  lines and bands per bucket; the threshold/LT-speed chart draws actual and
  adjusted official race paces and both 60 min equivalents. The prediction
  card shows an actual table and, when splits allow, an execution-adjusted
  table; `races --execution-adjusted` prints both blocks while the default
  report stays actual-only. The adjusted data is shared through
  `execution_adjusted_times`; the base model remains selectable.

- **Daniels VDOT in the race tables.** The prediction table now carries a
  `VDOT (pred / PB)` column: the VDOT of the predicted time and, where a
  standard-distance PB exists, the VDOT of that PB. The PB table has its own
  VDOT column. Only 5k/10k/HM/M get a PB VDOT; Trail and Other show `-`, since
  a raw trail/other time is not a road VDOT. The CLI `races` report and the
  Performance tab share `race_vdot` and the formatter.

- **Gear mileage uses one km scale per category.** `plot_equipment` is now a
  stacked-panel figure: shoes, bikes and other each get their own horizontal
  km axis, so a high-mileage bike no longer compresses the shoes. Category
  colours, retired fades, target markers and legend grouping are unchanged;
  a category with one item still renders. The Gear tab and
  `charts.sh equipment` share the same figure; the single-item monthly chart
  is unchanged.

- **Session links use the title, not the description.** The shared session
  renderer now prints `Strava: title (link)`; the description is only a
  fallback when a social row has no title, and a row with neither text but a
  URL prints the link alone. The description already appears in the activity
  text and is no longer duplicated in Links. The CLI, dashboard session page
  and race page share the renderer.

- **Incomplete today no longer dips the analysis averages.** The daily
  distance, time, zone-time and load series now end at yesterday while today
  has no run yet and start the planned projection tomorrow; an activity today
  includes today, and a rest day inside the window still counts as zero. The
  weekly bars keep covering the current week. `build_analysis_section` passes
  its tab end and the chart commands pass today, so the Analysis tab and
  `charts.sh volume|time|load` agree; a historical `--to` still includes its
  own endpoint. Shared helpers `_series_cutoff` and `_measured_end` live in
  `analysis/averages.py`.

- **Execution-adjusted race history.** `execution_adjusted_time` removes
  pacing, route and temperature from one long race: close 75 % of a positive
  half split (device laps, else sheet splits), use GAP when stored or a
  half-weight gain correction for sheet races, and subtract 0.27 %/°C above
  15 °C. `races --execution-adjusted` builds the HM/M history with that helper
  and passes it to the race model; 5k/10k stay actual and the dashboard keeps
  the base history. The real backtest matches the lab: 2024+ actual-target
  mean 1.15 → 0.82 min and within 1 min 80 % → 90 %; the 2024+ marathon falls
  5.20 → 3.24. The all-era actual backtest gets worse (bias −1.16) because old
  races were poorly executed, so this is a current-form layer, not historical
  scoring. The 2025 VCM is not explained by execution. `execution_adjusted_time`
  is pure; `_execution_adjusted_times` in `race_report.py` supplies the source
  lookups. The free Riegel fit remains the fallback.

- **Race prediction trial.** `analysis/race_prediction.py` carries the lab's
  time-weighted Riegel model: `time = 10k anchor × (distance / 10k)^exponent`,
  the exponent fitted over prior road races with a Gaussian kernel peaking at
  the midpoint of the latest short (≤10.5 km) and long (≥19 km) race
  (547 days, widening to 730/1095 when fewer than six races carry weight),
  and the anchor the geometric midpoint of the 10k-equivalent best and latest
  result; that range is the band. Trail, ultra (>50 km), relay and >20 m/km
  races are excluded; unknown elevation is kept. At least six prior races and
  one short plus one long are required. The `races` report prints the model
  as **Race prediction** when it is available and falls back to the incumbent
  Riegel estimate and equivalent-time table otherwise. The Performance tab
  now uses the same model: the race chart draws its line and band, the PB
  progression adds a dotted midpoint line and best-to-last band per bucket,
  and the prediction table carries the point, range and PB; the chart and
  table keep the incumbent fallback. Acceptance on the real log: 45
  walk-forward races under the short+long gate (the lab's 48 used its
  looser fallback) at 1.69 mean / 0.74 median min, bias -0.42, 60% within
  1 min; 2024+ 20 races at 1.15 / 0.31, 80% within 1. The slow 3y + best2
  baseline on the same targets is 1.89 / 0.96 / 51% all-history and
  1.34 / 0.43 / 75% for 2024+. Current:
  exponent 1.067 (547-day kernel) over 54 road races, 10k anchor 33:48;
  16:08 / 33:48 / 1:14:56 / 2:36:58 against PBs 16:08 / 33:57 / 1:16:44 /
  2:37:45. A synthetic 15:30 5k moves the exponent +0.0044 and the anchor
  -3.6%, matching the lab. The root session still owns the `METRICS.md` card.
  Caveats: current potential,
  not expected pacing; the point is a model prediction and the band is
  best-to-last, not a confidence interval.

- **Trail races no longer feed the road predictions.** `fit_riegel` drops
  `Trail` from the log-log fit while keeping `Other` non-trail races, so the
  `races` report, race chart and Performance tab predict from road races
  only; a Trail-only filter has no fit and prints no Riegel block.
  `race_pace_points` takes the trail activity ids and skips their official
  results, wired through `run_threshold_chart` and `dashboard/compare`, so a
  trail race is not drawn as a road race-pace marker. The report, Performance
  tab and race-chart annotation say the fit is road-only, and the
  `METRICS.md` Riegel row records the exclusion. Trail results stay in the
  race tables and raw bests.

- **Elevation in the reports.** The activities table (CLI default and the
  dashboard log) gains a climb-per-km column, and the session elevation line
  carries it too. When the device stored no GAP, the session report derives a
  coarse lap-gain GAP (equivalent flat distance `d + 4.5 · gain`, with the
  grade capped at 30 %). The Analysis tab closes with an elevation card over
  all history: stored climb coverage, trail suggestions for non-`trail_run`
  runs at least 40 m/km, and run routes ranked by climb per km (at least three
  measured sessions). `reports.sh elevation` prints the same three blocks from
  `climb_summary`, `trail_suggestions` and `route_difficulty`. The demo writes
  elevation and three routes; its size budget moved to 8 MB because the extra
  fields add provenance rows.

- **Event pages from the CLI.** `reports.sh event <id|date>` renders a
  planned session through the same `format_event` path as the dashboard's
  `event/<id>.html`: date, sport, planned time/distance/load, methods,
  targets, zone distribution, the description block and the plan-vs-actual
  table. A date may carry several sessions and prints each; untyped notes are
  skipped and review-excluded activities are not matched unless
  `--include-review` is given. `match_planned_events` moved from the dashboard
  to `planned.py`, so the CLI, the activities tab and the event pages share
  one matching rule.

- **Gear pages.** The Gear table links every item to `gear/<item>.html`:
  totals (sessions, km, km/month, first/last use), target and wear, a monthly
  bar and cumulative mileage chart, the item's activities (linked when the
  dashboard renders them) with the other gear on the session, and the co-used
  gear. `reports.sh equipment [item]` prints the same totals, a monthly table,
  the activity list and co-used gear; `charts.sh equipment --item NAME` draws
  the chart. `equipment_detail`/`select_equipment` are the shared analysis.
  Item file names sanitise source-scoped ids (`sheet:equipment:1` →
  `sheet-equipment-1.html`) because a percent-escaped colon does not survive a
  browser's URL decoding.

- **Body-weight card.** The recovery tab plots every stored weight measurement
  over the whole stored period with its 7-day calendar mean on its own kg
  axis: no readiness bands, and missing days stay in the series as `None` so
  the 2014–2023 gap is a gap. `weight_points` carries the series,
  `charts.sh weight` draws the same chart, and `recovery-report` adds a
  windowed weight row (no baseline) when weight is stored.

- **60 min race-pace dots.** The threshold/official-race-pace chart adds an
  open circle per race with the Riegel-scaled 60 min pace from that result
  (fixed exponent 1.06), beside the race-pace diamond. Both sit on the pace
  axis, share the date, and appear in the hover; the axis bounds include the
  derived values. `RacePacePoint` carries `pace_60_s_per_km`, computed in
  `race_pace_points` from the official distance/time.

- **Grouped session bullets.** The detailed session report's flat bullet list
  is now split into `### Session` (id, date, start, category, sub-sport,
  review), `### Workout` (methods, targets), `### Recording` (weather, device,
  route), `### Result` (stored metrics, duration through zones) and
  `### Links` (Intervals, Garmin, social). The shared renderer groups the
  CLI, dashboard activity page and race page the same way.

- **Stored session metrics in the report.** The shared session renderer reads
  `source.activity_metrics()` and prints `- Metrics:` (cadence in spm/rpm,
  stride, power, calories, training effect, GAP, average/min/max altitude) and
  `- Dynamics:` (vertical oscillation, GCT with percentage, balance, vertical
  ratio, respiration) for runs. The CLI session report, the dashboard activity
  page and the race page share the path, so all three show the same lines; a
  ride gets rpm cadence and no running dynamics. Integration tests pin both
  the CLI output and the dashboard page.

- **The overview EWMAs stop at yesterday until today is run.** A missing run
  today is not a zero-training day, so the Training Overview EWMAs end on the
  last completed day and the report says "No run recorded today; the EWMAs end
  <date>." A run today keeps the window through today; a ride today does not
  end it. The efficiency and VO2max figures use the same end date, and the
  heading and trailing notes name it. The effective VO2max is a row of the
  same table with 7/42/182-day EWMAs (it was a sentence below the table) and
  no planned value.

- **Marathon build comparison.** `reports.sh marathon-builds` (and a
  Performance-tab card) puts the N calendar weeks (default 18) before each
  marathon side by side. Each cell is volume · time · fast (Z3+Z4) · quality
  sessions; a Total row sums what is shown. The next planned marathon adds a
  column whose future weeks come from the event calendar and are marked `*`;
  started weeks keep their actual values. `--weeks N` changes the window.

- **Season starts are marked.** The volume and load charts add a faint
  dotted vertical line at the start of each season that begins inside the
  visible range, beside the existing band and quiet label; a season already
  underway at the left edge gets no marker. The CLI and dashboard share the
  chart code. Tests pin the line's position, dash, colour and layer, and the
  out-of-range case.

- **Readability baseline (root item 45).** `charts.py` (3,609 lines) is now
  the `charts/` package, split by family — `volume`, `time`, `subt`, `load`,
  `vo2max`, `pace_hr`, `races`, `gear`, `compare`, `recovery`, `overview` —
  over shared tokens and helpers in `charts/common.py`. Every public builder
  is re-exported from the package root, so the CLI and dashboard imports did
  not change. `analysis/__init__.py` drops the 34 re-exports nothing imported
  (154 → 121) and sorts the remaining surface.
  `tools/check_size.py` enforces the 1,000-line budget over package sources
  with a five-file allowlist (`writer`, `triage`, `runalyze_import`, `demo`,
  `format`), fails on a stale allowlist entry, and runs in both CI workflows
  beside `check_todos.py`; a deliberately oversized probe file fails it. The
  demo dashboard rebuilds with identical chart content (only the generated
  timestamp and Plotly div UUIDs differ).

- **Athlete-2 subT selection and derived rendering (root item 55).**
  `is_subt_activity`/`is_lt1_activity` now prefer the stored targets —
  `lt1` → LT1, `subthreshold` → subT, LT1 winning when both are stored — and
  keep the name as the fallback, with a stored fartlek still excluded. That
  carries a nameless Runalyze-only log into the subT report, the session work
  reps, the period report, the activities table and the `report` command,
  which all call the two functions. `format_session_activity` now puts a
  blank line after the derived-table and derived-reps notes, so
  Python-Markdown renders the table and list instead of swallowing them into
  a paragraph (the CLI renderer had tolerated it); a dashboard HTML test pins
  `<table>` and `<ul>`. The subT report marks a derived work block
  `(derived)` and explains the mark under the group heading.

- **Nameless activity labels.** `activity_display_name()` renders sport plus
  distance ("Run 10.00 km") when `name` is empty; the activity table, race
  tables, planned list and session header use it, so a Runalyze-only athlete
  never sees a blank title.
- **Effective VO2max and its methods chart.** The lab's promoted HR/economy
  metric retires item 15. `effective_vo2max()` is
  `(3.5 + 0.2 · speed_m_min) / (avg_hr / max_hr)`, using the running max-HR
  snapshot in force on the day and guarded to 1.5–6.0 m/s and an HR fraction
  of 0.5–0.95. Same-day runs are averaged, days without a run carry the last
  value forward, and the 42/182-day EWMAs use 910 days of warm-up. The
  overview chart's second axis now draws the 42-day (black) and 182-day
  (grey) lines instead of the stored Garmin value, and the `vo2max` chart
  became an all-runs methods comparison from 2023: the effective estimate and
  Runalyze's stored values each as 42/182-day EWMAs, raw Garmin markers per
  recording device (the latest device, the Enduro, adds both EWMA lines), and
  Daniels VDOT stars for official road races. The Performance tab gains the
  same chart and note; `compare-vo2max` keeps the raw Garmin-by-year view.
  The `vo2max` command now takes only an output path, like the other card
  charts. `docs/METRICS.md` and the architecture wording are root work.

- **Device labels.** `device_label()` gives a FIT product-only device the
  manufacturer and the product's marketing name (`garmin`/`enduro` →
  **Garmin Enduro**, `fr645` → **Garmin Forerunner 645**, `edge_540` →
  **Garmin Edge 540**) and keeps a stored provider name as-is, so the two
  writers' shapes read alike in the session line, the Gear tab, the
  `equipment` report and the timeline. The Product column was the same string
  as the label and is gone; the chart hover now carries the raw device id,
  which is what still separates the two `Garmin Enduro` rows (1,639 FIT
  activities vs 2 Intervals-only ones). The demo writes two FIT-shaped watches
  and one name-only bike computer, so both paths render in every build.
  Identity is not merged — see the handoff below.

- **Max HR in the reports.** The Data Health tab counts runs that carry an
  average HR but no HR-zone split, so a run without HR is reported once by the
  HR check and not twice. The per-year coverage table gains a Max HR column
  beside weather; it is counted from the activity itself, while weather still
  needs the caller's lookup. On the real log that is 595 runs with HR but no
  HR zones (none in the last year) and 2,803 of 3,405 runs with a session max
  HR; the 2016–2018 gap shows in the coverage column. The demo writes a
  session max HR under its threshold maximum, and the CLI `health` report
  prints the same line and column.

- **Clickable review queue.** The Data Health table links the item's activity
  and any `context.candidates`; a candidate outside the recent list gets its
  activity page written too, so the links do not dangle. The CLI `health`
  report prints the same candidate names, and the dashboard dead-link check
  covers the new pages.

- **Detail-page links.** `race/*.html` was rendered without the `../` root, so
  its nav, Performance back-link and health-banner link pointed inside
  `/race/`. The race page now uses the same root as the activity and event
  pages, and the dashboard build test walks every generated `href`/`src` and
  fails on a missing target.

- **One session renderer.** The CLI session report, the dashboard activity
  page and the race page now share `session_activity_lines` /
  `SessionRenderContext`. The dashboard used to assemble the renderer
  arguments itself and dropped `social`, so the Strava lines were missing
  from `activity/*.html` and `race/*.html`; the shared path also gives the
  race page the device, route and social lines.

- **Session elevation and data audit.** `Activity` now exposes `max_hr`,
  `elevation_gain_m` and `elevation_loss_m` from the existing columns, and
  the session report adds moving time, max HR, elevation (up/down), a
  meaningful sub-sport, route names and a device-id fallback; the compact
  report shows elevation too. The audit leaves `tz_offset_min` out because
  it is not on `Activity`, the weather extras because the payloads carry only
  temperature, and the wellness extras because the one-line wellness summary
  stays compact (item 3 owns the readiness/weight views).

- **Runalyze official race pair.** `race_results()` now takes the official
  results keyed by activity id and ranks on the official distance/time when
  both exist, falling back to the measured activity when the pair is
  incomplete. Bucket, PB qualification and time, the PB progressions, the
  Riegel fit and the equivalent times all use the same effective values, so
  they agree with the threshold chart that already preferred them. The
  Performance tab and the `races` report split the activity title
  (`Session`) from the race's own title (`Race`) and add Place and AG columns
  (`3rd/340`, participants only when known), and drop the HR/load columns
  from the results table. A distance or time without an official pair is
  italic with a note below the table (the PB table uses the same marking);
  the race-day report shows the official title, pair (measured in
  parentheses when they differ, `(measured)` when there is none) and
  placement lines, and the races/PB chart hovers add the official title when
  it differs. The demo's last three races carry distinct official titles and
  placements.

- **Static dashboard.** `dashboard.sh` writes a self-contained site with an
  overview (7/42/182-day hard/total EWMAs, running volume by intensity group,
  load, plan vs actual), recovery and health charts, activity list and detail
  pages, Docs and Lab tabs (README, experiments notebook, metric registry),
  and a canonical data-health banner; it opens the browser. `sync.sh`
  regenerates the same site after a successful sync without opening a browser.
  Charts use bundled plotly; generation is atomic.

Older work (imports, charts, tabs, review queue) lives in `git log`;
this list keeps the recent decisions only.

- **Standard-distance PBs.** `personal_bests()` only accepts a race within
  2% of the standard distance for 5k/10k/HM/M, so a short measured course no
  longer wins the 5k PB unless its official distance is 5k; Trail and Other
  still use the fastest raw time. The PB tables show the distance, and the
  Riegel `PB` column uses the same qualified PB. The official race pair
  (`race_results`, schema v16) now supplies the distance and time for the
  bucket, PB and fit, with the measured activity as the fallback.
- **Race report filters.** `races` accepts `--bucket 5k|10k|HM|M|Trail|Other`,
  `--year YYYY` (or `--from`/`--to`) and `--limit N`. Bucket and date
  filters scope the results, PB and Riegel tables; a date filter also scopes
  upcoming races, while bucket and limit leave them alone. Limit caps the
  result rows only, so PBs still use every matching race. Tests cover
  defaults, combined filters, truncation, and empty results.
- **EWMA lines draw shortest first.** The overview plot now goes window-major
  (every 7-day line, then 42, then 182) and the shared average-line helper
  draws fatigue → fitness → base, so the smoothest line ends up on top and a
  rough line no longer hides it. Legends follow the same order; tests pin it
  for the overview and the load chart.

- **Stable compare colors, strongest for the newest years.** All compare
  charts map a year through `compare_color(year)`, anchored on a fixed year
  (2026 today) and running backwards: the newest years get the saturated
  colours and old years fade into the pale tail. A year keeps one colour
  across the volume/time/load/runs/efficiency, pace/HR, and VO2max charts, the
  colours no longer shuffle when the data range or `--compare-window`
  changes, and a fixed anchor means dropping old years does not recolour
  anything. The 18 colours cover 2009–2026 without collision; tests pin the
  newest-first mapping and check all three charts.
- **One segment table in the session report.** The report now prints typed
  intervals when there is more than one, otherwise device laps when there is
  more than one, and nothing when there is a single segment on each side.
  The subT work-reps section and interval-based analysis are unchanged;
  `docs/ARCHITECTURE.md` records that laps are device splits and intervals
  are Intervals.icu's typed reps.

- **Per-build dashboard cache and timing.** `CachedDataSource` memoizes
  activity ranges (serving narrower requests from a covering block) plus
  intervals and laps by id; the dashboard command wraps the source in it.
  On the real database a build dropped from ~6,800 queries / ~5 s to about
  3,400 interval, 6 activity-range and 93 lap misses / ~1.4 s. `--timing`
  prints per-phase seconds and miss counts, and the demo build test bounds
  the misses.

- **Demo coverage check.** A test builds the synthetic database and asserts
  every embedded report plus the races, equipment, subT EWMA, session and
  race-day reports render their key sections; the dashboard test checks all
  eleven tabs and their markers. The demo now carries races across the
  whole log, so the Performance tab has results, PBs, a PB progression and
  a Riegel fit instead of empty states.

- **Data-driven chart ceilings.** `_axis_ceiling` drops the top few percent
  of the plotted values (so one ultra cannot set the axis), adds headroom and
  rounds up to the chart's step; `VOLUME_Y_MAX`, `TIME_Y_MAX`, `LOAD_Y_MAX`
  are gone. The 42/182-day averages are included, the 7-day average is not.
  On the real build the overview axis is 75 min instead of 90 with five long
  days marked, volume 120 km/week (was 130), time 10 h, load 150 with nine
  marked days. The RPE overlay now has its own scale instead of pinning the
  load axis to 0–150.

- **The demo Lab tab publishes no personal results.** A demo build renders
  the bench guide from `experiments/README.md` (everything before `## Ideas`)
  and nothing else: no idea table, no rejected or parked findings, no script
  list, no metric registry. The guide's registry link becomes plain text
  instead of a path into the repo. A test asserts the demo page cannot contain
  the notebook, the scripts, or the registry, and the dashboard test keeps the
  full Lab for non-demo builds. The docs README example already uses a neutral
  placeholder path.

- **VO2max is running-only in every chart.** `vo2max_points` and
  `vo2max_measurements` drop non-running activities, so the rides stop
  injecting a separate series; the daily chart is titled "Garmin running
  VO2max" and the compare chart is "Garmin running VO2max by year". The
  cycling series is not planned; `activities.sport` is the discriminator and no
  core column is needed, and the session report qualifies the label on
  non-runs.

- **The race chart draws the prediction line.** `plot_races()` draws
  `t = t_ref · (d/d_ref)^β` through the reference race instead of the free
  least-squares line, rings that race, and labels the line with the fitted
  exponent, n, and the anchor's bucket and date. `riegel_time()` is the one
  formula behind both the drawn line and `equivalent_times()`, so the chart
  and the table can no longer disagree; the `races` report names the anchor
  race as well. The estimator itself is unchanged — age weighting and a
  shape/level split are lab questions.

- **PB progression in pace, standard buckets only.** The chart plots
  average pace (min/km) on a `M:SS` axis instead of raw times, so a 15 s 5k
  gain is visible beside a marathon line, and only 5k/10k/HM/M get a line:
  Trail and Other have no standard distance, so a level there is a
  distance change, not a PB. Their fastest times stay in the tables as
  `Trail (raw)` / `Other (raw)`. Every other standard-distance race in the
  bucket is a hollow dot in the bucket's colour, unconnected to the line,
  so a PB reads against the races that missed it. The axis follows the PB
  lines, so a slower race is a triangle at the top rather than stretching
  the chart. Equal times do not advance a line; tests cover strict
  improvements, ties, bucket separation and short-course rejection. The 2%
  tolerance inside a bucket can go once the tables read the stored official
  distances.

- **Equivalent times with paces.** The Riegel table projects 5k, 7k, 10k,
  15k, HM, 30k and the marathon. 7k/15k/30k have no PB bucket, so they show
  a prediction only, and both the predicted and PB columns now carry a
  min/km pace (`EquivalentTime`). The `races` report and the Performance
  tab print the same rows.

- **The demo athlete follows a story.** Four weeks of continuous running
  and a first 5k (20:30), a rest week, a classical build to 10k (40:10) and
  half (1:34), a 10-day injury and a four-week return, down weeks, a taper
  and a first marathon (3:27), six boom-and-bust weeks with a slow comeback
  10k, then a threshold-focused Norwegian block that ramps from ~70 to
  ~110 km/week with double-threshold days and PBs down to
  18:10 / 37:00 / 1:24 / 2:59. One fitness curve (5k pace plus an endurance
  factor per distance) drives every race time and training pace, and VO2max
  follows it (42 to 53) with a slow wobble, so the log reads as one athlete.
  13 races across four years replace the five in the last seven months; the
  demo database grows to ~5.2 MB.

- **VO2max says which sport it belongs to.** The session report printed
  `VO2max: 59.1 (Garmin)` on a ride, where that is the cycling estimate.
  Non-running activities now qualify it from their own sport — `(Garmin,
  cycling)`, `(Garmin, swim)`, `(Garmin, strength training)` — while runs
  keep the plain label. The chart already filtered to running. The activity's
  own sport is the discriminator, so no core column is needed.

- **A bigger, calmer overview chart.** The main chart is 700 px tall
  instead of 520, with 10 px ticks and legend, compact trace names
  (`hard 7d`, `total 42d`, `planned hard`, ...), a two-row legend, and the
  card heading "Overview" instead of "Daily running minutes". A wrapped
  horizontal legend fills in reverse trace order, so the layout sets
  `traceorder: normal`. The EWMA lines draw after the bars and carry a pale
  outline (all outlines first, then all lines, so a crossing does not cut an
  earlier line), and are 2.0-2.6 px wide; tests pin the order, height, font,
  entry width and names.

- **Crosshair on hover.** `_crosshair()` sets `showspikes`,
  `spikemode="across"` and a thin grey dotted guide on every chart (and
  `yaxis2` where a chart has one, such as the load RPE overlay and the
  overview's VO2max). The vertical guide snaps to the nearest day; the
  horizontal one follows the cursor, so a value can be read anywhere.
  Tests cover the axes, the second axis, the snap modes and that an existing
  axis range survives; the demo dashboard test asserts every chart on every
  page carries spikes.

- **Pre-baseline efficiency, flagged.** `robust_baselines(backfill=True)`
  returns the earliest baseline for days before the first sample and marks
  it `estimated`; `resting_hr_baselines` exposes the flag and accepts an
  optional 35-70 bpm fallback used only when there is no sample at all. The
  session report says `2.23 m/excess beat (estimated baseline)` and the
  `eff` activities column `2.38 (estimated)`; the period, overview and
  compare aggregates still require a measured baseline. Backfill mode reads
  the whole wellness table, because the first sample can be years after an
  old activity. The metric-card update is root item 33.

- **The demo VO2max is a watch step, not a daily wobble.** `_vo2max_value()`
  interpolates a dedicated curve (42.6 to 51.4) instead of the sine: it
  drops through the 10-day injury and the boom-bust and climbs more slowly
  after the switch to threshold work. The value is written only on quality
  and long run days, quantized to 0.1 and held in between, so the chart has
  plateaus; rides carry no running VO2max (the demo has an easy ride on the
  recovery weeks again). Tests cover the grid, the plateaus, the bust drop
  and the empty rides.

- **Efficiency floor at 40 minutes.** `STEADY_MIN_DURATION_S` is 40 min, so a
  short easy run now enters the period/overview/compare aggregates. The band
  label comes from `STEADY_BAND_LABEL` everywhere it is printed (category
  table, period line, compare header, chart and CLI notes, README), because
  the duration model's `+135/T` term makes a 40-minute run read about 1.5 %
  lower than a 60-minute one. On the real log the floor adds 26 steady runs
  over the last year (108 → 134) and 314 all-time (1,165 → 1,479), while the
  aggregate moves by 0.002 last year (2.485 → 2.487) and 0.001 all-time
  (2.425 → 2.426), so it widens n without changing the trend. Quality
  sessions stay out. The metric card now says 40–75 in its definition,
  comparability, rendered list and HR-line section (root item 31).

- **The activities tab is a training log.** It keeps every completed
  activity row and appends a row for each planned event in the shown range
  and the next 14 days that has no matching activity (same date and sport
  for now). A Status column reads `done`, `planned` or `missed`; planned
  rows carry methods, targets, planned time, distance and load, and link to
  their event page (see below). Events without a sport and matched events
  never add a row.
  The `activities` CLI report is unchanged. Tests cover a matched event, a
  missed one, a future one and the demo's planned sessions.

- **Planned events open a page.** Every typed event in the tab's window (and
  on any session day) gets `event/<id>.html`: date, sport, planned
  time/distance/load, methods and targets, the planned zone distribution from
  `event_zone_times`, and the description. The date and name of a planned or
  missed row link to it, and the session report's planned block links there
  too, so a matched event — which has no tab row — stays reachable. A matched
  page adds a plan-vs-actual table by date and sport from
  `event_activity_links` (schema v21), and it links back to the activity. An untyped note, or an event without an id, stays plain text.
  Tests cover the planned and missed rows, the matched page, zones and
  methods, and the demo link.

- **A streaks report.** `reports.sh streaks` lists the current running streak
  (days, span, km, time, and whether today is already run) and the longest
  streaks with the same fields, cut by `--limit` (default 10). A streak day is
  a calendar day with one run of at least 10 minutes; a rest day ends it and a
  ride never extends it, so cross-training cannot hold a running streak.
  `analysis/streaks.py` does the grouping (two runs on one day count once,
  with both added), the current streak ends today or yesterday, and
  review-excluded runs never count. On the real log: current 23 days, best 117
  days of 961 streaks. The Analysis tab now shows the current streak, the
  run-day and streak totals, and the five longest across all history; the
  current row is always in the table and bold with `?` as its open end, after
  an ellipsis when it falls below the top five. The first column numbers the
  streaks from 1; an appended current row keeps its true rank and only the
  ellipsis is unnumbered. The CLI and the card share `streak_table_rows`, so
  only the row limit differs (ten vs five).

- **Long dashboard lists collapse.** `html.table()` takes a unique `collapse`
  key: past `TABLE_COLLAPSE_ROWS` (20) it renders a native checkbox and hides
  the extra rows with a CSS sibling rule, keeping the first 20 visible and
  printing "Showing the first 20 of N rows" beside a "Show all N rows" label
  (and "Show fewer" when open). Every row stays in the HTML, so the activity
  and race links and the browser's find keep working; it is CSS only, with no
  JavaScript and no build option. Wired on activities, race results, PBs, the
  review queue and gear; short tables and the Markdown reports are unchanged.
  The demo's activities tab (66 rows) collapses.

- **Weather in the reports.** The session report prints
  `- Weather: 12 °C, wind 3 m/s` (feels-like only when it differs by 3 °C or
  more); the pace/HR scatters on Analysis and Compare carry the same line in
  their hover and note coverage and range (`weather on 709 of 709 runs (median
  19 °C, 1 to 35 °C)`). The health tab gains a per-year coverage table from
  `analysis/coverage.py`: on the real log weather is 92–100 % from 2019 and 0 %
  before. `CachedDataSource` memoizes weather by activity, `DatabaseSource`
  exposes it, and the demo writes seasonal temperature and wind through
  `upsert_activity_weather` (about 3 % of days left empty). Max HR waits on the
  core exposure.

- **Session times read as M:SS.** A single activity or planned workout now
  prints `M:SS` (`H:MM:SS` past an hour) for duration, elapsed time, zone
  splits, the event page's plan-vs-actual table and the activities/planned
  tables; the compact `fmt_zones` variant is gone. Week, month, category,
  overview and streak totals keep `1h02`/`50min`, because they are sums and
  averages where seconds are noise. On the real log a 3,000 s session reads
  `50:00`, and `activities` shows `42:32` instead of `42min`.

- **subT efficiency ranges.** The efficiency panel now shows each session's
  worst–best work-rep efficiency as a thin stick, like the pace range, with
  the values and rep count in the hover. `SubtPoint` carries
  `lowest_efficiency`/`highest_efficiency` from `_subt_point()`, using the same
  usable reps as the weighted average (reps without HR or distance are
  skipped; a single rep has no range). The efficiency axis rounds to the bulk
  (top and bottom 5 % dropped) so a single 3.4 m/excess beat rep no longer
  stretches the panel past 3.2. Trends for the extremes were tried and removed
  again: three lines per category overloaded the panel, so only the weighted
  average keeps a line, and fastest/slowest rep pace and max HR never got one
  because rep length and count confound them.

- **Overview no longer repeats the planned report.** The activities tab owns
  the plan (rows and event pages), so the embedded `planned` Markdown card and
  its `planned_html` plumbing are gone; the overview chart's planned bars, the
  weekly planned averages and the `planned` CLI report stay. Tests assert the
  card is absent and the tab still carries the plan.

- **Efficiency lines on the Compare by-year scatter.** The by-year pace/HR
  chart now draws one dashed line per year, `HR = RHR + v·60/E`, with the
  year's weighted steady efficiency over the steady band and its median
  resting-HR baseline. The line takes a darkened year colour so it reads over
  the pale markers, the points keep their year colours, and the chart note
  lists every year's `E`. Years without two usable steady runs get no line.

- **The Analysis charts show the plan, 42 days ahead.** Volume, time and load
  draw the next 42 days. Planned volume weeks are faded, hatched bars in the
  same grey as the actuals, stacked on the current week's actual bar so its
  missing days show; planned time weeks are faded zone-coloured bars in both
  the hours and share panels, with the current week's plan stacked on its
  actual bar and the share panel normalized to the combined week; each week
  stacks hard done, hard planned, easy done, easy planned. Total time reads in
  hours while the hard averages use a right-hand minutes axis that mirrors the
  hour ticks (2 h = 120 min), so lines and bars share one scale. Load reads
  as weekly bars and weekly-scaled averages, with weekly planned load stacked
  on the current week's actual bar. Every hovered series is named (planned
  zones by zone, projections after their line, subT panels by category)
  instead of Plotly's `trace N`, and the subT range sticks skip the hover. The
  total, hard and zone averages
  project through the plan (dashed for the totals and hard lines, a
  translucent area for the zones), use the shared
  7-solid/42-dashed/182-dash-dot scheme, carry the same pale halo as the
  overview, and the axes extend to the last planned week. Series come from the
  existing
  `weekly_planned_*`/`daily_planned_load` helpers.

- **NSA subT tables collapse.** `collapse_tables()` re-renders long tables from
  the subT report's HTML through the same checkbox helper as the activities
  log, so the per-category tables collapse past 20 rows while the summary
  stays open. The demo's category tables (38, 46 and 112 rows) show the
  toggle; the CLI report stays plain Markdown.

- **Reports list their periods newest first.** The Compare tab's year and
  month comparison tables now start with the most recent period (chart series
  stay chronological), and the subT report blocks sort newest first within
  each category. Tests pin both orders.

- **Fartlek is its own category, end to end.** The core token and display kind
  already landed and the category table shows `quality/fartlek` (7 sessions on
  the real log). `is_subt_activity()`/`is_lt1_activity()` now return False for
  any activity with a stored `fartlek` method, so a name that says subT or LT1
  cannot pull it into the rep buckets; classification stays `quality/fartlek`
  even when the name says "tempo", because stored sets win and no read-time
  fallback can turn it into intervals. The demo story now carries one fartlek
  session (week 20), and a demo test checks the method row.

- **Season and illness bands.** The volume and load charts shade stored
  seasons behind the data, with a quiet label at each band start and the
  period and dates in the hover; recovery shades illness periods on every
  panel, and a one-day period is a thin band. Bands clamp to the visible
  range and leave a chart unchanged without periods. Period reports print a
  `Seasons` table and the illness days inside the range. The demo writes
  three seasons and two illness ranges (the story's injury and a recent
  cold). The pace/HR scatter stays unshaded because its x-axis is pace; item
  14 holds the idea.

- **Sickness report.** `reports.sh sickness` lists illness episodes in a
  range (default 365 days): episode count, illness-day share, longest and
  current/last episode, and a newest-first table with the sessions, time and
  load inside each episode. Illness days stay in the aggregates. The
  Recovery and Health tab embeds it over that tab's two-year window.

- **Gear by category.** The Gear tab and the `equipment` report split shoes,
  bikes and other: the chart groups and colours the categories (retired bars
  faded), each table has a section per category, and retirement candidates
  are grouped the same way. The summary keeps the overall active/retired
  counts plus the category counts, and the demo gained a bike and an other
  item.

- **CLI parity for the dashboard-only cards.** Added `charts.sh equipment`,
  `devices`, `threshold`, `races`, `pb`, `compare-vo2max` and
  `compare-pace-hr`, each rendering the same figure as its dashboard card for
  all history. Added `reports.sh health` for the Data Health tab's counts,
  missing-data table, review queue and yearly coverage. The command registry,
  charts.sh help and tests are updated.

- **Device timeline.** The Gear tab and equipment report list every
  recording device with its active period and activity count, plus a
  timeline chart. `DatabaseSource.devices()` is exposed, the session report
  adds a `- Device:` line, and the `vo2max` chart reads Garmin values per
  device so a step is attributable. The demo writes three devices and
  assigns every activity (rides to the Edge).

- **Threshold trend.** The Compare tab gains a threshold chart from the run
  `athlete_thresholds` snapshots: LTHR and max HR as step lines, threshold
  pace on a reversed min/km axis (one line per snapshot period, carried to
  today), and official race paces as markers with name and distance. The
  subT report adds `Δ threshold` per work block against the setting in
  effect. `DatabaseSource` now exposes `athlete_thresholds()` and
  `race_results()`; the demo writes four run snapshots and gives its latest
  three races official results.

- **Running-only load.** The promoted cross-training load-transfer handoff
  (best transfer factor 0) is consumed: the load chart stacks running and
  cross load but computes base/fitness/fatigue from running only, the
  overview's row is now `Run load / week`, planned load is split by sport,
  and compare load counts runs only. Cross load stays as context. The
  `docs/METRICS.md` card is handed off as root item 39.

## Bugs

_None._

## Handed off: device identity

The timeline can show one watch twice because the data, not the label, has
two records: FIT writes `fit:garmin:enduro:<serial>`, and the provider
fallback writes `intervals:garmin-enduro` for the activities with no FIT
source (2 rides/surf plus one `Runalyze` activity). Two further problems sit
in the import lane: a provider `device_name` that is really an app
(`Runalyze`, `Garmin Connect`, `Strava`) becomes a device row, and Intervals
spells the same watch `GARMIN ENDURO` in list payloads and `Garmin Enduro` in
detail payloads, so the stored name follows whichever refresh ran last.

Reports show what the data says. The fix belongs to import/core: skip app
names as devices, normalise the provider spelling, and decide whether a
serial-less provider name may claim the FIT device for its activity (that is
an identity rule for `device_id`, with a backfill for the three affected
rows). Until then the hover id is the honest way to tell the rows apart.

## Next

Schema v12-v21 moved the data under several items, so the picture changed:
the threshold trend, the season/illness bands, the device timeline, max HR,
elevation and routes (v20) and the wellness extras (v19) landed. Wellness is
reports-only; the per-activity zone config ids are exposed (item 4 done).
Item 11 has its data (`event_activity_links`, schema v21); 12's series needs
the lab gate in root item 31. Item 10 stays parked on its page-coverage cost, 9 is recurring
upkeep, and 14 is an open idea. Item 15 is retired by the effective-VO2max
metric. Gear link roles are the one open gap from the gear pages:
`DataSource` exposes the linked equipment rows but not the stored
primary/secondary role, so the item page names the other gear; exposing
`activity_equipment` is a core follow-up.

Numbers are stable identifiers and are not reused:
`docs/ARCHITECTURE.md` and the import queue point at "reports item 15", so a
finished item leaves its number empty instead of shifting every later
pointer. Items 1, 2, 4, 5, 6, 13, 15, 16, 17, 18, 19, 21, 22, 23, 24 and
26 are such gaps (6: the social-text policy is settled in `AGENTS.md` —
social-only unless a source target promotes it).

3. **Wellness extras.** The columns are exposed on `WellnessDay` (schema v19:
   weight, sleep score and quality, SpO2, steps, floors, CTL/ATL; readiness
   and stress are empty in the payloads), so this is reports-only: a
   readiness view. The weight card has landed.

7. **Metrics tab.** Render the analysis catalogue from root item 24 as a
   dashboard tab next to Docs: grouped by area (load, intensity, efficiency,
   races, wellness, tools), one anchor per entry, formulas as plain text or
   code so the site stays self-contained. If the catalogue is generated, the
   tab renders the same source the Markdown does.

8. **Coaching tab.** Render the latest coaching note and an index of past
   ones, through the same Markdown-to-HTML path as Docs, with front matter
   turned into a header (date, period, focus) and the decision sections
   linked. Must be empty — not leaking — in the public demo: exclude the
   `coaching/` directory when a demo label is set, or ship a synthetic
   example note. See root item 25.

9. **Periodic demo review.** Recurring upkeep, not a feature: at each
    release tag and schema bump, re-read the reports against the demo
    athlete's story — does every tab still show the era it describes, do new
    fields have demo data, and do the race times, workout paces and VO2max
    still agree? Keep the seed fixed so the output stays diffable. See root
    item 26.

10. **Click a point to open its activity.** The charts are the place an outlier
    is noticed, but the activity page is only reachable from the activities
    table, so inspecting a strange pace/HR point means searching for the date
    by hand. Make single-activity points clickable.
    - **Mechanism**: carry the activity id in `customdata` and attach a
      `plotly_click` handler that navigates to `activity/<id>.html` — through
      `to_html(post_script=...)` or one small bundled script, so it stays a
      single implementation. Ctrl/cmd/middle click opens a new tab; the hover
      text says "click to open".
    - **Scope**: charts where one point is one activity — the pace/HR scatter
      (analysis and compare), the race log-log chart, the PB progression steps,
      and the subT panels (a work rep links to its session). The stacked bars
      (volume, time, load, overview) are daily or weekly aggregates and are
      left alone; linking one arbitrary activity of the day would be a lie.
    - **Static constraint**: the site still does no data fetching — this is
      navigation only, and it must degrade to a plain chart when the id is
      missing.
    - **Tests**: the trace carries `customdata`; the rendered HTML contains the
      handler; a chart without ids still renders; the URL is
      `activity/<id>.html` (`race/<id>.html` for race points) relative to the
      page.
    - **Cost, measured (parked 2026-11-15).** The handler is cheap; coverage
      is not. The dashboard writes activity pages only for the recent list
      (50), while the charts reach back years, so a clickable point needs its
      page written: ~1,300 pages in the demo (~+9 MB, ~+2 s of build) and
      ~2,800 on the real log (~+20 MB, ~+4-6 s), one lap query each. The
      detail loop must also batch its per-day wellness and events lookups
      into two range queries, because it would go from ~50 distinct days to
      ~2,800.
    - **Plan when it resumes.** Build the href in Python (`activity_href`
      moves to `links.py`) and emit one `CHART_LINKS_JS` from `page()` when
      `plotly=True`, attaching to every `.js-plotly-plot`; take the nearest
      point that carries `customdata`, because the race and subT charts
      hover `x unified` and return every trace at that x. Ctrl/cmd-click
      opens a new tab. Every plotted activity gets a page (the pace/HR
      scatter and subT panels link to it); races and PB steps open the
      existing `race/<id>.html` instead, which adds no pages.

11. **Calendar view** (idea). A month grid where each day carries that day's
    sessions — completed, planned, missed — plus races, illness and season
    shading, and optionally wellness markers. The activities tab and the
    overview are chronological but not spatial; a calendar is how the shape of
    a week or a block is normally read.
    - **Shape**: one static page per month (`calendar/2026-11.html`) with
      previous/next links, or a single year page with twelve grids. The first
      navigates better on a phone, the second is one file.
    - **Cell content**: sport and name, duration/distance, load; done versus
      planned styling; a `missed` marker for a past plan with no activity; a
      race badge; a review flag. Clicking an activity opens its page.
    - **Cheap alternative first**: a year heat map — one square per day,
      coloured by load or distance, with a hover tooltip — shows the training
      shape in a single page with no navigation. Worth trying before the full
      grid.
    - **Depends on**: `event_activity_links` (schema v21) for done/planned/
      missed, and `training_periods` (schema v18) for illness and season
      shading.
    - **Open**: month grid or heat map first; wellness markers in the cells
      (they crowd it); whether it complements or replaces the activities tab;
      and how it degrades on a phone.

12. **Efficiency scope: an all-runs series.** The floor landed at 40 min, but
    every long run is still invisible to the trend, because the steady
    aggregate stops at 75 min (root item 31).
    - **All-runs series**: only after the lab passes it — a second labelled line
      over every run with HR, distance and duration, never merged into the
      steady aggregate. Both lines carry their own label.
    - **Card**: the efficiency card gains the second series.
    - **Tests**: the all-runs line includes a long run and a short easy run;
      the steady line does not; both labels render.

14. **Illness on the pace/HR scatter** (idea). That chart plots pace against
    heart rate, so a dated band cannot be shaded behind it. Marking the runs
    inside illness periods is the alternative — a ring, a muted marker or a
    hover note — but the encoding is open: the scatter already carries
    category symbols, steady outlines and efficiency lines, so the extra
    layer must stay quiet. The time-axis charts are shaded by the landed
    season/illness bands.

25. **Every activity page, with a fragment cache.** The dashboard writes
    activity pages only for the recent list (`detail_ids`, ~50), while the
    charts and tables reach back years; item 10's clickable points need a page
    for every plotted activity. Build a page for every non-excluded activity
    in the loaded range and cache its report fragment, so a routine build does
    not re-render thousands of unchanged reports. The real DB has 4,142
    non-excluded activities (3,395 runs); the earlier ~2,800 was the plotted
    subset.
    - **Cache unit**: the report fragment (`format_session_activity` markdown
      → HTML, including `collapse_tables`), not the whole page. `generated_at`,
      the health banner and the nav change on every build; the chrome is cheap
      to re-render and wraps the cached fragment.
    - **Fingerprint**: exactly what the fragment reads — the activity
      (including routes and workout sets), intervals, laps, test splits,
      source links, resting HR + `estimated`, weather, metrics, device, the
      wellness day, planned events, that activity's review items, social and
      provenance — plus a `FRAGMENT_VERSION`. Do not include `edit_log`,
      thresholds or zone configs: they are not rendered, and including them
      would re-render every page after any brush edit. Keep the fingerprint
      and the renderer arguments in one place.
    - **Store**: one SQLite file per canonical DB, at
      `HOBBYJOGGING_DASHBOARD_CACHE` or
      `$XDG_CACHE_HOME/hobbyjogging/dashboard/<db>/fragments.sqlite`, where
      `<db>` is the hash of the canonical DB path so two databases never
      share entries; rows `(activity_id, fingerprint, html, updated_at)`,
      with get/put/prune and a `busy_timeout` for concurrent builds;
      `--cache-dir` optional. It lives outside the repo, so no gitignore
      entry is needed.
    - **Set**: every non-excluded activity from `activity_start` to today;
      `activity_limit` still governs the activities table and `detail_ids`
      becomes all ids for the gear links. Race pages are unchanged.
    - **Invalidation**: reuse an unchanged fragment, re-render a changed one,
      prune ids absent from the build, ignore everything on a
      `FRAGMENT_VERSION` bump, read/write nothing with `--no-cache`, ignore
      hits and rewrite with `--rebuild`; the demo (`--demo-label`) and tests
      use none; `--timing` reports hits, misses and cache size.
    - **Batching**: preload wellness and events over the whole range into the
      render context (two range queries, not one per day; item 10 measured
      ~2,800 distinct days). Other child tables stay per-activity through the
      in-build cache for v1; measure, and add batched repository reads only if
      the fingerprint load dominates (that would be a core change).
    - **Tests**: a first build writes every fragment; a no-change second build
      reuses all and the pages differ only in the chrome; one changed input
      re-renders one fragment; a removed activity prunes its fragment; a
      version bump invalidates all; `--no-cache` and `--rebuild` behave as
      above; the demo has no private cache; two DBs never share entries; a
      health/generated-at change does not invalidate fragments; batched
      wellness/events equal the per-day lookups; and one test mutates each
      fingerprint input and expects a new hash.
    - **Measure**: record the cold, no-change and one-edit build times and the
      cache size on the real DB here and in the README.
    - **Revisit (interactive)**: with the fragment cache the prebuild is
      O(changes), so an on-the-fly server is not cheaper today. Revisit when a
      typical incremental build stays above ~10 s, when a view cannot be
      enumerated (arbitrary range, filter or comparison), or when the homelab
      cutover (root item 13) or a second viewer forces a server; then a thin
      localhost server on the same pure page builders with this cache in
      front. The demo stays static and the page builders stay free of direct
      SQL.

## Tests and docs

Covered now:

- normalization handles 4/5/7 zones and `SS`;
- planned zone seconds aggregate per label, kind, and week;
- empty zone times fall back to the total-time outline;
- zone EWMA points past the requested end are marked projected;
- PB selection per distance bucket (tolerance and short-course rejection)
  and the race-day report;
- the official race pair: bucket, PB and fit on the official distance/time,
  the measured fallback when only one half exists, placement ordinals and
  field sizes, and the Place/AG columns in the report and Performance tab;
- the Docs page render (README content present, nav marks Docs active);
- long-tab navigation: the sticky index links, the active-section marker and
  “Top” link, and the card anchors on Analysis, Compare, Recovery,
  Performance, Gear and NSA, and the folded daily, comparison,
  sickness/readiness, adjusted-prediction and gear-item blocks;
- dashboard density: the standard chart heights and legend font, the
  Activities column toggle keeping every row and link, and the one-line
  health banner linked to the full Data Health tab;
- cross-tab links: marathon result to its build page, activity page to
  Analysis/Compare, and a recovery wellness gap to Data Health;
- overview glance: this-week done/planned km/time/Z3+Z4/load, next-week
  planned km/time/Z3+Z4/load, the four-column alignment of the two weeks, and
  the 7-day resting HR, HRV, sleep and weight, with empty states;
- Data Health wellness coverage: wellness, resting-HR and weight day counts
  and shares, and the Recovery link landing on that card;
- dashboard interaction: glance links, dates and progress bars, the folded
  weekly averages, the Activities search/sport/status filters, the Compare
  chart switcher (year EWMA charts only, including the Z3+Z4 share; the page
  index points at the whole switcher and the newly visible chart resizes;
  threshold and pace/HR stay below it), and
  the Builds plot switch with its Comparison / Build charts index;
- season bands on the volume, time and load charts, with vertical labels on
  the band starts;
- NSA subT tables showing five rows before the toggle, behind a folded
  report;
- the 10-row preview on race results, personal bests, gear, the weekly
  comparison and Data Health coverage, the frozen first
  table column, the builds comparison’s all-week rows with collapsed
  columns, and the current-row highlight in the weekly, monthly, yearly,
  build, streak and activity tables;
- the accessibility baseline (skip link, `aria-current`, focus rings, card
  labels) and the header “More” menu with its active state;
- the compare pace/HR legend groups: a year toggles its points, efficiency
  line and halo together, and old years start `legendonly`;
- the Auto/light/dark theme cycle, the pre-paint script, the light/dark
  variables, the Plotly relayout and halo restyle hooks, and the light print
  palette;
- the phone-width layout: the scrolling header and page index, one-column
  glance, stacked filters, hidden dense period labels and wrapped legends;
- the race chart line passes through the reference race and matches the
  equivalent-time table at every standard distance, and the CLI `races`
  report and the Performance tab print the same predictions;
- the PB progression plots pace on a min/km axis, skips Trail and Other,
  and labels Trail/Other bests as raw in the tables;
- planned-event pages: a planned and a missed row link to their page, the
  page renders zones and methods, and a matched event shows the approximate
  plan-vs-actual table; the `event` CLI report renders the same page by id or
  date, prints every session on a date and skips untyped notes;
- elevation: climb per km in the activities table and session line, the
  lap-gain GAP (and its absence when a stored GAP exists or no lap
  measured climb), trail suggestions including the inclusive threshold,
  route difficulty with measured-session counts and non-run exclusion, and
  the CLI report's summary, tables and empty states;
- Riegel: a mixed set fits only the road points, Other stays in the fit, a
  Trail-only set has no fit or block, and `race_pace_points` skips a trail
  official result while keeping a road one;
- execution adjustment: device and sheet splits, the no-split fallback, the
  75 % closure, GAP/gain routes, the weather factor, 5k/10k left actual, and
  the CLI flag's adjusted note;
- zone normalization: 4/5/7-zone configs map to the report's four, a
  missing config keeps the fold, and the adapter resolves the config;
- resting-HR fallback: session/daily lines and the eff column use the
  estimated default without wellness, a measured sample wins, an implausible
  fallback is rejected, and the aggregates stay measured-only;
- actual/adjusted charts: both model lines and bands, the PB midpoint
  lines, the threshold race-pace points, the two prediction tables and the
  report's two blocks;
- race VDOT: known 5k/10k/HM/M values, a Trail PB showing `-`, and the same
  `predicted / PB` strings in the CLI report and Performance tab;
- race tables: upcoming prediction/pace in the report and Performance tab,
  the 7k and 60-minute distance rows, faint corrected PB dots, trail races
  dropped from the race chart, corrected points sharing the actual year
  colours and actual results drawn last, and the VO2max card on Analysis;
- gear chart: one panel and x-axis per category, a single-item category,
  the target marker on its item's panel, and the retired fade;
- weekly comparison: future weeks from the calendar, the current week's
  actual values with the expected total in brackets, today excluded only when
  a matching activity exists, the planned run/cross totals and the
  newest-first rows; the current month/year brackets and future planned
  months/years when the range extends past today;
- fast time: Z3+Z4 seconds through each activity's zone config, the build
  cumulative fast series, newest build lines on top, and the compare fast
  EWMA with the event-zone projection;
- marathon builds: key long runs/quality sessions and planned sessions, the
  metric series matching the weeks, the cumulative mileage/time comparison
  (including flat empty weeks and the plan continuing from the last actual
  point), the current week's remaining plan in the table and plots with today
  counted until it is logged, newest-first columns, their hours conversion,
  the clickable build columns and
  detail pages, the actual-vs-planned week table, the four-column legend wrap
  for many builds, the build page's zone chart, distance EWMAs and zone-less
  fallback, and the report/tab sharing
  the same cell;
- social links: title plus link only, description-only fallback, a URL-only
  link, and an empty row skipped;
- incomplete today: distance, time, zone and load series end yesterday, a
  run today is included, an inner rest day still counts, and a planned today
  is the first projected point (an unplanned today is skipped without a
  zero); the current-week planned bars include today;
- race prediction: the synthetic exponent/anchor recovery, band ordering,
  sparse history, no long race, trail/ultra/relay/hill exclusion, unknown
  elevation, the 5k-PB shock, and the report's trial-vs-fallback switch;
  the dashboard race chart's model line/band, its PB-progression midpoint
  lines and bands, and the model prediction table;
- streaks: gaps split, a ride does not extend, the minimum duration, two runs
  on one day, the current streak with and without today, the distance
  tie-break, the limit, and the report's shape;
- collapsible tables: a long table renders the toggle and the count with every
  row still in the HTML, a short or key-less one stays plain, and the demo's
  activities tab collapses;
- weather: `format_weather` variants, the point lookup, the hover and coverage
  note, per-year shares, the cached lookup, and the demo's weather lines;
- subT efficiency ranges: per-rep low/high (varied reps, a single rep, a rep
  without HR), the sticks and hover, the absence of extra trend lines, and the
  axis ignoring one extreme rep;
- fartlek: the stored method classifies as `quality/fartlek` even with a
  "tempo" name, keeps the session out of the subT/LT1 sets, and the demo now
  carries one;
- newest-first periods in the Compare tables and the subT blocks, the
  Overview page no longer carrying the planned report, the per-year
  efficiency lines (values, pale-run contrast, and the no-steady-run case),
  the analysis charts' planned traces, and the collapsible Markdown tables;
- training-period bands: visible-range clamping, one-day width, seasons on
  volume/load, illness on every recovery panel, no periods leaving a chart
  unchanged, the Seasons table and illness days, and the demo's periods;
- the Analysis streaks card: the current streak and today state, the totals,
  and a longest streak from before the analysis window;
- gear categories: the grouping order and labels, per-category report
  sections, the chart traces/colours and retired fading, and the demo's bike
  and other items;
- thresholds: the run snapshot series, the pace-at lookup, the chart traces
  and official race markers, the subT `Δ threshold` column, and the demo's
  snapshots and official results;
- devices: usage counts and periods, change dates, the session `- Device:`
  line, the VO2max markers, the timeline chart and the demo's devices;
- data health: a run with HR but no HR-zone split is counted, a run without HR
  is not, and the coverage table counts a session max HR per year.

New work adds its tests in the same change; no coverage gap is open.
