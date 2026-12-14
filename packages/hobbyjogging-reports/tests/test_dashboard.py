import json
import os
import tempfile
import unittest
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote, urlparse

from hobbyjogging_core.model import (
    ActivityMetrics,
    ActivitySocial,
    ActivityWeather,
    Equipment,
    Event,
    Lap,
    EventZoneTime,
    ReviewItem,
    Route,
    WellnessDay,
)
from hobbyjogging_report.builds_report import marathon_builds_report
from hobbyjogging_report.dashboard import build_dashboard, resolve_output_dir
from hobbyjogging_report.dashboard.analysis import build_analysis_section
from hobbyjogging_report.dashboard.builds import build_builds_section
from hobbyjogging_report.dashboard.lab import build_lab_section
from hobbyjogging_report.links import ActivityLinks
from hobbyjogging_report.overview import overview_ewma, planned_overview
from hobbyjogging_report.zone_groups import (
    planned_bars_without_actual,
    zone_group_series,
)
from hobbyjogging_report.model import AverageWindows
from support import FakeSource, activity_factory, make_interval

TODAY = date(2026, 11, 9)
activity = activity_factory()


def _plotly_data(html):
    index = html.index("Plotly.newPlot(")
    data, _ = json.JSONDecoder().raw_decode(html[html.index("[", index):])
    return data


def _source(*, weight=78.0, retired=False):
    shoe = Equipment(
        id="shoe1",
        type="shoe",
        name="Demo Shoe",
        brand="Acme",
        acquired_on=TODAY - timedelta(days=200),
        target_distance_m=100000,
    )
    equipment = [shoe]
    riverside = Route(
        id="route-riverside",
        name="Riverside loop",
        distance_m=10000,
    )
    hill = Route(id="route-hill", name="Hill loop", distance_m=8000)

    if retired:
        equipment.append(
            Equipment(
                id="old-shoe",
                type="shoe",
                name="Old Shoe",
                retired_on=TODAY - timedelta(days=30),
            )
        )

    return FakeSource(
        equipment=equipment,
        metrics={
            "run1": ActivityMetrics(
                cadence=172.0,
                stride_m=1.29,
                vertical_oscillation_mm=94.0,
                stance_time_ms=239.0,
                stance_time_pct=35.0,
                stance_balance_pct=48.2,
                vertical_ratio_pct=7.4,
                respiration_bpm=34.0,
                power_w=326.0,
                calories_kcal=692.0,
                training_effect=3.7,
                gap_mps=3.78,
                altitude_avg_m=191.0,
                altitude_min_m=185.0,
                altitude_max_m=214.0,
            ),
        },
        activities=[
            activity(
                id="run1",
                date=TODAY - timedelta(days=1),
                name="Easy",
                duration_s=3600,
                distance_m=10000,
                avg_hr=140,
                vo2max_garmin=54.2,
                training_load=50,
                pace_zone_times=[1800, 1200, 600, 0],
                feel=2,
                rpe=3,
                workout_methods=["continuous"],
                workout_targets=["base"],
                equipment=[shoe],
                elevation_gain_m=120,
                routes=[riverside],
            ),
            activity(
                id="run2",
                date=TODAY - timedelta(days=4),
                name="Tempo",
                duration_s=1800,
                distance_m=5000,
                avg_hr=150,
                training_load=30,
                pace_zone_times=[600, 600, 300, 300],
                feel=2,
                rpe=5,
                equipment=[shoe],
                elevation_gain_m=60,
                routes=[riverside],
            ),
            activity(
                id="ride1",
                date=TODAY - timedelta(days=3),
                type="ride",
                name="Bike",
                duration_s=3600,
                training_load=20,
            ),
            activity(
                id="bad",
                date=TODAY - timedelta(days=2),
                name="Flagged",
                duration_s=1800,
                distance_m=5000,
                needs_review=True,
            ),
            activity(
                id="race1",
                date=TODAY - timedelta(days=10),
                name="Spring 5k",
                duration_s=1200,
                distance_m=5000,
                avg_hr=175,
                training_load=40,
                pace_zone_times=[0, 0, 300, 900],
                workout_methods=["race"],
                workout_targets=["speed"],
                elevation_gain_m=40,
                routes=[riverside],
            ),
            activity(
                id="old",
                date=TODAY - timedelta(days=20),
                name="Old run",
                duration_s=2400,
                distance_m=8000,
                avg_hr=145,
                training_load=40,
                pace_zone_times=[1200, 600, 300, 0],
                elevation_gain_m=400,
                routes=[hill],
            ),
        ],
        intervals={
            "run1": [
                make_interval(300, 1000, avg_hr=160, max_hr=170),
                make_interval(300, 1000, avg_hr=162, max_hr=172),
            ],
        },
        events=[
            Event(
                id="ev-subt",
                date=TODAY + timedelta(days=1),
                name="5x5 subT",
                type="run",
                distance_m=12000,
                duration_s=3000,
                training_load=60,
                workout_methods=["intervals"],
                workout_targets=["threshold"],
                zone_kind="pace",
                zone_times=[
                    EventZoneTime("Z1", 600, 1),
                    EventZoneTime("Z3", 1500, 3),
                    EventZoneTime("Z4", 300, 4),
                ],
            ),
            Event(
                id="ev-long",
                date=TODAY + timedelta(days=3),
                name="Long",
                type="run",
                distance_m=20000,
                duration_s=6000,
                training_load=80,
            ),
            Event(
                id="ev-marathon",
                date=TODAY + timedelta(days=40),
                name="Autumn Marathon",
                type="run",
                distance_m=42195,
                training_load=150,
                zone_kind="pace",
                zone_times=[EventZoneTime("Z1", 3600, 1)],
                workout_methods=["race"],
            ),
            Event(
                date=TODAY + timedelta(days=2),
                name="Travel note",
            ),
            Event(
                id="ev-matched",
                date=TODAY - timedelta(days=1),
                name="Matched easy",
                type="run",
            ),
            Event(
                id="ev-missed",
                date=TODAY - timedelta(days=5),
                name="Missed tempo",
                type="run",
            ),
        ],
        laps={
            "race1": [
                Lap(index=1, duration_s=600, distance_m=2500, avg_hr=172),
                Lap(index=2, duration_s=610, distance_m=2500, avg_hr=178),
            ],
        },
        wellness=[
            WellnessDay(
                date=TODAY - timedelta(days=1),
                hrv=60,
                resting_hr=45,
                sleep_s=8 * 3600,
                weight_kg=weight,
            ),
            WellnessDay(
                date=TODAY - timedelta(days=2),
                hrv=55,
                resting_hr=46,
                sleep_s=7.5 * 3600,
                weight_kg=None if weight is None else weight + 0.4,
            ),
        ],
        weather={
            "run1": ActivityWeather(temp_c=12.4, wind_speed_ms=3.2),
        },
        links={
            "run1": ActivityLinks(
                intervals="https://intervals.icu/activities/i1",
                garmin="https://connect.garmin.com/app/activity/2",
            ),
        },
        social={
            "run1": [
                ActivitySocial(
                    activity_id="run1",
                    source="strava",
                    title="Morning spin",
                    description="Easy along the river",
                    url="https://www.strava.com/activities/1",
                )
            ],
            "race1": [
                ActivitySocial(
                    activity_id="race1",
                    source="strava",
                    title="Autumn race",
                    url="https://www.strava.com/activities/2",
                )
            ],
        },
        review_items=[
            ReviewItem(
                id=7,
                category="field_conflict",
                severity="warn",
                detail="avg_hr differs by 6 bpm",
                reported_at="2026-11-09T10:00:00Z",
                activity_id="run2",
                activity_date=TODAY - timedelta(days=4),
                activity_name="Tempo",
                sport="run",
                source="intervals",
                external_id="i2",
            ),
        ],
    )


class _LinkCollector(HTMLParser):

    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)

        for key in ("href", "src"):
            value = values.get(key)

            if value:
                self.links.append(value)


class DashboardBuildTests(unittest.TestCase):

    def _assert_no_dead_links(self, target: Path) -> None:
        for page in target.rglob("*.html"):
            collector = _LinkCollector()
            collector.feed(page.read_text(encoding="utf-8"))

            for value in collector.links:
                parsed = urlparse(value)

                if parsed.scheme or parsed.netloc or value.startswith("#"):
                    continue

                link = page.parent / unquote(parsed.path)
                self.assertTrue(
                    link.exists(),
                    f"{page.relative_to(target)} -> {value}",
                )

    def test_review_candidates_get_pages_and_links(self):
        old = TODAY - timedelta(days=400)
        source = FakeSource(
            [
                activity(
                    id="old",
                    date=old,
                    name="Old run",
                    duration_s=1800,
                    distance_m=5000,
                )
            ],
            review_items=[
                ReviewItem(
                    id=1,
                    category="ambiguous_match",
                    severity="warn",
                    detail="runalyze distance_mismatch: 1 candidate",
                    reported_at="2026-11-18T10:00:00Z",
                    context={
                        "candidates": [
                            {
                                "activity_id": "old",
                                "date": str(old),
                                "name": "Old run",
                                "sport": "run",
                            }
                        ]
                    },
                )
            ],
        )

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"

            build_dashboard(
                source,
                target,
                days=14,
                activity_limit=10,
                today=TODAY,
            )

            self.assertTrue((target / "activity" / "old.html").exists())
            health = (target / "health.html").read_text()
            self.assertIn('href="activity/old.html"', health)
            self.assertIn("Old run", health)

    def test_builds_tab_compares_and_links_each_build(self):
        marathon = activity(
            id="autumn",
            date=date(2026, 10, 4),
            name="Autumn Marathon",
            distance_m=42195,
            duration_s=12000,
            workout_methods=["race"],
        )
        upcoming = Event(
            id="spring",
            date=date(2027, 1, 3),
            name="Spring Marathon",
            type="run",
            distance_m=42195,
            workout_methods=["race"],
        )
        section = build_builds_section(
            FakeSource([marathon], events=[upcoming]),
            today=TODAY,
        )

        self.assertEqual(2, len(section.cards))
        self.assertIn("Autumn Marathon 2026-10-04", section.cards[0].title)
        self.assertEqual("build/2026-10-04.html", section.cards[0].href)
        self.assertIn("(planned)", section.cards[1].title)
        self.assertIn("Plotly.newPlot", section.cards[0].body_html)
        self.assertIn("planned km", section.cards[1].body_html)
        self.assertIn("<th>Week</th>", section.cards[0].body_html)
        self.assertIn('<th class="num">Actual</th>', section.cards[0].body_html)
        self.assertIn('<th class="num">Planned</th>', section.cards[0].body_html)

        self.assertIn("<th>Week</th>", section.summary_html)
        self.assertIn(
            'href="build/2027-01-03.html"',
            section.summary_html,
        )
        self.assertLess(
            section.summary_html.index("build/2027-01-03.html"),
            section.summary_html.index("build/2026-10-04.html"),
        )
        for metric_html in (section.volume_html, section.time_html):
            self.assertIn(
                '"name":"Autumn Marathon 2026-10-04 (3:20:00)"',
                metric_html,
            )
            self.assertIn(
                '"name":"Spring Marathon 2027-01-03 (planned)"',
                metric_html,
            )
        self.assertIn("Cumulative mileage by build", section.volume_html)
        self.assertIn("Cumulative time by build", section.time_html)
        self.assertIn(
            "Cumulative fast running by build",
            section.fast_html,
        )

        report = marathon_builds_report(
            FakeSource([marathon], events=[upcoming]),
            today=TODAY,
        )
        planned_cell = "42 · - · - · 1 *"

        self.assertIn(planned_cell, section.summary_html)
        self.assertIn(planned_cell, report)

    def test_builds_pages_and_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"

            result = build_dashboard(
                _source(),
                target,
                days=14,
                activity_limit=10,
                today=TODAY,
            )

            self.assertEqual(target, result)
            self.assertTrue((target / "index.html").exists())
            self.assertTrue((target / "activities.html").exists())
            self.assertTrue((target / "recovery.html").exists())
            self.assertTrue((target / "health.html").exists())
            self.assertTrue((target / "docs.html").exists())
            self.assertTrue((target / "performance.html").exists())
            self.assertTrue((target / "builds.html").exists())
            self.assertFalse((target / "reports.html").exists())
            self.assertTrue((target / "activity" / "run1.html").exists())
            self.assertTrue((target / ".hobbyjogging-dashboard").exists())
            self.assertGreater(
                (target / "plotly.min.js").stat().st_size,
                1000,
            )

            index = (target / "index.html").read_text()
            self.assertIn("Training overview", index)
            self.assertIn("At a glance", index)
            self.assertIn("This week · km", index)
            self.assertIn("Next week · km", index)
            self.assertIn("HRV · 7d", index)
            self.assertIn("Sleep · 7d", index)
            self.assertIn('class="grid cols-4"', index)
            self.assertIn("Weekly averages", index)
            self.assertIn('href="analysis.html#analysis-volume"', index)
            self.assertIn('href="recovery.html#recovery-trends"', index)
            self.assertIn("Nov 9–15", index)
            self.assertIn('class="progress"', index)
            self.assertIn("Runs / week", index)
            self.assertIn("Cross / week", index)
            self.assertIn("Run time / week", index)
            self.assertIn("Run km / week", index)
            self.assertIn("Run load / week", index)
            self.assertIn("Z3+4 / week", index)
            self.assertIn("7-day EWMA", index)
            self.assertIn("42-day EWMA", index)
            self.assertIn("182-day EWMA", index)
            self.assertIn("Next 14 days (avg/week)", index)
            self.assertIn("1h15", index)
            self.assertIn("16.0", index)
            self.assertIn("15min", index)
            self.assertIn(">Overview</h2>", index)
            self.assertIn("Training Comparison by Week", index)
            self.assertIn("(current)", index)
            nav = index[index.index("<nav>"):index.index("</nav>")]
            nav_order = [
                "index.html",
                "analysis.html",
                "nsa.html",
                "recovery.html",
                "compare.html",
                "performance.html",
                "builds.html",
                "gear.html",
                "activities.html",
                "docs.html",
                "lab.html",
                "health.html",
            ]
            positions = [
                nav.index(f'href="{name}"') for name in nav_order
            ]
            self.assertEqual(sorted(positions), positions)
            self.assertIn("hard 7d", index)
            self.assertIn("hard 42d", index)
            self.assertIn("hard 182d", index)
            self.assertIn("total 7d", index)
            self.assertIn("total 42d", index)
            self.assertIn("total 182d", index)
            self.assertIn("planned hard", index)
            self.assertIn("planned easy", index)
            self.assertIn("minutes", index)
            self.assertIn("2026-09-01", index)
            self.assertIn("2026-11-23", index)
            self.assertIn("Daily Training Report", index)
            self.assertIn("Daily training report", index)
            self.assertIn('<details class="fold">', index)
            self.assertNotIn("Planned Workouts", index)
            self.assertNotIn("Plan vs actual", index)
            self.assertNotIn("Training load", index)
            self.assertNotIn("Quality sessions", index)
            self.assertIn("Plotly.newPlot", index)
            self.assertIn("plotly.min.js", index)
            self.assertIn("plotly_hover", index)
            self.assertIn("stack-crosshair", index)
            self.assertIn("--header-height", index)
            self.assertIn("ResizeObserver", index)
            self.assertIn("requestAnimationFrame", index)
            self.assertIn('class="repo"', index)
            self.assertIn('class="skip-link"', index)
            self.assertIn('id="main-content"', index)
            self.assertIn('aria-current="page"', index)
            self.assertIn('id="theme-toggle"', index)
            self.assertIn("hobbyjogging-theme", index)
            self.assertIn("Plotly.relayout", index)
            self.assertIn("--surface: #161b22;", index)
            self.assertIn('class="nav-more"', index)
            self.assertIn("<summary>More</summary>", index)
            self.assertIn("Showing the first 10 of", index)
            self.assertIn("th:first-child", index)
            self.assertIn('class="current-row"', index)
            self.assertIn(
                'href="https://github.com/markuswess/hobbyjogging"',
                index,
            )
            self.assertIn("hidden by review", index)
            self.assertIn("Details → Data Health", index)
            self.assertIn("missing-data check", index)
            self.assertIn("Recovery and Health", index)
            self.assertIn(">Data Health</a>", index)
            self.assertIn(">Docs</a>", index)
            self.assertIn(">Lab</a>", index)
            self.assertIn(">Performance</a>", index)
            self.assertIn(">Gear</a>", index)

            recovery = (target / "recovery.html").read_text()
            self.assertIn("Recovery and Health", recovery)
            self.assertIn(
                "Recovery and Health · 2024-11-10 → 2026-11-09",
                recovery,
            )
            self.assertIn("Recovery Report — Moving Averages", recovery)
            self.assertIn("7/42/182-day averages ending 2026-11-09", recovery)
            self.assertIn("Sickness report", recovery)
            self.assertIn("No illness periods in this range", recovery)
            self.assertIn("7-day avg", recovery)
            self.assertIn("HRV", recovery)
            self.assertIn("58 ms", recovery)
            self.assertIn('<h3>Night</h3>', recovery)
            self.assertIn("2026-11-08: HRV 60 ms, RHR 45 bpm, Sleep 8h00", recovery)
            self.assertIn("2 of 730 days have wellness data", recovery)
            self.assertIn(
                '"range":["2026-11-07","2026-11-08"]',
                recovery,
            )
            self.assertIn("Body weight", recovery)
            self.assertIn("Measurements in the recovery window", recovery)
            self.assertIn("7-day avg", recovery)
            self.assertNotIn("No weight data", recovery)
            self.assertIn("Plotly.newPlot", recovery)
            self.assertNotIn('class="grid"', recovery)
            self.assertIn('class="page-toc"', recovery)
            self.assertIn("Sickness and illness periods", recovery)
            self.assertIn("Show the readiness notes", recovery)
            self.assertIn("Wellness coverage details", recovery)
            self.assertIn(
                'href="health.html#wellness-coverage"',
                recovery,
            )

            activities = (target / "activities.html").read_text()
            self.assertIn("activity/run1.html", activities)
            self.assertIn("Bike", activities)
            self.assertIn("Old run", activities)
            self.assertIn("Methods", activities)
            self.assertIn("Status", activities)
            self.assertIn("Climb", activities)
            self.assertIn('id="activities-columns"', activities)
            self.assertIn("Show more columns", activities)
            self.assertIn('class="activities-table"', activities)
            self.assertIn('id="activities-search"', activities)
            self.assertIn('id="activities-sport"', activities)
            self.assertIn('id="activities-status"', activities)
            self.assertIn('id="activities-shown"', activities)
            self.assertIn("row.hidden", activities)
            self.assertIn(
                'href="activities/archive.html"',
                activities,
            )
            archive = (target / "activities" / "archive.html").read_text()
            year_page = (target / "activities" / "2026.html").read_text()
            self.assertIn("All activities", archive)
            self.assertIn('href="2026.html"', archive)
            self.assertIn("Activities 2026", year_page)
            self.assertIn('href="../activity/run1.html"', year_page)
            self.assertIn("planned", activities)
            self.assertIn("missed", activities)
            self.assertIn("Missed tempo", activities)
            self.assertIn("5x5 subT", activities)
            # A matched event is not duplicated, and a typed-less note is not
            # a workout row.
            self.assertNotIn("Matched easy", activities)
            self.assertNotIn("Travel note", activities)
            self.assertIn("Continuous", activities)
            self.assertIn("Base", activities)
            self.assertIn("activities are hidden by import review", activities)
            # Four rows stay below the collapse threshold.
            self.assertNotIn('class="table-toggle"', activities)
            self.assertIn(".table-toggle:not(:checked)", index)
            self.assertIn('href="event/ev-subt.html"', activities)
            self.assertIn('href="event/ev-missed.html"', activities)

            planned = (target / "event" / "ev-subt.html").read_text()
            self.assertIn("Planned 2026-11-10", planned)
            self.assertIn("5x5 subT", planned)
            self.assertIn("Planned pace times", planned)
            self.assertIn("Z3 25:00", planned)
            self.assertIn("Intervals", planned)
            self.assertIn("Threshold", planned)
            self.assertIn("12.0 km", planned)
            self.assertIn('href="../activities.html"', planned)

            # A matched event has no tab row, so its page is reached from the
            # session report's planned block and carries the approximate
            # plan-vs-actual comparison.
            matched = (target / "event" / "ev-matched.html").read_text()
            self.assertIn("Plan vs actual", matched)
            self.assertIn("approximate", matched)
            self.assertIn("../activity/run1.html", matched)
            self.assertFalse((target / "event" / "ev-marathon.html").exists())

            analysis = (target / "analysis.html").read_text()
            self.assertIn("Analysis · 2024-11-09 → 2026-11-09", analysis)
            self.assertIn(
                'href="analysis.html" class="active"',
                analysis,
            )
            self.assertIn("Weekly running volume", analysis)
            self.assertIn(
                "Weekly running time by pace zone",
                analysis,
            )
            self.assertIn("Training load and session RPE", analysis)
            self.assertIn("RPE 7d", analysis)
            self.assertIn("RPE 42d", analysis)
            self.assertIn("RPE 182d", analysis)
            self.assertIn("Pace vs heart rate", analysis)
            self.assertIn("Running streaks", analysis)
            self.assertNotIn("Elevation and routes", analysis)
            self.assertNotIn("analysis-elevation", analysis)
            self.assertNotIn("Trail suggestions", analysis)
            self.assertNotIn("Route difficulty", analysis)
            self.assertNotIn("Riverside loop", analysis)
            self.assertNotIn("220 m", analysis)
            self.assertIn("weather on 1 of", analysis)
            # The next 14 days' plan appears on the volume, time and load
            # charts, beyond the actual window.
            self.assertIn("planned km", analysis)
            self.assertIn("planned zones", analysis)
            self.assertIn('"name":"planned run"', analysis)
            self.assertIn("avg HR (bpm)", analysis)
            self.assertIn("VO2max methods", analysis)
            self.assertIn('class="page-toc"', analysis)
            self.assertIn('id="analysis-volume"', analysis)
            self.assertIn('href="#analysis-vo2max"', analysis)
            self.assertIn(
                '<a class="toc-top" href="#main-content">Top</a>',
                analysis,
            )
            self.assertNotIn('class="analysis-switcher', analysis)
            self.assertNotIn("analysis-view", analysis)
            self.assertNotIn("subT and LT1 intervals", analysis)
            self.assertEqual(5, analysis.count("Plotly.newPlot"))

            nsa = (target / "nsa.html").read_text()
            self.assertIn("NSA · 2025-11-10 → 2026-11-09", nsa)
            self.assertIn('href="nsa.html" class="active"', nsa)
            self.assertIn("subT EWMA Report", nsa)
            self.assertIn("<h3>Pace</h3>", nsa)
            self.assertIn("<h3>Heart rate</h3>", nsa)
            self.assertLess(
                nsa.find("subT EWMA Report"),
                nsa.find("subT and LT1 intervals"),
            )
            self.assertIn("subT and LT1 intervals", nsa)
            self.assertIn("subT Report", nsa)
            self.assertIn(
                '<details class="fold"><summary>subT report</summary>',
                nsa,
            )
            self.assertIn("No subT or LT1 sessions", nsa)
            self.assertNotIn("Weekly running volume", nsa)

            compare = (target / "compare.html").read_text()
            self.assertIn('href="compare.html" class="active"', compare)
            self.assertIn("Year comparison", compare)
            self.assertIn("Z3+Z4 time", compare)
            self.assertIn("2026 planned", compare)
            self.assertIn('class="page-toc"', compare)
            self.assertIn('href="#compare-charts"', compare)
            self.assertIn("Comparison charts", compare)
            self.assertIn('class="current-row"', compare)
            self.assertNotIn('href="#compare-fast"', compare)
            self.assertNotIn('href="#compare-volume"', compare)
            self.assertIn("Year comparison table", compare)
            self.assertIn("Month comparison table", compare)
            self.assertIn('<details class="fold">', compare)
            self.assertIn(
                'class="compare-switcher view-switcher"',
                compare,
            )
            self.assertIn('id="compare-view-all"', compare)
            self.assertIn('id="compare-view-volume" checked', compare)
            self.assertIn('id="compare-view-fast-share"', compare)
            self.assertIn('class="compare-panel compare-fast"', compare)
            self.assertIn('class="compare-panel compare-fast-share"', compare)
            self.assertIn("Plotly.Plots.resize", compare)
            self.assertIn("scheduleResize", compare)
            self.assertNotIn("compare-view-threshold", compare)
            self.assertNotIn("compare-view-pace-hr", compare)
            self.assertIn('id="compare-threshold"', compare)
            self.assertIn('id="compare-pace-hr"', compare)
            self.assertIn('aria-label="Volume chart"', compare)
            self.assertIn('aria-label="Threshold chart"', compare)
            self.assertIn("Garmin running VO2max by year", compare)
            self.assertIn("Pace vs heart rate by year", compare)
            self.assertIn("182-day EWMA", compare)
            self.assertIn("volume", compare)
            self.assertIn("time", compare)
            self.assertIn("Training Comparison by Year", compare)
            self.assertIn("Training Comparison by Month", compare)
            self.assertIn("<h1>Compare</h1>", compare)
            self.assertIn("Plotly.newPlot", compare)

            detail = (target / "activity" / "run1.html").read_text()
            self.assertIn("Session 2026-11-08", detail)
            self.assertIn('href="../analysis.html#analysis-pace-hr"', detail)
            self.assertIn('href="../compare.html#compare-volume"', detail)
            self.assertIn("Easy", detail)
            self.assertIn("Intervals", detail)
            self.assertIn("Work", detail)
            self.assertIn("Methods", detail)
            self.assertIn("Continuous", detail)
            self.assertIn("Targets", detail)
            self.assertIn("Base", detail)
            self.assertIn("https://intervals.icu/activities/i1", detail)
            self.assertIn(
                "https://connect.garmin.com/app/activity/2",
                detail,
            )
            self.assertIn("../index.html", detail)
            self.assertIn('href="../activities.html"', detail)
            self.assertIn('href="../event/ev-matched.html"', detail)
            self.assertIn("Weather: 12 °C, wind 3 m/s", detail)
            self.assertIn(
                "Metrics: Cadence 172 spm, Stride 1.29 m, Power 326 W, "
                "692 kcal, TE 3.7, GAP 3.78 m/s, "
                "Alt avg 191 m (185-214 m)",
                detail,
            )
            self.assertIn(
                "Dynamics: VO 94 mm, GCT 239 ms (35 %), Balance 48.2 %, "
                "VR 7.4 %, Resp 34 /min",
                detail,
            )
            self.assertIn("Morning spin", detail)
            self.assertNotIn("Easy along the river", detail)
            self.assertIn("https://www.strava.com/activities/1", detail)

            health = (target / "health.html").read_text()
            self.assertIn("Data coverage", health)
            self.assertIn("Weather", health)
            self.assertIn("Max HR", health)
            self.assertIn("Runs without HR zones", health)
            self.assertIn("Open the local review brush", health)
            self.assertIn("http://127.0.0.1:8765/", health)
            self.assertIn("2026", health)
            self.assertIn("Review queue", health)
            self.assertIn("field conflict", health)
            self.assertIn("avg_hr differs by 6 bpm", health)
            self.assertIn('href="activity/run2.html"', health)
            self.assertIn("2026-11-09", health)
            self.assertIn("Flagged", health)
            self.assertIn("hidden", health)
            self.assertIn("Missing data", health)
            self.assertIn("Wellness coverage", health)
            self.assertIn('id="wellness-coverage"', health)
            self.assertIn("Resting HR", health)
            self.assertIn("Weight", health)

            docs = (target / "docs.html").read_text()
            self.assertIn(">Docs</a>", docs)
            self.assertIn('class="nav-more active"', docs)
            self.assertIn("Reports guide", docs)
            self.assertIn("class=\"toc\"", docs)

            lab = (target / "lab.html").read_text()
            self.assertIn(">Lab</a>", lab)
            self.assertIn("Lab session ground rules", lab)
            self.assertIn("hr_efficiency_line.py", lab)
            self.assertIn("Experiment scripts", lab)
            self.assertIn("Efficiency (m/excess beat)", lab)
            self.assertIn("Metrics", lab)
            self.assertIn("class=\"toc\"", lab)

            performance = (target / "performance.html").read_text()
            self.assertIn(">Performance</a>", performance)
            self.assertIn("Upcoming races", performance)
            self.assertIn("Autumn Marathon", performance)
            self.assertIn("42.20 km", performance)
            self.assertIn("Spring 5k", performance)
            self.assertIn("Personal bests", performance)
            self.assertIn("PB progression", performance)
            self.assertIn("Riegel estimate", performance)
            self.assertIn("Prediction", performance)
            self.assertIn("Pace", performance)
            self.assertIn("race/race1.html", performance)
            self.assertNotIn("Marathon builds", performance)
            self.assertNotIn("VO2max methods", performance)
            self.assertTrue((target / "race" / "race1.html").exists())

            builds = (target / "builds.html").read_text()
            self.assertIn('href="builds.html" class="active"', builds)
            self.assertIn("<h1>Marathon builds</h1>", builds)
            self.assertIn("Autumn Marathon", builds)
            self.assertIn("(planned)", builds)
            self.assertIn("Comparison", builds)
            self.assertIn("Mileage", builds)
            self.assertIn("Cumulative mileage by build", builds)
            self.assertIn("Cumulative time by build", builds)
            self.assertIn("Cumulative fast running by build", builds)
            self.assertIn('href="build/2026-12-19.html"', builds)
            self.assertIn("Plotly.newPlot", builds)
            self.assertIn('class="page-toc"', builds)
            self.assertIn('id="builds-comparison"', builds)
            self.assertIn('href="#builds-charts"', builds)
            self.assertIn("Build charts", builds)
            self.assertIn('class="current-row"', builds)
            self.assertNotIn('href="#builds-mileage"', builds)
            self.assertIn('class="builds-switcher view-switcher"', builds)
            self.assertIn('id="builds-view-mileage" checked', builds)
            self.assertIn('id="builds-view-all"', builds)
            self.assertIn('class="builds-panel builds-mileage"', builds)
            self.assertIn('class="builds-panel builds-fast"', builds)
            self.assertIn("Plotly.Plots.resize", builds)
            self.assertTrue((target / "build" / "2026-12-19.html").exists())

            build = (target / "build" / "2026-12-19.html").read_text()
            self.assertIn("Autumn Marathon 2026-12-19", build)
            self.assertIn("← Marathon builds", build)
            self.assertIn("Key sessions", build)
            self.assertIn("<th>Week</th>", build)
            self.assertIn("Weekly time by pace zone", build)
            self.assertIn("182d avg (weekly)", build)
            self.assertIn("42d avg (weekly)", build)
            self.assertIn("7d avg (weekly)", build)
            self.assertIn("Plotly.newPlot", build)

            race = (target / "race" / "race1.html").read_text()
            self.assertIn("Race 2026-10-30", race)
            self.assertIn("Race execution", race)
            self.assertIn("Pace zones", race)
            self.assertIn("Autumn race", race)
            self.assertIn("https://www.strava.com/activities/2", race)
            self.assertIn('href="../performance.html"', race)
            self.assertIn('href="../index.html"', race)

            self._assert_no_dead_links(target)

            gear = (target / "gear.html").read_text()
            self.assertIn(">Gear</a>", gear)
            self.assertIn("Demo Shoe", gear)
            self.assertIn("Shoes", gear)
            self.assertIn("15", gear)
            self.assertIn("Retirement candidates", gear)
            self.assertIn("Devices", gear)
            self.assertIn("No recording devices", gear)
            self.assertIn("Plotly.newPlot", gear)
            self.assertIn("plotly.min.js", gear)
            self.assertIn('class="page-toc"', gear)
            self.assertIn('href="#gear-retirement"', gear)
            self.assertIn('href="gear/shoe1.html"', gear)

            item = (target / "gear" / "shoe1.html").read_text()
            self.assertIn("Demo Shoe", item)
            self.assertIn("Sessions", item)
            self.assertIn("Distance", item)
            self.assertIn("km/month", item)
            self.assertIn("Mileage", item)
            self.assertIn("Activities", item)
            self.assertIn("Co-used gear", item)
            self.assertIn('<details class="fold">', item)
            self.assertIn('href="../activity/run1.html"', item)
            self.assertIn('href="../gear.html"', item)
            self.assertIn("Plotly.newPlot", item)
            self.assertIn("plotly.min.js", item)

    def test_reports_flag_is_a_compatibility_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"

            build_dashboard(
                _source(),
                target,
                today=TODAY,
                reports=("overview", "planned"),
            )

            self.assertTrue((target / "docs.html").exists())
            self.assertTrue((target / "performance.html").exists())
            self.assertFalse((target / "reports.html").exists())

    def test_unknown_markdown_report_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                build_dashboard(
                    _source(),
                    Path(tmp) / "site",
                    today=TODAY,
                    reports=("nope",),
                )

    def test_include_review_links_flagged_activities(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"

            build_dashboard(
                _source(),
                target,
                today=TODAY,
                include_review=True,
            )

            index = (target / "index.html").read_text()
            self.assertIn("included with review items", index)
            self.assertTrue(
                (target / "activity" / "bad.html").exists()
            )
            health = (target / "health.html").read_text()
            self.assertIn("bad.html", health)
            self.assertIn("included", health)

    def test_weight_card_has_an_empty_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"

            build_dashboard(
                _source(weight=None),
                target,
                today=TODAY,
            )

            recovery = (target / "recovery.html").read_text()

        self.assertIn("Body weight", recovery)
        self.assertIn("No weight data.", recovery)

    def test_retired_gear_without_sessions_still_gets_a_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"

            build_dashboard(
                _source(retired=True),
                target,
                today=TODAY,
            )

            page = (target / "gear" / "old-shoe.html").read_text()
            gear = (target / "gear.html").read_text()

        self.assertIn("Old Shoe", page)
        self.assertIn("retired", page)
        self.assertIn("No sessions recorded.", page)
        self.assertIn("No co-used gear.", page)
        self.assertIn("No gear mileage to plot.", page)
        self.assertIn('href="gear/old-shoe.html"', gear)

    def test_recovery_window_can_be_overridden(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"

            build_dashboard(
                _source(),
                target,
                today=TODAY,
                recovery_days=60,
            )

            recovery = (target / "recovery.html").read_text()

        self.assertIn(
            "Recovery and Health · 2026-09-11 → 2026-11-09",
            recovery,
        )
        self.assertIn("2 of 60 days have wellness data", recovery)

    def test_analysis_averages_stop_at_yesterday_without_a_run(self):
        activities = [
            activity(
                id="yesterday",
                date=TODAY - timedelta(days=1),
                duration_s=3600,
                distance_m=10000,
                training_load=50,
            )
        ]

        section = build_analysis_section(
            FakeSource(activities=activities),
            start=TODAY - timedelta(days=30),
            end=TODAY,
        )

        for html, name in (
            (section.volume_html, "182d avg (weekly)"),
            (section.time_html, "182d avg (weekly)"),
            (section.load_html, "Base (182d)"),
        ):
            traces = [
                trace
                for trace in _plotly_data(html)
                if trace.get("name") == name
                and trace.get("x")
                and trace["x"][-1] <= TODAY.isoformat()
            ]
            self.assertTrue(traces, name)
            self.assertEqual(
                (TODAY - timedelta(days=1)).isoformat(),
                traces[0]["x"][-1],
                name,
            )

    def test_analysis_current_week_plan_includes_today(self):
        today = date(2026, 12, 12)
        previous = today - timedelta(days=1)
        events = [
            Event(
                id="today-plan",
                date=today,
                type="run",
                distance_m=10000,
                duration_s=3600,
                training_load=40,
            )
        ]
        section = build_analysis_section(
            FakeSource(
                [
                    activity(
                        id="yesterday",
                        date=previous,
                        distance_m=10000,
                        duration_s=3600,
                        pace_zone_times=[600, 600, 600, 600],
                    )
                ],
                events=events,
            ),
            start=today - timedelta(days=30),
            end=today,
            future_days=1,
        )
        planned = next(
            trace
            for trace in _plotly_data(section.volume_html)
            if trace.get("name") == "planned km"
        )
        week = today - timedelta(days=today.weekday())

        self.assertEqual([week.isoformat()], planned["x"])
        self.assertEqual([10.0], planned["y"])

    def test_analysis_streaks_use_all_history(self):
        old_start = TODAY - timedelta(days=100)
        activities = [
            activity(
                id=f"old{index}",
                date=old_start + timedelta(days=index),
                duration_s=1800,
                distance_m=5000,
            )
            for index in range(10)
        ]
        activities.extend(
            activity(
                id=f"new{index}",
                date=TODAY - timedelta(days=index),
                duration_s=1800,
                distance_m=5000,
            )
            for index in range(3)
        )

        section = build_analysis_section(
            FakeSource(activities=activities),
            start=TODAY - timedelta(days=30),
            end=TODAY,
        )

        self.assertIn("<strong>Current:</strong> 3 days", section.streaks_html)
        self.assertIn("13 run days across all history", section.streaks_html)
        # A ten-day streak before the analysis window is still the longest.
        self.assertIn(str(old_start), section.streaks_html)
        self.assertIn(">10</td>", section.streaks_html)
        self.assertIn(">#</th>", section.streaks_html)
        self.assertIn(">1</td>", section.streaks_html)
        self.assertIn("today run", section.streaks_html)
        # The current streak is in the top rows, so it carries the current-row
        # style with an open end and there is no ellipsis.
        self.assertIn('class="current-row"', section.streaks_html)
        self.assertIn(">?</td>", section.streaks_html)
        self.assertNotIn("⋮", section.streaks_html)

    def test_analysis_streaks_append_a_long_current_streak_below_the_top(self):
        activities = []
        block_start = TODAY - timedelta(days=200)

        for block in range(6):
            first = block_start - timedelta(days=block * 12)

            for index in range(10):
                activities.append(
                    activity(
                        id=f"old{block}-{index}",
                        date=first + timedelta(days=index),
                        duration_s=1800,
                        distance_m=5000,
                    )
                )

        activities.extend(
            activity(
                id=f"new{index}",
                date=TODAY - timedelta(days=index),
                duration_s=1800,
                distance_m=5000,
            )
            for index in range(3)
        )

        section = build_analysis_section(
            FakeSource(activities=activities),
            start=TODAY - timedelta(days=30),
            end=TODAY,
        )

        html = section.streaks_html

        self.assertIn("⋮", html)
        self.assertIn(">#</th>", html)
        self.assertIn(">5</td>", html)
        self.assertIn(">7</td>", html)
        self.assertIn(">3</td>", html)
        self.assertIn('class="current-row"', html)
        self.assertIn(">?</td>", html)
        # The current row follows the ellipsis, after the five top streaks.
        self.assertLess(html.index("⋮"), html.index('class="current-row"'))

    def test_health_tab_covers_all_history(self):
        old = TODAY - timedelta(days=100)
        activities = [
            activity(
                id="old",
                date=old,
                duration_s=1800,
            ),
            activity(
                id="new",
                date=TODAY,
                duration_s=1800,
                distance_m=5000,
                avg_hr=140,
                training_load=40,
                pace_zone_times=[600, 600, 300, 300],
            ),
        ]

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"

            build_dashboard(
                FakeSource(activities=activities),
                target,
                today=TODAY,
            )

            health = (target / "health.html").read_text()

        self.assertIn(f"Data Health · {old} → {TODAY}", health)
        self.assertIn('<div class="stat-value">2</div>', health)
        # The old activity has no load/zones/HR/distance, hence all-history
        # missing counts rather than a 14-day zero.
        self.assertIn("Activities without load", health)

    def test_recovery_plots_span_the_two_year_window(self):
        wellness = [
            WellnessDay(
                date=TODAY - timedelta(days=index),
                hrv=60.0,
                resting_hr=45.0,
                sleep_s=8 * 3600,
            )
            for index in range(760)
        ]

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"

            build_dashboard(
                FakeSource(wellness=wellness),
                target,
                today=TODAY,
            )

            recovery = (target / "recovery.html").read_text()

        # More than a year of points reaches the chart, not just the baseline
        # window used for its readiness bands.
        self.assertIn(
            (TODAY - timedelta(days=700)).isoformat(),
            recovery,
        )

    def test_empty_source_still_renders_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"

            build_dashboard(
                FakeSource(),
                target,
                today=TODAY,
            )

            self.assertTrue((target / "index.html").exists())
            self.assertTrue((target / "recovery.html").exists())
            self.assertIn(
                "No activities found",
                (target / "activities.html").read_text(),
            )
            # The plan lives on the activities tab, not Overview.
            self.assertNotIn(
                "Planned Workouts",
                (target / "index.html").read_text(),
            )
            self.assertIn(
                "No wellness data",
                (target / "recovery.html").read_text(),
            )
            analysis_path = target / "analysis.html"
            self.assertTrue(analysis_path.exists())
            analysis = analysis_path.read_text()
            self.assertIn("No running volume", analysis)
            self.assertIn("No running time", analysis)

            nsa_path = target / "nsa.html"
            self.assertTrue(nsa_path.exists())
            self.assertIn(
                "No subT or LT1 sessions",
                nsa_path.read_text(),
            )

    def test_second_build_replaces_dashboard_atomically(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"
            build_dashboard(_source(), target, today=TODAY)
            (target / "stale.txt").write_text("old")

            build_dashboard(_source(), target, today=TODAY)

            self.assertFalse((target / "stale.txt").exists())
            self.assertTrue((target / "index.html").exists())

    def test_refuses_to_replace_an_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "other"
            target.mkdir()
            (target / "keep.txt").write_text("keep")

            with self.assertRaises(ValueError):
                build_dashboard(_source(), target, today=TODAY)

            self.assertTrue((target / "keep.txt").exists())


class DashboardOutputTests(unittest.TestCase):

    def test_explicit_output_wins(self):
        self.assertEqual(
            Path("/tmp/dashboard"),
            resolve_output_dir("/tmp/dashboard"),
        )

    def test_env_var_adds_dashboard_subfolder(self):
        with patch.dict(
            os.environ,
            {"HOBBYJOGGING_DASHBOARD_DIR": "/tmp/reports"},
        ):
            self.assertEqual(
                Path("/tmp/reports/dashboard"),
                resolve_output_dir(),
            )

    def test_default_is_repo_data_dashboard(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                Path("data/dashboard"),
                resolve_output_dir(),
            )


class DashboardEwmaTests(unittest.TestCase):

    def test_planned_bars_include_today_without_an_actual_run(self):
        events = [
            Event(
                date=TODAY,
                name="Today plan",
                type="run",
                duration_s=3600,
                zone_kind="pace",
                zone_times=[
                    EventZoneTime("Z1", 600, 1),
                    EventZoneTime("Z3", 300, 3),
                ],
            ),
            Event(
                date=TODAY + timedelta(days=1),
                name="Tomorrow plan",
                type="run",
                duration_s=3600,
                zone_kind="pace",
                zone_times=[
                    EventZoneTime("Z1", 600, 1),
                    EventZoneTime("Z3", 300, 3),
                ],
            ),
        ]
        actual_bars = [
            (TODAY, 0.0, 0.0, 0.0),
            (TODAY - timedelta(days=1), 600.0, 0.0, 0.0),
        ]

        bars = planned_bars_without_actual(
            events,
            actual_bars,
            TODAY,
            TODAY + timedelta(days=1),
        )

        self.assertEqual(
            [TODAY, TODAY + timedelta(days=1)],
            [row[0] for row in bars],
        )

    def test_planned_bars_drop_today_after_an_actual_run(self):
        events = [
            Event(
                date=TODAY,
                name="Today plan",
                type="run",
                duration_s=3600,
                zone_kind="pace",
                zone_times=[EventZoneTime("Z1", 600, 1)],
            ),
            Event(
                date=TODAY + timedelta(days=1),
                name="Tomorrow plan",
                type="run",
                duration_s=3600,
                zone_kind="pace",
                zone_times=[EventZoneTime("Z1", 600, 1)],
            ),
        ]
        actual_bars = [(TODAY, 600.0, 0.0, 0.0)]

        bars = planned_bars_without_actual(
            events,
            actual_bars,
            TODAY,
            TODAY + timedelta(days=1),
        )

        self.assertEqual(
            [TODAY + timedelta(days=1)],
            [row[0] for row in bars],
        )

    def test_zone_group_series_uses_planned_when_no_actual(self):
        events = [
            Event(
                date=TODAY,
                type="run",
                duration_s=3600,
                zone_kind="pace",
                zone_times=[
                    EventZoneTime("Z1", 600, 1),
                    EventZoneTime("Z3", 300, 3),
                ],
            )
        ]

        series = zone_group_series(
            [],
            events,
            TODAY,
            TODAY,
            windows=AverageWindows(),
        )

        self.assertEqual(1, len(series.points))
        point = series.points[0]
        self.assertTrue(point.projected)
        self.assertEqual(600, point.easy_s)
        self.assertEqual(300, point.hard_s)
        self.assertGreater(point.easy_7, 0)
        self.assertGreater(point.hard_7, 0)
        self.assertGreater(point.total_7, 0)

    def test_zone_group_series_prefers_actual_over_planned(self):
        events = [
            Event(
                date=TODAY,
                type="run",
                duration_s=3600,
                zone_kind="pace",
                zone_times=[EventZoneTime("Z3", 1800, 3)],
            )
        ]
        activities = [
            activity(
                id="actual",
                date=TODAY,
                duration_s=3600,
                distance_m=10000,
                pace_zone_times=[600, 600, 1800, 600],
            )
        ]

        series = zone_group_series(
            activities,
            events,
            TODAY,
            TODAY,
            windows=AverageWindows(),
        )

        point = series.points[0]
        self.assertFalse(point.projected)
        self.assertEqual(1200, point.easy_s)
        self.assertEqual(2400, point.hard_s)
        self.assertGreater(point.total_7, 0)

    def test_planned_overview_totals_next_period(self):
        source = _source()
        planned = planned_overview(
            source._events,
            TODAY + timedelta(days=1),
            TODAY + timedelta(days=14),
        )

        self.assertEqual(2, planned.runs)
        self.assertEqual(0, planned.cross)
        self.assertEqual(9000, planned.run_time_s)
        self.assertEqual(32000, planned.run_distance_m)
        self.assertEqual(140, planned.load)
        self.assertEqual(1800, planned.z3_z4_s)

    def test_ewma_rows_are_weekly_equivalents(self):
        activities = [
            activity(
                id=f"run{index}",
                date=TODAY - timedelta(days=index),
                duration_s=3600,
                distance_m=10000,
            )
            for index in range(100)
        ]

        rows = {
            row.label: row
            for row in overview_ewma(
                activities,
                TODAY - timedelta(days=99),
                TODAY,
            )
        }

        runs = rows["Runs / week"]
        self.assertGreater(runs.values[7], runs.values[42])
        self.assertGreater(runs.values[42], runs.values[182])
        self.assertLessEqual(runs.values[7], 7)

        run_time = rows["Run time / week"]
        self.assertGreater(run_time.values[7], run_time.values[42])
        self.assertGreater(run_time.values[42], run_time.values[182])
        self.assertLessEqual(run_time.values[7], 7 * 3600)


class LabSectionTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lab = Path(self.tmp.name)
        (self.lab / "README.md").write_text(
            "# Private notebook\n\n## Ideas\n\n| Idea |\n\n"
            "### Parked notes\n\nPersonal detail.\n",
            encoding="utf-8",
        )
        (self.lab / "experiment_one.py").write_text(
            '"""Experiment one summary."""\n',
            encoding="utf-8",
        )

    def _env(self):
        return patch.dict(
            os.environ,
            {"HOBBYJOGGING_LAB_DIR": str(self.lab)},
        )

    def test_demo_section_shows_the_bench_guide_only(self):
        section = build_lab_section(demo=True)

        self.assertTrue(section.demo)
        self.assertEqual("", section.scripts_html)
        self.assertEqual("", section.metrics_html)
        self.assertIn("Lab session ground rules", section.readme_html)
        self.assertNotIn(">Ideas<", section.readme_html)
        self.assertNotIn("Parked notes", section.readme_html)

    def test_demo_never_reads_the_private_lab(self):
        with self._env():
            section = build_lab_section(demo=True)

        self.assertNotIn("Private notebook", section.readme_html)
        self.assertNotIn("experiment_one.py", section.readme_html)

    def test_demo_guide_does_not_link_to_the_registry(self):
        section = build_lab_section(demo=True)

        self.assertNotIn("../docs/", section.readme_html)
        self.assertIn("<code>docs/METRICS.md</code>", section.readme_html)

    def test_full_section_reads_the_private_notebook(self):
        with self._env():
            section = build_lab_section()

        self.assertFalse(section.demo)
        self.assertIn("Lab session ground rules", section.readme_html)
        self.assertIn("Private notebook", section.readme_html)
        self.assertIn(">Ideas<", section.readme_html)
        self.assertIn("experiment_one", section.scripts_html)
        self.assertIn("Experiment one summary.", section.scripts_html)
        self.assertIn("Promoted", section.metrics_html)

    def test_a_missing_lab_directory_is_reported(self):
        with patch.dict(
            os.environ,
            {"HOBBYJOGGING_LAB_DIR": str(self.lab / "missing")},
        ):
            section = build_lab_section()

        self.assertIn("Lab session ground rules", section.readme_html)
        self.assertIn("No lab directory", section.scripts_html)


if __name__ == "__main__":
    unittest.main()
