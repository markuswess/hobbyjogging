# hobbyjogging-reports

This package is part of the
[`hobbyjogging`](https://github.com/markuswess/hobbyjogging) workspace; run the
commands below from the repository root. The demo dashboard renders this README
on its Docs tab, so it has to read well in a browser too.

Produces the static training dashboard and the Markdown reports behind it,
from the canonical hobbyjogging database. The dashboard is the main view; the
Markdown reports carry the same numbers for the terminal.

## Dashboard

A self-contained static site, generated from the same analysis layer as the
Markdown reports.

`dashboard` writes it to
`$HOBBYJOGGING_DASHBOARD_DIR/dashboard` when that variable is set, or to
`data/dashboard` otherwise. `--output DIR` overrides the location exactly.
`./dashboard.sh` prints the generated directory and opens the browser;
`./sync.sh` regenerates it after a successful sync without opening a browser.

    ./dashboard.sh
    ./dashboard.sh --days 30 --activities 100
    ./dashboard.sh --chart-days 90 --future-days 21
    ./dashboard.sh --output /tmp/dashboard
    ./dashboard.sh --timing
    ./dashboard.sh --cache-dir /tmp/dashboard-cache
    ./dashboard.sh --no-cache
    ./dashboard.sh --rebuild
    ./dashboard.sh --demo-label "Synthetic demo data"

The build wraps the source in a read-only per-build cache: activity ranges
are memoized and narrower ranges are served from a covering block, while
intervals, laps, social text and provenance are cached by activity id.

Every non-excluded activity from the first stored activity to today gets an
activity page, not only the recent table rows. Each page's report fragment is
kept in a persistent SQLite cache, so a routine build re-renders only changed
activities while the page chrome is rebuilt around the cached fragment.
The cache lives at `HOBBYJOGGING_DASHBOARD_CACHE`, or
`$XDG_CACHE_HOME/hobbyjogging/dashboard/<database>/fragments.sqlite` by
default; `--cache-dir DIR` overrides it, `--no-cache` reads and writes none,
and `--rebuild` ignores hits and rewrites every fragment. Demo builds never
use the private cache. On the real 4,142-activity log the cold build took
14.2 s, a no-change build 5.6 s and a one-edit build 5.6 s with one miss;
the cache held 4,142 fragments (17.8 MiB). `--timing` prints per-phase
seconds, query misses and the cache hit/miss/size line (or “fragment cache:
disabled” with `--no-cache`). A corrupt cache file is disposable: the build
removes and recreates it. Bump `FRAGMENT_VERSION` for any change to the
session report, its classifier, report formatting or `collapse_tables`, not
only the report text.

The input load plus fingerprint measured 1.3 s for 4,144 activities (29k
rows), so batched child-table reads are not needed. Revisit a live on-the-fly
server only when a typical incremental build stays above ~10 s, a view cannot
be enumerated (arbitrary range, filter or comparison), or the homelab cutover
(root item 13) or a second viewer forces one; then use a thin localhost
server on the same pure page builders with this cache in front. The demo
stays static.

Pages:

The tab bar sticks to the top, and long tabs start with a sticky “On this
page” strip below it; the strip marks the section currently in view and ends
with a “Top” link. Data Health, Lab and Docs sit behind a “More” menu in
the header, keeping the primary tabs on one row. Wide tables keep their first
column fixed while the rest scrolls sideways. Secondary reports and tables —
the daily log, the Compare year/month tables, sickness and readiness notes,
the adjusted prediction table, the gear item tables and the NSA subT report —
fold behind a summary, so the headline stays visible. Every page starts with
a “Skip to content” link, marks the active tab with `aria-current`, shows a
visible focus ring on links, summaries and the table toggles, and labels the
chart and table cards for screen readers. A point that represents one
activity opens that activity page from the Analysis and Compare pace/HR
scatters, the subT markers and the race/PB charts; races and PB steps open
their existing race page. Ctrl/cmd/middle-click opens a new tab, and a chart
without ids stays a plain chart.

Pages follow the operating system's light or dark preference by default. The
header button shows the current choice — **Auto**, **Light** or **Dark** — and
cycles through them; a manual choice is stored, and Auto returns to the system
scheme. A small head script sets `data-theme` before the first paint so there
is no flash. The page chrome uses one set of CSS variables with a muted dark
palette, every Plotly chart is relaid out to the matching paper/plot/font/grid
colours, and printing forces the light palette. The CLI reports are unchanged.

On a phone the header navigation and the sticky page index scroll sideways,
the active index link scrolls itself into view, the glance and filter controls
stack into one column, and tables tighten their padding while keeping the
frozen first column. Dense season/period labels are hidden on narrow charts
and the legends reflow to two columns; the layout is checked at 390 px width.

- `index.html` — an at-a-glance strip (this week's done/planned
  km/time/Z3+Z4/load with progress bars, next week's planned totals, and the
  7-day resting HR, HRV, sleep and weight averages; the week boxes link to
  Analysis and the recovery boxes to Recovery), then a 7/42/182-day EWMA
  overview (weekly equivalents of
  runs, cross sessions, time, km, running load, and Z3+4) behind a “Weekly
  averages” disclosure, plus a planned weekly average for the next 14 days;
  the main overview chart; a weekly comparison table for the recent 12 weeks
  plus the next 4 weeks' plan, showing 10 rows before the `Show all` toggle;
  and the daily report. Upcoming
  races live on the Performance tab, and the plan itself on the activities
  tab (rows and event pages), so Overview no longer repeats the planned
  report. The EWMA overview and the daily report are the rendered `overview`
  and `daily` Markdown reports; the weekly comparison is the rendered
  `compare weeks` report, and the chart uses the last 182 days plus the next
  14 by default.
- `activities.html` — a training log: the recent activities (default 42),
  linked to per-activity pages that exist for every non-excluded activity,
  plus a row for every planned event in the
  shown range and the next 14 days that has no matching activity. The table
  opens with the core columns; “Show more columns” reveals methods, targets,
  climb and feel, with every row and link still in the HTML. A search box and
  sport/status filters narrow the visible rows without removing any row from
  the page. The Status column reads `done`, `planned` or `missed` (past date,
  no activity); “Browse all activities” opens an archive grouped by year,
  with a year index (counts and totals) and a compact linked list for every
  activity. The archive covers the same rows as `reports.sh activities
  --limit N`.
  planned rows show the target time, distance and load, and link to their
  event page.
  Long tables collapse behind a native checkbox toggle: the first 20 rows of
  the activities log and the review queue stay visible, while race results,
  personal bests, the gear and coverage tables, the weekly comparison and the
  Data Health coverage
  table show 10. The label says "Show all N rows", and every row remains in
  the HTML, so the links and the browser's find keep working. It is CSS only,
  with no JavaScript and no build option; the Markdown reports are unchanged.
  The current week, month and year rows, the current build week, the current
  streak and today's activity rows are shaded and bold.
- `analysis.html` — one long list: the weekly volume, weekly
  time-by-pace-zone, and load/RPE charts, then the pace-vs-heart-rate scatter
  with its two regression halves and two dashed efficiency lines, the VO2max
  methods chart from 2023, and the running streaks. The charts cover the last
  two years
  (`--analysis-days`, default 731). The elevation/routes card is not on the
  dashboard for now; `reports.sh elevation` still prints its blocks. Runs with
  stored ambient weather carry the
  temperature and wind in their hover and the chart notes how many runs have
  it and the range those cover. A row without an ambient temperature is not
  drawn, so the watch reading never becomes a weather point. While today
  has no run yet, the measured lines end yesterday and today's planned
  session is the first projected point (an unplanned today is skipped
  without a zero); the weekly bars include the current day's plan. The
  next 42 days are drawn as well: planned
  weeks as faded, hatched bars in the running-volume colour (stacked on the
  current week's actual bar), planned zone bars in the same faded zone colours
  as the actuals in both the time and share panels (the current week's plan
  stacks on its actual bar, with the share panel normalized to the combined
  week), and weekly planned load stacked on the current week's actual bar.
  Each week
  stacks hard done, hard planned, easy done, easy planned from the bottom up.
  Season bands shade the volume, time and load charts behind the bars, with a
  faint dotted vertical line and a vertical label at each visible band start,
  and the dates in the hover. Running time reads in
  hours on the left; the hard-running averages sit on a
  right-hand axis in minutes per week that mirrors the hour ticks (2 h =
  120 min), so the lines and bars keep one vertical scale. The total, hard
  and zone averages project through the plan (hard time from the planned
  zones), with the projected zone area drawn translucent; the averages use the
  shared line scheme (7d solid,
  42d dashed, 182d dash-dot) and the same pale halo as the overview so they
  read over the bars. The tab ends with a running-streaks card: the current
  streak (always a bold table row with `?` as its open end, after an ellipsis
  when it is below the top five), the run-day and streak totals, and the five
  longest, numbered from the best, across all history.
- `nsa.html` (NSA) — the subT EWMA report (7/42/182-day pace, heart-rate,
  and efficiency EWMAs per category), the subT/LT1 chart, and the
  `subT Report` over the last year. The report sits behind a “subT report”
  summary; its long per-category tables show five rows by default behind the
  same checkbox toggle (the summary stays open); sessions read newest first.
- `compare.html` — a switchable chart view (Volume by default, with Time,
  Z3+Z4, Z3+Z4 %, Efficiency, VO2max and All choices) for volume (km/week),
  time (hours/week), Z3+Z4 time (hours/week), the Z3+Z4 share of running time
  (the smoothed fast hours divided by the smoothed total hours, so rest days
  do not drag it down), and efficiency EWMA lines per
  calendar year over a fixed Jan–Dec axis (`--compare-window`, default 182),
  with dashed projected volume/time/Z3+Z4 lines that follow actual values
  through today and then the plan, plus the Garmin running VO2max line plot
  with one raw value per activity. Switching panels resizes the newly shown
  chart to the card width, and the page index treats the whole switch as one
  “Comparison charts” target. The threshold chart (LTHR, max HR, the
  threshold-pace steps and actual plus execution-adjusted race paces and
  their 60 min equivalents) and the pace-vs-heart-rate scatter coloured by
  year with weather in its hover and one dashed steady-efficiency line per
  year (`HR = RHR + v·60/E`, with the yearly `E` values in the chart note)
  sit outside the switcher; toggling a year in the scatter legend hides its
  points, dashed line and halo together. The year and month comparison
  reports follow
  (which include the period average Garmin VO2max and a weighted efficiency
  column). The current
  month and year rows put their expected total (logged plus the remaining
  plan) in brackets after the actual values; the weekly form of the same
  comparison sits on the Overview tab. All charts show only the
  five most recent years by default; older years remain available from the
  legend. The efficiency chart drops years with
  fewer than 20 HR-backed runs and years without a resting-HR baseline
  (currently 2022–2026 only, because resting HR starts in Sep 2022).
- `activity/<id>.html` — the session report body (metrics, weather and
  recording device when recorded, route and social lines, workout methods and
  targets, zone times, description, the field-provenance block, the raw
  segment table, and subT/LT1 work reps), exactly as `reports.sh session`
  renders it. Its planned block links to the day's event page, and the page
  header links back to Activities, Analysis and Compare.
- `event/<id>.html` — one planned session: date, sport, planned time, distance
  and load, methods and targets, the planned zone distribution, and the
  description. When an activity matches the event by date and sport, the page
  adds an approximate plan-vs-actual table and links to that activity;
  reports do not read `event_activity_links` yet. Untyped notes have no page.
  `reports.sh event <id|date>` renders the same report as Markdown.
- `performance.html` (Performance) — upcoming races with the current
  predicted finish and `/km` pace, race results with separate Session and
  Race columns (the activity title and the official race title), overall and
  age-group placement (no HR or load columns), and personal bests, a
  per-bucket PB progression chart in pace (5k/10k/HM/M only, with the races
  that missed the line as hollow dots in the bucket's colour, corrected
  results as faint dots and slow ones above the axis marked), actual and
  adjusted model midpoint lines and best-to-last bands per bucket, a log-log
  race chart with both models' dashed lines and bands plus actual and
  corrected race points (trail races are left out; corrected points share the
  year colour and actual results sit on top), actual and adjusted
  race-prediction tables for 5k/7k/10k/HM/M and a 60-minute target row with
  predicted time, pace, range, PB and Daniels VDOT (`predicted / PB`), and a
  personal-bests table with VDOT. The model uses road races only; when
  there is too little history the chart and table fall back to the incumbent
  Riegel fit and equivalent-time table.
  The official race result supplies the distance and time when it has both;
  the measured activity is the fallback and is italicised with a note.
  Results and PBs link to per-race pages with splits and execution details;
  marathon results also link to their build page.
- `builds.html` (Builds) — a sticky Comparison / Build charts index
  and a Mileage / Time / Fast / All switch. The comparison table (the 18 weeks
  before each marathon side by side, newest and planned builds first) shows
  every week; only the first four columns (Week plus three builds) are
  visible, with a `Show all N columns` toggle. It sits above
  cumulative mileage, time and Z3+Z4 plots with a line per build, one plot at
  a time by default; the visible plot resizes when shown. The build legend
  wraps into up to four columns below the plot, with the bottom margin sized
  for it, so many builds no longer cover the chart. Planned
  weeks are dashed open markers, the current week adds its remaining plan
  (today until logged), and newer build lines draw on top while the legend
  stays newest-first. Every build column links to `build/<date>.html`, which
  carries that build's weekly volume chart with 7/42/182-day distance EWMAs,
  a weekly time-by-zone chart, its actual-versus-planned week table and
  its key long-run and quality sessions (both tables 10 rows before the
  toggle). `reports.sh marathon-builds` renders
  the overview table, `reports.sh marathon-build DATE` one build, and
  `./charts.sh builds` the comparison (`--metric time|fast`, `--build DATE`);
  `./charts.sh volume` and `./charts.sh time` over the same build weeks
  reproduce the EWMAs and zone stacks.
- `gear.html` (Gear) — gear mileage bars in one panel per category (shoes,
  bikes, other) with its own km axis, target markers and faded retired
  bars, one table
  section per category (10 rows before the toggle), per-year coverage with
  and without gear (also 10 rows), a device
  timeline with activity counts, and retirement candidates grouped the same
  way. Every gear row links to `gear/<item>.html`: the item's totals
  (sessions, km, km/month, first and last use), target and wear, a monthly
  and cumulative mileage chart, its activities (linked when the dashboard
  also renders that activity) with the other gear worn on the session, and
  the co-used gear with session counts. A device is labelled from its stored name, else from the FIT
  manufacturer and product (`garmin` + `enduro` → **Garmin Enduro**), so the
  FIT shape and the Intervals/Runalyze name read the same. The hover carries
  the raw device id, because two ids can still describe one watch: the label
  makes them read alike, it does not merge them.
- `recovery.html` — the `recovery-report` (7/42/182-day moving averages,
  the 365-day baseline column, and the last four nights), then HRV, resting
  HR, and sleep as interactive plotly panels over the last two years
  (`--recovery-days`, default 730) with 7-day averages, readiness bands,
  illness periods shaded behind each panel, the `sickness` report for the same
  window, a body-weight card, and a data-completeness note. The weight card
  uses the same two-year window as the recovery panels, with its 7-day mean on
  its own kg axis and no readiness bands; a gap stays a gap rather than being
  interpolated, and a short wellness window links to Data Health.
- `docs.html` (Docs) — the `hobbyjogging-reports` README, rendered as HTML
  with a table of contents. The overview, daily, planned, recovery, NSA, and
  compare reports are embedded on their own pages, so there is no separate
  Reports tab.
- `lab.html` (Lab) — the experiments notebook from `experiments/README.md`,
  the list of current experiment scripts with their one-line summaries, and
  the metric registry from `docs/METRICS.md`, each with a contents list.
- `health.html` (Data Health) — the open review queue (severity, category,
  detail, the item's activity or candidate activities as links, reported
  date), the activities hidden by review, missing-data counts, wellness
  coverage (wellness days, resting HR and weight), and a per-year
  data-coverage table (activities and how many carry stored ambient weather
  or a session max HR, 10 rows before the toggle). Review candidates outside
  the recent list get an
  activity page too, so the links never dangle. The tab's counts cover **all
  history**, while the banner on every other page uses the short dashboard
  window. The Recovery completeness note links to the wellness coverage card
  when its two-year window is short.

The `--reports` dashboard option is accepted as a compatibility no-op;
those Markdown reports are already embedded on their relevant pages. The Docs
tab renders the README; the Lab tab renders the experiments notebook, scripts
and metric registry. A demo build (`--demo-label`) shows the lab's bench rules
only: the notebook, the script list, and the registry hold this athlete's own
results and are left out.

The main chart shows daily running **minutes** on an axis sized to the
typical day (see *Chart axes* below),
stacked as **hard (Z3+Z4)** at the base, **easy (Z1+Z2)** above it, and
**unzoned** on top. It draws 7/42/182-day EWMAs for **hard** and **total**
running, with the hard lines in reds at the base and the total lines in blues
above them, and the effective VO2max as a black 42-day and a grey 182-day
line on a second axis on the right. It defaults to **182 days back and 14
days forward**; `--chart-days` and `--future-days` change those. Planned
workouts appear as
hatched bars on days without a recorded run, including today, so an
uncompleted planned session is visible; once a run is recorded, the actual bar
replaces the plan bar. Events without pace zones count as unzoned.

Charts are plotly figures built by one shared layer: the CLI writes PNGs via
kaleido, and the dashboard embeds the exact same figures as HTML, so the
overview can be zoomed and panned. The pages remain static snapshots: there
is no client-side data fetching and no server-side report process.
`plotly.min.js` is bundled into the generated site so it works offline.

Chart axes follow the data instead of a fixed template: each y-axis drops the
top few percent of the plotted values, adds a little headroom and rounds up to
a step suited to the chart (20 km, 1 h, 25 load, 15 min for the overview).
That keeps the axis fitted to a normal training week, so one ultra or a
24-hour day cannot flatten a year of training. Bars above the axis are drawn
clipped and marked with a grey triangle; hover shows the real value. The
42/182-day averages are included when choosing the axis, the 7-day average is
not, so a single spike can briefly leave the top instead of stretching the
whole chart. Every chart draws a thin vertical guide at the nearest day and
a horizontal guide that follows the cursor, so a value can be read off either
axis; in a stacked chart (time, recovery, subT) one vertical line follows the
hover across every panel, not just the one under the pointer. That guide is a
positioned overlay, so moving it does not redraw the chart. Every series
the unified hover can show is named: planned segments by
zone (`Z4 planned`), projections under the line they extend, and subT session
markers by category. An unnamed trace would surface as `trace N`, which says
nothing about the series, so range sticks and halos skip the hover instead.

Every page carries a GitHub link to the source repository in the top-right
corner. Generation builds a temporary directory and atomically swaps it into
place.
It refuses to replace a non-empty directory unless it is a previous
dashboard (marked with `.hobbyjogging-dashboard`).

The data-health banner is one status line: hidden review activities and the
number of missing-data checks, with a “Details → Data Health” link. The Data
Health tab carries the full per-check counts and the open review queue itself
(severity, category, detail, the item's activity and any review candidates,
date) through `DataSource.review_items(status="open")`. A run without an
average HR is reported by the HR check rather than the HR zone check, so the
two counts do not double-report.

## Synthetic demo database

`demo-db` writes a complete, deterministic training database with an
invented athlete who follows a four-year story: four weeks of continuous
running and a first 5k, a rest week, a classical build to 10k and half
marathon, a 10-day injury and a careful return, a first marathon, six
boom-and-bust weeks, then a threshold-focused Norwegian singles block with
double-threshold days. Thirteen races, intervals, a fartlek, zone times,
wellness, planned workouts, two future races and four shoes; the last three
races carry official results with distinct race titles, overall and age-group
placements. One fitness curve (5k pace plus an endurance factor per distance)
drives every race time, training pace and the Garmin VO2max value, so they
stay in line while still moving: easy and long runs stay in zones 1–2,
workouts carry the hard zones, the Garmin VO2max estimate only updates on a
quality or long run (held on a 0.1 grid in between, and absent on rides), and
the 16-week future plan mirrors the last four complete weeks. It never reads
the canonical database or any personal data.

    python -m hobbyjogging_report demo-db --out build/demo.db

    # optional: smaller/larger, reproducible seed, fixed build date,
    # a couple of review items for screenshots, or overwrite
    python -m hobbyjogging_report demo-db --out build/demo.db \
        --months 12 --seed 7 --today 2026-11-12 \
        --with-review-items --force

`--out` is required and an existing file is refused without `--force`;
the canonical `HOBBYJOGGING_DB` is never used. The file is about 5.2 MB
and contains no raw source payloads.

Build the demo site from it with an explicit database path and the
synthetic-data badge:

    HOBBYJOGGING_DB=build/demo.db ./dashboard.sh \
        --demo-label "Synthetic demo data — not a real athlete"

`--demo-label` is opt-in and prints a banner on every page; normal
dashboard builds are unchanged.

## Data sources

Reports depend on the `DataSource` protocol from `hobbyjogging-core`. The
only adapter is `DatabaseSource`, which reads the canonical SQLite database;
raw payloads stay in `source_records`, so there is no live API path to keep
in sync with the importers.

## Reports and charts

Reads activity, wellness and planned-session data through the canonical
database `DataSource` and produces the Markdown reports and charts. A single
session or planned workout shows its time as `M:SS` (`H:MM:SS` past an hour),
including the elapsed time and zone splits; week, month and category totals
stay compact (`1h02`).

- **daily** — Yesterday's activities, today's planned workout,
  and recovery (HRV / RHR / sleep) from the last nights.
- **overview** — 7/42/182-day EWMAs for runs, cross sessions, run time,
  km, running load, and Z3+4, plus the planned weekly average for the next 14
  days, plus an Efficiency row in the same table using the trailing
  7/42/182-day weighted steady efficiency (40–75 min, no planned value), plus
  the latest effective-VO2max 7/42/182-day values. When today has no run yet
  the averages end yesterday (and the report says so), so an unfinished day
  does not drag them down.
- **weekly** — Aggregated running and cross-training stats,
  quality sessions and recovery over the last 7 days, including weighted
  steady efficiency (40–75 min) in the running block and category table.
- **monthly** — Same summary over the last 30 days.
- **yearly** — Same summary over the last 365 days.
- **all** — Daily + weekly + monthly + yearly in one report.
- **report** — A summary report for an arbitrary inclusive date range
  (`--days`, `--from`, `--to`), with the same weighted steady efficiency
  total and category column. Period reports also print a `Seasons` table
  (label, kind, dates or ongoing, days inside the range) and the illness
  days inside the range.
- **subt-report** — All subT and LT1 sessions in a range, grouped by
  short/medium/long/LT1. Shows work-block and summary tables; when run
  threshold snapshots exist, each block adds its work pace minus the
  threshold setting in effect (`Δ threshold`, positive = slower).
- **races** — Race results with separate Session and Race columns (the
  activity title and `race_results.name`; `-` when there is no official
  result), overall and age-group placement (`3rd/340`; the field size only
  when known), and no HR or load columns. A distance or time without an
  official pair is italicised, with a note below the table; personal bests
  use the same marking. Buckets are 5k, 10k, HM, M, trail and other with
  short-course tolerance. The report carries upcoming races (with the
  current predicted finish and `/km` pace), the results and PB tables, and a
  prediction block. When at least six prior road races and one short plus one
  long race exist, the report prints a trial race prediction:
  `time = 10k anchor × (distance / 10k)^exponent`, with a time-weighted
  exponent (547/730/1095-day kernel) and the best-to-last 10k anchor band,
  for 5k/7k/10k/HM/M and a 60-minute distance target with the predicted
  time, pace, range, all-time PB and Daniels VDOT (`predicted / PB`). The PB
  table carries its own VDOT
  column; only 5k/10k/HM/M get a PB VDOT, while Trail and Other show `-`.
  Trail, ultra, relay and hill races are excluded; unknown elevation is
  kept. With less history the report falls back to the incumbent Riegel
  estimate and equivalent times: a road-only exponent fit, a reference race
  (the newest road 10k, else the newest road race) and predictions at 5k,
  7k, 10k, 15k, HM, 30k and the marathon, each with the predicted and PB
  pace. `--execution-adjusted` adds an execution-adjusted HM/M prediction
  block beside the actual one (75 % positive half-split closure, GAP or
  half-weight gain, 0.27 %/°C above 15 °C); 5k/10k stay actual. The
  Performance tab shows both models. The official race result supplies the
  distance and time when it has both, so the
  bucket, PB, fit and tables all rank the same values; the
  measured activity is the fallback. Standard-distance PBs require an
  effective distance within 2% of the standard, so a short measured course
  cannot win the 5k PB unless its official distance is 5k; Trail and Other
  are labelled raw, keep the fastest raw time, and get no PB progression
  line. Filter with `--bucket 5k|10k|HM|M|Trail|Other`, `--year YYYY` (or
  `--from`/`--to`), and `--limit N` for the latest results, e.g.
  `./reports.sh races --bucket 10k --year 2026 --limit 10` or
  `./reports.sh races --execution-adjusted`. Filters scope
  the results and PB tables; a date filter also scopes upcoming races,
  while `--bucket` and `--limit` leave them unfiltered.
- **race <activity-id>** — One race-day report: the official race title,
  distance, time and placement when the race result has them (measured
  values in parentheses when they differ, or `(measured)` when there is no
  official pair), then splits, first/second-half pace, planned-vs-actual
  zones and duration/distance when a race event exists on the same date.
- **streaks** — The current running streak (days, span, km, time, and
  whether today is already run) and the numbered longest streaks (1 is the
  best) with the same fields, cut by `--limit N` (default 10). A streak day
  needs one run of at least 10 minutes; a rest day ends the streak and a ride
  never extends it, so cross-training cannot hold a running streak. All
  history from the first activity is used, review-excluded runs do not count,
  and a run later today is not reported as a missed day. The current streak
  is always a table row, bold with `?` for its open end; when it falls below
  `--limit` it follows an ellipsis row and keeps its true rank, so the gap in
  the numbering is visible. The Analysis card uses the same rows and
  selection logic with five longest (the CLI defaults to ten) and the same
  totals.
- **marathon-builds** — The last N calendar weeks (default 18) of training
  before each marathon, one column per build, so builds compare side by side.
  Each cell is volume (km) · time · fast (Z3+Z4) · quality sessions; a Total
  row sums what is shown. Columns run from the newest build (the planned one
  when it exists) to the oldest. The next planned marathon adds a column
  whose future weeks come from the event calendar and are marked `*`, with
  actual values for weeks that have already started; the week containing
  today adds its remaining planned runs to the values already logged.
  `--weeks N` changes the window.
- **marathon-build** — One build, selected by its race date: the same four
  values per week in an Actual and a Planned column, a Total row, then the
  key long-run and quality sessions. This is the Markdown form of a build
  detail page.
- **sickness** — Illness episodes in a range (default the last 365 days):
  episode count, illness days and their share of the range, the longest and
  current (or last) episode, and a newest-first table of each episode with
  the sessions, time and load done inside it. Illness days are shaded, never
  excluded from the aggregates.
- **equipment** — Gear mileage and use from `equipment` →
  `activity_equipment` → activities: sessions, km, km/month, last used,
  target/wear and retirement candidates, split into shoes, bikes and other
  sections, plus a recording-device table with active periods and activity
  counts and the same device labels as the Gear tab. The chart keeps the
  same categories in one panel each with its own km axis; the summary keeps
  the overall and per-category counts. Shoes without `target_distance_m`
  use an 800 km default.
  `equipment <item>` (an id or a name substring, ambiguity refused) prints one
  item's page as Markdown: the same totals, a monthly/cumulative mileage
  table, its activities and the co-used gear.
- **elevation** — Stored climb coverage over every run, trail suggestions
  (runs at least 40 m/km that are not `trail_run`, newest first) and run
  routes ranked by climb per km (at least three measured sessions), all
  history. The dashboard Analysis tab renders the same three blocks; the
  card and the report share `climb_summary`, `trail_suggestions` and
  `route_difficulty`. A missing stored gain produces no evidence, and a
  route average leaves those sessions out.
- **health** — The Data Health tab's numbers as Markdown: activity count,
  open review items, hidden/flagged activities, missing load/pace and HR
  zones/HR/distance, the review queue (with candidate names when the item has
  no activity) and per-year ambient-weather and max-HR coverage. Covers all
  history, like the tab.
- **recovery-report** — HRV, resting HR, and sleep with simple 7/42/182-day
  moving averages ending today, plus the robust 365-day baseline used by the
  recovery chart bands, and the last four nights' values in the same layout
  as the daily report. Missing days are skipped. A weight row appears once
  weight is stored; it has no baseline because weight is descriptive.
- **subt-ewma-report** — 7/42/182-day EWMAs of the work-interval pace,
  session heart rate, and efficiency (m/excess beat) for short, medium,
  long, and LT1, ending today.
- **planned** — Upcoming planned workouts starting tomorrow, as a compact
  key-facts table (date, weekday, workout, sport, distance, time, planned
  Z3+4 time, load); ends with weekly-average total time and Z3+4 time.
  Next 28 days by default.
- **event <id|date>** — One planned session as the dashboard's event page:
  date, sport, planned time, distance and load, methods, targets, the planned
  zone distribution, the description block and the plan-vs-actual table when
  a matching activity exists. A date may carry several sessions and prints
  each; matching is by date and sport, and review-excluded activities are
  skipped unless `--include-review` is given.
- **session [date|id|last]** — Detailed report for one session, chosen by
  date, activity id, or `last` (the default): category, workout methods and
  targets, tags, VO2max (qualified with the sport on a non-run, because
  Garmin keeps one estimate per sport), review status and open items, totals
  including moving and elapsed time, elevation, average and max HR,
  efficiency (m/excess beat), zones, description, the day's planned workout
  and wellness, a field-provenance block (owner source, value and any open
  disagreement after the metrics), one raw segment table (typed intervals
  when there is more than one, otherwise the measured test splits with their
  block total, otherwise device laps when there is more than one), subT/LT1
  work reps, Intervals/Garmin Connect links and the social
  lines (Strava and other sources) when they exist.
- **corrections [--days N|--from DATE|--to DATE] [--format markdown|csv|json]**
  — Read-only source-side checklist from open `field_conflict` items, grouped
  by the platform whose value disagrees: date, activity, field, canonical value
  and owner, that source's value, cause, suggested action and a deep link
  (Intervals, Garmin or Strava when known), plus the open quality findings that
  carry a source. With no range it covers every open item. `markdown` is the
  default; `csv` and `json` are flat checklists.
- **debug** — Dump raw API data (activities, wellness, events,
  intervals).
- **overview-chart** — the main training chart (`./charts.sh overview`):
  daily running minutes, stacked hard (Z3+Z4) / easy (Z1+Z2) / unzoned,
  with hard and total 7/42/182-day EWMAs and hatched planned days, plus the
  effective VO2max 42-day (black) and 182-day (grey) lines on a second axis
  on the right. Long days above the axis are marked and clipped.
- **volume** — Weekly running volume chart with 182/42/7-day
  distance averages and the planned weekly distance; last 90 days by
  default. Bigger weeks above the axis are marked and clipped.
- **load** — Weekly load bars stacked as running and cross load (the sum of
  each Monday-to-Sunday week), with 182-day base, 42-day fitness and 7-day
  fatigue exponentially weighted averages of **running** load only, scaled to
  load per week. Cross load stays as context and does not feed the averages;
  the lab found no positive transfer to running fitness. Planned running and
  cross load stack on the current week, and the three session-RPE EWMAs sit
  on a right-hand axis (RPE carries the last rated value between sessions).
  The RPE axis is scaled to the RPE series (minimum 6), not to the load axis,
  so the overlay always fits.
- **time** — Weekly running time stacked by pace zone (Z1 on top, higher zones
  at the bottom; Z1/Z2 in blues and Z3/Z4 in reds), with 182/42/7-day time
  averages, a share-of-week panel, a per-zone EWMA panel, and planned weekly
  time including planned pace zone distributions. An activity's zone times
  are normalized through the config they were measured against, so 5/7-zone
  eras map into the four displayed zones instead of folding every high zone
  into Z4. Bigger weeks above the axis are marked and clipped.
- **recovery** — HRV, resting HR, and sleep trends with a rolling
  calendar-day average and planned-workout markers. Readiness bands shade
  the background using a robust 365-day baseline computed at the end of the
  displayed range: the centre is the median and the spread is 1.4826 × MAD.
  HRV is green at/above the centre, amber down to one spread below, red
  below; resting HR mirrored; sleep is absolute (green 7–9 h, amber 6–7 h
  or 9–10 h, red outside). A one-year window is deliberate: a short window
  becomes a long illness (March 2026 read RHR 58 green), while in a stable
  period its tiny SD makes a 2 bpm rise red instead of amber.
- **subt** — subT and LT1 work intervals over the last 365 days by
  default, with pace, average HR, and efficiency (m/excess beat) as three
  stacked panels sharing a date axis. Dots are color-coded by rep length
  (short/medium/long) or LT1; pace ranges show fastest–slowest, HR ranges
  show average–max, and the efficiency panel shows each session's worst–best
  work rep. The pace/HR lines are 42-day EWMAs and the efficiency average is a
  42-day *weighted* mean (sum(distance)/sum(excess beats)); the worst and best
  reps are shown as the range only, because trends for them overloaded the
  panel. The pace axis is fixed at 4:20–3:15 min/km (faster up), HR at
  140–180 bpm, and efficiency follows the bulk (the top and bottom 5 % are
  rounded away) so one extreme rep cannot flatten the panel; the hover keeps
  the full values.
- **equipment / devices** — the Gear tab's two charts for all history:
  mileage in one panel per gear category, and the recording-device timeline.
  `equipment --item NAME` draws one item's monthly bars, cumulative line and
  target instead.
- **weight** — the body-weight card over the recovery window (`--days` /
  `--from` / `--to`, default 730 days): points, the 7-day mean, no readiness
  bands, and gaps left as gaps.
- **threshold** — the run LTHR/max-HR/threshold-pace steps with actual and
  execution-adjusted road race paces (trail results are skipped) and, for
  each race, the 60 min pace derived from it by Riegel scaling (open
  circles, exponent 1.06), for all history.
- **races / pb** — the Performance tab's log-log race chart with actual and
  adjusted model lines, bands and corrected race points (falling back to
  the Riegel fit; trail races are excluded and actual results draw on top),
  and the PB progression chart in pace with actual and adjusted midpoint
  lines and bands per bucket and faint corrected-race dots.
  Both use the official distance/time when the race result supplies both,
  and their hover shows the official race title when it differs from the
  activity title.
- **builds** — the Builds tab's cumulative mileage, time or Z3+Z4 comparison,
  one line per marathon build over the shared T-17 … T-0 weeks; planned weeks
  are dashed open markers, and newer lines draw on top. `--metric time|fast`
  switches the metric, and `--build DATE` draws one build's weekly volume
  against its plan instead.
- **compare-vo2max / compare-pace-hr** — the Compare tab's raw VO2max by year
  and the year-coloured pace/HR scatter.
- **vo2max** — the Performance tab's VO2max methods chart from 2023: the
  effective estimate (all runs) as 42- and 182-day EWMAs, Runalyze's stored
  values as the same pair of EWMAs, raw Garmin readings per recording device
  (the latest device adds its 42- and 182-day lines), and official race VDOT.
- **pace-hr** — Scatter of average speed vs average heart rate, one point
  per run, for aerobic-efficiency analysis. The x axis is linear speed
  (m/s) labelled in min/km ticks; the point colour runs from blue (oldest)
  to red (newest) with a shared year colour bar. Each run category gets its
  own fixed marker symbol (easy ○, recovery ◇, intervals □, long run △,
  race ★, tempo +, fartlek ⬟, race support ▽, other ×) so the aerobic cloud
  does not mix protocols, and the legend/annotation spells out the key. A
  least-squares line is fitted to the older and newer half of the runs
  (parameters on the chart and printed by the CLI). Each half also gets a
  dashed efficiency line, `HR = RHR + v·60/E`, where `E` is that half's
  weighted efficiency over steady runs in the 40–75 min band
  (`Σdistance / Σexcess beats`, in **m/excess beat**) and `RHR` is its median
  resting-HR baseline; the label shows both values and the band. The scatter
  keeps every run, but the steady-band points that feed those dashed lines
  carry a dark outline, and the chart note says so. The compare page keeps
  the same fixed per-year colours and uses the same category symbols per
  point.
- **compare** — One EWMA line per calendar year over a fixed Jan–Dec axis;
  `--metric volume|time|fast|fast_share|load|runs|efficiency` and `--window N`
  (default
  182) choose the metric and smoothing. Each year keeps one fixed colour
  across the compare charts, regardless of the data range. Volume is in
  km/week, time in hours/week, fast in Z3+Z4 hours/week and fast_share is the
  smoothed Z3+Z4 hours divided by smoothed total running hours, in percent,
  matching the
  dedicated charts. Volume, time and fast also draw dashed projection lines
  for the current and future years: actual values through today, then the
  planned events; the fast projection uses only events that carry zone
  times. If today has no run yet, today's planned value is used. The textual
  year/month comparison reports include the period average Garmin VO2max
  for each period. The EWMA is computed over the whole history, so
  each year starts on the previous year's closing value. Only the five most
  recent years are visible by default; older years stay in the legend and can
  be enabled there. The current year is partial and marks today. `compare
  weeks` renders the weekly table used on Overview: future weeks come from
  the event calendar and the current week puts its expected total (done plus
  the remaining plan) in brackets after each actual value. The month and year
  tables use the same rule; extend their range with `--to` to show future
  planned periods.
- **classify** — Print the workout category for each activity over
  the last N days (default 30).
- **activities** — Table of recent activities (default: last 20), with
  selectable columns.

## Setup

Install dependencies:

    uv sync

Create environment (`.env`):

    export HOBBYJOGGING_DB=<your/path/databasefile.db>
    export HOBBYJOGGING_DASHBOARD_DIR=<your/path/dashboard-parent>

The dashboard is written to
`$HOBBYJOGGING_DASHBOARD_DIR/dashboard` when that variable is set, and to
`data/dashboard` otherwise.

Run:

    uv run --env-file .env python -m hobbyjogging_report daily
    uv run --env-file .env python -m hobbyjogging_report overview
    uv run --env-file .env python -m hobbyjogging_report weekly
    uv run --env-file .env python -m hobbyjogging_report monthly
    uv run --env-file .env python -m hobbyjogging_report yearly
    uv run --env-file .env python -m hobbyjogging_report all
    uv run --env-file .env python -m hobbyjogging_report dashboard
    uv run --env-file .env python -m hobbyjogging_report report --days 90
    uv run --env-file .env python -m hobbyjogging_report subt-report --days 90
    uv run --env-file .env python -m hobbyjogging_report planned
    uv run --env-file .env python -m hobbyjogging_report activities --limit 20
    uv run --env-file .env python -m hobbyjogging_report session
    uv run --env-file .env python -m hobbyjogging_report session 2026-02-22
    uv run --env-file .env python -m hobbyjogging_report session 7a2bf884-2b25-585f-8430-530749f80afa
    uv run --env-file .env python -m hobbyjogging_report corrections --days 90
    uv run --env-file .env python -m hobbyjogging_report corrections --format csv
    uv run --env-file .env python -m hobbyjogging_report debug
    uv run --env-file .env python -m hobbyjogging_report volume [output.png]
    uv run --env-file .env python -m hobbyjogging_report overview-chart [output.png]
    uv run --env-file .env python -m hobbyjogging_report load [output.png]
    uv run --env-file .env python -m hobbyjogging_report time [output.png]
    uv run --env-file .env python -m hobbyjogging_report recovery [output.png]
    uv run --env-file .env python -m hobbyjogging_report subt [output.png]
    uv run --env-file .env python -m hobbyjogging_report vo2max [output.png]
    uv run --env-file .env python -m hobbyjogging_report classify [days]

Every command supports `--help`, for example:

    uv run --env-file .env python -m hobbyjogging_report time --help
    ./charts.sh time --help
    ./reports.sh session --help

### Quick reports

`reports.sh` wraps the long `uv run` command, copies the generated
Markdown to the clipboard with `wl-copy`, and renders headings, lists
and tables for the terminal:

    ./reports.sh                 # daily
    ./reports.sh daily
    ./reports.sh overview
    ./reports.sh monthly
    ./reports.sh report --days 90
    ./reports.sh report --from 2026-01-01 --to 2026-03-31
    ./reports.sh subt-report --days 90
    ./reports.sh marathon-builds
    ./reports.sh marathon-builds --weeks 12
    ./reports.sh planned
    ./reports.sh planned --days 56
    ./reports.sh event 2026-11-10
    ./reports.sh elevation
    ./reports.sh session 2026-10-22
    ./reports.sh session 7a2bf884-2b25-585f-8430-530749f80afa
    ./reports.sh session last
    ./reports.sh corrections --days 90
    NO_PRETTY=1 ./reports.sh corrections --format csv

The static dashboard has its own wrapper:

    ./dashboard.sh
    ./dashboard.sh --days 30 --activities 100
    ./dashboard.sh --no-open

`dashboard.sh` also opens the generated `index.html` in the browser. Use
`--no-open` or `NO_OPEN=1` to skip that.

The clipboard receives the original Markdown before terminal
formatting, so pasting gives clean Markdown. Use `NO_COPY=1` to skip
the clipboard, `NO_COLOR=1` to disable ANSI colours, or `NO_PRETTY=1`
to print raw Markdown.

When stdout is a terminal, the direct CLI also displays reports with
the same formatting. Redirected or piped output remains raw Markdown.

## Charts

Every chart is a plotly figure from the same shared layer the dashboard embeds,
so a PNG and a dashboard panel always show the same thing.

### Quick charts

`charts.sh` wraps the chart commands and prints the generated file path:

    ./charts.sh                          # weekly volume, last 90 days
    ./charts.sh overview
    ./charts.sh overview --chart-days 90 --future-days 21
    ./charts.sh volume --days 90
    ./charts.sh volume --output dist.png
    ./charts.sh volume --planned-days 0
    ./charts.sh load --days 180
    ./charts.sh load --base-days 182 --fitness-days 42 --fatigue-days 7
    ./charts.sh time --days 90
    ./charts.sh time --zones 4 --zone-window base
    ./charts.sh recovery --days 90
    ./charts.sh subt --days 365
    ./charts.sh subt --output subt.png
    ./charts.sh subt --from 2026-01-01 --to 2026-06-30 --output subt.png
    ./charts.sh vo2max
    ./charts.sh builds
    ./charts.sh builds --metric time
    ./charts.sh builds --build 2027-04-11

Charts accept the same `--days` / `--from` / `--to` / `--output` options
as the direct CLI. The all-history cards (`equipment`, `devices`, `threshold`,
`races`, `pb`, `builds`, `vo2max`, `compare-vo2max`, `compare-pace-hr`) take
only an output path.

### Load chart

`load` shows weekly load bars stacked as running and cross load, plus three
exponentially weighted averages of **running** load, all in load per week:

- **Base (182d)** — long-term training base
- **Fitness (42d)** — medium-term fitness
- **Fatigue (7d)** — short-term fatigue

The averages use time-constant EWMA (`alpha = 1 - exp(-1 / days)`) and are
computed from running load with history before the displayed range and scaled
by seven to per-week units. Cross load is drawn as context but excluded from
the averages, following the lab's cross-training load transfer result (the
best transfer factor is zero). Planned running and cross load continue the
averages into the future as dashed lines and stack on the current week's
actual bars as faded, hatched bars. Change the horizons with `--base-days`,
`--fitness-days`, and `--fatigue-days`.

Activities without `training_load` are treated as zero load and get a note.
The database currently only has load data from late 2025, so the 182-day
line will still be warming up in earlier charts.

The `volume` chart applies the same three windows to daily running
distance and scales them to weekly equivalents, so volume and its trends
share one `km / week` axis. Volume bars are Monday–Sunday weeks.

### Time chart

`time` shows weekly running time in hours as Monday–Sunday bars,
stacked by pace zone. It uses running activities only and defaults to
four zones (`Z1`–`Z4`).

The top panel overlays the 182/42/7-day averages of total running time,
scaled to weekly hours. The lower panel stacks the pace-zone EWMAs for the
selected `--zone-window` (`base`, `fitness`, or `fatigue`; default
`fitness` / 42 days), also in weekly hours. Its boundary lines are
cumulative: `Z4`, `Z3+Z4`, `Z2+Z3+Z4`, then all zones.

Planned running workouts that carry a pace zone distribution are drawn as
hatched stacked bars over the actual week. Zones beyond `--zones` fold
into the last displayed zone, and `SS` buckets are ignored. Planned zones
of other kinds (HR or power) are ignored so the stack matches the actual
pace zones. Weeks whose planned workouts have no pace zones keep the
dashed total-time outline. The lower EWMA panel continues through planned
pace zones as dashed projections, using planned daily zone time and
treating unplanned days as rest.

    ./charts.sh time
    ./charts.sh time --days 90
    ./charts.sh time --zones 4 --zone-window base
    ./charts.sh time --base-days 182 --fitness-days 42 --fatigue-days 7

Time outside recorded pace zones is shown as an `Unzoned` segment, so each
bar still totals the recorded running time. Weekly charts expand the
requested range to whole Monday–Sunday weeks.

### Recovery chart

`recovery` shows HRV, resting HR, and sleep as three panels sharing a
date axis:

- daily values as points,
- a calendar-day rolling average (default 7 days).

    ./charts.sh recovery
    ./charts.sh recovery --days 90
    ./charts.sh recovery --window 14

Missing values are skipped rather than treated as zero, so a gap in the
wellness data does not pull an average down.

### Weight chart

`weight` plots body weight over every stored day:

- measurements as points,
- the 7-day calendar mean as a line,
- a gap wherever none of the trailing seven days has a measurement.

There are no readiness bands and no shared scale with the recovery panels;
weight is descriptive. The recovery tab shows the same chart for all stored
time, so a long gap between measurement periods stays visible.

    ./charts.sh weight

### VO2max chart

`vo2max` compares every VO2max method rather than plotting Garmin's stored
estimate alone, and it starts in 2023. The primary series is the lab's
effective estimate, the ACSM running oxygen cost divided by the heart-rate
fraction:

    VO2max = (3.5 + 0.2 * speed_m_min) / (avg_hr / max_hr)

`max_hr` is the running max HR from the latest `athlete_thresholds` snapshot
on or before the run's day (the earliest snapshot covers days before it).
A run is dropped when it has no average HR or duration, when its speed falls
outside 1.5–6.0 m/s, or when the HR fraction falls outside 0.5–0.95.

Same-day runs are averaged, and days without a value carry the last one
forward, so the 42- and 182-day EWMAs (`alpha = 1 - exp(-1 / days)`) describe
each metric's standing value. The chart keeps 910 days (five long windows) of
history before the first plotted run.

Three methods are drawn, each as a 42-day solid and a 182-day dash-dot EWMA:

- **Estimate** — the effective estimate over all runs, in green.
- **Runalyze** — Runalyze's stored effective VO2max, in grey. It stores the
  value with an internal 0.93 correction already applied, so it is not
  divided again.
- **Garmin Enduro** — the raw readings as one marker series per recording
  device (a stored device name wins, else manufacturer + product, so the FIT
  and provider shapes read alike); the latest device (the Enduro) also
  carries its 42-day (dotted) and 182-day lines. An earlier watch keeps its
  raw markers only, and a device with no readings after 2023 is left out.

Official road-race results add Daniels' VDOT as red stars. Garmin readings
and Runalyze values are comparison series and never feed the estimate.
Individual readings are not reliably comparable across devices or formulas;
the EWMAs are the point.

    ./charts.sh vo2max
    ./charts.sh vo2max vo2max.png

### Planned workouts

The volume, load, time, and recovery charts include planned workouts.
Unless `--to` is given, they extend the right edge of the chart by
`--planned-days N` (default 28); `--planned-days 0` disables the
extension.

- **volume** — planned running distance per Monday–Sunday week, as a
  dashed target line.
- **time** — planned running time per week, as an outlined bar over the
  actual pace-zone stack. Planned pace zone distributions, when
  available, are drawn as hatched stacked bars; other planned events
  keep the total-time outline.
- **load** — planned load per day for all sports, as outlined daily
  bars.
- **recovery** — one tick per planned workout along the bottom of the
  sleep panel.

Events without a sport type (illness or travel notes) are ignored.
The volume chart also skips planned events without a distance.

The 182/42/7-day EWMA lines continue through the planned days as dashed
segments, using planned daily distance, time, or load and treating
unplanned days as rest. The time chart's weekly pace-zone stack and its
pace-zone EWMA panel include planned pace zones; the recovery averages
stay actual-only.

## Session detail

`session` renders one detailed activity report at a time:

    ./reports.sh session                 # most recent session
    ./reports.sh session last            # same
    ./reports.sh session 2026-10-22      # all sessions on that day
    ./reports.sh session <activity-id>   # one exact activity

The report includes the activity id and date, category, review status,
duration/moving/elapsed time, distance, elevation (up, down and climb per
km) and pace, average/max HR,
stored session metrics (cadence, stride, power, calories, training effect,
GAP and altitude), a coarse lap-gain GAP when the device stored none, and
running dynamics (vertical oscillation, stance time and
balance, vertical ratio, respiration), sub-sport when it is meaningful,
load/RPE/feel/intensity, efficiency, tags, VO2max, equipment, device and
route when known, social lines such as
`Strava: title (link)` (a description is used only when the row has no
title), pace and HR zones, a fenced description
block, the day's planned workout and wellness, one raw segment table, and the
subT/LT1 work-rep summary when applicable. The bullets are grouped under
Session, Workout, Recording, Result and Links headings.
The segment table shows typed intervals when there is more than one;
otherwise it shows the measured test splits with their block total; otherwise
it falls back to device laps when there is more than one. A single segment on
either side is skipped because it only restates the activity. Open review
items for the session are listed with their severity and detail.

Id lookup scans recent history and expands up to about 20 years. If an
activity is hidden by an open import review item, add `--include-review`.

## Planned workouts report

`planned` always starts tomorrow, even if `--from` is today or in the past.
The table lists the planned sessions and ends with a summary:

- total planned time per 7 days;
- planned Z3+4 time per 7 days.

Both are averaged over the report range; a range shorter or longer than a
week is scaled to a weekly rate.

## subT report

`subt-report` collects subT and LT1 sessions in a range and groups their work
into short, medium, long, and LT1 tables:

    ./reports.sh subt-report                 # last 90 days
    ./reports.sh subt-report --days 365
    ./reports.sh subt-report --from 2026-01-01 --to 2026-06-30

Selection prefers the stored workout targets — `lt1` → LT1,
`subthreshold` → subT — and falls back to the session name when neither is
stored (`fartlek` always stays out). That keeps a nameless Runalyze-only log
working. A row is one work block: all same-category reps in a session are
merged. A session with work in several categories therefore appears in each
relevant group; blocks whose reps were inferred from device laps are marked
`(derived)`. A derived set without a group id is inferred from consecutive
work reps with the same duration and pace target; a duration or target change,
or a recovery over ten minutes, starts a new set. An explicit group id always
wins. LT1 sessions always go to the LT1 group, and sessions without
usable work reps are omitted.

## subT EWMA report

`subt-ewma-report` smooths each category's work pace, session heart rate,
and efficiency over the last 7, 42, and 182 days:

    ./reports.sh subt-ewma-report

```
| Category | 7-day EWMA | 42-day EWMA | 182-day EWMA |
|---|---:|---:|---:|
| Short | 3:28/km | 3:29/km | 3:33/km |
| Medium | 3:38/km | 3:36/km | 3:41/km |
| Long | 3:43/km | 3:45/km | 3:47/km |
| LT1 | 3:48/km | 3:51/km | 3:58/km |
```

A second table repeats the shape for average heart rate, and a third for
efficiency (sum(distance) / sum(excess beats)). Days between sessions keep
the last measured value, so the tables describe the standing level of each
category. The report also tops the NSA dashboard tab.

The report starts with a summary table (sessions, reps, weekly work time
and distance, weighted pace, average/max HR) and then shows one table
per non-empty category. Work pace, fastest/slowest rep pace, and HR are
derived from the same work reps used by the classification and charts.

## Marathon builds

`marathon-builds` puts the same training window in front of every marathon
so the builds compare column by column:

    ./reports.sh marathon-builds
    ./reports.sh marathon-builds --weeks 12

The window is N calendar weeks (default 18) ending with the race week, so
the rows run `T-17` … `T-0` and the weeks are aligned to each race rather
than to today. Each cell holds four numbers:

| part | meaning |
|---|---|
| volume | running km in the week |
| time | running time in the week |
| fast | time in Z3+Z4, the hard running |
| quality | quality sessions, race support/warm-ups excluded |

The next planned marathon is added as a column of its own. Its weeks that
have already started show actual values; future weeks with a plan use the
event calendar and carry a `*`. The current week keeps its logged values and
adds the remaining planned runs — today included until a matching activity
is logged — so it is marked `*` as well. The Total row
sums the values shown, so a column with any planned values is itself marked
`*`. Columns are ordered newest first, with the planned build leading. A
marathon is any race
in the `M` bucket (40–44.5 km); an upcoming race is the next event of that
distance.

`marathon-build <date>` renders one build on its own: the same four values
in an Actual and a Planned column, the Total row, and the key long-run and
quality sessions. `./charts.sh builds` compares the cumulative totals of all
builds over the shared weeks (mileage, or `--metric time`), while
`--build <date>` draws one build's weekly volume against its plan.

## Efficiency (m/excess beat)

Metres per heartbeat above resting:
`distance_m / ((avg_hr - resting_hr) × duration_min)`. The definition, the
365-day resting baseline, the validation numbers and the caveats live in the
[metric card](https://github.com/markuswess/hobbyjogging/blob/main/docs/METRICS.md#efficiency-mexcess-beat).

Which runs feed which number:

- Session report, daily compact line, `eff` activities column: one raw
  per-activity value, no duration band.
- Period/category, overview and compare aggregates: steady non-quality runs
  from 40–75 min, with the band printed next to the number. The 40-minute
  floor includes short easy runs; the duration term makes one read about
  1.5 % lower than a 60-minute run, and printing the band keeps that bias
  visible.
- Pace/HR chart: every run in the scatter; only the dashed efficiency lines
  use steady 40–75 min runs, whose points carry a dark outline.
- subT chart and summary tables: work-rep efficiency, not steady runs.

Aggregates are always `Σdistance / Σexcess beats`, never the mean of
per-sample ratios. Resting HR starts in Sep 2022 in the current database, so
older years have no measured baseline and are left out of the compare
efficiency chart. The session report and the `eff` column still show a value
for those older runs by back-filling the earliest baseline, marked
`(estimated baseline)`; the trend aggregates never use that estimate. An
athlete with no resting HR at all gets the documented 55 bpm fallback,
also marked estimated, and the aggregates stay measured-only.

## Activities table

`activities` lists recent activities as a Markdown table.

    ./reports.sh activities                          # last 20 activities
    ./reports.sh activities --limit 50               # last 50
    ./reports.sh activities --days 30                # everything in the last 30 days
    ./reports.sh activities --days 90 --limit 10     # newest 10 from the last 90 days
    ./reports.sh activities --add id,category        # defaults plus id and category
    ./reports.sh activities --columns date,name,distance

Without a date range, the table covers the most recent activities up to
`--limit` (default 20). With a range, every activity in the range is shown,
capped by `--limit` if given. Rows are newest first.

Default columns: date, sport, name, duration, distance, pace, avg HR,
load, RPE, feel, methods, targets. `--columns` replaces them (in the order
given); `--add` appends. Available columns: id, date, started (UTC), sport,
name, duration, elapsed, distance, pace, avg_hr, load, rpe, feel, intensity,
category, methods, targets, eff (m/excess beat). The category is only computed when requested,
and uses intervals for subT/LT1 sessions (stored target first, name as the
fallback). Methods and targets are the
canonical set tokens with their display labels.

## Date ranges

`report`, `subt-report`, `volume`, `load`, `time`, `recovery`,
`subt`, `classify` and `activities` accept:

    --days N              look back N days from today
    --from YYYY-MM-DD     start date (inclusive)
    --to YYYY-MM-DD       end date (inclusive)

`planned` uses the same options but looks forward:

    --days N              next N days from today (default 28)
    --from YYYY-MM-DD     start date (inclusive)
    --to YYYY-MM-DD       end date (inclusive)

The chart commands also accept:

    --output FILE         chart output path

Examples:

    uv run --env-file .env python -m hobbyjogging_report report --days 90
    uv run --env-file .env python -m hobbyjogging_report report --from 2026-01-01 --to 2026-03-31
    uv run --env-file .env python -m hobbyjogging_report classify --days 90
    uv run --env-file .env python -m hobbyjogging_report classify --from 2026-01-01 --to 2026-03-31
    uv run --env-file .env python -m hobbyjogging_report subt --from 2026-02-01
    uv run --env-file .env python -m hobbyjogging_report subt --to 2026-06-30 --days 120 --output subt.png
    uv run --env-file .env python -m hobbyjogging_report planned
    uv run --env-file .env python -m hobbyjogging_report planned --days 56
    uv run --env-file .env python -m hobbyjogging_report planned --to 2026-12-31

Rules:

- `--from` and `--to` together select exactly that inclusive range.
- `--from` alone runs from that date through today.
- `--to` alone counts back `--days` (or the command default) from that date.
- With neither, count back `--days` (or the command default) from today.
- `planned` looks forward instead: `--from` alone runs `--days` from
  that date, `--to` alone runs from today through that date, and with
  neither it lists the next `--days` days (default 28).
- The old forms still work: `classify 30` and `subt out.png`.
  An explicit `--days` / `--output` wins when both are supplied.
- The fixed presets (`daily`, `weekly`, `monthly`, `yearly`, `all`)
  keep their existing windows; use `report` for a custom range.
  `report` defaults to the last 30 days when no range is given.

## Workout categories

```
quality
├── intervals
│   ├── subt-short   (avg rep <= 4:00)
│   ├── subt-medium  (avg rep 4:01-7:00)
│   ├── subt-long    (avg rep > 7:00)
│   ├── lt1
│   └── other
├── fartlek          (unstructured quality)
├── longrun          (> 90 min)
├── race
├── race-support     (warmup / cooldown)
└── tempo            (continuous + threshold; there is no `tempo` method)
non-quality
├── easy
└── recovery
cross-training
unknown
```

The heuristic lives in `hobbyjogging_core.classify`; its module docstring is
the reference. It prefers the stored method/target sets and falls back to
name, RPE and intensity when an activity is unclassified.

Reports add two things on top: weekly, monthly and yearly reports include a
**category breakdown** (sessions, time, load and share per category), and subT
sessions are refined by rep length when interval data is available.

## Feel ratings

Intervals.icu's 1–5 feel rating is shown alongside RPE in the daily
and session reports (`- Feel: 2 (Good)`). Weekly, monthly and yearly
reports show the average feel for running and cross-training
separately. The scale is reversed compared with some watches:

| Feel | Meaning |
|---:|---|
| 1 | Strong |
| 2 | Good |
| 3 | Normal |
| 4 | Poor |
| 5 | Weak |

## Architecture

Data access and analysis are separated so the data source can be
replaced (e.g. Intervals.icu API → local database) without touching
analysis or chart code:

- `hobbyjogging_core/model.py` — source-agnostic types (`Activity`,
  `WellnessDay`, `Event`, `Interval`).
- `hobbyjogging_core/datasource.py` — the `DataSource` protocol.
- `cli.py` — shared command-line date-range and source parsing.
- `commands.py` — command registry and per-command help.
- `command_support.py` — shared review/fetch helpers for CLI handlers.
- `report_commands.py` — report command handlers.
- `chart_commands.py` — range chart command handlers.
- `history_chart_commands.py` — all-history chart command handlers.
- `recent.py` — widening-lookback search shared by session and activity
  selection.
- `sessions.py` — session selection and the detailed session report.
- `debug.py` — raw stored payload dump (reads `source_records`).
- `sources/__init__.py` — the data-source factory.
- `sources/database.py` — canonical SQLite database adapter.
- `analysis/` — pure metrics over model objects (no API, no plotting): one
  module per area (`averages`, `baseline`, `common`, `compare`, `coverage`,
  `devices`, `efficiency`, `equipment`, `load`, `pace_hr`, `planned`, `races`,
  `recovery`, `rpe`, `streaks`, `subt`, `subt_ewma`, `thresholds`, `vo2max`,
  `zones`).
- `series.py` — pure daily-series, moving-average, and EWMA helpers.
- `summary.py` — period totals, quality-session lists, and recovery averages.
- `classify.py` — category aggregation for display (`CategoryStat`,
  `category_breakdown`). The heuristic lives in
  `hobbyjogging_core.classify` and prefers the stored workout classification
  (`activity_workout_methods/targets`), falling back to name/RPE/intensity
  when an activity is unclassified.
- `charts/` — plotly chart builders shared by the CLI and dashboard, split by
  family (`volume`, `time`, `subt`, `load`, `vo2max`, `pace_hr`, `races`,
  `compare`, `recovery`, `overview`, `gear`) over shared tokens and helpers in
  `charts/common.py`. The package root re-exports every builder, so the
  import path is unchanged.
- `format.py` — model-based report formatting helpers.
- `links.py` — Intervals and Garmin Connect URLs for canonical activities.
- `mdpretty.py` — dependency-free terminal Markdown renderer.
- `daily.py`, `period_report.py`, `subt_report.py`, `subt_ewma_report.py`,
  `overview.py`, `recovery_report.py`, `race_report.py`, `sickness_report.py`,
  `streak_report.py`, `equipment_report.py`, `health_report.py` — one Markdown
  report per file, obtaining model objects through a `DataSource`.
- `activity_list.py` — the recent-activities table (selection, columns,
  rendering).

The `debug` command dumps the payloads already stored in the database.

To add a visualization: compute the metric in `analysis/` from model
objects, then plot it in the matching `charts/` family module.
