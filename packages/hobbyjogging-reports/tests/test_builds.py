import unittest
from datetime import date, timedelta

from hobbyjogging_core.model import Event, EventZoneTime
from hobbyjogging_report.analysis import (
    MARATHON_WEEKS,
    RaceResult,
    build_cumulative_series,
    build_volume_series,
    marathon_builds,
    week_start,
    weekly_time_by_zone,
)
from hobbyjogging_report.builds_report import (
    build_week_table,
    marathon_build_report,
    marathon_builds_report,
    marathon_builds_table,
)
from support import FakeSource, activity_factory

RACE_DAY = date(2026, 10, 4)  # Sunday
TODAY = date(2026, 11, 24)
UPCOMING = date(2027, 1, 3)  # Sunday, 40 days out

run = activity_factory()


def marathon_activity(**overrides):
    values = dict(
        id="marathon",
        date=RACE_DAY,
        name="",
        distance_m=42195,
        duration_s=3 * 3600 + 600,
        pace_zone_times=[600, 900, 1200, 900],
        workout_methods=["race"],
    )
    values.update(overrides)
    return run(**values)


def marathon_result(activity=None):
    activity = activity or marathon_activity()

    return RaceResult(
        activity=activity,
        bucket="M",
        pace_s_per_km=300,
        distance_m=42195,
        time_s=activity.duration_s,
    )


class MarathonBuildTests(unittest.TestCase):

    def test_only_marathon_results_and_the_next_event_are_built(self):
        half = run(
            id="half",
            date=RACE_DAY - timedelta(days=90),
            distance_m=21097.5,
            duration_s=5400,
            workout_methods=["race"],
        )
        results = [
            RaceResult(
                activity=half,
                bucket="HM",
                pace_s_per_km=255,
                distance_m=21097.5,
                time_s=5400,
            ),
            marathon_result(),
        ]
        upcoming = Event(
            id="next",
            date=UPCOMING,
            name="Spring Marathon",
            type="run",
            distance_m=42195,
            workout_methods=["race"],
        )

        builds = marathon_builds(
            [half, marathon_activity()],
            results,
            [upcoming],
            TODAY,
        )

        self.assertEqual(
            ["Marathon", "Spring Marathon"],
            [build.name for build in builds],
        )
        self.assertFalse(builds[0].planned)
        self.assertTrue(builds[1].planned)

    def test_each_build_has_the_default_eighteen_weeks(self):
        builds = marathon_builds(
            [marathon_activity()],
            [marathon_result()],
            [],
            TODAY,
        )
        weeks = builds[0].weeks

        self.assertEqual(MARATHON_WEEKS, len(weeks))
        self.assertEqual("T-17", weeks[0].label)
        self.assertEqual("T-0", weeks[-1].label)
        self.assertEqual(
            week_start(RACE_DAY) - timedelta(days=7 * 17),
            weeks[0].week_start,
        )

    def test_weekly_actual_volume_time_fast_and_quality(self):
        previous = RACE_DAY - timedelta(days=8)
        activities = [
            marathon_activity(),
            run(
                id="easy",
                date=previous,
                name="Easy",
                distance_m=10000,
                duration_s=3600,
                pace_zone_times=[1800, 1200, 600, 0],
                workout_targets=["base"],
            ),
            run(
                id="quality",
                date=previous + timedelta(days=1),
                name="Intervals",
                distance_m=8000,
                duration_s=2400,
                pace_zone_times=[600, 300, 1200, 300],
                workout_methods=["intervals"],
                workout_targets=["vo2max"],
            ),
        ]

        builds = marathon_builds(
            activities,
            [marathon_result()],
            [],
            TODAY,
        )
        weeks = {week.label: week for week in builds[0].weeks}

        self.assertEqual(42.195, weeks["T-0"].distance_km)
        self.assertEqual(3 * 3600 + 600, weeks["T-0"].time_s)
        self.assertEqual(2100, weeks["T-0"].fast_s)
        self.assertEqual(1, weeks["T-0"].quality)

        self.assertEqual(18.0, weeks["T-1"].distance_km)
        self.assertEqual(6000, weeks["T-1"].time_s)
        self.assertEqual(2100, weeks["T-1"].fast_s)
        self.assertEqual(
            [2400.0, 1500.0, 1800.0, 300.0],
            weeks["T-1"].zone_times,
        )
        self.assertEqual(1, weeks["T-1"].quality)
        self.assertIsNotNone(weeks["T-1"].ewma_7)
        self.assertIsNotNone(weeks["T-1"].ewma_42)
        self.assertIsNotNone(weeks["T-1"].ewma_182)

    def test_build_zone_seconds_match_the_analysis_weekly_totals(self):
        previous = RACE_DAY - timedelta(days=8)
        activities = [
            run(
                id="easy",
                date=previous,
                distance_m=10000,
                duration_s=3600,
                pace_zone_times=[1800, 1200, 600, 0],
                workout_targets=["base"],
            ),
            run(
                id="quality",
                date=previous + timedelta(days=1),
                distance_m=8000,
                duration_s=2400,
                pace_zone_times=[600, 300, 1200, 300],
                workout_methods=["intervals"],
                workout_targets=["vo2max"],
            ),
        ]

        builds = marathon_builds(
            activities,
            [marathon_result()],
            [],
            TODAY,
        )
        week = {week.label: week for week in builds[0].weeks}["T-1"]
        analysis = weekly_time_by_zone(
            activities,
            week.week_start,
            week.week_start + timedelta(days=6),
            zone_count=4,
        )

        self.assertEqual(analysis[0].zones, week.zone_times)
        self.assertEqual(sum(analysis[0].zones[2:4]), week.fast_s)

    def test_a_future_week_with_a_plan_shows_planned_values(self):
        planned_day = date(2026, 12, 7)
        events = [
            Event(
                id="planned",
                date=planned_day,
                name="Threshold",
                type="run",
                distance_m=15000,
                duration_s=4500,
                zone_kind="pace",
                zone_times=[
                    EventZoneTime("Z1", 600, 1),
                    EventZoneTime("Z2", 600, 2),
                    EventZoneTime("Z3", 900, 3),
                    EventZoneTime("Z4", 300, 4),
                ],
                workout_methods=["intervals"],
                workout_targets=["threshold"],
            ),
            Event(
                id="race",
                date=UPCOMING,
                name="Spring Marathon",
                type="run",
                distance_m=42195,
                workout_methods=["race"],
            ),
        ]

        builds = marathon_builds(
            [],
            [],
            events,
            TODAY,
        )
        weeks = {week.label: week for week in builds[0].weeks}
        week = weeks["T-3"]

        self.assertTrue(week.planned)
        self.assertEqual(15.0, week.planned_distance_km)
        self.assertEqual(4500, week.planned_time_s)
        self.assertEqual(1200, week.planned_fast_s)
        self.assertEqual(
            [600.0, 600.0, 900.0, 300.0],
            week.planned_zone_times,
        )
        self.assertEqual(1, week.planned_quality)

    def test_a_past_week_of_the_upcoming_build_shows_actual_values(self):
        past = run(
            id="past",
            date=TODAY - timedelta(days=2),
            distance_m=12000,
            duration_s=4200,
            workout_targets=["base"],
        )
        events = [
            Event(
                id="race",
                date=UPCOMING,
                name="Spring Marathon",
                type="run",
                distance_m=42195,
                workout_methods=["race"],
            )
        ]

        builds = marathon_builds([past], [], events, TODAY)
        weeks = {week.label: week for week in builds[0].weeks}
        current = weeks["T-6"]

        self.assertFalse(current.planned)
        self.assertTrue(current.has_data)
        self.assertEqual(12.0, current.distance_km)

    def test_the_current_week_adds_its_remaining_plan(self):
        done = run(
            id="done",
            date=date(2026, 11, 23),
            name="Monday run",
            distance_m=10000,
            duration_s=3600,
            workout_targets=["base"],
        )
        events = [
            Event(
                id="today",
                date=TODAY,
                name="Today run",
                type="run",
                distance_m=20000,
                duration_s=7200,
                workout_methods=["long_run"],
            ),
            Event(
                id="remaining",
                date=date(2026, 11, 26),
                name="Thursday intervals",
                type="run",
                distance_m=8000,
                duration_s=2700,
                workout_methods=["intervals"],
                workout_targets=["vo2max"],
            ),
            Event(
                id="race",
                date=UPCOMING,
                name="Spring Marathon",
                type="run",
                distance_m=42195,
                workout_methods=["race"],
            ),
        ]

        builds = marathon_builds([done], [], events, TODAY)
        week = {
            week.label: week for week in builds[0].weeks
        }["T-5"]

        self.assertTrue(week.current)
        self.assertFalse(week.planned)
        self.assertEqual(28.0, week.planned_distance_km)
        self.assertEqual(9900, week.planned_time_s)
        self.assertEqual(2, week.planned_quality)

        headers, rows = build_week_table(builds[0])
        values = {row[0]: row for row in rows}
        self.assertEqual("10 · 1h00 · - · 0", values["T-5"][1])
        self.assertEqual("28 · 2h45 · - · 2 *", values["T-5"][2])

        _, matrix = marathon_builds_table(builds)
        matrix_row = {row[0]: row for row in matrix}["T-5"]
        self.assertEqual("38 · 3h45 · - · 2 *", matrix_row[1])

    def test_today_is_left_out_when_it_is_already_logged(self):
        monday = run(
            id="monday",
            date=date(2026, 11, 23),
            distance_m=10000,
            duration_s=3600,
            workout_targets=["base"],
        )
        today_run = run(
            id="today",
            date=TODAY,
            distance_m=20000,
            duration_s=7200,
            workout_methods=["long_run"],
        )
        events = [
            Event(
                id="today",
                date=TODAY,
                name="Today run",
                type="run",
                distance_m=20000,
                duration_s=7200,
                workout_methods=["long_run"],
            ),
            Event(
                id="remaining",
                date=date(2026, 11, 26),
                name="Thursday intervals",
                type="run",
                distance_m=8000,
                duration_s=2700,
                workout_methods=["intervals"],
                workout_targets=["vo2max"],
            ),
            Event(
                id="race",
                date=UPCOMING,
                name="Spring Marathon",
                type="run",
                distance_m=42195,
                workout_methods=["race"],
            ),
        ]

        builds = marathon_builds([monday, today_run], [], events, TODAY)
        week = {
            week.label: week for week in builds[0].weeks
        }["T-5"]

        self.assertEqual(8.0, week.planned_distance_km)
        self.assertEqual(2700, week.planned_time_s)
        self.assertEqual(1, week.planned_quality)

        headers, rows = build_week_table(builds[0])
        values = {row[0]: row for row in rows}
        self.assertEqual("30 · 3h00 · - · 1", values["T-5"][1])
        self.assertEqual("8 · 45min · - · 1 *", values["T-5"][2])

        _, matrix = marathon_builds_table(builds)
        matrix_row = {row[0]: row for row in matrix}["T-5"]
        self.assertEqual("38 · 3h45 · - · 2 *", matrix_row[1])

    def test_the_matrix_puts_the_planned_build_first(self):
        old = marathon_activity(
            id="old",
            date=date(2026, 4, 5),
            name="Old Marathon",
        )
        upcoming = Event(
            id="race",
            date=UPCOMING,
            name="Spring Marathon",
            type="run",
            distance_m=42195,
            workout_methods=["race"],
        )
        builds = marathon_builds(
            [old, marathon_activity()],
            [marathon_result(old), marathon_result()],
            [upcoming],
            TODAY,
        )
        headers, _rows = marathon_builds_table(builds)

        self.assertIn("Spring Marathon 2027-01-03 (planned)", headers[1])
        self.assertIn("Marathon 2026-10-04", headers[2])
        self.assertIn("Old Marathon 2026-04-05", headers[3])

    def test_a_long_run_plan_is_not_an_upcoming_race(self):
        events = [
            Event(
                id="long",
                date=UPCOMING,
                name="Long run",
                type="run",
                distance_m=42195,
                workout_methods=["long_run"],
            )
        ]

        self.assertEqual([], marathon_builds([], [], events, TODAY))

    def test_weeks_must_be_positive(self):
        with self.assertRaises(ValueError):
            marathon_builds([], [], [], TODAY, weeks=0)

    def test_key_sessions_are_the_long_runs_and_quality_workouts(self):
        long_run = run(
            id="long",
            date=RACE_DAY - timedelta(days=21),
            name="Sunday long run",
            distance_m=30000,
            duration_s=9000,
            workout_methods=["long_run"],
        )
        intervals = run(
            id="intervals",
            date=RACE_DAY - timedelta(days=17),
            name="Track 6x1k",
            distance_m=12000,
            duration_s=3600,
            workout_methods=["intervals"],
            workout_targets=["vo2max"],
        )
        easy = run(
            id="easy",
            date=RACE_DAY - timedelta(days=16),
            name="Easy",
            distance_m=8000,
            duration_s=2700,
            workout_targets=["base"],
        )

        builds = marathon_builds(
            [long_run, intervals, easy, marathon_activity()],
            [marathon_result()],
            [],
            TODAY,
        )
        sessions = builds[0].key_sessions

        self.assertEqual(
            ["2026-09-13", "2026-09-17", "2026-10-04"],
            [session.date.isoformat() for session in sessions],
        )
        self.assertEqual(
            ["longrun", "intervals", "race"],
            [session.kind for session in sessions],
        )
        self.assertEqual("Sunday long run", sessions[0].name)
        self.assertEqual(30000, sessions[0].distance_m)
        self.assertEqual(9000, sessions[0].time_s)

    def test_the_upcoming_build_lists_planned_key_sessions(self):
        planned = Event(
            id="threshold",
            date=date(2026, 12, 15),
            name="Threshold 5x2k",
            type="run",
            distance_m=16000,
            duration_s=4800,
            workout_methods=["intervals"],
            workout_targets=["threshold"],
        )
        race = Event(
            id="race",
            date=UPCOMING,
            name="Spring Marathon",
            type="run",
            distance_m=42195,
            workout_methods=["race"],
        )

        builds = marathon_builds([], [], [planned, race], TODAY)
        sessions = builds[0].key_sessions

        self.assertEqual(
            [("2026-12-15", "intervals", True), ("2027-01-03", "race", True)],
            [
                (session.date.isoformat(), session.kind, session.planned)
                for session in sessions
            ],
        )

    def test_cumulative_series_holds_empty_weeks_and_carries_the_plan(self):
        past = run(
            id="past",
            date=TODAY - timedelta(days=2),
            distance_m=12000,
            duration_s=4200,
            workout_targets=["base"],
        )
        events = [
            Event(
                id="long",
                date=date(2026, 12, 7),
                name="Long run",
                type="run",
                distance_m=28000,
                duration_s=9000,
                workout_methods=["long_run"],
            ),
            Event(
                id="race",
                date=UPCOMING,
                name="Spring Marathon",
                type="run",
                distance_m=42195,
                workout_methods=["race"],
            ),
        ]

        builds = marathon_builds([past], [], events, TODAY)
        actual, planned = build_cumulative_series(builds[0], "volume")

        actual_by_week = dict(actual)
        self.assertEqual(("T-17", 0.0), actual[0])
        self.assertEqual(12.0, actual_by_week["T-6"])
        self.assertEqual(12.0, actual_by_week["T-4"])
        self.assertEqual(("T-4", 12.0), planned[0])
        self.assertEqual(("T-3", 40.0), planned[1])
        self.assertEqual(("T-0", 82.195), planned[-1])

    def test_cumulative_series_adds_the_rest_of_the_current_week(self):
        done = run(
            id="done",
            date=date(2026, 11, 23),
            distance_m=10000,
            duration_s=3600,
            workout_targets=["base"],
        )
        events = [
            Event(
                id="remaining",
                date=date(2026, 11, 26),
                name="Thursday intervals",
                type="run",
                distance_m=8000,
                duration_s=2700,
                workout_methods=["intervals"],
                workout_targets=["vo2max"],
            ),
            Event(
                id="race",
                date=UPCOMING,
                name="Spring Marathon",
                type="run",
                distance_m=42195,
                workout_methods=["race"],
            ),
        ]

        builds = marathon_builds([done], [], events, TODAY)
        actual, planned = build_cumulative_series(builds[0], "volume")

        self.assertEqual(10.0, dict(actual)["T-5"])
        self.assertEqual(("T-5", 10.0), planned[0])
        self.assertEqual(("T-5", 18.0), planned[1])
        self.assertEqual(("T-0", 60.195), planned[-1])

    def test_volume_series_matches_the_weekly_weeks(self):
        planned = Event(
            id="long",
            date=date(2026, 12, 7),
            name="Long run",
            type="run",
            distance_m=28000,
            duration_s=9000,
            workout_methods=["long_run"],
        )
        race = Event(
            id="race",
            date=UPCOMING,
            name="Spring Marathon",
            type="run",
            distance_m=42195,
            workout_methods=["race"],
        )

        builds = marathon_builds([], [], [planned, race], TODAY)
        actual, planned_series = build_volume_series(builds[0])
        weeks = {week.label: week for week in builds[0].weeks}

        self.assertEqual([], actual)
        self.assertEqual(
            [
                (week.label, week.planned_distance_km)
                for week in builds[0].weeks
                if week.planned
            ],
            planned_series,
        )
        self.assertIn(("T-3", 28.0), planned_series)
        self.assertEqual(28.0, weeks["T-3"].planned_distance_km)

    def test_the_table_has_one_row_per_week_plus_a_total(self):
        builds = marathon_builds(
            [marathon_activity()],
            [marathon_result()],
            [],
            TODAY,
        )
        headers, rows = marathon_builds_table(builds)

        self.assertEqual("Week", headers[0])
        self.assertIn("Marathon", headers[1])
        self.assertEqual(19, len(rows))
        self.assertEqual("T-17", rows[0][0])
        self.assertEqual("T-0", rows[-2][0])
        self.assertEqual("Total", rows[-1][0])
        self.assertIn("42 · 3h10 · 35min · 1", rows[-2][1])

    def test_the_table_marks_planned_cells(self):
        events = [
            Event(
                id="race",
                date=UPCOMING,
                name="Spring Marathon",
                type="run",
                distance_m=42195,
                duration_s=3 * 3600,
                workout_methods=["race"],
            )
        ]
        builds = marathon_builds([], [], events, TODAY)
        headers, rows = marathon_builds_table(builds)

        self.assertIn("(planned)", headers[1])
        self.assertIn("42 · 3h00 · - · 1 *", rows[-1][1])


class MarathonBuildReportTests(unittest.TestCase):

    def test_the_report_renders_the_build_table(self):
        source = FakeSource(
            [marathon_activity()],
            events=[
                Event(
                    id="race",
                    date=UPCOMING,
                    name="Spring Marathon",
                    type="run",
                    distance_m=42195,
                    workout_methods=["race"],
                )
            ],
        )

        report = marathon_builds_report(source, today=TODAY)

        self.assertIn("# Marathon builds", report)
        self.assertIn("18-week blocks", report)
        self.assertIn("| Week |", report)
        self.assertIn("| T-17 |", report)
        self.assertIn("| Total |", report)
        self.assertIn("(planned)", report)
        self.assertIn("quality sessions", report)

    def test_the_overview_report_is_only_the_matrix(self):
        source = FakeSource(
            [marathon_activity()],
            events=[
                Event(
                    id="race",
                    date=UPCOMING,
                    name="Spring Marathon",
                    type="run",
                    distance_m=42195,
                    workout_methods=["race"],
                )
            ],
        )

        report = marathon_builds_report(source, today=TODAY)

        self.assertNotIn("## ", report)
        self.assertNotIn("| Date | Session |", report)

    def test_one_build_report_has_the_week_table_and_sessions(self):
        long_run = run(
            id="long",
            date=RACE_DAY - timedelta(days=21),
            name="Sunday long run",
            distance_m=30000,
            duration_s=9000,
            workout_methods=["long_run"],
        )
        source = FakeSource([long_run, marathon_activity()])

        report = marathon_build_report(
            source,
            build_date=RACE_DAY,
            today=TODAY,
        )

        self.assertIn("# Marathon 2026-10-04 (3:10:00)", report)
        self.assertIn("| Week | Actual | Planned |", report)
        self.assertIn("| T-0 | 42 · 3h10 · 35min · 1 | - |", report)
        self.assertIn("| 2026-09-13 | Sunday long run | longrun | 30.0 |", report)
        self.assertIn("| 2026-10-04 | Run | race | 42.2 |", report)

    def test_one_build_report_rejects_an_unknown_date(self):
        source = FakeSource([marathon_activity()])

        with self.assertRaisesRegex(ValueError, "no marathon build ends"):
            marathon_build_report(
                source,
                build_date=date(2026, 1, 1),
                today=TODAY,
            )

    def test_the_week_table_pairs_actual_and_planned_values(self):
        planned = Event(
            id="long",
            date=date(2026, 12, 7),
            name="Long run",
            type="run",
            distance_m=28000,
            duration_s=9000,
            workout_methods=["long_run"],
        )
        race = Event(
            id="race",
            date=UPCOMING,
            name="Spring Marathon",
            type="run",
            distance_m=42195,
            workout_methods=["race"],
        )

        builds = marathon_builds([], [], [planned, race], TODAY)
        headers, rows = build_week_table(builds[0])
        values = {row[0]: row for row in rows}

        self.assertEqual(["Week", "Actual", "Planned"], headers)
        self.assertEqual("-", values["T-3"][1])
        self.assertEqual("28 · 2h30 · - · 1 *", values["T-3"][2])
        self.assertEqual("70 · 2h30 · - · 2 *", values["Total"][2])

    def test_the_report_handles_no_builds(self):
        report = marathon_builds_report(FakeSource([]), today=TODAY)

        self.assertIn("No marathon results or upcoming marathon.", report)
        self.assertNotIn("| Week |", report)

    def test_the_report_rejects_a_bad_window(self):
        with self.assertRaises(ValueError):
            marathon_builds_report(FakeSource([]), weeks=0)


if __name__ == "__main__":
    unittest.main()
