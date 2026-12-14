# Status and next steps

Updated 2026-12-14.

## Done

Recently landed; git history is the changelog. Structure and settled rules
live in [ARCHITECTURE.md](ARCHITECTURE.md), metric cards in
[METRICS.md](METRICS.md), and each package's own list in
`packages/*/NEXT_UP.md`.

- **Dashboard pass 0.5.0 (2026-12-14).** Every activity page with the
  fragment cache (cold 14.2 s, no-change 5.6 s, one-edit 5.6 s with one miss;
  4,142 fragments, 17.8 MiB), clickable chart points, the all-activities
  archive and the today's-plan fix. The manual overlay was re-exported (137
  manual fields, 555 workout sets, 42 equipment links, 39 exclusions, 1,365
  review answers); `verify_canonical` reports 4,144 activities, 68,385
  fields, 0 drift / dangling / unmapped. No schema or data-task change, so
  the rebuild proof is unchanged. Tagged **0.5.0**.
- **Reports dashboard pass (2026-12-11).** Dark mode, the overview glance,
  phone-width layout, table previews, the compare/build/analysis rework and
  the build-page zone/EWMA charts. The manual overlay was re-exported (137
  manual fields, 555 workout sets, 42 equipment links, 39 exclusions, 1,365
  review answers) and `verify_canonical` reports 4,140 activities, 68,304
  fields, 0 drift / dangling / unmapped. No schema or data-task change, so
  the rebuild proof is unchanged. Tagged **0.4.1**.
- **Localhost brush UI (65a) (2026-12-10).** `hobbyjogging-import brush`
  serves the queue-first review UI on 127.0.0.1 with the stdlib server:
  filters, per-item actions, batch manifests, the provenance dossier, health,
  the status filter with read-only reopen, source links, `./brush.sh`, the
  doctor status and the Data Health link. The 30-minute no-terminal acceptance
  passed; schema 31, no new data tasks. Tagged **0.4.0**.
- **Phase 3 close — session 5 (2026-12-07).** The manual overlay was
  re-exported (137 manual fields, 555 workout sets, 42 equipment links, 39
  exclusions, 1,365 review answers). `verify_canonical`: 4,135 activities,
  68,205 fields, 0 drift / dangling / unmapped. The rebuild proof passed:
  4,135 activities, 90,970 values, 0 drift / missing / extra, 39/39
  exclusions, 2,881 FIT files present, empty canonical diff. Baseline: 0 open
  review items, 0 hidden, 4,135 activities; the known coverage gaps (no load
  1,245, no pace zones 1,137, no HR zones 565, weather 0% in 2018) are
  unchanged. Tagged **0.3.1**.
- **Intervals tag input (2026-12-09).** The Intervals activity tags are
  imported: 5 tags on the 2026-12-04 and 2026-12-07 sessions, a re-run wrote
  none, and no Runalyze row changed. The gear import is available and one
  Intervals gear link is stored; the stored Runalyze tags/gear stay historical
  inputs. The tag input now lives in Intervals.
- **Local-time authority (2026-12-04).** `tz_offset_min` and `local_date`
  rank Intervals, FIT, Runalyze, then Strava, so a device offset replaces a
  Strava export's account timezone (0 for a UTC account) and the local day
  follows; a manual value still wins and Strava can never displace a device.
  `started_at_utc` is unchanged. The rule is in `AGENTS.md`; the athlete2
  pilot acceptance waits on the clone's FIT archive (import queue).
- **Strava German export aliases (2026-12-02).** The German `activities.csv`
  headers map now: `Aktivitätsart` → sport, `Distanz` → distance (both
  copies), `Max. Herzfrequenz` → max HR, `Höhenzunahme` → elevation and
  `Aktivitätsausrüstung` → gear (the numeric `Ausrüstung` id no longer
  wins). The reader warns when a known column (id, date, title, sport,
  distance) has no matching alias, so the next export language cannot
  silently import a blank column.
- **Athlete-2 report/text fixes (2026-11-28).** Derived subT reps without a
  `group_id` now group into sets: consecutive work reps with the same duration
  and pace target form one point, while a duration or target change, or a
  recovery over 10 minutes, starts a new set; an explicit group id stays
  authoritative. Six 5:00 reps render `6x5:00`, and two separated sets stay
  two points. `name`/`description` gain `authority=("strava",)`, so an athlete
  who sets the Strava text target gets Strava's text over a Garmin owner; the
  default social-only target and direct social rows are unchanged, and a
  manual value still wins.
- **Athlete-2 P1 fixes (2026-11-28).** `RunalyzeClient` retries a timeout or
  connection error three times with exponential backoff (45 s default); when
  the retries are exhausted, enrich stops the window as `partial` with the
  pending count, `--wait` exits cleanly instead of sleeping, and a rerun or a
  later window resumes; 429 handling is unchanged. `recompute_canonical` no
  longer writes NULL into a NOT NULL activity column: a missing derived
  `sport` (or any required field) is reported as `unmapped`, the stored value
  is kept and the run completes; `verify_canonical` reports the same gap.
- **Leistungstests race history and splits (2026-11-27).** The sheet importer
  stores each `Leistungstests` block as a `sheet` `performance_test` source
  record; `leistungstests_v1` matches it by local date and distance (3 % or
  250 m, start time only to break a tie) and never guesses. A race block
  creates or completes a `race_results` row (`source='sheet'`,
  `officially_measured=0`) with the block distance/time, place and result
  note, without touching a Runalyze or manual row; a non-race test adds the
  `time trial` tag. Splits land in `activity_laps` under
  `source='sheet_test'` (schema 31 rebuilds the table with the wider key), so
  device laps and derived intervals are unchanged, and the session report
  renders the test splits with their total. The real-DB copy found 39 blocks,
  27 matches, 22 new results (20 pre-2019), 447 split rows and 9 reported
  unmatched blocks; the 2019+ Runalyze results were kept.
- **Gear pages and body weight (2026-11-27).** Every gear row links to a
  `gear/<item>.html` page with its totals, target/wear, monthly and
  cumulative mileage chart, activities and co-used gear;
  `reports.sh equipment [item]` and `charts.sh equipment --item NAME` share
  the analysis, so the console and the page agree. The recovery tab gains a
  body-weight card over all stored weight: points, a 7-day mean, its long
  gaps left as gaps and no readiness bands; `charts.sh weight` draws the
  same chart and `recovery-report` adds a weight row. The stored
  primary/secondary link role is not exposed by `DataSource`, so the item
  page names the session's other gear instead of claiming a role.
- **Brush bug block 67/68/75 (2026-11-27).**
  - Duplicate detection now requires starts within ±15 min when both rows
    carry one; a missing start on one side keeps the same-day fallback. The
    live 8-hour-apart pairs (1352/1353) no longer open, the true surf pair
    stays, and a sheet row without a start still matches.
  - The sheet importer skips `Schuhe` when the stored activity is a ride
    (`ride`, `mtb_ride`, `gravel_ride`, `virtual_ride`); `drop_ride_shoe_links_v1`
    removes the two existing source shoe links on rides and keeps manual
    links, the hike and every other sport.
  - `temp_c` is ambient air only. Intervals writes `average_weather_temp` when
    `has_weather` and never `average_temp`; the sheet writes its value through
    the new ambient-temperature writer. `weather_ambient_v1` restores the
    sheet values, clears the device-only rows and leaves other weather fields
    alone. A weather row without an ambient temperature renders no weather
    line, and the health coverage counts ambient temperature only.
- **Brush gear block 66/69/70 (2026-11-27).**
  - `equipment link <activity> <equipment> [--role primary|secondary]`
    appends a manual secondary link without promoting the existing primary;
    `equipment unlink` removes one link. Both resolve the activity by
    id/date/`last`/name, log the equipment change and support `--dry-run`.
  - `equipment_from_tags_current` resolves the mapped `Thule` /
    `thule half half` tags to the Thule trailer, links it secondary when the
    activity already has gear and primary only when it has none, and never
    displaces a manual or existing link. It also notes unmapped gear-like
    tags. On the real-DB copy: 122 tagged activities, 50 new links, 72
    already present, then a no-op re-run.
  - Schema 30 drops the `role = 'primary'` filter from `equipment_usage`, so
    a secondary trailer contributes its sessions and km; Thule now shows 125
    activities and its distance in the gear report. Primary-only gear is
    unchanged.
- **Brush classification block 71/72 (2026-11-27).**
  - `drills` is a workout method beside `strides`; it is additive and never
    makes a session quality. `LTT`, `Lauftechnik` and `Lauf-ABC` map to drills
    instead of threshold. Reports show `Drills`.
  - `drills_from_tags_v1` adds drills to non-manual LTT/Lauftechnik sets.
    On the real-DB copy: 32 tagged, 31 added, 1 manual set skipped.
  - A specific tag now refines a classifier/backfill projection in place
    (`source='tag'`); a sheet or manual set wins over tag and comment
    evidence; a comment only fills an empty classification; generic `other`
    never overrides a specific target; `Raceday` stays context, not a race
    method; drills/strides are unioned into a non-manual set.
    `workout_classification_queue` opens no evidence item.
  - `workout_classification_evidence_v1` applied the policy once on the copy:
    276 tag refinements accepted, 273 items closed, 0 open
    `workout_classification` items, and a second run is a no-op.
- **Brush comment evidence 74 (2026-11-27).**
  - `description_proposal` ignores recap/PB sentences, negated or alternative
    clauses, race-as-a-verb and false compounds; Wechseltempo/Fahrtspiel is
    fartlek, a structured interval with a target is intervals, and a real
    tempo before `statt` survives.
  - Comment evidence also reads the per-source `activity_social.description`.
    A structured comment on a classifier/backfill projection opens one review
    item; manual and sheet sets are untouched. On the copy the queue opened
    11 material comment items and kept prior decisions.
- **Open-Meteo ambient weather (2026-11-27).**
  `hobbyjogging-import weather [--from|--to|--days] [--dry-run] [--refresh]`
  fetches the keyless historical archive. The start coordinate comes from the
  FIT session (re-reading the archive for old payloads), rounded to ~1 km and
  the UTC hour; one response is cached as an `open-meteo` `weather` source
  record and serves every activity in that cell. It writes temperature,
  feels-like, humidity, wind/gust/direction, pressure, cloud cover, condition
  and the day/night flag. Open-Meteo owns the ambient fields, the sheet and
  Intervals are the fallback, an indoor sport stays empty, and a missing
  coordinate is a reported gap. A 2026 dry run on the copy found 396 outdoor
  activities, 385 cells to fetch and 2 missing coordinates.
- **Release 0.3.0 (2026-11-25).** All five `pyproject.toml` files and
  `uv.lock` say `0.3.0`; the changelog names schema 29, the new data tasks and
  the new CLI/report surface, and an annotated `v0.3.0` tag marks the phase-3
  state. The user pushes the tag.
- **Manual writes, equipment and selectors (2026-11-25).** Every manual write
  now appends one `edit_log` row per changed field: `race-result`, `threshold`,
  `period`, `equipment`, triage `(v)`/`(t)` and the existing activity edits.
  `equipment add|list|edit|retire|history` lands with schema 29
  (`equipment.is_manual`), so a later import links to a manual row without
  rewriting it; retire sets `retired_on`. `activity edit`, `race-result`,
  `threshold history`, `period remove|history`, `equipment edit|retire|history`
  and the review activity commands accept an id, ISO date, `last` or a name
  substring; ambiguity lists candidates and refuses to guess, and interactive
  edit prompts.
- **Duplicate detection and sheet cleanup (2026-11-25).**
  `duplicate_candidates_current` scans the whole database for same-session
  pairs (sport/day, distance 2 %, duration 5 %, HR 5 bpm) and opens one hiding
  `duplicate` item per pair; `sheet_duplicates_v1` copies a sheet-only
  duplicate's description to a blank device row and excludes the sheet row.
  On a copy: 33 pairs (30 sheet/device, 3 other); the cleanup filled 23
  descriptions, excluded 30 sheet rows, left 3 non-sheet duplicates for review,
  and `verify_canonical` stayed at 0 drift. Resolution is exclusion, never a
  merge.
- **Pre-run snapshots (2026-11-25).** A real maintenance run writes a
  `VACUUM INTO` snapshot beside the database
  (`<db>.bak-YYYYmmddTHHMMSSZ`), keeps the last five and prints the path; a dry
  run and a skipped backfill write none. A snapshot failure aborts the run. On
  the full copy the snapshot is 119 MB and takes about 0.35 s.
- **Tag lexicon and evidence proposals (2026-11-25).** The one normalized
  tag -> meaning table now drives the audit and the proposals: 157 of 216
  stored tags are mapped (the 59 unmapped are places and people), and the
  audit accounts for every tag. An empty run classification is filled from a
  mapped tag (`source='tag'`) or an explicit description (`source='comment'`)
  after the classifier/sheet/Runalyze-type proposals; on a copy this filled 32
  historical comments and rejected ambiguous strength reps and non-run tags.
  `illness_candidates_current` and `trail_candidates_current` open
  non-hiding `period_candidate`/`consistency` items (7 illness, 41 trail on a
  copy), and triage `(a)ccept` writes a suggested sport as manual. The
  `health` report and dashboard card already carry the review queue and
  coverage; duplicate counts appear there once item 42 opens them. The eight
  existing seasons are already labeled with their goal race and no year lacks
  a start, so no season candidates are needed now.
- **Evidence conflicts for classified activities (2026-11-25).**
  `workout_classification_queue` now compares a mapped tag or explicit
  description with the stored sets of an already-classified activity. It opens
  one `workout_classification` item only when the evidence names a method or
  target the stored set lacks; agreeing or absent evidence resolves stale
  items. The item context carries the evidence source, its sets and the stored
  sets, and triage `(k)` offers `4) evidence` and `s) kept stored` alongside
  the classifier/sheet choices. Choosing a set writes manual values and logs
  old/new through `edit_log`; `kept stored` resolves without a write. Nothing
  is applied automatically, and a resolved decision is not reopened.
- **Date and time-zone integrity (2026-11-25).** The canonical quality rules
  now parse `started_at_utc`, require `tz_offset_min` to be within −12..+14 h,
  and check that the UTC start plus the offset lands on `local_date`. A
  mismatch opens one `quality` item (`local_date_mismatch`,
  `tz_offset_out_of_range` or `started_at_invalid`) and rewrites nothing. FIT,
  Intervals and the sheet imports feed the same check; `review scan` and
  `refresh_activity_quality` re-run it over stored rows. Correct rows and
  missing evidence stay quiet, and a re-run is a no-op.
- **Field provenance in the session report (2026-11-25).** `DataSource`
  exposes `activity_field_sources`, and the session block lists each owned
  field (distance, duration, avg/max HR, elevation, sport, load, both VO2max
  owners and device) with its source and value. An open `field_conflict`
  supplies the losing source, its value, the cause and a link; a single-source
  activity collapses to one line. The CLI and the dashboard share the block,
  and the dashboard applies the usual collapsible-table treatment.
- **Corrections export (2026-11-25).** `reports.sh corrections
  [--days|--from|--to] [--format markdown|csv|json]` lists open
  `field_conflict` items grouped by the platform whose value disagrees, with
  the canonical value and owner, that source's value, cause, suggested action
  and a deep link (Intervals, Garmin or Strava when known), plus
  source-attributable quality findings. It is read-only: it never writes,
  calls a source API or resolves an item. With no range it covers every open
  item; CSV and JSON are flat checklists.
- **Sheet leftovers (2026-11-25).** Activities display the recorded local
  start (`started_at_utc` + `tz_offset_min`) instead of UTC in the activity
  table and the session report; `local_date` already carries the local day for
  every chart and range. Every started activity on the real DB has an offset
  (4,093/4,093). The sheet's equipment size, price, colour, legacy total km
  and remarks stay provenance text in `equipment.notes`: no report or rule
  consumes typed fields, and the canonical mileage is derived from activity
  links.
- **Classifier-sourced workout sets are re-derived (2026-11-25).**
  `workout_sets_current` now re-derives an activity whose sets are entirely
  classifier-sourced from the current name/RPE/intensity/work reps, so a
  rename cannot leave stale sets. Manual, sheet, Runalyze-type and imported
  sets stay untouched; a sheet-only or merged sheet proposal is written as
  `source='sheet'`, and no classifier evidence keeps the stored set
  (`stale_no_evidence`). A copy with a seeded stale `intervals`+`subthreshold`
  classifier set became `intervals`+`lt1`, and a second run was unchanged.
- **Session metrics (2026-11-25).** `activity_metrics` (v27/v28) stores one
  nullable row per activity: cadence, stride, vertical oscillation, stance
  time/percent/balance, vertical ratio, respiration, power, calories, training
  effect, GAP and average/min/max altitude. FIT owns device-measured dynamics,
  Intervals owns altitude, Runalyze fills the gaps, and a per-field source map
  keeps that stable across reimports. The FIT parser, the three other
  importers and `activity_metrics_v1` share one extractor; the session report
  shows `Metrics`/`Dynamics` lines and `maintenance audit --fit-sample`
  reports coverage and conflicts. On a copy: 2,917 rows, 0 canonical drift.
  The remaining chart work is item 62.
- **Activity editing (2026-11-24).** `activity edit <id>` is the
  direct human write surface: name, description, duration, distance, sport,
  sub-sport, RPE, feel, tags, methods, targets and equipment, plus `--clear`,
  `--dry-run`, `--history` and an interactive mode. Every change is a manual
  input through the triage write path; an item-less edit closes the matching
  `field_conflict` and, after a set change, the `workout_classification`
  item. Schema 26 adds the append-only `edit_log`.
- **Phase 2 complete (2026-11-24).** `init`/`doctor`, the full-source `sync`,
  the install docs, the MIT licence, CI, the lab detach, the
  source-capability matrix and selection, and the Runalyze+Garmin profile
  (items 44, 49–54 and the name label) landed; schema is v25. The acceptance
  run on a second athlete's real data passed; its findings 55 (subT selection
  and the derived table) and 56 (threshold coverage) are fixed and tested.
- **The canonical pipeline and all sources (phase 1).** FIT archive,
  Intervals.icu, the Garmin Personal API fetch, Runalyze (inventory,
  comments/tags, gear, race results, `vo2max_runalyze`) and the Strava CSV are
  imported and applied on the real DB: 4,143 non-excluded activities, schema
  v23, since grown to 4,148 and v25.
- **Inputs vs projections (item 17).** `activity_manual_fields` (v23) holds
  manual values and owner patches; `derive.py` declares the per-source mapping;
  `verify_canonical` reports 68,122 owned fields with 0 drift, 0 dangling and 0
  unmapped, and `recompute_canonical` is a no-op on the real DB.
- **Import policy and settings (item 40).** `sources.toml` carries enabled,
  create and text targets; the ladder creates only when nothing is left to
  review; `hobbyjogging-import sources|settings` and `reports.sh settings`
  render it.
- **Strava CSV (item 16).** 2,554 of 2,590 rows matched, 35 unmatched, 1
  ambiguous; 5 bikes, 3 equipment rows and 64 activity links. Social text is
  per source in `activity_social` (v22).
- **Runalyze payload repair.** All 2,843 payloads were re-read (the `hr_avg`
  gap fell from 1,752 to 5) and `vo2max_runalyze` went from 843 to 2,225
  values (2019-01-22 → 2026-11-16).
- **Race evidence.** `race_links_current` treats a non-excluded `race_results`
  row as evidence, so all 37 official results carry the `race` method.
- **Stored detail (v12–v21).** Routes, race results and race links, devices,
  training periods, wellness extras, weather, elevation and max HR, thresholds
  and zone configs.
- **Reports and lab.** One session renderer for CLI and dashboard, a clickable
  review queue, max HR/elevation lines, data-driven chart ceilings, official
  race pairs and Riegel anchoring; the lab promoted the efficiency line shape
  and running-only load, and parked the duration correction and the
  race-fitness bundle.
- **Four suites green**, and the demo deploys weekly from GitHub Actions.

## Bugs

_None._

## Next

Numbers are labels, not a schedule: a completed item leaves a gap and a new
one takes the next free number, so cross-references stay valid. The phases and
their exit tests are in [ARCHITECTURE.md](ARCHITECTURE.md). Work is picked by
impact per unit of effort, bugs first; small features (a bug fix, a dashboard
fix, a report over stored data, a promoted lab metric, docs) may land in their
package at any time and do not wait for a phase.

### Phase 2: works for someone else

Exit test: a computer-savvy Linux user clones the repo, runs `./demo.sh` with
no credentials, then fills `.env` and `sources.toml` and runs `init`, `doctor`,
`sync` (which covers every configured source) and the dashboard on their own
machine — no code or SQL edits. And a **Runalyze+Garmin athlete's dashboard is
usable**: categories, laps/reps, zones, load, wellness and races render.

**Phase 2 complete (2026-11-24).** Every code path exists, the source
capability matrix and selection are in place, and the fresh-database path is
covered by the demo and the suites. The acceptance run on a second athlete's
real data (a fresh DB with Runalyze + Garmin and the FIT archive, no Intervals)
passed; its two findings — **55** (subT selection and the derived table) and
**56** (threshold coverage) — are fixed and tested.

**2a · Install**

- **`doctor` and `init` (done 2026-11-24)** — `hobbyjogging-maintenance init`
  creates and migrates a fresh DB and the FIT directory, idempotently;
  `doctor` checks `uv`, the DB path, schema version, FIT dir, every configured
  credential, a bounded liveness probe (Garmin token exchange, Intervals and
  Runalyze reads), pending data migrations, source staleness and the sources
  file, and prints the next command. Root wrappers: `./init.sh`,
  `./doctor.sh`.
- **`sync.sh` skips an unconfigured source (done 2026-11-24)** — a missing
  credential or a disabled source is a warning, never a failed sync (item 44
  covers the rest).
- **44 sync covers every configured source (done 2026-11-24)** — Runalyze,
  Strava and the offline derivations join the one command. A budgeted Runalyze
  window, the offline gear/VO2max derivations, race results and the newest
  unimported Strava export run after the recording sources; `sync.sh` then runs
  the maintenance recomputes, the scan and the dashboard. Item 44 is closed.
- **`./demo.sh` as the zero-credential first run (done 2026-11-24)** —
  documented as the install proof and tested in CI and locally with no
  `.env`.
- **`sources.toml`, `.env.example` and the README first-run path (done
  2026-11-24)** — copy, edit, `init`, `doctor`, `sync` (GDPR export or
  `garmin fetch` → `sync` → dashboard).
- **A pull-request workflow and an MIT `LICENSE` (done 2026-11-24)** — the
  workflow runs the four suites, the todo check and the demo build on 3.12.
- **22 release versioning (done 2026-11-24)** — `CHANGELOG.md` records schema,
  data tasks and report changes with a compatibility line; `v0.1.0` tags the
  phase-1 state locally (the user pushes), `v0.2.0` waits for the phase-2
  exit.
- **29 lab detach (done 2026-11-24)** — the scripts and notebook moved to
  `~/projects/laufen_private/lab/`; the bench rules, template, `lab.sh` and
  the Lab tab stay, and a demo build never reads the private directory.
- **Defaults consolidation and the Python floor (done 2026-11-24)** — the
  athlete-tuned numbers live in `hobbyjogging_report/defaults.py` with the
  conflict tolerances re-exported from `core.import_rules`; `requires-python`
  is `>=3.12`, all four suites pass there, and the pull-request workflow runs
  on 3.12.

**2b · A usable dashboard without Intervals** (the Runalyze+Garmin profile)

- **49 Runalyze workout type → canonical sets (done 2026-11-24)** — Jogging,
  Long Slow Distance and SubThreshold map to canonical sets, applied on create
  and as a gap-filler; `runalyze types` audits every stored type. This is what
  gives a name-less athlete categories.
- **51 typed reps without Intervals (done 2026-11-24)** — `derived_intervals_current`
  infers WORK/RECOVERY from device laps, gated by the source type or lap
  variance and marked `source='derived'`; a measured set always wins, and the
  session report labels derived reps.
- **53 a load fallback (done 2026-11-24)** — `fit_trimp`/`trimp` fills an empty
  `training_load` under `source='runalyze'`; Intervals outranks it, and the
  vendor scale is documented per athlete.
- **50 manual thresholds and local zone configs (done 2026-11-24)** —
  `threshold add|list` writes dated per-sport snapshots; `derived_zone_configs_current`
  builds local HR/pace configs and lap zone times from them, and Intervals
  still wins where it has a config. The max-HR snapshot feeds effective VO2max.
- **52 Garmin wellness (done 2026-11-24)** — daily resting HR, HRV, sleep,
  steps, SpO2, floors and weight join `sync` after the activity fetch;
  fill-only, so the Intervals wellness stays the owner.
- **A name label (done 2026-11-24)** — when `name` is empty, tables and the
  session header render the sport plus distance ("Run 10.00 km") instead of a
  blank title.

### Phase 3: trustworthy data

Phase 3 is complete (2026-12-07); it was current since 2026-11-24. **45**
(readability baseline), **34**
(manual overlay + rebuild proof), **37**'s audit and evidence proposals,
**43**'s tag lexicon, the CLI write surface, **38/35** (session metrics),
**21** (sheet leftovers), **42** (duplicates), **47** (time-zone integrity),
**48** (field provenance), **57** (corrections export) and **22** (release
0.3.0) are done, the first brush bug block **67/68/75** is done, the gear
block **66/69/70** is done, the classification block **71/72** is done,
comment evidence **74** is done, Open-Meteo ambient weather **76** is done,
and Leistungstests **78** is done. Place tags **73** are parked for the lab
and the bike mapping **77** waits for the table editor (item 65b); neither
blocks phase 3. The CLI brush ran on 2026-11-27: every pass in
[DATA_BRUSH.md](DATA_BRUSH.md) is workable through the CLI, and session 5
closed the brush on 2026-12-07 (overlay, rebuild proof, baseline, tag 0.3.1 —
see the Done entry). All four
athlete-2 bug reports (82–85) are fixed.
The localhost brush (65a) is done (2026-12-10); the table editor (65b) is
later.

Order: **45** (readability baseline, done) → **34** (manual overlay + rebuild
proof, the safety gate, done) → **37** audit and evidence (done) → the CLI
write surface (done) → **38/35** (session metrics, done; charts are item 62) →
**21** sheet leftovers (done) → **43** tag lexicon (done) → **42** duplicates
(done) → the CLI brush (run 2026-11-27). The remaining brush follow-ups are
**73** (parked: lab) and **77** (deferred: table editor); the athlete-2 bugs
**82–85** are fixed. The metric charts **62** and the
pace/HR calibration follow-up **64** slot alongside.

**Data brush handover (2026-11-27).** The brush baseline is recorded, the
coverage/weather/gear/illness decisions are accepted in the private curation
list, and the Intervals zones for 2019–2022 were updated (the re-import and
the threshold/zone tasks are done). The cross-package coding session then
takes these root items:

1. **Bugs first (done)**: **67** duplicate start gate, **68** shoes on rides,
   **75** watch temperature.
2. **Gear (done)**: **66** secondary link, **69** Thule from tags, **70**
   usage counts every link; 66 and 68 unblock the manual Bob/bike pass in
   **77**, which waits for the table editor (item 65b).
3. **Classification (done)**: **72** drills first, then **71** (accept the
   tag-specific refinements, close the rest by policy, and stop the task
   reopening them).
4. **Tags and comments**: **73** place tags → routes is parked for the lab
   (route identity and value); **74** Strava comment evidence is done.
5. **Sources (done)**: **76** ambient weather, **78** Leistungstests.

Manual work stays with the athlete: the bike period mapping for 77 (after the
browser), the pre-2019 threshold snapshots (`threshold add`), the 41 trail
and 7 illness decisions, and item 739.
Session 5 closed the brush on 2026-12-07: the overlay, rebuild proof,
`verify_canonical`, baseline and tag 0.3.1 are recorded in the Done entry.

**Athlete-2 bug reports (2026-11-28).** The second athlete's database exposed
four cross-package bugs. **82** (Runalyze transient timeouts), **83**
(recompute-canonical NULL required fields), **84** (subT derived-rep grouping)
and **85** (Strava text ownership) are fixed and tested. Item 85 needed the
`import_rules` authority in code; setting `title`/`description` in
`sources.toml` alone could not displace the Garmin owner. A later pilot
finding, Strava's account timezone, is fixed by the
`tz_offset_min`/`local_date` authority (2026-12-04, see the Done entry): a UTC
account wrote offset 0 and a bulk FIT import would have opened ~2,000
conflicts. The pilot acceptance waits on the clone's missing FIT files
(import queue, "Waiting on").

### After phase 3: chunks

Phase 3 was the last gated phase. Work is chunked by urgency:

- **Immediate**: **25** LLM coaching, **27** performance budget, plus the
  small reports/import/maintenance items that can land anytime (92b's audit
  check is one).
- **Later**: **65b** table editor (with **77** and **92a**), **13** homelab
  cutover, **14** complete platform independence (the Intervals half; the tag
  input already moved to Intervals).
- **When needed**: the Strava API, per-second streams and extra sources.

Each chunk has its own acceptance; there is no umbrella exit test.

Item 40 is closed (see its entry): the recording sources keep `enabled`, so
there is no create policy to wire. Item 41 (device identity) landed as a bug
fix, not as phase work. Items 12, 16, 17, 24, 32 and 39 are landed; 15 is a
reports item; 28 is the recurring cleanup.

12. **Runalyze enrichment** (core + import + reports). Phases 1–5 are landed
    and applied; this entry keeps only what matters to rerun it or to explain
    the open queue. Per-phase detail lives in the import package's list and in
    [SOURCE_NOTES.md](SOURCE_NOTES.md).
    - **What it supplies**: comments (fill a blank `description`), detail tags,
      gear identity, official race results and `vo2max_runalyze`. It never
      writes `name`, timing or distance.
    - **Access**: the header is `token: <key>` (not `Authorization: Bearer`);
      the collection is `/api/v1/activity` (singular) with `page` /
      `itemsPerPage`, and its `time[...]` filters are ignored, so the range is
      filtered locally. `sport`, `recurring-route`, `planned-race` and
      `device-profile` answer 403; the nested activity payload covers what they
      would have provided. The budget is 240 requests per window
      (`X-RateLimit-Reset`), so a full-history detail pass spans several
      windows — `runalyze enrich --wait` sleeps through them. Tags are
      detail-only; `vo2max` is Runalyze's effective estimate (the
      `_by_time`/`_with_elevation` variants stay in the raw payload).
    - **No Garmin id**: matching is temporal plus distance. A row the matcher
      rejects gets one exact-twin check (same day, duration within 2 s,
      distance within 10 m, exactly one candidate); a twin that is a sheet
      duplicate of a device row is treated as the duplicate. Everything else
      keeps its detail stored and opens one `ambiguous_match` item with the
      day's candidates; triage links a candidate and applies the stored note
      and tags.
    - **Gear identity** (settled): co-occurrence → normalized name
      (colour-stripped, acquisition date to break a tie) → a new
      `runalyze:equipment:<id>` row. A gear record only adds a source link to an
      existing equipment row; it never rewrites that row's name, brand, model
      or dates.
    - **State**: 2,225 `vo2max_runalyze` values (2019-01-22 → 2026-11-16), 37
      race results, 32 equipment rows and 3,299 activity links; the 19
      unmatched rows are open `ambiguous_match` items (3 suggesting the device
      row). That queue is user triage, not import code.
    - **Backstop**: `runalyze.com/my/exports` (CSV/JSON from the web UI) if the
      API regresses; the bulk path, not the daily one.
    - **Not scheduled for this athlete**: Runalyze weather (0 rows here, but
      `weather_condition` is on every athlete-2 payload — revisit when a
      non-Intervals athlete needs it), routes (0 here; `route_name` and
      `recurring_route` exist on athlete-2 payloads but the identity stays
      source-scoped), health entries (0 illness periods, 0 wellness rows) and
      the gear category map (two hard-coded IDs that a second athlete does not
      share — root item 23).

13. **Homelab cutover** (later): DB + importer + dashboard generator +
    static server, periodic backups of the database **and the FIT archive**,
    Tailscale
    or basic auth. The archive is the only irreplaceable raw data (per-second
    streams), so it is backed up beside the database, not instead of it.
14. **Platform independence** (later; dormant; ingestion unchanged). The
    goal is to stop depending on Intervals.icu as the *system of record* — not
    to stop using it as transport. **The tag input moved to Intervals
    (2026-12-09); this item covers the remaining Intervals half.** The trigger
    is a paywall or wanting out, so nothing here starts now: Garmin, Intervals
    and FIT ingestion stay exactly as they are.
    - **Acceptance test**: for every action taken in Intervals today there is a
      local equivalent, and a reimport cannot undo it.
    - **What is missing**: events are Intervals-authoritative (`upsert_event`
      replaces every field including NULLs, removal soft-excludes), wellness has
      no owner tracking, and planned workouts carry methods/targets/zones but no
      step list.
    - **Source exit checklists**: a platform is retired **per metadata type,
      not per platform** — the type gets a DB surface first, the import keeps
      backfilling, and the platform stays a read-only fallback until the DB is
      at least as good for that type. Runalyze is nearly reachable: race
      results already have the manual `race-result` CLI (about five per year),
      comments live in Intervals, tags have the manual edit surface, and the
      only missing surface is equipment add/edit/retire; the lost series is
      `vo2max_runalyze`. Intervals is the hard one (plans, wellness, events,
      thresholds, zones), which is why it comes last.
    - **Phases**, in order: owner-tracked events (`event_field_sources`, manual
      wins, a new `AGENTS.md` rule) → planned-workout steps and authoring →
      subjective wellness ownership → thresholds/zones (item 8) → the front end
      from the `activity edit` surface → Garmin/FIT ingest so Intervals becomes
      optional.
    - **Not needed**: a notes/comments table. The field inventory shows one
      training-notes text per activity (`description`) plus a social text on
      Strava, so this work reuses `description` rather than adding
      `activity_notes`.
    - **Parked decisions**: whether programmed workouts are followed on the
      watch (which would need a `.fit` workout export and upload) or the lap
      button is enough — the 370 intervals activities with ≥3 WORK reps suggest
      the latter; and whether the front end ever replaces the CLI.
    - **Edit history** (`edit_log`, schema 26) is a prerequisite, not an extra:
      without it, dropping the platform also drops the audit trail.

15. **Reports backlog** — handed to the reports session; the list lives in
   `packages/hobbyjogging-reports/NEXT_UP.md` and is kept current there rather
   than duplicated here.
16. **Social titles, descriptions and links** (core + import + reports; phase
    1). Strava is the first social layer, but not the only possible one.
    - **Landed (Nov 2026)**: `activity_social` (schema v22), keyed by
      `(activity_id, source)`, with title, description, external id, url,
      source record and manual flag. A source refreshes only its own row; a
      manual row survives imports. The session report renders a `Strava: …`
      line under the external links. Schema v22 is applied to the real DB.
    - **CSV first, no subscription**: `hobbyjogging-import strava <zip|dir>`
      reads `activities.csv`, `bikes.csv` and `shoes.csv`. It matches by the
      export's date zone (`--date-zone auto|local|utc`) and falls back to the
      exact-twin rule. Distance is km by default (`--distance-unit m` for
      single-column exports). It writes nothing for an unmatched row today;
      the per-source create policy (item 40) makes that choice configurable,
      and this athlete's config keeps Strava at `ignore` (social + gear only).
    - **Text target**: title and description are written to `activity_social`
      first, always. A per-source target (item 40) may also promote them to
      `activities.name`/`description`; the default is social, because a
      promoted title feeds `classify()` and can flip a run's category
      ("Race you to the bakery" → race, a quality session). Descriptions do
      not feed the classifier.
    - **Gear**: exact normalized name links to existing equipment; an unknown
      name creates `strava:gear:<slug>` with the CSV brand/model; a matched
      row is never rewritten. The CSV has no gear distance or retirement date,
      so derive distance from the linked activities.
    - **Real export (Nov 2026)**: the 2026 archive is wide (`Distance` and
      `Elapsed Time` repeated, the second `Distance` in metres) and its
      `Activity Date` is the account timezone (UTC here). Applied: 2,554 of
      2,590 social rows, 35 unmatched (mostly other sports or genuine distance
      disagreements), 1 ambiguous; 5 bikes, 3 new equipment rows, 2 linked,
      64 activity links. A re-run is a no-op for social rows.
    - **Remaining**: optionally add the API for continuous sync and comments.
      The Strava-only creation question is settled — every source that yields
      activity rows may create, the per-source policy decides (item 40), and
      this athlete's config keeps Strava at `ignore`.
    - **API, deferred**: OAuth refresh token; app creation requires a Strava
      subscription in 2026; single-player reads are 100/15 min and 1,000/day.
      `suffer_score` is not `training_load`.
17. **Inputs vs projections: the manual layer, derive check and rebuild**
    (core + import + maintenance; phase 2, before item 38). Principle 3 stays:
    ownership is owner-based with per-field ranked exceptions and a review item
    on disagreement — no global source order. The ownership pointer is an
    **input** (a recorded decision); the canonical row is a **cache** rebuilt
    from inputs: payloads, pointers, manual edits, links, exclusions and review
    answers. The manual layer, the declared mapping, the derive check and the
    rebuild have landed; item 34's overlay export and fresh-database proof
    remain.
    - **Manual input layer (done Nov 2026, schema v23)**:
      `activity_manual_fields` holds one row per `(activity, field)` with
      either a `value_json` (a manual value) or an `owner_source` (a manual
      ownership decision), never both. `set_manual_field` keeps the derived
      pointer and its snapshot; `clear_manual_field` restores it (or the
      column default), so the stale-value bug is gone. Triage `(t)` records an
      owner patch for every field the force took, and another source can no
      longer override it. The migration copied the 73 existing manual edits.
      Force decisions made before this change are indistinguishable from a
      normal source win and cannot be recovered.
    - **Declared mapping (done Nov 2026)**: `hobbyjogging_import.derive`
      declares `FIELD_MAPS` per source (Intervals, FIT, Runalyze, Strava) and
      `SHEET_MAPS` per worksheet, with named transforms for units, sport
      vocabulary, dates and the device id. Contract tests compare every map
      with its importer, so a remap is a one-line, reviewable change.
    - **`verify_canonical` (done Nov 2026, read-only)**: derives each owned
      field from the manual patch → owner patch → stored pointer → payload and
      diffs it against the stored value. On the real DB: 4,143 activities,
      68,001 owned fields, **0 drift, 0 dangling, 0 unmapped**. It is the gate
      before a rebuild; run `maintenance run verify_canonical`.
    - **`recompute_canonical` (done Nov 2026)**: projects every owned field
      from the manual value, owner patch or stored pointer and writes it back
      through `project_activity_field`. On the real DB it is a no-op: 68,001
      fields, 0 written, 0 dangling. It never re-decides ownership and never
      touches links, exclusions, review answers, child tables or entity rows;
      manual edits are applied last. A mapping change is now a recompute, not
      a re-import.
    - **Documented**: ARCHITECTURE gains the inputs/projections paragraph; the
      pointer is described as a decision, not a derivation.
    - **Not doing**: a total priority order, a `redecide_field_owners` replay
      and a virtual read path. The pointer stays the decision of record; a
      rebuild that wants to change it is a separate, explicit task.
    - **Companion**: item 34 exports the overlay and proves the rebuild on a
      fresh database; item 38 consumes the mapping for `activity_metrics`;
      item 40 shows the mapping and the policy in the settings report.
    - **Order**: manual layer → mapping → `verify_canonical` → rebuild (all
      done). Item 34 and item 38 consume the result.

20. **Intervals' own metrics as a cross-check** (lab first, then reports; any
    time). The payload carries `decoupling`, `efficiency_factor`,
    `icu_intensity` and `icu_variability_index`, computed independently of
    ours. Compare them with our efficiency and intensity on the same activities
    to catch a formula bug before adding another derived number. Follows the
    metrics gate: a lab script first, a card only if it earns one.

62. **Session metric charts** (reports; small, phase 3, after item 38).
    `activity_metrics` now carries cadence, stride, running dynamics, power,
    calories, GAP and altitude, and the session report prints the two lines.
    What remains from item 38 is the visual layer: cadence/stride trends,
    a power or dynamics scatter, and calories/altitude over time, all over
    stored data. No schema change; follow the report parity rule (CLI and
    dashboard), and keep derived metrics (decoupling, efficiency, critical
    speed) in the lab with a card rather than adding them here.

64. **Pace/HR outlier calibration** (lab + import; after the lab). The first
    pass at 3.5 MAD / 12 bpm flagged 37 gross points, many legitimate, so the
    rule is not enabled. Calibrate on steady easy/recovery runs, excluding
    trail, race and interval sessions and explaining heat/elevation, then add
    the review rule only if the steady subset is clean. Evidence belongs in a
    lab script and a metric card first.

65. **Localhost table editor (65b)** (reports + import; later chunk). The
    brush (65a) is done: the stdlib server, filters, batch, dossier, health,
    status/reopen and source links live in the import `app/` and
    `hobbyjogging-import brush`. 65b extends the same server into the general
    table editor; the CLI stays the reference.
    - **Stack**: the stdlib `ThreadingHTTPServer` + server-rendered forms
      from 65a; revisit Flask/Bottle only if the editor outgrows it.
    - **Scope**: a table editor for activities, races, equipment, thresholds,
      periods, events and routes. Editable = inputs/decisions (manual activity
      fields, tags, workout sets, equipment links, race results, events,
      thresholds, periods, routes, social, review answers, exclusions);
      read-only = canonical projections, classification, zone times, metrics,
      source payloads/FIT, weather feed and `edit_log`; intervals and laps
      become editable inputs through item 92a.
    - **Create/delete**: no manual activity create at first; manual race,
      event, equipment, threshold, period and route rows are allowed; delete
      is exclusion, retire or remove, never a hard delete.
    - **Semantics**: manual values outrank imports; show the owner and a
      "revert to source"; undo is a new manual write, never a log edit;
      validation uses `values.py` and the canonical vocabularies; bulk actions
      preview, confirm and manifest, with a backup or an overlay export. Build
      the small missing write surfaces per table first (manual event, route
      link, social text, weather fallback, race `performance_excluded`); the
      UI never runs its own SQL. Keep the server in import until the editor
      justifies `hobbyjogging-app`.
    - **Tests**: handler/action tests on a temp DB, no browser automation;
      CSRF/Origin, validation errors, redirects and `edit_log`; the CLI and
      browser agree; the public demo never serves a write endpoint.
    - **Acceptance (65b)**: the same no-terminal check for the table editors;
      only inputs change, every write lands in `edit_log`, and the CLI and
      browser agree.

92. **Interval/lap overrides and GPS quality evidence** (core + import +
    maintenance + reports; with 65b; split into 92a and 92b). The 2026-12-11
    glitch showed that a measured rep can be wrong while the speed stream is
    fine, and that no correction survives today: the Intervals refresh
    replaces the whole interval set, a FIT re-import replaces the device laps,
    and a raw row edit is unaudited and absent from the overlay. The session
    distance can already be pinned with `activity edit <id> --distance …`; a
    FIT editor is a separate project, and editing the archive alone leaves the
    Intervals-owned distance and interval set untouched.
    - **92a · Manual interval/lap override** (core + import + maintenance +
      reports). A `source='manual'` set in the existing `activity_intervals`
      and `activity_laps` tables, written through the writer with `edit_log`;
      `repository.activity_intervals`/`activity_laps` prefer it, so the
      subT/work-rep points and the zone derivation follow without per-consumer
      changes. `replace_activity_intervals` must skip a manual set (laps are
      already replaced per provenance, so `manual` survives on its own);
      export and import it in the manual overlay (version bump; rebuild
      already copies both child tables). CLI first: `activity interval edit
      <id> --rep N --distance … --duration …` with `--clear`, `--history`,
      `--dry-run`, and the same for a lap; the 65b editor consumes it. A
      corrected rep does not pin the session distance; that stays the explicit
      `activity edit --distance`. Tests: an Intervals refresh and a FIT
      re-import keep the manual set; overlay round-trip; rebuild; zone times;
      reports; revert; demo. Acceptance on a copy: the 2026 rep 5 (186 s,
      ~900 m) replaces 1121 m, and the subT point and pace zone times move to
      it while the raw FIT and provider payload stay unchanged.
    - **92b · GPS quality evidence** (maintenance + reports; after 92a). The
      `bad GPS` tag is the curated truth but only two activities carry it
      (2026-12-11 and 2024-08-12), and they are different shapes: a localized
      burst (~168 m phantom, 1.4 % of the session) and a session-wide 6.7 %
      distance/speed bias. Position teleports are common in city runs (~15 %
      of a 300-session sample), so they cannot open review items; the strict
      sustained distance-vs-speed burst (≥1 % of the session) flagged 0.7 %
      and caught 2026 but not 2024. Build it audit-only first: a
      `gps_quality` summary (phantom metres, burst timestamps, session bias,
      teleport count) cached by FIT checksum behind an `audit --gps` flag
      (~10 min for 2,883 files uncached); promote to a non-hiding
      `consistency` review item only after calibration. The sheet also marks
      approximate distances: `Trainigstyp='u'` on 33 rows (2011–2017, no FIT,
      “Strecke ungefähr”/“Weg ungenau”), readable only from the raw sheet
      payload because the sheet codes were dropped from tags; add a backfill
      that records `distance_estimated` for them.
    - **Not**: editing the FIT archive in place. It is the raw record, the
      import keys on its checksum, and the platform copy would still differ.

73. **Place tags become routes** (parked: lab; no active code).
    **Deferred 2026-11-27**: route identity is unresolved and the only
    consumer is the session line; the lab may test whether a route-use view
    adds value. Promote only through the METRICS gate; otherwise close.
    393 active activities (2021–2026) carry one of 30 geographic tags —
    `Wienerberg` 44, `kanal` 43, `hauptallee` 34, `Arsenal` 30, `Prater` 27,
    `donaukanal` 27, … — and **none links a route**; `activity_routes` is
    sheet-only and stops in 2019 (384 links, 36 routes). Runalyze
    `recurring_route` is not a substitute: 2,777 payloads carry 2,504
    mostly-singleton ids.
    - **Why it is parked**: a tag can name a *place*, a *route*, a
      *surface* or an *event*; `kanal`/`donaukanal` and
      `Wienerberg`/`Wienerbergteich` may or may not be the same loop. Decide
      the identity (place vs route), who curates aliases, whether a route may
      have several places, and whether a tag route may coexist with a sheet or
      manual route before building the backfill.
    - **Kind**: add `place` to the tag lexicon for the geographic tags; the
      remaining unmapped tags (people, errands, events) stay unmapped.
    - **Identity**: a tag-derived route is source-scoped
      (`runalyze:tag:<slug>`) and never merges with a sheet route; normalize
      only the aliases that are explicitly accepted, in one small map beside
      the lexicon.
    - **Backfill** `routes_from_place_tags_v1`: create the route and link the
      activity with `source='tag'`, idempotent; a manual route link wins.
    - **Acceptance**: modern route coverage is non-zero and the session report
      shows the place; the sheet routes are untouched; a re-run is a no-op.

77. **Manual bike assignment for rides without one** (import + maintenance;
    deferred until item 65b, the table editor). **Deferred 2026-11-27**: the
    period mapping is a batch edit and belongs in the browser's batch actions,
    not a CLI; the 236 rides are a known, accepted gap until then. 236 active
    rides have no bike link: 2013 3, 2019 23, 2020 61, 2021 11, 2022 15,
    2023 53, 2024 60, 2025 5, 2026 5. Two carried only the Lunge Fis shoe
    (item 68 removed it). The sheet ends 2021, the Strava gear field is empty
    for 2022–2023, and Runalyze has no 2023 links, so the usual bike is the
    athlete's knowledge, not a payload.
    - **Shape**: a browser batch action "assign bike to a date range / selected
      rides" calling the same writer; the CLI `equipment assign` is optional
      and not built now. It links the bike as primary and manual only where
      the activity has no bike; an existing bike or manual link is untouched;
      a shoe-only ride is left for item 68.
    - **Mapping**: filled per period in the private curation list (e.g.
      2023-05-05..2023-11-24 → Mery); the action prints the affected rides
      and skips the rest.
    - **Acceptance**: the browser lists the rides per period; only gaps
      change; `is_manual=1`; a re-run is a no-op; a trailer ride keeps Bob
      secondary.

81. **Gear subcategories and target mileage** (core + import + reports;
    schema migration, not small). `equipment.type` is only shoe/bike/other, and
    every shoe without an explicit target gets the single 800 km
    `DEFAULT_SHOE_TARGET_M`. Add a subcategory — race, trail, daily,
    supertrainer, barefoot, hiking, … — with a default target per subcategory
    and `target_distance_m` as the per-item override.
    - **Schema**: additive `category TEXT NOT NULL DEFAULT ''` on `equipment`
      (migration); an empty category keeps today's single default.
    - **Vocabulary**: one small map in core (labels and default targets), like
      `sports`; the athlete's numbers live there, not in the report code.
    - **Writer/CLI**: `equipment add/edit --category`; a manual category is
      never overwritten by a later sheet or Runalyze gear import; `equipment
      list` groups by it.
    - **Reports**: the Gear tab groups shoes by subcategory, colours the
      mileage chart by it, and marks a default target versus an explicit one.
      The usage view still counts every link (item 70).
    - **Acceptance**: a race shoe with the race default shows that target; an
      explicit target wins; a reimport keeps a manual category; the Gear tab
      groups by subcategory; existing totals do not change.

87. **Non-canonical sport values from the athlete2 bulk import** (core +
    reports; small). The 2026-12-04 import produced `mountaineering` (15 open
    conflicts), `klettern`, `handbike` and `wassersport`. `wassersport` is
    settled: Strava's German label maps to `kayaking` in `sports.py` (the
    linked FIT file reports `kayaking`), so a recompute canonicalizes the
    stored value and the source disagreement disappears. `canonical_sport`
    still passes the other three through normalized, so they sit outside
    `CANONICAL_SPORTS` and the reports and quality rules do not recognize
    them. Decide each: add
    a canonical sport (label, groups, no-distance flag) or map it to an
    existing one (`handbike` → ride and `mountaineering` → hike are
    candidates; `klettern` has no canonical home). Do not guess silently:
    record the decision in `sports.py` with a test, or list the value as an
    accepted passthrough in the audit. The import sport-specificity item must
    not accept the remaining values until they are settled.
    - **Acceptance**: every value the athlete2 bulk import produced is
      canonical, mapped, or an explicit accepted passthrough; the sport audit
      has no unexplained values; reports group them consistently.

89. **Lactate tests** (lab first, then core + import + reports; may need
    schema). The log has speed/HR test blocks (`Geschw/Puls Test` and the
    `Leistungstests` splits) but no lactate layer: no mmol/L stages, no
    LT1/LT2 derivation and no comparison with the threshold snapshots. Start
    in the lab with one or two tests: read the stages, derive LT1/LT2 (2/4
    mmol or baseline+1 — the lab decides), and compare the resulting speed
    and HR with the threshold in force. If it passes the gate, add the test
    stages as an input (sheet columns and/or a manual `lactate-test` surface),
    a small curve/detail report and the threshold comparison. Not small:
    likely an additive schema and a backfill; never invent a missing lactate
    value.
    - **Acceptance**: a test's stages and derived LT1/LT2 are stored and
      rendered; the comparison names the threshold snapshot; a test without
      lactate values is reported, not guessed; a re-import is idempotent.

90. **Opt-out races for performance predictions** (core + import + reports;
    additive schema). A race run as a workout (not all out) still feeds the
    race prediction and the LT-speed/threshold race-pace points. Add a manual
    per-result flag (`performance_excluded` 0/1, default 0), settable through
    the `race-result` surface and preserved by the overlay/rebuild.
    `race_prediction`, its anchor/fit and the threshold race-pace points skip
    flagged races; the results and PB tables keep them, labelled "not all
    out". The decision is manual, never inferred from the split or weather.
    - **Tests**: the prediction fit ignores a flagged race; the PB keeps it; a
      rebuild preserves the flag; the label renders; a re-run is a no-op.

91. **More Garmin recovery metrics** (core + import + reports; additive
    schema). The Garmin daily summary already carries recovery data the
    importer drops: body battery (wake, highest, lowest, most recent, during
    sleep, charged/drained), stress (average, max, qualifier and the
    rest/low/medium/high durations), respiration (average waking, highest,
    lowest) and the HRV summary (status, weekly average, baseline, feedback).
    Sleep score/stages and training readiness are not in the summary; probe
    the sleep-detail and readiness endpoints on the real account before
    promising them (the current docstring says sleep detail/score are not
    exposed).
    - **Schema**: add the daily scalars to `wellness_days` (nullable, like the
      existing sleep/SpO2/weight fields), extend `WELLNESS_FIELDS` and the
      fill-only `upsert_wellness`; keep intraday series in the raw payload. A
      long `wellness_metrics` table only if the field count grows further.
      Additive migration. The sleep score is Garmin's own value passed through
      Intervals, so reuse the existing `sleep_score` (and `sleep_quality`
      where present) rather than adding a separate column.
    - **Import**: map the summary fields (Garmin fills NULLs; Intervals stays
      the day's owner), parse the HRV status/baseline, and add the sleep/
      readiness endpoints only if the account returns them; a missing endpoint
      is a warning, not a failed sync.
    - **Reports**: the Recovery tab/report gains body battery, stress,
      respiration and HRV status; sleep score/stages/readiness if available.
      Raw vendor values only, no invented composite; CLI parity.
    - **Tests**: a summary with the fields fills them; a re-import is a no-op;
      an Intervals-owned field is not overwritten; missing endpoints warn.

23. **Portability for a second user** (core + import + reports + CI; phase 2 —
    the acceptance checklist for the phase-2 exit test). The model is portable
    already: canonical activity, owner-based fields with ranked exceptions, the
    migration machinery, the importers, reports over `DataSource`, the
    synthetic demo. What is personal is the defaults. **One athlete per DB**;
    the second athlete's data stays private; there is no multi-tenant schema.
    Fix the generic code, do not fork it.

    **Target profile** (the real athlete's data comes later): Garmin, Runalyze
    and Strava — no Intervals, no sheet. Phase 2 proves the path on a fresh DB;
    the athlete's own run is the later validation. Athlete 2's profile is
    **Runalyze + Garmin, no Intervals**: no activity names, no thresholds or
    zones, tags plus Runalyze's own workout type, and FIT laps for structure.
    It is the acceptance case for 2b (items 49, 51, 50, 52 and 53), and the FIT
    import supplies the device serial, max HR and laps.

    - **Setup (import + CI)**
      - [x] `init` creates and migrates a fresh DB explicitly; a second run is
            a no-op.
      - [x] `doctor` checks `uv`, the DB path and writability, the schema
            version, the FIT directory, that each credential is present, a
            bounded liveness probe where the API allows one (Garmin token
            exchange, Runalyze ping), pending data migrations, whether a
            configured source has gone stale, and the sources file, and names
            what is missing.
      - [x] `sources.toml` alone selects the sources: Intervals and the sheet
            disabled, Runalyze `review`, Strava `create` or `ignore`.
      - [x] `sync.sh` skips an unconfigured source instead of failing on an
            absent credential, and never assumes Intervals.
      - [x] a pull-request workflow runs the four suites plus the demo build;
            today CI only covers pushes to `main`.
      - [x] an MIT `LICENSE`, `.env.example` and a README first-run path (GDPR
            export or `garmin fetch` → `sync`).
    - **Ingestion (core + import)**
      - [x] Garmin FIT is the only device source: `moving_s`/`elapsed_s` fall
            back to FIT through the existing ranked authority, with no code
            change.
      - [x] device identity is FIT-first: app names never become devices, a
            provider name claims the unique FIT device of its model, and an
            unused provider row is soft-excluded (landed).
      - [x] Strava `create` makes a summary activity using the configured
            timezone; title and description follow the text target.
      - [x] Runalyze honours `create|review|ignore`; unmatched rows become
            review items when set to `review`.
      - [x] gear works without a sheet: exact name → new row → ambiguous item,
            with the co-occurrence branch simply never firing.
      - [x] race results arrive without Intervals (Runalyze); no training
            periods and no planned events is an accepted empty state, not an
            error.
    - **Analysis and reports (reports)**
      - [x] no Intervals assumption in the read path: missing thresholds,
            zones, events or wellness degrade to an explicit "not available",
            never a wrong number or a crash.
      - [x] chart ceilings come from the data (landed); the known personal
            constants that remain are `COMPARE_VISIBLE_YEARS`, the compare colour
            anchor and `RACE_DAYS`.
      - [x] the analysis defaults (RPE > 3, 90-min long run, 40–75 min
            efficiency band, subT buckets, 5-bpm HR conflict, 10 %/20 m
            elevation) are one documented module of defaults, not laws.
      - [x] the demo builds from the synthetic athlete and renders every tab,
            so the second athlete's empty paths are exercised too — including
            the effective-VO2max overview and methods card, which is the
            zero-credential install proof.
      - [x] the Runalyze+Garmin profile renders categories, laps/reps, zones,
            load and wellness (items 49–53), and the demo still covers the
            empty paths.
    - **Language floor**: [x] `requires-python` is `>=3.12`; the suites pass
      there and the pull-request workflow runs on 3.12.

    **Acceptance passed 2026-11-24.** A fresh DB with athlete 2's Runalyze +
    Garmin data, no Intervals and no sheet: `init`/`doctor`/`sync` ran on the
    documented path, the dashboard rendered categories, laps/reps, zones, load,
    wellness and races, and `verify_canonical` was clean. The two findings it
    produced (55, 56) are fixed and tested.

    **Out of scope, stated**: multi-athlete, imperial units, a hosted service,
    arbitrary platforms, a per-athlete UI.

24. **Metric catalogue** (docs; decided 2026-11-19). The registry used to
    document only what passed the lab gate, so most computed numbers had no
    reference. The decision: **one document, two jobs.**
    - `docs/METRICS.md` stays the only home. It keeps the promotion gate, the
      short cards for promoted metrics, the rejected list, and a
      **`## Reference catalogue`** table: one line per number or method —
      definition in a phrase, the module that computes it, where it renders.
      It is written; keep it current when a number is added or removed.
    - **No `docs/ANALYSIS.md`.** A second document would restate the same facts
      and rot in a different place.
    - **No dashboard Metrics tab.** The Docs tab already publishes
      `METRICS.md`, so a tab would render the same file twice. Reports item 7
      has no input left under this decision and should be retired there.
    - **No generated registry and no prose-grep test.** A test that asserts
      every `analysis/` module is named is fragile and proves only that a name
      appears; the catalogue is hand-written and checked in the periodic
      cleanup (item 28).
    - **Where the detail lives**: a formula, its validation and its caveats
      belong to the promoted card or to the module's docstring — the catalogue
      only names the path. Paper references belong to the card that promotes a
      number, not to a shared bibliography; coaching conventions say so.

25. **LLM coaching workflow** (root + reports; immediate chunk). The workflow
    exists but lives outside the repo: another model reads the Markdown reports
    and plans through a terminal agent, discusses them, and writes a coaching
    note as Markdown that could be shown in the dashboard. Nothing defines
    where that note lives,
    what shape it has, or how the dashboard finds it. ARCHITECTURE already plans
    a deterministic "LLM coaching bundle" and an append-only decision log; this
    item makes the real workflow first-class and feeds that plan.
    - **Notes**: a `coaching/` directory of committed Markdown notes, one file
      per session, with front matter (`date`, `period`, `focus`, linked
      events) and sections (state, assessment, decision, next). The decision
      section *is* the append-only decision log ARCHITECTURE asks for.
    - **Input**: the model reads reports through the CLI on demand (`session`,
      `period`, `races`, `plan`) rather than a giant dump. A
      `reports.sh coaching-bundle` command would emit a compact digest — goals,
      planned events, load and recovery trends, key sessions, explicit caveats
      — plus pointers, bounded in size and reproducible for a date range.
    - **Continuity**: a session starts by reading the last N notes, so a
      recommendation and whether it was followed carries over; the next note
      records the outcome.
    - **Write safety**: the model never writes the database. Reports stay
      read-only and the only write is the note file.
    - **Dashboard**: a Coaching tab with the latest note rendered and an index
      of past ones, through the Markdown-to-HTML path the Docs tab already
      uses. The public demo builds from the synthetic database and must not
      ship real notes — exclude `coaching/` when a demo label is set, or ship a
      synthetic example.
    - **Later**: plans authored as events instead of prose, which ties into the
      platform-independence item.
    - **Open questions**: committed notes or local-only; one file per session
      or per week; JSON, Markdown or both for the bundle; and whether the tab
      is "Coaching" or part of "Docs".

26. **Keep the demo data current** (reports; recurring — the phase-2 install
    fixture and each release). The synthetic demo is
    now both the public face and a smoke test — it builds in CI on every
    relevant push. But `demo.py` predates the newest features, so a tab or chart
    that reads a new field (max HR, elevation, weather, devices, routes, Strava
    notes, thresholds and zones, fartlek) renders empty and the demo stops
    proving the feature works.
    - **Rule**: a change that adds a user-visible field, chart or tab updates
      `demo.py` in the same work; the demo build is part of the acceptance
      check, and it already runs in CI.
    - **Coverage check**: a `demo-db --check` (or a test) asserting that every
      report and dashboard tab renders non-empty content from the demo
      database, so a feature without demo data fails loudly instead of showing
      a blank card.
    - **Recurring review**: at each release tag (item 22) and schema bump,
      re-read the feature list against the demo and fill the gaps. Keep the seed
      fixed so the output stays deterministic and diffable.
    - **Open**: how realistic the synthetic athlete should be — a plausible
      build, a taper, a race, a couple of devices — versus how much to leave
      empty so the "no data" paths stay exercised.

27. **Performance budget** (reports + import; immediate chunk; watch, do not
    optimise blindly). Sync and dashboard run times grow with the data. They
    are not yet a nuisance, so the work is to measure, record and notice — and
    only optimise when a ceiling is crossed.
    - **Baseline** (real DB, 4,136 activities): a full dashboard build takes
      **~5 s and issues 6,803 SQL queries** — 4,457 `activity_intervals` calls,
      219 `activities(start, today)` range loads and 95 lap loads.
    - **Instrument**: a `--timing` summary on the CLI with per-phase numbers
      (read, analysis, charts, write), plus one line at the end of a dashboard
      build and of a sync, so a regression is visible in the log.
    - **Budget**: a ceiling (for example dashboard under 15 s on the real DB)
      that counts as a bug when crossed; re-record the numbers at each release
      tag (item 22).
    - **Suspects, in order**: per-activity interval/lap lookups inside loops;
      each dashboard section loading its own `activities()` range (219 calls
      per build); per-activity `classify()`; chart rendering.
    - **Cheap first**: a read-only per-build cache on `DataSource` —
      `activities()` by range and `activity_intervals()`/`activity_laps()` by
      id — removes most of it without touching the analysis code. Do that
      before rewriting queries.
    - **Tests**: bound the query count on the demo database, so a new N+1 fails
      the suite instead of the wall clock.

28. **Periodic cleanup pass** (all packages + docs; recurring). Nothing guards
    readability automatically: no linter is configured, and documentation
    drifts toward duplication. Human review is the guard, and the cadence is
    event-driven rather than calendar-based.
    - **Triggers**: a **phase boundary** (one session); **before extending a
      package** (the cheap one — review the package you are about to grow);
      **each release tag** once item 22 lands (today the phases are the
      anchor); and the **boy-scout rule** in every session.
    - **File budget**: a source file stays under 1,000 lines. A new file over
      it is a design decision, not drift; the known giants are a short
      allowlist that only shrinks (item 45, `tools/check_size.py`). A package
      that grows more than a quarter in one phase gets a pass before the next
      phase starts.
    - **Docs, done once (2026-11-19)**: the root `## Done` list is a short
      "recently landed" list and the landed Runalyze milestone is a summary
      rather than a phase log. Package lists trim their own `## Done`
      sections; they are not root edits.
    - **Docs, every pass**: sweep for facts stated twice (the phase paragraph,
      the roadmap pointer, the schema version) and for entries that restate
      git history.
    - **Code**: dead exports (start with `analysis/__init__`), unused flags and
      parameters, duplicated helpers, and a file that has outgrown its
      purpose. No `TODO`/`FIXME` markers exist today — keep it that way.
    - **Mechanical guard**: `tools/check_size.py` (item 45) fails a new
      oversized file. `ruff` remains an open question — it would catch unused
      imports and enforce formatting, at the cost of a first pass of violations
      and config churn; decide after phase 2.
    - **Acceptance**: no dead exports, no duplicated doc sections, no file that
      has outgrown its purpose without being split or trimmed.

29. **Detach the lab into `laufen_private`, keep the bench** (root + reports;
    done 2026-11-24). The lab's scripts and notebook carry personal research
    and findings and no longer live in the project repo; the bench ships so
    another user can run their own.
    - **Split (done)**: `experiments/` keeps the rules and `template.py`;
      `lab.sh`, the gate in `docs/METRICS.md` and the Lab tab stay. The 19
      scripts and the candidate table/notebook moved to
      `~/projects/laufen_private/lab/` (the existing private repo).
    - **Env vars (done)**: `shell.py` writes plots to
      `HOBBYJOGGING_LAB_OUTPUT_DIR` (default `data/lab`);
      `HOBBYJOGGING_LAB_DIR` now names the notebook and defaults to
      `experiments/`, so a fresh clone still works.
    - **Dashboard (done)**: a local build renders the shipped bench rules plus
      the notebook and scripts from `$HOBBYJOGGING_LAB_DIR`; a demo build never
      reads that directory and shows the bench guide only.
    - **Evidence split (done)**: `docs/METRICS.md` keeps the contract, the
      baselines and the aggregate statistics; the private narrative is the
      notebook, referenced by name.
    - **Risks accepted**: two repos to clone on a new machine; `lab.sh` fails
      clearly when an explicit lab dir is missing; CI never needs the private
      repo; the moved scripts keep their content but not their in-repo
      history.
    - **Related**: item 23 (its lab case), item 26 (demo upkeep) and item 25 —
      the coaching notes will live in the same private repo.

31. **Efficiency over all activities** (lab first, then reports and the card;
    any time after the gate). The steady aggregate stops at 75 min (`STEADY_DURATION_BAND`), so a long run
    contributes nothing to the trend; it used to start at 45 min as well.
    - **40-minute floor (landed).** The duration model gives `+135/T` bpm, so a
      40-minute run reads about 1.5 % lower than a 60-minute one; inside the
      40–75 min band that spread is acceptable while the band is printed. On the
      real log it added 26 steady runs over the last year (108 → 134) and 314
      all-time (1,165 → 1,479), moving the aggregate by 0.002 and 0.001. The
      card now says 40–75 min.
    - **An all-runs series.** Every run with HR, distance and duration, as a
      second labelled line beside the steady aggregate — never merged into it.
      The card's Comparability caveat says whole-session interval averages are
      not comparable to steady runs, so the two have to stay visually distinct
      and separately labelled.
    - **Lab first**: does the all-runs series track the steady one, and is it
      more reliable (more n) or noisier (protocols mixed)? Split-half
      reliability and a year-by-year comparison, per the gate in
      `docs/METRICS.md`.
    - **Card**: if it lands, the efficiency card gains the 40 min floor, the
      all-runs series and the reason they are not merged.
    - **Split**: the implementation lives in the reports list, under the
      efficiency-scope item; the lab files the candidate row in
      `experiments/README.md` and runs the split-half comparison. The root
      session updates the card.

32. **Explicit ownership on the todo lists** (docs + tools). Each package has
    its own `NEXT_UP.md` and the root list tags items with their packages, but
    ownership is prose: an item says what blocks it, not who owns it, and the
    numbered cross-references break silently when the root list is renumbered —
    which happened twice in one session.
    - **Check (done)**: `tools/check_todos.py` fails when a package list
      references a root item that does not exist, or when a root number appears
      twice. It runs in the CI test job, so a renumbering cannot land with a
      dangling pointer.
    - **Convention**: `AGENTS.md` says a package session starts from its own
      list and treats root items as dependencies, not work.
    - **Target format** for new or edited package items: one line —
      `Owner: <pkg> · Needs: root #N (title) · Status: blocked|ready` — so the
      state is visible to an agent that only reads the package list.
    - **Open**: whether the root items also get an owner line, and whether the
      check should compare the parenthetical title with the root item's title
      (fragile — probably not).

33. **Efficiency fallback when no resting-HR baseline exists** (reports + card;
    any time, and it helps the phase-2 athlete without wellness history).
    `robust_baselines` returns `None` for a date before the first wellness
    sample, so `excess_beats` yields `None` and efficiency is `-` for the whole
    pre-Sep-2022 log — eleven years of activities.
    - **Backward fill**: for a date before the first sample, use the earliest
      available 365-day median (the first baseline) instead of `None`. It is
      data-driven and continuous at the boundary, with no invented number.
    - **Last resort**: a configured resting HR only when the wellness table has
      no resting HR at all (an athlete with no recovery metrics), set the same
      way as the threshold snapshots — a documented default or a manual/dated
      value — not a hard-coded number buried in the renderer. The default needs
      no schema; a manual snapshot would add `resting_hr` to
      `athlete_thresholds` and the `threshold add` surface.
      `resting_hr_baselines` already accepts `fallback`, but no caller passes
      it, so wiring it is part of this item. Print it as an assumption.
    - **Mark it estimated**: the lookup returns the value plus an `estimated`
      flag, so the session report and the activities column can say "estimated
      baseline" while the trend aggregates keep using measured baselines only —
      an estimated period must not look measured.
    - **Guard**: keep `avg_hr − rhr ≥ 10` and reject a fallback outside a
      plausible 35–70 bpm range; a too-low fallback inflates efficiency.
    - **Card**: the efficiency card records the fallback, when it applies, and
      why the trends stay measured-only.
    - **Tests**: an activity before the first wellness day gets a value with the
      estimated flag; a database with no resting HR at all gets the configured
      fallback, also flagged estimated, and a manual resting-HR value wins over
      it; the compare and overview aggregates still exclude both; a fallback of
      0 or 200 is rejected.

34. **Manual-layer export and rebuild check** (maintenance + core; done
    2026-11-24, the safety gate). The raw layer is preserved and SQLite stays
    readable, so the data does not disappear; what dies with the code is the
    *meaning*: which values were overridden, which sessions were deliberately
    excluded, which conflicts were decided.
    - **Export (done)**: `maintenance export-manual` writes JSONL — the
      `activity_manual_fields` overlay, manual workout sets, manual tags,
      manual equipment links, activity exclusions and the ignored/resolved
      review answers — and `import-manual` re-applies it to a database with the
      raw/structural layer. The format has a version header, sorted records and
      no timestamps, so it is diffable. On the real DB: 73 manual fields,
      529 manual set records, 8 exclusions and 734 review answers; 1,345
      lines, about 300 KB.
    - **Rebuild proof (done)**: `maintenance rebuild --source DB` copies the
      raw records, activity identities, links, ownership pointers, devices and
      equipment into a fresh schema, applies the overlay, projects
      `local_date`/`sport` first, runs `recompute_canonical`, and diffs every
      canonical value and the exclusion set; it also checks that the FIT
      archive files the raw records point at are present. On a copy of the real
      DB: **4,149 activities, 91,278 values, 0 drift, 0 missing, 0 extra, 8/8
      exclusions, 2,864 FIT files present** in about 2 s. It does not re-import
      from the network, re-match activities or re-decide ownership; the
      pointers stay the recorded decisions, and the proof is the projection.
    - **Placement and cadence**: the overlay lives in `laufen_private` next to
      the database (`hobbyjogging.manual.jsonl`) and is exported at each release
      tag. It is not a backup; `sqlite3 .backup` remains the safety net.
    - **Not doing**: a CSV/JSON export of the whole canonical database, and
      re-importing the FIT archive just to rebuild scalar fields.
    - **Why first, though it is insurance**: it protects the decisions and the
      design claim if the project is handed over, and the empty diff makes
      every later phase confident in `recompute_canonical`.

39. **Running-only load card** (docs; done 2026-11-19). The card is in
    `docs/METRICS.md` under Promoted, with its load row in the reference
    catalogue; the reports code landed in `66dd91b` and the evidence is
    `experiments/cross_training_load.py`. The number stays only so the reports
    list's handoff pointer keeps resolving.

40. **Import policy, settings view and source configuration** (core + import +
    maintenance + reports; done). Every source that yields activity
    rows may create; what varies per athlete is policy, not capability.
    - **Done (Nov 2026)**: `SourceProfile` declares `yields_activities` and
      `creation_fields` (no create/enrich role). `sources.toml` (or
      `HOBBYJOGGING_SOURCES`) carries `enabled`, `create`, `title` and
      `description`; unknown keys and impossible values fail loudly. The
      resolved policy is printed and recorded in the import run.
    - **Policy**: `create | review | ignore` for Strava and Runalyze; the
      recording sources (FIT, Intervals, sheet) always create and use
      `enabled`. `--create` / `--no-create` override one run.
    - **Ladder guard**: create only when there is nothing to review; a
      rejected candidate becomes a review item, not a duplicate.
    - **Create paths**: Strava and Runalyze create a summary activity when
      configured (Strava needs the configured timezone; its title and
      description still go to `activity_social`). A `review` outcome queues a
      `create_activity` item; triage `(c)` creates it from the stored values.
    - **Text targets**: Strava's title/description go to `activity_social`
      (default) or the canonical `name`/`description`; a promoted title feeds
      the classifier. `sources.toml` is the switch, so no separate promote
      command is needed.
    - **Settings view**: `hobbyjogging-import sources` prints the effective
      policy; `hobbyjogging-import settings` (also `reports.sh settings`)
      renders sources, field rules, matching, review categories, causes,
      classification and the payload mapping. The report delegates to the
      import package because it owns the rules and the mapping.
    - **Remainder, decided (2026-11-19)**: the recording sources keep `enabled`
      only. A recording source's unmatched row is the recording itself, so
      "do not create" would discard the only copy of the activity; there is no
      create policy to wire. `promote_social_text` is the existing
      `sources.toml` text target, not a command. The **dashboard Settings tab**
      stays optional reports polish (the CLI report already covers the
      question); the registry extension is unnecessary because the settings
      report renders quality and causes from the import side.
    - **Not doing**: migrating FIT/Intervals/sheet onto `decide_match`, a
      primary-source rank, and an import-order key in `sources.toml`.
    - **Sequence**: done; item 23's second-athlete test is the acceptance test.

41. **Device identity for provider-derived devices** (core + import +
    maintenance; done — bug fix, any time). The reports handoff
    (`packages/hobbyjogging-reports/NEXT_UP.md`, "Handed off: device
    identity") is the evidence: two provider rows duplicate FIT devices, app
    names become devices, and the provider casing flips on refresh. The rules
    are in ARCHITECTURE ("Device identity"); this item carries the import fix
    and the backfill.
    - **Import package**: skip app names (`Runalyze`, `Garmin Connect`,
      `Strava`, `intervals.icu`) in `intervals._device_id`; require a serial in
      `fit_import.device_id_from` (a serial-less FIT upload is not a device);
      normalise the provider name to title case and never overwrite an
      existing `devices.name`; map a provider name onto the unique FIT device
      (same manufacturer and product) instead of creating an `intervals:` row.
      Ambiguous models keep the provider id.
    - **Backfill `device_identity_v1` (applied Nov 2026)**: reassign the two
      `intervals:garmin-enduro` activities — Ramsau am Dachstein Surfing
      (`31bdd2f2-949a-5971-874e-c6a2b4a810a7`, 2024-08-04) and Vienna Cycling
      (`37a1b0a9-4316-52f7-b725-1bf55883ff3b`, 2025-09-04) — to
      `fit:garmin:enduro:3386253273`; set `device_id = NULL` on Höchst Other
      (`2e7411a6-2be1-581d-b15a-7608948d4129`, 2025-07-08,
      `intervals:runalyze`). The two 2019 "Garmin Connect" activities stay
      NULL.
    - **Tail (done Nov 2026)**: `devices.excluded_at` (v24) and the
      `TrainingRepository.devices()` filter; `device_identity_orphans_v1`
      soft-excluded the two unused provider rows (`intervals:garmin-enduro`,
      `intervals:runalyze`). The device report lists the four FIT devices only;
      never hard delete.
    - **Acceptance**: the device report shows one Enduro row, no app-name
      device rows, and a re-import leaves the stored ids and names unchanged.
    - **Reports**: no change; the hover id stays for a genuinely provider-only
      device.

44. **Sync covers every configured source** (import + maintenance + reports;
    done 2026-11-24). `hobbyjogging-import sync` runs the whole configured
    pipeline and `sync.sh` adds the stored derivations and the dashboard.
    - **Done**: Garmin, Intervals, the FIT archive, a budgeted Runalyze
      `enrich --since <last success − 14 d>`, the offline `runalyze gear` and
      `vo2max` passes, race results, and the newest **unimported**
      `export_*.zip` from the Strava drop directory. A `429` or a missing
      credential is a warning with a pending count, never a failed sync.
    - **Order**: fetch → offline derive → maintenance recomputes → review scan
      → dashboard. A disabled source or a missing credential prints a skip; a
      configured source that fails is reported and the rest still run.
    - **Freshness**: `hobbyjogging_import.freshness` reads the last successful
      run per source, the imported Strava export paths and staleness; `doctor`
      reports them. A dedicated CLI report stays optional.
    - **Acceptance (verified on a copy)**: one command brings every configured
      source in; a second run is a no-op for unchanged data; removing one
      credential skips that source and leaves the others working.

45. **Readability baseline pass** (reports + tools; done 2026-11-24, phase 3
    first, reports session). The codebase was not bloated yet, but reports and
    import were two-thirds of it and two files were doing too much. Measured
    2026-11-19: reports 75 modules / 22.8k lines, import 41 / 16k, core 14 /
    6.3k, maintenance 33 / 4.6k; `charts.py` 3,610 lines, `writer.py` 2,898,
    and `analysis/__init__` re-exported 154 names.
    - **Done**: `charts.py` is now a `charts/` package split by family
      (overview, volume, load, time, subt, races, compare, gear, recovery,
      vo2max, pace/HR, common) behind the same public imports; it left the
      `check_size` allowlist, which now lists the five cohesive or mechanical
      giants (`writer.py`, `demo.py`, `triage.py`, `runalyze_import.py`,
      `format.py`). The dead `analysis/__init__` exports are gone — the surface
      is 121 names, down from 154 — and `tools/check_size.py` enforces the
      1,000-line budget with that shrinking allowlist and is wired into CI
      beside `check_todos.py`.
    - **Not now**: splitting `writer.py` (cohesive) or `demo.py` (mechanical),
      a linter, package renames, or extracting `hobbyjogging-app` — that waits
      for the front end (the `activity edit` CLI is its reference).
    - **Acceptance**: four suites green, the demo dashboard renders
      identically, the public import paths still resolve, and a deliberately
      oversized new file fails CI.

49. **Runalyze workout type → canonical sets** (import + maintenance; done
    2026-11-24). Runalyze's `type` object is the one classification signal a
    name-less, RPE-less athlete has.
    - **Done**: `hobbyjogging_import.runalyze_types` maps Jogging → `continuous`
      + `base`, Long Slow Distance → `long_run` + `base`, SubThreshold →
      `intervals` + `subthreshold`, by name or abbreviation and case/separator
      insensitive. It is applied on create and as a gap-filler in
      `workout_sets_current` when the classifier and sheet have nothing;
      manual and existing source sets always win. Only run sports are mapped.
    - **Audit**: `hobbyjogging-import runalyze types` prints the distinct
      stored types with counts and the unmapped ones. On this athlete's log it
      finds `Easy Run`/`JOG` mapped and eight unmapped types; the athlete-2
      slice (`Jogging`, `SubThreshold`, `Long Slow Distance`) maps completely.
    - **Not this item**: rep structure and laps (item 51); Runalyze's laps are
      untyped auto splits and never create work reps.
    - **Acceptance**: Jogging runs read easy, LSD long runs and SubThreshold
      quality; a re-run is a no-op; unmapped types are reported; the current
      athlete's Intervals/sheet sets are untouched.

50. **Manual thresholds and local zone configs** (core + import + maintenance +
    reports; done 2026-11-24).
    - **Write surface (done)**: `threshold add|list` writes dated, per-sport
      `max_hr`, `lthr` and `threshold_pace_mps` snapshots with
      `source='manual'`; a re-add for the same date replaces the values. No
      schema change, and `athlete_thresholds_current` only replaces its own
      `intervals` source, so a manual snapshot survives every recompute.
    - **Derivation (done)**: `derived_zone_configs_current` builds a local
      config from the snapshot in force on the activity's date — HR at 80/89/
      100/110 % of LTHR (or 60–90 % of max HR), pace at 75/85/100/110 % of
      threshold speed — and sums lap zone times from the device laps. An
      activity with no applicable threshold, or no laps, stays without zone
      times; an Intervals config and its times always win.
    - **Unlocks**: HR/pace zones for a non-Intervals athlete, the max-HR
      snapshot effective VO2max reads, and threshold-relative subT.
    - **Not**: Runalyze's zone percentages as canonical zones.
    - **Applied**: 242 activities gained a local config and 99 gained lap zone
      times; 2,238 kept their Intervals config, and 1,201 predate the first
      threshold snapshot.

51. **Typed work reps without Intervals** (import + maintenance + reports;
    done 2026-11-24). Athlete 2's FIT archive gives device laps but no
    WORK/RECOVERY typing; `derived_intervals_current` infers them.
    - **Probe first**: one of 782 sampled FIT files carries Garmin
      `workout`/`workout_step` messages (17 steps, `open`/`distance`/`time`
      durations, 50 laps). The steps describe the plan but do not type the
      laps, so a step-to-lap matcher is not justified; the lap heuristic is
      the fallback and a programmed-workout importer stays unplanned.
    - **Heuristic**: run sports only, at least two laps of ≥60 s and ≥100 m,
      no measured interval set, and the gate is the stored `intervals` method /
      `subthreshold` target (Runalyze type, item 49) or a lap-pace spread of
      1.50. A WORK lap is within 1.20 of the fastest third's pace; at least
      two WORK laps and one slower RECOVERY lap are required, so a uniform
      easy run stays laps.
    - **Storage**: `activity_intervals.source` (schema v25) records `intervals`
      or `derived`; `replace_derived_intervals` never touches a measured set
      and is idempotent. `interval_source_v1` stamped the 14,680 existing rows.
    - **Reporting**: the session report labels a derived interval table and
      its work reps, so a derived rep is never mistaken for a measured one.
    - **Acceptance**: the synthetic tests cover a structured set, a uniform
      easy run, a measured set and a re-run; on this athlete's log 0 runs
      derive (the structured ones already have Intervals sets) and the 4 false
      positives the first pass found were road rides, now excluded by the
      run-only gate.

52. **Garmin wellness** (import + reports; done 2026-11-24).
    - **Probe**: the Personal API exposes
      `/usersummary-service/usersummary/daily?user=<id>&calendarDate=…`
      (resting HR, sleep seconds, steps, floors, SpO2),
      `/hrv-service/hrv/<date>?user=<id>` (last-night HRV) and
      `/weight-service/weight/range/<start>/<end>?user=<id>` (weight in
      grams). Sleep detail and sleep score are 404 and stay empty; the GDPR
      export remains the fallback for a missing feed.
    - **User id**: `ownerDisplayName` or `ownerId` from one activity summary;
      no activity means no id, and the import reports that instead of guessing.
    - **Write**: `wellness_days` with hrv, resting_hr, sleep_s, weight_kg,
      spo2, steps and floors_climbed. The importer filters to the fields the
      stored day leaves NULL, so an existing value is never overwritten and
      Intervals stays the owner where both run.
    - **Sync**: joins `sync` after the Garmin activity fetch; idempotent, and a
      missing wellness feed is a skip with a warning, never a failed sync.
      `hobbyjogging-import garmin wellness --days N` runs it alone.
    - **Applied**: 8 recent days read on the real DB, 0 written, 8 unchanged —
      the Intervals values already fill every exposed field.

53. **A load fallback when there is no Intervals** (import + maintenance +
    reports; done 2026-11-24).
    - **Mapping (done)**: the Runalyze `FIELD_MAP` takes `fit_trimp` first and
      `trimp` as the fallback. `training_load` declares the ranked authority
      Intervals → Runalyze, so a mixed database keeps the Intervals value and a
      Runalyze TRIMP fills only an empty one, under `source='runalyze'`.
    - **Create and refresh**: the derive map fills a Runalyze-created activity;
      `runalyze_load_current` fills a matched activity from its stored payload.
      Applied to the real DB: 15 historical 2019/2021 runs gained a load,
      2,815 Intervals-owned values were kept, and `verify_canonical` stayed at
      0 drift.
    - **Reports**: no code change; the load chart, EWMAs and compare read
      `training_load`. The metric card states that a Runalyze-only series is a
      different vendor scale and its level is not comparable with Intervals'.
    - **Acceptance**: an Intervals-less database renders the overview/load/
      compare from TRIMP; a mixed database keeps Intervals; provenance shows
      the source.

54. **Source capability matrix and capability selection** (core + import +
    maintenance; done 2026-11-24). The capability layer is now registered,
    rendered, selected and checked.
    - **Register (done)**: Runalyze declares `workout_type` and `trimp` (and
      `training_load` as a creation field); Garmin declares `wellness`;
      Intervals declares `intervals`. The profile stays the single capability
      declaration.
    - **Render (done)**: `settings` (and `reports.sh settings`) prints a
      capability matrix — per source the record types, yields-activities,
      match, detail need, budget and creation fields — plus capability
      selection, the uncovered record types and activity fields, and the
      dashboard coverage. Uncovered entries distinguish
      `<source> (source disabled)` from `<source> (capability disabled)` and
      "not available in any profile".
    - **Doctor (done)**: one fixed `DASHBOARD_CAPABILITIES` list (wellness,
      load, zones, social, reps/intervals, race results) drives a `capabilities`
      warning when the enabled sources cannot supply a visible area. It is a
      warning, never a failure, and names the disabled source or capability or
      the manual fallback (`threshold add` for zones).
    - **Select (done)**: `sources.toml` accepts `tags`, `gear`, `races`,
      `vo2max`, `workout_type` and `trimp` under `[sources.runalyze]`, and
      `wellness` under `[sources.garmin]`, all true by default. Unknown keys
      and non-booleans fail loudly. A disabled capability skips only its step:
      `tags` the enrich step, `gear`/`vo2max`/`races` their derivations,
      `workout_type` the type gap-filler, `trimp` the load fallback, `wellness`
      the Garmin feed. Tests cover each skip.
    - **Not**: field priority or an import-order key. The four axes stay
      distinct — capability (profile), selection (TOML), precedence
      (owner-based plus per-field ranked authority in code), review (the queue
      and its causes). Manual and triage remain the per-athlete override.
    - **Acceptance**: the settings matrix and the uncovered list render for the
      Runalyze+Garmin profile; the doctor warns about zones and social; a
      disabled capability is visible and skips its step; no ownership or
      canonical value changes; four suites green. The real second-athlete
      acceptance run is the next session's work.

55. **Athlete-2 report bugs: subT selection and derived tables** (reports; done
    2026-11-24). The acceptance run found two bugs; both are fixed and tested.
    - **SubT/LT1 selection was name-only.** `analysis/common.py`'s
      `is_subt_activity`/`is_lt1_activity` only checked `a.name`, so a session
      with the stored `subthreshold` target never reached the subT report, the
      session's work-reps section, the period report, the activities table or
      the report command.
      - Fixed: the stored sets win — `fartlek` still wins, `lt1` target → LT1,
        `subthreshold` target → subT; with no sets the name is the fallback, so
        the current athlete's behaviour is unchanged. Every call site goes
        through those two functions.
      - A session still needs usable reps: derived intervals supply them; a
        SubThreshold run with no laps stays out by design.
      - A derived work-rep block is labelled as derived in the subT report.
    - **The derived table and list broke in the dashboard.** `format_session`
      appended the "Derived from device laps…" note directly before the
      Markdown table, and the "Reps are derived…" note directly before the
      list; Python-Markdown needs a blank line, while the CLI renderer is
      lenient.
      - Fixed: a blank line after both notes, plus a test that renders a
        derived session through `markdown_to_html` and asserts `<table>` and
        `<ul>`.
    - **Acceptance (2026-11-24)**: athlete 2's SubThreshold sessions list in the
      subT report and show work reps; the dashboard activity page renders the
      derived table and list; the current athlete's name-based selection is
      unchanged where no sets exist; four suites green.
    - **Not**: no schema change; no name-based heuristics written into the
      stored sets.

56. **Threshold coverage for historical activities** (import + maintenance;
    done 2026-11-24). `threshold add` defaulted `effective_from` to today, and
    `derived_zone_configs_current` only accepts a snapshot with
    `effective_from <= activity.date`, so the historical gap was silent.
    - **CLI (done)**: `--from first` resolves to the earliest non-excluded
      activity of the sport; `--from` still takes an explicit date and defaults
      to today. After saving, the command prints the effective date and, when
      there are earlier activities of that sport with no zone config,
      `N earlier <sport> activities stay unzoned (use --from first)`. The help
      and the import README document it.
    - **Task (done)**: `derived_zone_configs_current` adds one note with the
      `no_threshold` count and the earliest snapshot date, so the gap appears
      in the run summary.
    - **No silent backfill**: earlier dates do not borrow the first snapshot;
      the VO2max earliest-snapshot fallback remains separate and documented.
    - **Acceptance**: `threshold add --from first` anchors on the earliest
      activity; the message names the coverage; an Intervals config still wins;
      four suites green.

## Parked ideas

Not queued and not scheduled; recorded so they are not re-invented. The lab
owns experimentation, and items 13/14/25 own the eventual home.

- **What-if load sandbox** — add or remove a hypothetical session and read the
  42/182-day load impact from the existing load model (lab, no schema).
- **Race execution scorecard** — pacing vs plan, split consistency, HR drift
  and heat for a race day, from data already stored (lab first, then a card if
  it earns one).
- **"As-of" reports** — render the log as it looked at a past date; possible
  because inputs are preserved, expensive, so later, not an immediate chunk.

## Notes

- Reports hide activities with open review items by default
  (`--include-review` shows them); excluded activities never appear.
- `events sync` defaults to today .. today + 182 days; `--from`/`--to`
  override the window, and `--dry-run` reports without writing.
- `./sync.sh` runs the whole pipeline — Garmin → Intervals → FIT → Runalyze →
  Strava → offline derivations → maintenance recomputes → review scan →
  dashboard; `--no-garmin`, `--no-intervals`, `--no-fit`, `--no-runalyze`,
  `--no-strava`, `--no-derive`, `--no-maintenance`/`--no-classify`, `--no-scan`
  and `--no-dashboard` skip those steps. `./init.sh` creates and migrates the
  database and `./doctor.sh` checks the installation.
- `./dashboard.sh` regenerates the dashboard and opens `index.html` in the
  browser; `--no-open` or `NO_OPEN=1` suppresses the browser.
- The `planned` report always starts tomorrow.
- Reports use `duration_s` (recording/timer time) for pace and time.
  `moving_s` is stored for provenance and the `moving_time_mismatch` rule
  only; it is not a report denominator.
- The Garmin key is valid for 30/90/180/365 days; each run exchanges it for a
  24 h bearer token.
- Runalyze's activity payload exposes no Garmin activity id, so matching stays
  temporal.
