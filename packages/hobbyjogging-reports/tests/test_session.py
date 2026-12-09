import unittest
from datetime import date

from hobbyjogging_core.model import (
    ActivityMetrics,
    Event,
    EventZoneTime,
    FieldProvenance,
    Interval,
    Lap,
    ReviewItem,
    Route,
    WellnessDay,
)
from hobbyjogging_report.html import markdown_to_html
from hobbyjogging_report.links import ActivityLinks
from hobbyjogging_report.sessions import select_session, session_report
from support import FakeSource, activity_factory

D1 = date(2026, 10, 1)
D2 = date(2026, 10, 3)

activity = activity_factory(
    name="Easy",
    duration_s=2400,
    distance_m=8000,
    rpe=2,
    feel=2,
)


def work_intervals(count=5):
    return [
        Interval(
            group_id="g",
            type="WORK",
            duration_s=300,
            distance_m=1000,
            avg_hr=160,
            max_hr=170,
        )
        for _ in range(count)
    ]


def _lap(index):
    return Lap(
        index=index,
        duration_s=300,
        distance_m=1000,
        avg_hr=150,
        max_hr=160,
    )


class SessionDetailTests(unittest.TestCase):

    def test_detail_lines_cover_elevation_hr_moving_time_and_route(self):
        source = FakeSource([
            activity(
                id="a",
                date=D1,
                name="Hill run",
                sub_sport="treadmill",
                duration_s=2400,
                moving_s=2340,
                elapsed_s=2500,
                distance_m=8000,
                avg_hr=150,
                max_hr=178,
                elevation_gain_m=320,
                elevation_loss_m=315,
                device_id="dev-1",
                routes=[Route(id="r1", name="Hill loop")],
            )
        ])

        report = session_report("a", source)

        self.assertIn("- Moving: 39:00", report)
        self.assertIn("- Elapsed: 41:40", report)
        self.assertIn(
            "- Elevation: 320 m up, 315 m down, 40 m/km",
            report,
        )
        self.assertIn("- Max HR: 178 bpm", report)
        self.assertIn("- Sub-sport: Treadmill", report)
        self.assertIn("- Device: dev-1", report)
        self.assertIn("- Route: Hill loop", report)

        for heading in (
            "### Session",
            "### Workout",
            "### Recording",
            "### Result",
        ):
            self.assertIn(heading, report)

    def test_session_report_carries_field_provenance(self):
        source = FakeSource(
            [activity(id="a", date=D1, distance_m=10000)],
            provenance={
                "a": [
                    FieldProvenance(
                        activity_id="a",
                        field="distance_m",
                        source="fit",
                        value=10000.0,
                    ),
                ]
            },
        )

        report = session_report("a", source)

        self.assertIn(
            "- All 1 owned field(s) from fit; no open disagreement.",
            report,
        )

    def test_session_report_links_a_field_conflict(self):
        source = FakeSource(
            [activity(id="a", date=D1, distance_m=10000)],
            provenance={
                "a": [
                    FieldProvenance(
                        activity_id="a",
                        field="distance_m",
                        source="intervals",
                        value=10000.0,
                    ),
                ]
            },
            review_items=[
                ReviewItem(
                    id=9,
                    category="field_conflict",
                    activity_id="a",
                    context={
                        "field": "distance_m",
                        "incoming": {
                            "source": "fit",
                            "value": 10500.0,
                        },
                        "cause": "distance_estimate",
                    },
                )
            ],
        )

        report = session_report("a", source, include_review=True)

        self.assertIn(
            "disagrees: fit 10.50 km (distance_estimate)",
            report,
        )
        self.assertIn("review #9", report)

    def test_activity_metrics_and_dynamics_are_shown(self):
        source = FakeSource(
            [activity(id="a", date=D1)],
            metrics={
                "a": ActivityMetrics(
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
                )
            },
        )

        report = session_report("a", source)

        self.assertIn("- Metrics: Cadence 172 spm", report)
        self.assertIn("Stride 1.29 m", report)
        self.assertIn("Power 326 W", report)
        self.assertIn("692 kcal", report)
        self.assertIn("GAP 3.78 m/s", report)
        self.assertIn("- Dynamics: VO 94 mm", report)
        self.assertIn("GCT 239 ms", report)
        self.assertIn("Balance 48.2 %", report)
        self.assertIn("Resp 34 /min", report)

    def test_derived_gap_uses_lap_gain_when_stored_gap_is_missing(self):
        source = FakeSource(
            [activity(id="a", date=D1, distance_m=10000)],
            laps={
                "a": [
                    Lap(
                        index=1,
                        duration_s=1800,
                        distance_m=5000,
                        elevation_gain_m=25,
                    ),
                    Lap(index=2, duration_s=1800, distance_m=5000),
                ]
            },
        )

        report = session_report("a", source)

        self.assertIn("- GAP (laps): 5:56/km (coarse)", report)

    def test_stored_gap_is_not_replaced_by_the_lap_estimate(self):
        source = FakeSource(
            [activity(id="a", date=D1, distance_m=10000)],
            metrics={"a": ActivityMetrics(gap_mps=3.78)},
            laps={
                "a": [
                    Lap(
                        index=1,
                        duration_s=1800,
                        distance_m=5000,
                        elevation_gain_m=25,
                    ),
                    Lap(index=2, duration_s=1800, distance_m=5000),
                ]
            },
        )

        report = session_report("a", source)

        self.assertIn("GAP 3.78 m/s", report)
        self.assertNotIn("GAP (laps)", report)


class SegmentTableRuleTests(unittest.TestCase):

    def _report(self, intervals, laps):
        source = FakeSource(
            [activity(id="a", date=D1)],
            intervals={"a": intervals},
            laps={"a": laps},
        )
        return session_report("a", source)

    def test_multiple_intervals_win_over_laps(self):
        report = self._report(work_intervals(count=2), [_lap(1), _lap(2)])

        self.assertIn("### Intervals", report)
        self.assertNotIn("### Laps", report)

    def test_laps_are_used_when_there_is_one_interval(self):
        report = self._report(work_intervals(count=1), [_lap(1), _lap(2)])

        self.assertIn("### Laps", report)
        self.assertNotIn("### Intervals", report)

    def test_one_lap_does_not_replace_multiple_intervals(self):
        report = self._report(work_intervals(count=2), [_lap(1)])

        self.assertIn("### Intervals", report)
        self.assertNotIn("### Laps", report)

    def test_one_segment_on_each_side_renders_neither(self):
        report = self._report(work_intervals(count=1), [_lap(1)])

        self.assertNotIn("### Intervals", report)
        self.assertNotIn("### Laps", report)

    def test_a_derived_set_is_labelled(self):
        intervals = work_intervals(count=2)
        for interval in intervals:
            interval.source = "derived"

        report = self._report(intervals, [_lap(1), _lap(2)])

        self.assertIn("### Intervals", report)
        self.assertIn(
            "Derived from device laps; not an imported interval set.",
            report,
        )


class DerivedMarkdownRenderTests(unittest.TestCase):
    """The notes must not swallow the table and work-rep list."""

    def _html(self, name="subT", targets=None):
        intervals = work_intervals(count=2)
        for interval in intervals:
            interval.source = "derived"

        source = FakeSource(
            [
                activity(
                    id="a",
                    date=D1,
                    name=name,
                    workout_targets=targets or [],
                )
            ],
            intervals={"a": intervals},
        )

        return markdown_to_html(session_report("a", source))

    def test_the_derived_table_and_list_render(self):
        html = self._html()

        self.assertIn(
            "Derived from device laps; not an imported interval set.",
            html,
        )
        self.assertIn(
            "Reps are derived from device laps, not measured.",
            html,
        )
        self.assertIn("<table>", html)
        self.assertIn("<ul>", html)

    def test_a_stored_target_renders_the_list_without_a_name(self):
        html = self._html(name="", targets=["subthreshold"])

        self.assertIn("Reps are derived from device laps, not measured.",
                      html)
        self.assertIn("<ul>", html)


class SessionSelectionTests(unittest.TestCase):

    def setUp(self):
        self.latest = activity(
            id="b",
            date=D2,
            name="5x5' subT medium",
            duration_s=3000,
            distance_m=8000,
            rpe=4,
            description="# Warm up\n- 10 min easy",
        )
        self.first = activity(id="a", date=D1)
        self.source = FakeSource(
            [self.latest, self.first],
            {"b": work_intervals()},
        )
        self.today = date(2026, 10, 5)

    def test_default_is_latest(self):
        day, activities, excluded = select_session(
            self.source,
            today=self.today,
        )

        self.assertEqual(D2, day)
        self.assertEqual(["b"], [a.id for a in activities])
        self.assertEqual(0, excluded)

    def test_last_alias(self):
        _, activities, _ = select_session(
            self.source,
            "last",
            today=self.today,
        )

        self.assertEqual(["b"], [a.id for a in activities])

    def test_date_selects_that_day(self):
        day, activities, _ = select_session(
            self.source,
            "2026-10-01",
            today=self.today,
        )

        self.assertEqual(D1, day)
        self.assertEqual(["a"], [a.id for a in activities])

    def test_id_selects_one_activity(self):
        day, activities, _ = select_session(
            self.source,
            "a",
            today=self.today,
        )

        self.assertEqual(D1, day)
        self.assertEqual(["a"], [a.id for a in activities])

    def test_unknown_id_returns_nothing(self):
        day, activities, _ = select_session(
            self.source,
            "missing",
            today=self.today,
        )

        self.assertIsNone(day)
        self.assertEqual([], activities)

    def test_latest_skips_reviewed_activity(self):
        flagged = activity(
            id="flagged",
            date=date(2026, 10, 4),
            name="Flagged",
            needs_review=True,
        )
        source = FakeSource([self.first, flagged])

        day, activities, excluded = select_session(
            source,
            today=self.today,
        )

        self.assertEqual(D1, day)
        self.assertEqual(["a"], [a.id for a in activities])
        self.assertEqual(1, excluded)


class SessionReportTests(unittest.TestCase):

    def setUp(self):
        self.latest = activity(
            id="b",
            date=D2,
            name="5x5' subT medium",
            duration_s=3000,
            distance_m=8000,
            rpe=4,
            description="# Warm up\n- 10 min easy",
        )
        self.source = FakeSource(
            [activity(id="a", date=D1), self.latest],
            {"b": work_intervals()},
        )
        self.today = date(2026, 10, 5)

    def test_default_report_is_latest_session(self):
        report = session_report(
            None,
            self.source,
            today=self.today,
        )

        self.assertIn("# Session 2026-10-03", report)
        self.assertIn("## Run — 5x5' subT medium", report)
        self.assertIn("- ID: b", report)
        self.assertNotIn("- ID: a", report)

    def test_nameless_session_header_uses_sport_and_distance(self):
        nameless = activity(
            id="c",
            date=D2,
            name="",
            duration_s=3600,
            distance_m=10000,
        )
        source = FakeSource([nameless], {"c": []})

        report = session_report("c", source, today=self.today)

        self.assertIn("## Run 10.00 km", report)

    def test_old_session_gets_an_estimated_baseline(self):
        old = activity(
            id="old",
            date=date(2015, 5, 1),
            type="run",
            duration_s=3600,
            distance_m=10000,
            avg_hr=150,
        )
        source = FakeSource(
            [old],
            wellness=[
                WellnessDay(date=date(2022, 9, 1), resting_hr=50),
            ],
        )

        report = session_report("old", source, today=date(2026, 10, 5))

        self.assertIn("(estimated baseline)", report)

    def test_no_wellness_uses_the_estimated_default_baseline(self):
        source = FakeSource([
            activity(
                id="a",
                date=D1,
                duration_s=3600,
                distance_m=10000,
                avg_hr=150,
            )
        ])

        report = session_report("a", source, today=D2)

        self.assertIn(
            "- Efficiency: 1.75 m/excess beat (estimated baseline)",
            report,
        )

    def test_detailed_report_has_intervals_and_description(self):
        report = session_report("b", self.source)

        self.assertIn("- Category: quality/intervals/subt-medium", report)
        self.assertIn("### Description", report)
        self.assertIn("```", report)
        self.assertIn("# Warm up", report)
        self.assertIn("### Intervals", report)
        self.assertIn(
            "| # | Type | Time | Distance | Pace | Avg HR | Max HR |",
            report,
        )
        self.assertIn(
            "| 1 | Work | 5:00 | 1.00 km | 5:00/km | 160 | 170 |",
            report,
        )
        self.assertIn("### Work reps", report)
        self.assertIn(
            "5x5:00 subT-medium: 5:00/km, 160 avg / 170 max bpm",
            report,
        )

    def test_report_includes_context_details(self):
        source = FakeSource(
            [
                activity(
                    id="a",
                    date=D1,
                    duration_s=3600,
                    distance_m=10000,
                    avg_hr=150,
                    tags=["commute", "demo"],
                    vo2max_garmin=54.2,
                    vo2max_runalyze=53.8,
                )
            ],
            wellness=[
                WellnessDay(
                    date=D1,
                    hrv=55,
                    resting_hr=46,
                    sleep_s=7.5 * 3600,
                )
            ],
            events=[
                Event(
                    date=D1,
                    name="Planned 5x5 subT",
                    type="run",
                    duration_s=3000,
                    distance_m=10000,
                    workout_methods=["intervals"],
                    workout_targets=["subthreshold"],
                    zone_kind="pace",
                    zone_times=[
                        EventZoneTime("Z1", 900, 1),
                        EventZoneTime("Z3", 1800, 3),
                    ],
                )
            ],
            laps={
                "a": [
                    Lap(
                        index=1,
                        duration_s=1800,
                        distance_m=5000,
                        avg_hr=145,
                        max_hr=160,
                        elevation_gain_m=20,
                    ),
                    Lap(
                        index=2,
                        duration_s=1800,
                        distance_m=5000,
                        avg_hr=150,
                        max_hr=165,
                    ),
                ]
            },
            review_items=[
                ReviewItem(
                    id=1,
                    category="field_conflict",
                    detail="HR differs between devices",
                    severity="warn",
                    status="open",
                    activity_id="a",
                )
            ],
        )

        report = session_report("a", source)

        self.assertIn("- Tags: commute, demo", report)
        self.assertIn(
            "- VO2max: 54.2 (Garmin), 53.8 (Runalyze)",
            report,
        )
        self.assertIn("- Review: open", report)
        self.assertIn("### Review", report)
        self.assertIn(
            "- **Warn · field conflict**: HR differs between devices",
            report,
        )
        self.assertIn("### Planned — Planned 5x5 subT", report)
        self.assertIn("- Planned pace times: Z1 15:00 | Z3 30:00", report)
        self.assertIn("### Wellness", report)
        self.assertIn("- HRV 55 ms, RHR 46 bpm, Sleep 7h30", report)
        self.assertIn("### Laps", report)
        self.assertIn(
            "| 1 | 30:00 | 5.00 km | 6:00/km | 145 | 160 | 20 m |",
            report,
        )
        self.assertIn(
            "| 2 | 30:00 | 5.00 km | 6:00/km | 150 | 165 | - |",
            report,
        )

    def test_report_shows_clear_review_status(self):
        report = session_report("a", FakeSource([activity(id="a", date=D1)]))

        self.assertIn("- Review: clear", report)
        self.assertNotIn("### Review", report)

    def test_report_includes_source_links(self):
        source = FakeSource(
            [activity(id="a", date=D1)],
            links={
                "a": ActivityLinks(
                    intervals="https://intervals.icu/activities/i42",
                    garmin=(
                        "https://connect.garmin.com/app/activity/99"
                    ),
                ),
            },
        )

        report = session_report("a", source, today=self.today)

        self.assertIn(
            "- Intervals: [i42](https://intervals.icu/activities/i42)",
            report,
        )
        self.assertIn(
            "- Garmin Connect: "
            "[99](https://connect.garmin.com/app/activity/99)",
            report,
        )

    def test_report_omits_links_when_unknown(self):
        source = FakeSource([activity(id="a", date=D1)])

        report = session_report("a", source, today=self.today)

        self.assertNotIn("Intervals: [", report)
        self.assertNotIn("Garmin Connect:", report)

    def test_unknown_id_suggests_include_review(self):
        report = session_report("missing", self.source)

        self.assertIn("No activity found for `missing`", report)
        self.assertIn("--include-review", report)

    def test_date_without_activity(self):
        report = session_report("2026-10-02", self.source)

        self.assertIn("# Session 2026-10-02", report)
        self.assertIn("No activity", report)

    def test_include_review_shows_flagged_activity(self):
        flagged = activity(
            id="flagged",
            date=D2,
            name="Flagged",
            needs_review=True,
        )
        source = FakeSource([flagged])

        report = session_report(
            "flagged",
            source,
            include_review=True,
        )

        self.assertIn("- ID: flagged", report)
        self.assertNotIn("No activity found", report)


if __name__ == "__main__":
    unittest.main()
