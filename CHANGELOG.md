# Changelog

One repo-level version; the four packages move together. A version answers
"which code built this database": the schema version, the registered data
tasks and the report surface are listed per release. Experiments, report
output and docs are not versioned.

Compatibility is stated as "requires schema ≥ N, migrates to M". The database
records its own `PRAGMA user_version`, migrations are forward-only, and
`migrate()` refuses a database newer than the code.

## 0.5.0 — 2026-12-14

Schema: **31**. Compatibility: requires schema ≥ 1, migrates to 31.
No new registered data tasks.

### Dashboard

- Every non-excluded activity gets a page, not only the recent table rows;
  the Activities tab adds “Browse all activities” with a year archive
  (`activities/archive.html`, `activities/<year>.html`) and every row opens
  its page.
- Clicking a single-activity point on the Analysis/Compare pace and
  heart-rate scatters, the subT markers, the race log-log chart or the PB
  progression opens that activity or race page; ctrl/cmd/middle click opens a
  new tab and stacked daily/weekly bars stay unlinked.
- A persistent per-database fragment cache (`HOBBYJOGGING_DASHBOARD_CACHE`,
  `$XDG_CACHE_HOME/hobbyjogging/dashboard`, or `--cache-dir`) keys each
  activity report on exactly the rows it reads, so a routine build re-renders
  only changed reports. `--no-cache`, `--rebuild` and `--timing` control it; a
  corrupt cache is recreated, and the demo never touches the private cache.
  Real DB: cold 14.2 s, no-change 5.6 s, one-edit 5.6 s with one miss; 4,142
  fragments, 17.8 MiB.
- Today's planned session now starts the volume/time/load/zone projections
  when today has no run, and the current-week planned bars include it, so the
  CLI and dashboard agree.

### Tooling

- `dashboard.sh --cache-dir/--no-cache/--rebuild`; `--timing` reports
  fragment hits, misses and cache size.

## 0.4.1 — 2026-12-11

Schema: **31**. Compatibility: requires schema ≥ 1, migrates to 31.
No new registered data tasks.

### Dashboard

- The Overview opens with an at-a-glance strip: done against plan for the
  current week, the week's planned sessions, and HRV and sleep averages beside
  resting HR and weight, each linked to its tab.
- A persistent tab bar, a per-tab page index with a scrollspy and a “Top”
  link, contextual links between tabs, and a header “More” menu.
- The dashboard is usable at phone width (360–420 px): the sticky header and
  index, the glance strip, the tables and the chart legends fit without
  horizontal page scroll.
- Long tables preview 10 rows behind a toggle and freeze their first column
  while scrolling sideways; the NSA subT report folds behind a summary, and
  the builds comparison shows every week row with its build columns collapsed.
- Compare gains a panel switcher that resizes its charts, weekly and per-build
  Z3+Z4 share views, pace/HR years grouped with their efficiency lines and
  vertical season labels; threshold and pace/HR stay outside the switcher.
- Analysis is split into training and trends views with one shared list, the
  race predictions are extended and VO2max moves to the analysis page.
- Each single build page adds weekly time-in-pace-zones and Z3+Z4 charts and
  the 7/42/182-day distance EWMAs; the comparison legend wraps below the plot.
- An auto/light/dark theme cycle follows `prefers-color-scheme` and is set
  before the first paint, with a muted dark palette, muted bar fills and
  themed Plotly layouts and line halos.
- Standardised chart heights, quieter hovers, highlighted current rows and
  streaks, expected totals bracketed in the week/month/year tables, a
  condensed health banner and wellness coverage in Data Health.
- The accessibility baseline: skip link, `aria-current`, focus rings and card
  labels.

### Tooling

- `charts.sh builds --metric fast`, `charts.sh weight` with the usual
  `--days/--from/--to` window, and `reports.sh compare weeks`.

## 0.4.0 — 2026-12-10

Schema: **31**. Compatibility: requires schema ≥ 1, migrates to 31.
No new registered data tasks.

### Localhost brush

- `hobbyjogging-import brush` serves the queue-first review UI on
  `127.0.0.1` with the stdlib `ThreadingHTTPServer`: category/sport/year and
  name/date filters, per-item resolve/ignore/exclude/pick/accept/link/trust/
  classify/create, and batch preview/apply with a JSON manifest.
- The item page carries the provenance dossier (owners, sources, manual
  inputs, tags, gear, race result, review items, `edit_log`) and the health
  gaps; the queue filters by status and a closed item is read-only with a
  reopen form. Reopen returns it to the queue and appends `edit_log`.
- The item page links the Garmin, Strava, Intervals and Runalyze activity
  where the source can be resolved.
- `./brush.sh start|stop|restart|status|logs` manages the server from a
  `.run` state; `doctor` reports its status.
- Every write goes through `actions.py` and appends `edit_log`; the CLI uses
  the same service and `review reopen <id>` is the parity command.

### Reports

- The Data Health tab gains a Review brush card linking to the local server;
  a build with a demo label omits it.

### Maintenance

- The Intervals importer is split into `intervals.py`,
  `intervals_common.py`, `intervals_events.py` and `intervals_gear.py`, under
  the 1,000-line budget.

## 0.3.2 — 2026-12-09

Schema: **31**. Compatibility: requires schema ≥ 1, migrates to 31.
No new registered data tasks; the rebuild now copies the child inputs.

### Reports

- The race prediction shows the actual and the execution-adjusted
  predictions side by side; the race tables gain a Daniels VDOT column for
  the predicted and the PB time (standard road distances only).
- Marathon builds get a dedicated tab with one card per build, a weekly
  actual-vs-planned chart, a cumulative comparison, the current week's plan
  and the newest build first; `reports.sh marathon-builds` keeps the same
  numbers.
- Zone times normalize through each activity's own config (5/7 zones mapped
  to the report's 4) in the time chart, zone EWMAs, overview bars, weekly
  tables, marathon build and race zones; the core now exposes the
  per-activity zone config ids.
- A documented resting HR supplies the efficiency baseline when the athlete
  has no wellness sample; it is marked `estimated` and the trend aggregates
  stay measured-only.
- The gear mileage chart gives shoes, bikes and other their own km scale; the
  session Links line shows the social title and link only; the analysis
  averages end at the last completed day when today has no run.

### Import

- Intervals activity tags and gear links are imported. Tags are a per-source
  set; gear ids resolve through the athlete gear list and link primary or
  secondary without rewriting an existing row. On the real DB: 5 tags on 2
  sessions and one gear link; a re-import wrote neither again.

### Maintenance

- The rebuild copies the activity child inputs (tags, equipment links, race
  results, routes, workout sets, intervals and laps) and diffs them against
  live, so the canonical proof also covers the child tables.

## 0.3.1 — 2026-12-07

Schema: **31**. Compatibility: requires schema ≥ 1, migrates to 31.

### Leistungstests

- The sheet importer accepts the `Leistungstests` worksheet and stores each
  block as a `sheet` / `performance_test` source record; it writes no
  canonical row itself.
- `leistungstests_v1` matches a block by local date and distance (3 % or
  250 m, start time only to break a tie), creates or completes a
  `sheet` race result (`officially_measured=0`) with its place and result
  note, and never overwrites a Runalyze or manual result. A non-race block
  gets the `time trial` context tag.
- Schema 31 adds `activity_laps.source`; a performance-test split is stored
  under `source='sheet_test'` and is excluded from the device-lap read, so
  derived intervals, zone times and evidence are unchanged. The session
  report renders the test splits and their block total.
- On the real-DB copy: 39 blocks, 27 matches, 22 new results (20 before
  2019), 447 split rows and 9 reported unmatched blocks; the 2019+ Runalyze
  results were kept.

### Strava export

- The reader maps the German `activities.csv` headers: `Aktivitätsart` →
  sport, `Distanz` → distance (both copies), `Max. Herzfrequenz` → max HR and
  `Höhenzunahme` → elevation. A German export now carries the same fields as
  the English one instead of matching on date and duration only.
- The German activity nouns now map to the canonical sports: `Lauf` → run,
  `Radfahrt` → ride, `Virtueller Lauf` → virtual_run, `Spaziergang` → walk,
  `Gewichtstraining`/`Crossfit` → training, `Rudern` → row, `Fußball` → soccer,
  `Kajak fahren` → kayaking, `Ski Alpin` → alpine_skiing, `Skilanglaufen` →
  cross_country_skiing, `Stand-up-Paddeln` → sup, `Surfen` → surfing and
  `Snowboarden` → snowboarding, so a German export created or reviewed through
  Strava no longer writes `lauf`/`radfahrt` outside the run/ride groups.
- The German gear column `Aktivitätsausrüstung` (the gear name) now wins over
  the numeric `Ausrüstung` id. On the real export 1,730 rows resolve to the 39
  gear names instead of numeric ids, so the gear links can match shoes and
  bikes again.
- `read_export` warns when a known column (activity id, date, title, sport,
  distance) has no matching alias, so a new export language cannot silently
  import a blank column.
- The German activity type `Wassersport` maps to `kayaking` in the core sport
  vocabulary; the linked FIT file for that activity reports `kayaking`, so a
  recompute canonicalizes the stored value and the Strava/FIT disagreement
  disappears.
- `tz_offset_min` and `local_date` rank Intervals, FIT, Runalyze, then
  Strava. A bulk FIT import replaces a Strava export's account timezone (0 for
  a UTC account) and moves the local day; manual values still win and Strava
  can never displace a device. `started_at_utc` is unchanged.
- A Strava shoe row with an empty `Schuhname` is named from brand + model,
  and an activity's gear string resolves against the short name, `brand
  model` and the full label. On the athlete2 copy: 34 shoes (was 2), 1,710
  shoe links, 0 duplicate rows.

### FIT import

- A multi-valued HR `event_timestamp` no longer aborts the parse: the custom
  data processor leaves the timestamp as decoded, so `--inspect` and the
  importer read the file. A 147-byte synthetic FIT covers the upstream
  `TypeError`.
- FIT matching applies the Runalyze distance ladder (5 % or 100 m): one
  agreeing candidate links, several stay ambiguous, a mismatch opens
  `ambiguous_match` with `reason=distance_mismatch`, and a contained segment
  or a row without distance keeps every candidate.

### Athlete-2 P1 fixes

- `RunalyzeClient` retries a request timeout or connection error three times
  with exponential backoff and a 45 s default timeout. When the retries are
  exhausted, enrichment stops the window as `partial` with the pending count
  instead of aborting; `--wait` exits cleanly on the transient stop and a
  rerun or later window resumes. A 429 is not retried.
- `recompute_canonical` no longer writes NULL into a NOT NULL activity column.
  A derivation that yields no value for `sport` (or another required field) is
  reported as `unmapped`, the stored value is kept and the run completes;
  `verify_canonical` reports the same gap. The create/import path keeps its
  `other` fallback and quality item.

### Athlete-2 report and text fixes

- `subt_work_points` groups consecutive derived reps without a `group_id` into
  one set while their duration and pace target match. A duration or target
  change, or a recovery over ten minutes, starts a new set; an explicit group
  id stays authoritative. Six 5:00 reps render `6x5:00`, and two separated
  identical sets stay two points.
- `name` and `description` declare `authority=("strava",)`. An athlete who
  sets the Strava text target now gets Strava's text over a Garmin owner; the
  default social-only target is unchanged, the social row stays, and a manual
  value still wins.

### Brush bug fixes

- Duplicate detection requires starts within ±15 min when both rows carry
  one; a missing start on one side keeps the same-day fallback. The
  eight-hour-apart pairs no longer open.
- The sheet importer skips `Schuhe` when the stored activity is a ride;
  `drop_ride_shoe_links_v1` removes the existing source shoe links on rides
  and keeps manual links and every other sport.
- `activity_weather.temp_c` is ambient air only. Intervals writes
  `average_weather_temp` when `has_weather` and never `average_temp`; the sheet
  writes its value through `set_activity_ambient_temperature`, and
  `weather_ambient_v1` restores the sheet values and clears the device-only
  rows. A weather row without ambient temperature renders no weather line;
  health coverage counts ambient temperature only.

### Classification

- `drills` is a workout method beside `strides`; it never makes a session
  quality by itself and is additive. `LTT`, `Lauftechnik` and `Lauf-ABC` map
  to drills instead of threshold.
- `drills_from_tags_v1` adds drills to the non-manual sets of LTT/Lauftechnik
  activities. On the real-DB copy: 32 tagged, 31 added, 1 manual set skipped.
- Evidence policy: a specific tag refines a classifier/backfill projection in
  place (`source='tag'`); a sheet or manual set wins over tag and comment
  evidence; a comment only fills an empty classification; generic `other`
  never overrides a specific target; `Raceday` is context, not a race method.
  The queue no longer opens evidence items.
- `workout_classification_evidence_v1` applies that policy once. On the copy
  it accepted 276 tag refinements, closed 273 items by policy, and left 0
  open `workout_classification` items; a second run is a no-op.
- Sport precedence: a generic incoming sport (`other`, `training`, `workout`)
  never displaces a specific owner, a specific child refines its family base
  (`ride` ← `virtual_ride`/`mtb_ride`/`gravel_ride`, `run` ←
  `track_run`/`treadmill_run`/`trail_run`/`virtual_run`), a base never
  replaces its child, and a cross-family or equally specific value stays a
  conflict. A pure placeholder never displaces `training`.

### Comments

- `description_proposal` now ignores recap/PB sentences, negated or
  alternative clauses (`statt`, `instead of`, `not`, `ohne`, `zu hügelig`),
  and race-as-a-verb; Wechseltempo/Fahrtspiel is fartlek, a structured
  interval with a target is intervals, and `Wohlfühltempo` is not a threshold
  session.
- Comment evidence reads the per-source `activity_social.description` as well
  as the canonical field. A structured comment on a classifier/backfill
  projection opens one review item; a manual or sheet set never changes. On
  the copy the queue opened 11 material comment items and kept prior decisions.

### Ambient weather

- New keyless `open-meteo` source and `hobbyjogging-import weather
  [--from|--to|--days] [--dry-run] [--refresh]` command. The start coordinate
  comes from the FIT session (the archive is re-read for old payloads),
  rounded to ~1 km and the UTC hour; one response is cached as an `open-meteo`
  `weather` source record and serves every activity in that cell.
- It writes temperature, feels-like, humidity, wind/gust/direction, pressure,
  cloud cover, condition and the day/night flag. Open-Meteo owns the ambient
  fields; the sheet and Intervals are the fallback, an indoor sport stays
  empty, and a missing coordinate is a reported gap. A 2026 dry run on the
  real-DB copy found 396 outdoor activities, 385 cells to fetch and 2 missing
  coordinates.

### Wellness

- `garmin wellness` treats a non-JSON HRV or weight-range response as a
  warning and still writes the day's resting HR, sleep and steps instead of
  rolling the whole run back.

### Gear

- `equipment link <activity> <equipment> [--role primary|secondary]` appends a
  manual link without promoting the existing primary; `equipment unlink`
  removes one link. Both accept an activity id/date/`last`/name, write an
  `edit_log` row and support `--dry-run`.
- `equipment_from_tags_current` links mapped equipment tags (Thule) as
  secondary when the activity already has gear and primary only when it has
  none; existing and manual links are untouched, and the task notes unmapped
  gear-like tags.
- Schema 30 drops the `role = 'primary'` filter from the `equipment_usage`
  view, so a secondary trailer contributes its sessions and km. The gear
  report already reads all activity links; the view now agrees.

### Data tasks

- `derived_zone_configs_current` refreshes zone times whenever an activity
  has a config and laps, not only when the config was just assigned. A bulk
  FIT import now fills the zone times for the athlete2 runs whose configs
  predated the laps; a second run is a no-op.

### Reports

- `reports.sh event <id|date>` renders a planned session through the same
  `format_event` path as the dashboard's `event/<id>.html`: date, sport,
  planned time/distance/load, methods, targets, the zone distribution, the
  description and the plan-vs-actual table. A date may carry several sessions;
  untyped notes are skipped and review-excluded activities need
  `--include-review`. `match_planned_events` is shared with the activities tab
  and the event pages.
- The race model is a time-weighted log-log fit with a PB-progression band;
  the `races` report and the dashboard plots show its anchor and the
  trial-vs-fallback switch. Trail and Other races stay out of the fit and out
  of the threshold race-pace markers.
- `races` gains the execution-adjusted race history (device and sheet splits,
  the no-split fallback) beside the official result.

## 0.3.0 — 2026-11-25 (phase 3: trustworthy data)

Schema: **29**. Compatibility: requires schema ≥ 1, migrates to 29.

### Surface

- Schema 26–29: `edit_log`, `activity_metrics` (and its per-field source map),
  and `equipment.is_manual`.
- New data tasks: `activity_metrics_v1`; the classification/evidence tasks
  `workout_classification_v1`, `workout_sets_current` and
  `workout_classification_queue`; duplicate detection and cleanup
  (`duplicate_candidates_current`, `sheet_duplicates_v1`); and the evidence
  candidates `illness_candidates_current` and `trail_candidates_current`.
- New write surface: `activity edit`, `equipment`, `race-result`, `threshold`,
  `period`, the shared id/date/`last`/name resolver, and an `edit_log` row for
  every manual write.
- New report surface: field provenance in the session report and the
  read-only `reports.sh corrections` checklist (Markdown, CSV, JSON).

### Provenance and corrections

- The session report (CLI and dashboard) now explains each owned field:
  distance, duration, average/max HR, elevation, sport, load, both VO2max
  owners and device, with the owner source and its value. An open
  `field_conflict` adds the losing source, its value, the cause and a review
  link; a single-source activity collapses to one line. The block reads
  `activity_field_sources` through the new `DataSource.activity_field_sources`
  method; no schema change.
- `reports.sh corrections [--days|--from|--to] [--format markdown|csv|json]`
  is the read-only source-side checklist. It groups open conflicts by the
  platform whose value disagrees and also lists source-attributable quality
  findings: date, activity, field, canonical value and owner, source value,
  cause, suggested action and a deep link where one exists. It never writes,
  calls an API or resolves an item.

### Evidence conflicts
- `workout_classification_queue` compares a mapped tag or explicit description
  with the stored sets of a classified activity. It opens one
  `workout_classification` item only when the evidence names a method or
  target the stored set lacks; agreeing or absent evidence resolves stale
  items. Nothing is written automatically.
- The item context carries `evidence_source`, the evidence sets and the stored
  sets. Triage `(k)` offers `4) evidence` and `s) kept stored` alongside the
  classifier/sheet choices; a chosen set is written as manual values and logs
  old/new in `edit_log`, while `kept stored` resolves without a write.

### Manual write coverage

- `race-result`, `threshold`, `period` and `equipment` now append one
  `edit_log` row per changed field, in the same transaction; `--dry-run` writes
  none and each has a `history` command. Triage `(v)` and `(t)` log their
  manual value and owner patch too.
- `equipment add|list|edit|retire|history` is the manual gear surface. Schema
  29 adds `equipment.is_manual`; a manual row keeps its fields when a later
  sheet, Runalyze or Strava import links to it. Retire sets `retired_on`; a
  duplicate normalized name is refused with the existing row named.
- `activity edit`, `race-result`, `threshold history`, `period remove|history`,
  `equipment edit|retire|history` and the review commands that take an activity
  accept an id, ISO date, `last` or a name substring. An ambiguous date or name
  lists the candidates and refuses to guess; interactive `activity edit`
  prompts for the choice.

### Session metrics

- `activity_metrics` (v27/v28) stores one nullable row per activity for the
  session averages already in FIT, Intervals, Runalyze and the sheet: cadence
  (steps/min for runs, rpm for rides), stride, vertical oscillation, stance
  time and percent, stance balance, vertical ratio, respiration, power,
  calories, training effect, grade-adjusted pace and average/min/max altitude.
  FIT owns device-measured dynamics, Intervals owns altitude and fills
  cadence/stride/calories where FIT has none, and Runalyze fills the remaining
  gaps; a per-field source map keeps that authority stable across reimports.
- The FIT parser extracts the averages (calories was already parsed and
  dropped), the Intervals/Runalyze/sheet imports write them through one
  extractor, and `activity_metrics_v1` backfills the existing rows (re-reading
  the FIT archive for the old FIT payloads). Per-second streams stay in the
  archive.
- The session report and dashboard show a `Metrics` line and a running
  `Dynamics` line; `maintenance audit --fit-sample N` reports coverage, units
  and cross-source disagreements.
- On a copy of the real database the backfill produced 2,917 rows (cadence
  2,416, stride 2,356, dynamics 2,146, calories 2,877, GAP 2,234, altitude
  2,811) with `verify_canonical` still at 0 drift.

### Editing

- `activity edit <id>` is the direct human write surface: name, description,
  duration, distance, sport, sub-sport, RPE, feel, tags, workout methods and
  targets, and equipment. It needs no review item; every change is a manual
  input written through the same path as triage, and a reimport cannot undo
  it. `--clear` removes a manual value and its ownership, `--dry-run` rolls
  the whole edit back, `--history` reads the audit trail, and no edit flags
  starts an interactive field-by-field mode.
- `edit_log` (schema 26) is the append-only audit trail for manual writes
  (entity, field, old/new JSON, source, note). An item-less edit resolves the
  open `field_conflict` for a touched field and the `workout_classification`
  item after a set change; the log records which items closed.
- Manual editing now covers `name`, `description`, `sub_sport`, `rpe` and
  `feel`; clearing a manual text value restores the column default.

### Classification

- `workout_sets_current` now re-derives sets whose rows are entirely
  classifier-sourced from the current name, RPE, intensity and work reps, so
  a rename cannot leave a stale classification. Manual, sheet, Runalyze-type
  and imported sets are inputs and stay untouched; a sheet-only or merged
  sheet proposal is written as `source='sheet'` so it cannot be overwritten.
  With no classifier evidence the stored set is kept (`stale_no_evidence`).
  A reclassification opens no review item; it is a projection update.

### Duplicates

- `duplicate_candidates_current` scans the whole database for the same session
  recorded twice (same sport/day, distance within 2 %, duration within 5 %,
  average HR within 5 bpm) and opens one `duplicate` review item per pair with
  both ids. The start time is recorded but is not a gate: the sheet's minute
  time is approximate. The item is hiding until resolved.
- `sheet_duplicates_v1` is the deliberate historical cleanup: for a unique
  device candidate it copies the sheet description to a blank device row (as a
  manual value with an `edit_log` entry) and excludes the sheet row. It never
  touches a non-sheet pair; ambiguous candidates stay in review. Resolution is
  exclusion, never a merge.
- On a copy: 33 pairs (30 sheet/device, 3 other); the sheet cleanup filled 23
  descriptions, kept the device text where present, excluded 30 sheet rows and
  left 3 non-sheet duplicates for review. `verify_canonical` stayed at 0 drift.

### Historical evidence

- `hobbyjogging_import.tag_lexicon` is the one normalized tag → meaning table:
  workout sets, illness/recovery, race/trail evidence, rep lengths, sheet area
  codes, context and deliberate ignores. The audit now accounts for every
  stored tag as mapped or unmapped (157 mapped / 59 unmapped on the real DB;
  the rest are places and people), and adding a meaning is one entry.
- `workout_sets_current` fills an empty run classification from a mapped tag
  (`source='tag'`) or an explicit description (`source='comment'`) after the
  classifier/sheet/Runalyze-type proposals; a tag wins over a comment, and
  generic notes or ambiguous strength reps do not propose. On a copy this
  filled 32 historical descriptions, none of the false `3x15 Liegestütz` or
  non-run kinds.
- `illness_candidates_current` opens non-hiding `period_candidate` items for
  illness tags not covered by a stored period; `wieder gesund` closes the
  range and overlapping ranges merge. On a copy: 7 candidates from the
  `verkühlt` tags, none written as a period.
- `trail_candidates_current` opens non-hiding `consistency` items suggesting
  `trail_run` from elevation (≥40 m/km), sub-sport, the `Trail` tag and a
  supporting route name; a route name alone is not enough. On a copy: 41
  candidates. Triage `(a)ccept suggestion` writes the sport as manual.
- `consistency` and `period_candidate` are new review categories; both are
  non-hiding, so a suggestion never removes an activity from reports.

### Time and gear

- The canonical quality rules check that `started_at_utc` plus
  `tz_offset_min` lands on `local_date` and that the offset is within
  −12..+14 h. A mismatch opens one `quality` item and rewrites nothing; FIT,
  Intervals, the sheet, `review scan` and the post-edit refresh all run it.
- The activity table and session report display the recorded local start
  (`started_at_utc` + `tz_offset_min`) instead of UTC; `local_date` remains the
  local day used by every chart and range. Every started activity on the real
  DB has an offset.
- The sheet's equipment size, price, colour, legacy total km and remarks stay
  provenance text in `equipment.notes`; no typed columns, because no report or
  rule consumes them and canonical mileage comes from activity links.

### Safety

- A real maintenance run first writes a `VACUUM INTO` snapshot beside the
  database (`<db>.bak-YYYYmmddTHHMMSSZ`), keeps the last five and prints the
  path; a dry run writes no snapshot. It protects the minutes around one task,
  not the machine, and a snapshot failure aborts the run.
- `maintenance export-manual`/`import-manual` move the manual decisions as
  JSONL (manual fields, sets, tags, equipment links, exclusions, review
  answers); `maintenance rebuild --source DB` proves the canonical projection
  on a fresh schema and reports drift, missing/extra activities and the
  exclusion set.
- `maintenance audit` is the read-only historical evidence report: field and
  year coverage, unmapped raw keys and tags, interval-like descriptions, trail
  and race evidence, classification gaps and illness/season periods.

## 0.2.0 — 2026-11-24 (phase 2: works for someone else)

Schema: **25**. Compatibility: requires schema ≥ 1, migrates to 25.

### Install

- `init` creates and migrates a fresh database and the FIT directory; a second
  run only checks the schema.
- `doctor` checks `uv`, the database path and permissions, the schema version,
  the FIT directory, each configured credential, bounded API liveness probes,
  pending backfills, source freshness and `sources.toml`, and prints the next
  command.
- `sync.sh` skips a disabled source or a missing credential with a warning;
  only a configured source that fails makes it exit non-zero.
- `sync.sh` covers every configured source: Garmin, Intervals, the FIT
  archive, a budgeted Runalyze window, the offline Runalyze derivations, the
  newest unimported Strava export, the maintenance recomputes, the review scan
  and the dashboard.
- `./demo.sh` remains the zero-credential first run; `.env.example`, an MIT
  licence, a pull-request workflow (four suites plus the demo build) and
  Python 3.12+ are in place. The athlete-tuned numbers live in
  `hobbyjogging_report/defaults.py`.

### Schema and data tasks

- v25 adds `activity_intervals.source` (`intervals` or `derived`); a derived
  set from device laps never replaces a measured one.
- v24 adds `devices.excluded_at`; `TrainingRepository.devices()` lists only
  active rows.
- `device_identity_v1` re-points provider fallback devices at the FIT device
  they claim; `device_identity_orphans_v1` soft-excludes the provider rows no
  activity uses.
- `interval_source_v1` stamps the pre-v25 interval rows with
  `source='intervals'`; `derived_intervals_current` infers WORK/RECOVERY reps
  from device laps for runs with no measured set.
- `runalyze_load_current` fills an empty `training_load` from Runalyze's
  `fit_trimp`/`trimp`; Intervals outranks it in a mixed database.
- `derived_zone_configs_current` builds local HR/pace zone configs and lap
  zone times from the dated threshold snapshots; Intervals wins.

### Reports

- Device labels come from a stored name or the FIT product; the device report
  hides the soft-excluded provider rows.
- A nameless activity renders as sport plus distance ("Run 10.00 km") in the
  activity tables, race tables and the session header.
- SubT/LT1 sessions are selected from the stored targets, with the name only
  as a fallback, so a name-less athlete reaches the subT report and work reps.
- A derived interval set and its work-reps list render correctly in the
  dashboard; the subT report labels derived reps.

### Classification

- Runalyze's activity type maps Jogging, Long Slow Distance and SubThreshold to
  canonical sets on create and as a gap-filler; existing Intervals/sheet sets
  win, and `runalyze types` audits the unmapped types.

### Import

- Garmin daily wellness fills resting HR, HRV, sleep, steps, SpO2, floors and
  weight from the Personal API (fill-only; Intervals stays the owner).

### Configuration

- The source profiles declare the phase-2 capabilities (Runalyze
  `workout_type`, `trimp`; Garmin `wellness`; Intervals `intervals`), and
  `settings` renders the capability matrix, the selection, the uncovered
  record types/fields and the dashboard coverage.
- `sources.toml` can disable each optional capability (`tags`, `gear`, `races`,
  `vo2max`, `workout_type`, `trimp`, `wellness`); unknown keys fail loudly and
  a disabled capability skips only its step. `doctor` warns when the enabled
  sources cannot supply wellness, load, zones, social, reps or races.
- `threshold add --from first` anchors the snapshot on the earliest activity of
  the sport and reports how many earlier activities stay unzoned;
  `derived_zone_configs_current` prints the `no_threshold` count and the first
  snapshot date.

## 0.1.0 — 2026-11-19 (phase 1: works for me)

Schema: **23**. Compatibility: requires schema ≥ 1, migrates to 23.

- Canonical pipeline complete: FIT archive, Intervals.icu, the Garmin Personal
  API, Runalyze (activities, gear, race results, VO2max) and the Strava CSV.
- Inputs vs projections: `activity_manual_fields` (v23), a declared per-source
  mapping, `verify_canonical` (0 drift on the real database) and
  `recompute_canonical`.
- Import policy and settings (`sources.toml`, create/review/ignore, text
  targets), social text per source (v22) and race evidence.
- Reports and lab: one session renderer, the review queue, max HR/elevation,
  race pairs and Riegel anchoring; the efficiency and running-load cards.
- Four suites green; the demo deploys from GitHub Actions.
