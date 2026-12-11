import math
import unittest
from datetime import date, timedelta

from hobbyjogging_core.model import (
    ActivityWeather,
    Event,
    EventZoneTime,
    Lap,
    RaceResult as OfficialRaceResult,
    WellnessDay,
)
from hobbyjogging_report.analysis import (
    compare_periods,
    compare_year_ewma,
    compare_year_planned_ewma,
)
from hobbyjogging_report.analysis.compare import (
    EFFICIENCY_MIN_RUNS,
    _daily_metric,
)
from hobbyjogging_report.compare import compare_report
from hobbyjogging_report.dashboard.compare import build_compare_section
from support import FakeSource, activity_factory

D = date(2026, 10, 1)
activity = activity_factory()


class ComparePlannedEwmaTests(unittest.TestCase):

    def _run(self, day, distance_m=10000, ident=None):
        return activity(
            id=ident or f"run-{day}",
            date=day,
            duration_s=3600,
            distance_m=distance_m,
            avg_hr=150,
        )

    def test_projection_uses_actuals_until_today_then_the_plan(self):
        today = date(2026, 1, 3)
        activities = [
            self._run(date(2026, 1, 1)),
            self._run(date(2026, 1, 2)),
        ]
        events = [
            Event(
                date=today,
                type="run",
                distance_m=20000,
            ),
            Event(
                date=date(2026, 1, 4),
                type="run",
                distance_m=20000,
            ),
        ]

        projection = dict(
            compare_year_planned_ewma(
                activities,
                events,
                "volume",
                42,
                today=today,
            )[0][1]
        )
        actual = dict(
            compare_year_ewma(
                activities,
                "volume",
                42,
                today=today,
            )[0][1]
        )

        # The history before today is unchanged.
        self.assertEqual(actual[date(2026, 1, 1)], projection[date(2026, 1, 1)])
        self.assertEqual(actual[date(2026, 1, 2)], projection[date(2026, 1, 2)])
        # Today had no workout, so the planned 20 km is used.
        self.assertGreater(
            projection[date(2026, 1, 3)],
            actual[date(2026, 1, 3)],
        )

    def test_an_actual_workout_today_wins_over_the_plan(self):
        today = date(2026, 1, 3)
        activities = [
            self._run(date(2026, 1, 1)),
            self._run(date(2026, 1, 2)),
            self._run(today, distance_m=10000),
        ]
        events = [
            Event(
                date=today,
                type="run",
                distance_m=50000,
            ),
            Event(
                date=date(2026, 1, 4),
                type="run",
                distance_m=20000,
            ),
        ]

        projection = dict(
            compare_year_planned_ewma(
                activities,
                events,
                "volume",
                42,
                today=today,
            )[0][1]
        )
        actual = dict(
            compare_year_ewma(
                activities,
                "volume",
                42,
                today=today,
            )[0][1]
        )

        self.assertEqual(actual[date(2026, 1, 3)], projection[date(2026, 1, 3)])

    def test_projection_continues_into_next_year(self):
        today = date(2026, 12, 31)
        activities = [self._run(date(2026, 12, 30))]
        events = [
            Event(
                date=today,
                type="run",
                distance_m=10000,
            ),
            Event(
                date=date(2027, 1, 2),
                type="run",
                distance_m=12000,
            ),
        ]

        series = compare_year_planned_ewma(
            activities,
            events,
            "volume",
            42,
            today=today,
        )

        self.assertEqual([2026, 2027], [year for year, _ in series])
        self.assertGreater(dict(series[1][1])[date(2027, 1, 2)], 0)

    def test_only_volume_and_time_have_planned_series(self):
        self.assertEqual(
            [],
            compare_year_planned_ewma(
                [],
                [Event(date=date(2026, 1, 1), type="run", distance_m=10000)],
                "efficiency",
                42,
            ),
        )
        self.assertEqual(
            [],
            compare_year_planned_ewma(
                [],
                [Event(date=date(2026, 1, 1), type="run", distance_m=10000)],
                "load",
                42,
            ),
        )


class ComparePeriodsTests(unittest.TestCase):

    def test_yearly_rows_sum_runs_and_cross_training(self):
        activities = [
            activity(
                id="a",
                date=date(2025, 6, 1),
                duration_s=3600,
                distance_m=10000,
                avg_hr=140,
            ),
            activity(
                id="b",
                date=date(2025, 6, 2),
                duration_s=1800,
                distance_m=5000,
                avg_hr=150,
            ),
            activity(
                id="c",
                date=date(2025, 7, 1),
                type="ride",
                duration_s=3600,
                avg_hr=160,
            ),
            activity(
                id="d",
                date=date(2026, 1, 1),
                type="trail_run",
                duration_s=7200,
                distance_m=20000,
                avg_hr=145,
            ),
        ]

        rows = compare_periods(
            activities,
            "years",
            date(2025, 1, 1),
            date(2026, 12, 31),
        )

        self.assertEqual(["2025", "2026"], [row.label for row in rows])

        first = rows[0]
        self.assertEqual(2, first.runs)
        self.assertEqual(1, first.cross_sessions)
        self.assertEqual(5400, first.run_time_s)
        self.assertEqual(3600, first.cross_time_s)
        self.assertEqual(15000, first.run_distance_m)
        self.assertEqual(360, first.pace_s_per_km)
        self.assertEqual(145, first.avg_hr)

        second = rows[1]
        self.assertEqual(1, second.runs)
        self.assertEqual(0, second.cross_sessions)
        self.assertEqual(7200, second.run_time_s)
        self.assertEqual(0, second.cross_time_s)
        self.assertEqual(20000, second.run_distance_m)
        self.assertEqual(360, second.pace_s_per_km)
        self.assertEqual(145, second.avg_hr)

    def test_monthly_rows_fill_empty_periods(self):
        activities = [
            activity(
                id="a",
                date=date(2026, 1, 15),
                distance_m=10000,
            )
        ]

        rows = compare_periods(
            activities,
            "months",
            date(2025, 12, 1),
            date(2026, 2, 28),
        )

        self.assertEqual(
            ["2025-12", "2026-01", "2026-02"],
            [row.label for row in rows],
        )
        self.assertEqual(0, rows[0].runs)
        self.assertEqual(1, rows[1].runs)
        self.assertEqual(0, rows[2].runs)

    def test_pace_uses_total_time_and_distance(self):
        activities = [
            activity(
                id="a",
                date=D,
                duration_s=3600,
                distance_m=10000,
            ),
            activity(
                id="b",
                date=D,
                duration_s=3600,
                distance_m=20000,
            ),
        ]

        rows = compare_periods(activities, "years", D, D)

        # 7200 s over 30 km is 4:00/km, not the 4:30 mean of 6:00 and 3:00.
        self.assertEqual(240, rows[0].pace_s_per_km)

    def test_avg_hr_uses_runs_with_hr_only(self):
        activities = [
            activity(id="a", date=D, avg_hr=140),
            activity(id="b", date=D, avg_hr=150),
            activity(id="c", date=D, avg_hr=None),
            activity(id="d", date=D, type="ride", avg_hr=170),
        ]

        rows = compare_periods(activities, "years", D, D)

        self.assertEqual(145, rows[0].avg_hr)

    def test_empty_period_is_a_zero_row(self):
        rows = compare_periods(
            [activity(date=date(2025, 1, 1))],
            "years",
            date(2027, 1, 1),
            date(2027, 12, 31),
        )

        self.assertEqual(1, len(rows))
        self.assertEqual("2027", rows[0].label)
        self.assertEqual(0, rows[0].runs)

    def test_weekly_rows_carry_the_plan_and_the_current_total(self):
        today = date(2026, 12, 10)  # Thursday
        activities = [
            activity(
                id="past",
                date=date(2026, 12, 1),
                duration_s=3600,
                distance_m=10000,
            ),
            activity(
                id="current",
                date=date(2026, 12, 8),
                duration_s=3600,
                distance_m=10000,
            ),
        ]
        events = [
            Event(
                id="before-today",
                date=date(2026, 12, 9),
                type="run",
                distance_m=20000,
                duration_s=7200,
            ),
            Event(
                id="today",
                date=today,
                type="run",
                distance_m=5000,
                duration_s=1800,
            ),
            Event(
                id="current-plan",
                date=date(2026, 12, 12),
                type="run",
                distance_m=8000,
                duration_s=2700,
            ),
            Event(
                id="current-ride",
                date=date(2026, 12, 12),
                type="ride",
                duration_s=3600,
            ),
            Event(
                id="future-run",
                date=date(2026, 12, 15),
                type="run",
                distance_m=12000,
                duration_s=3600,
            ),
            Event(
                id="future-ride",
                date=date(2026, 12, 16),
                type="ride",
                duration_s=3600,
            ),
        ]

        rows = compare_periods(
            activities,
            "weeks",
            date(2026, 11, 30),
            date(2026, 12, 20),
            events=events,
            today=today,
        )
        by_label = {row.label: row for row in rows}

        past = by_label["2026-W49"]
        self.assertEqual(1, past.runs)
        self.assertFalse(past.planned)
        self.assertFalse(past.current)

        current = by_label["2026-W50"]
        self.assertTrue(current.current)
        self.assertFalse(current.planned)
        self.assertEqual(1, current.runs)
        self.assertEqual(3600, current.run_time_s)
        self.assertEqual(3, current.planned_runs)
        self.assertEqual(1, current.planned_cross_sessions)
        self.assertEqual(8100, current.planned_time_s)
        self.assertEqual(3600, current.planned_cross_time_s)
        self.assertEqual(23000, current.planned_distance_m)

        future = by_label["2026-W51"]
        self.assertTrue(future.planned)
        self.assertEqual(1, future.runs)
        self.assertEqual(1, future.cross_sessions)
        self.assertEqual(3600, future.run_time_s)
        self.assertEqual(3600, future.cross_time_s)
        self.assertEqual(12000, future.run_distance_m)

    def test_weekly_current_week_does_not_double_count_today(self):
        today = date(2026, 12, 10)
        activities = [
            activity(
                id="today",
                date=today,
                duration_s=1800,
                distance_m=5000,
            ),
        ]
        events = [
            Event(
                id="today",
                date=today,
                type="run",
                distance_m=5000,
                duration_s=1800,
            ),
            Event(
                id="remaining",
                date=date(2026, 12, 12),
                type="run",
                distance_m=8000,
                duration_s=2700,
            ),
        ]

        rows = compare_periods(
            activities,
            "weeks",
            date(2026, 12, 7),
            date(2026, 12, 13),
            events=events,
            today=today,
        )

        self.assertEqual(1, len(rows))
        row = rows[0]
        self.assertEqual(1, row.runs)
        self.assertEqual(1800, row.run_time_s)
        self.assertEqual(2, row.planned_runs)
        self.assertEqual(4500, row.planned_time_s)
        self.assertEqual(13000, row.planned_distance_m)

    def test_reversed_range_has_no_rows(self):
        self.assertEqual(
            [],
            compare_periods(
                [activity(date=D)],
                "years",
                date(2027, 12, 31),
                date(2027, 1, 1),
            ),
        )


class CompareReportTests(unittest.TestCase):

    def test_years_report_starts_at_first_activity_year(self):
        source = FakeSource(
            [
                activity(
                    id="a",
                    date=date(2025, 6, 1),
                    duration_s=3600,
                    distance_m=10000,
                    avg_hr=140,
                ),
                activity(
                    id="b",
                    date=date(2026, 1, 1),
                    type="ride",
                    duration_s=1800,
                ),
            ]
        )

        report = compare_report(
            "years",
            None,
            date(2026, 12, 31),
            source,
            today=date(2027, 1, 1),
        )

        self.assertIn("# Training Comparison by Year", report)
        self.assertIn("2025-01-01 → 2026-12-31", report)
        self.assertIn(
            "| Period | Runs | Cross | Run time | Cross time | Run km | "
            "Avg pace | Avg HR | Garmin VO2max avg | Steady efficiency (40–75 min) |",
            report,
        )
        self.assertIn(
            "| 2025 | 1 | 0 | 1h00 | - | 10.0 | 6:00/km | 140 | - | - |",
            report,
        )
        self.assertIn(
            "| 2026 | 0 | 1 | - | 30min | - | - | - | - |",
            report,
        )
        # The newest period is the first data row.
        self.assertLess(
            report.index("| 2026 | 0 | 1"),
            report.index("| 2025 | 1 | 0"),
        )

    def test_months_report_uses_calendar_months(self):
        source = FakeSource(
            [
                activity(
                    id="a",
                    date=date(2026, 1, 15),
                    duration_s=3600,
                    distance_m=10000,
                )
            ]
        )

        report = compare_report(
            "months",
            date(2025, 12, 1),
            date(2026, 2, 28),
            source,
        )

        self.assertIn("# Training Comparison by Month", report)
        self.assertIn("| 2025-12 | 0 | 0 | - | - | - | - | - | - |", report)
        self.assertIn(
            "| 2026-01 | 1 | 0 | 1h00 | - | 10.0 | 6:00/km | - | - | - |",
            report,
        )

    def test_years_report_brackets_the_current_year_total(self):
        today = date(2026, 12, 10)
        source = FakeSource(
            [
                activity(
                    id="a",
                    date=date(2026, 11, 1),
                    duration_s=3600,
                    distance_m=10000,
                )
            ],
            events=[
                Event(
                    id="this-year",
                    date=date(2026, 12, 20),
                    type="run",
                    distance_m=10000,
                    duration_s=3600,
                ),
                Event(
                    id="next-year",
                    date=date(2027, 1, 5),
                    type="run",
                    distance_m=20000,
                    duration_s=7200,
                ),
            ],
        )

        report = compare_report(
            "years",
            None,
            today,
            source,
            today=today,
        )

        self.assertIn(
            "| 2026 (current) | 1 (2) | 0 | 1h00 (2h00) | - | "
            "10.0 (20.0) | 6:00/km | - | - | - |",
            report,
        )
        self.assertNotIn("2027", report)

    def test_months_report_brackets_the_current_month_and_shows_plan(self):
        today = date(2026, 12, 10)
        source = FakeSource(
            [
                activity(
                    id="a",
                    date=date(2026, 12, 8),
                    duration_s=3600,
                    distance_m=10000,
                )
            ],
            events=[
                Event(
                    id="this-month",
                    date=date(2026, 12, 20),
                    type="run",
                    distance_m=10000,
                    duration_s=3600,
                ),
                Event(
                    id="next-month",
                    date=date(2027, 1, 5),
                    type="run",
                    distance_m=20000,
                    duration_s=7200,
                ),
            ],
        )

        report = compare_report(
            "months",
            date(2026, 11, 1),
            today,
            source,
            today=today,
        )

        self.assertIn(
            "| 2026-12 (current) | 1 (2) | 0 | 1h00 (2h00) | - | "
            "10.0 (20.0) | 6:00/km | - | - | - |",
            report,
        )

        extended = compare_report(
            "months",
            date(2026, 12, 1),
            date(2027, 1, 31),
            source,
            today=today,
        )

        self.assertIn(
            "| 2027-01 * | 1 | 0 | 2h00 | - | 20.0 | - | - | - | - |",
            extended,
        )

    def test_weeks_report_shows_plan_and_current_total(self):
        today = date(2026, 12, 10)
        source = FakeSource(
            [
                activity(
                    id="past",
                    date=date(2026, 12, 1),
                    duration_s=3600,
                    distance_m=10000,
                ),
                activity(
                    id="current",
                    date=date(2026, 12, 8),
                    duration_s=3600,
                    distance_m=10000,
                ),
            ],
            events=[
                Event(
                    id="today",
                    date=today,
                    type="run",
                    distance_m=5000,
                    duration_s=1800,
                ),
                Event(
                    id="current-plan",
                    date=date(2026, 12, 12),
                    type="run",
                    distance_m=8000,
                    duration_s=2700,
                ),
                Event(
                    id="future-run",
                    date=date(2026, 12, 15),
                    type="run",
                    distance_m=12000,
                    duration_s=3600,
                ),
                Event(
                    id="future-ride",
                    date=date(2026, 12, 16),
                    type="ride",
                    duration_s=3600,
                ),
            ],
        )

        report = compare_report(
            "weeks",
            date(2026, 11, 30),
            date(2026, 12, 20),
            source,
            today=today,
        )

        self.assertIn("# Training Comparison by Week", report)
        self.assertIn(
            "| 2026-W51 * | 1 | 1 | 1h00 | 1h00 | 12.0 | - | - | - | - |",
            report,
        )
        self.assertIn(
            "| 2026-W50 (current) | 1 (3) | 0 | 1h00 (2h15) | - | "
            "10.0 (23.0) | 6:00/km | - | - | - |",
            report,
        )
        self.assertIn(
            "| 2026-W49 | 1 | 0 | 1h00 | - | 10.0 | 6:00/km | - | - | - |",
            report,
        )
        self.assertLess(
            report.index("| 2026-W51 *"),
            report.index("| 2026-W50 (current)"),
        )
        self.assertLess(
            report.index("| 2026-W50 (current)"),
            report.index("| 2026-W49 |"),
        )

    def test_review_items_are_excluded_and_noted(self):
        source = FakeSource(
            [
                activity(id="a", date=D, distance_m=10000),
                activity(
                    id="b",
                    date=D,
                    distance_m=5000,
                    needs_review=True,
                ),
            ]
        )

        report = compare_report(
            "years",
            D,
            D,
            source,
            today=date(2027, 1, 1),
        )

        self.assertIn("1 activity excluded (import review)", report)
        self.assertIn(
            "| 2026 | 1 | 0 | 1h00 | - | 10.0 | 6:00/km | - | - | - |",
            report,
        )

    def test_report_adds_weighted_efficiency(self):
        source = FakeSource(
            [
                activity(
                    id="a",
                    date=date(2025, 6, 1),
                    duration_s=3600,
                    distance_m=10000,
                    avg_hr=140,
                )
            ],
            wellness=[WellnessDay(date=date(2025, 6, 1), resting_hr=50)],
        )

        report = compare_report(
            "years",
            None,
            date(2025, 12, 31),
            source,
        )

        # 10 km / ((140 - 50) * 60) excess beats.
        self.assertIn(
            "| 2025 | 1 | 0 | 1h00 | - | 10.0 | 6:00/km | 140 | - | 1.85 |",
            report,
        )

    def test_report_averages_garmin_vo2max(self):
        source = FakeSource(
            [
                activity(
                    id="a",
                    date=date(2025, 6, 1),
                    distance_m=10000,
                    vo2max_garmin=54.2,
                ),
                activity(
                    id="b",
                    date=date(2025, 6, 3),
                    distance_m=10000,
                    vo2max_garmin=55.0,
                ),
            ]
        )

        report = compare_report(
            "years",
            date(2025, 1, 1),
            date(2025, 12, 31),
            source,
        )

        self.assertIn(
            "| 2025 | 2 | 0 | 2h00 | - | 20.0 | 6:00/km | - | 54.6 | - |",
            report,
        )

    def test_empty_range_has_no_table(self):
        report = compare_report(
            "years",
            D,
            D,
            FakeSource(),
        )

        self.assertIn("- No activities in this range", report)
        self.assertNotIn("| Period |", report)



class CompareYearEwmaTests(unittest.TestCase):

    def test_one_series_per_year_aligned_to_january(self):
        activities = [
            activity(id="a", date=date(2025, 3, 1), distance_m=10000),
            activity(id="b", date=date(2026, 3, 1), distance_m=20000),
        ]

        series = compare_year_ewma(
            activities,
            "volume",
            7,
            today=date(2026, 11, 11),
        )

        self.assertEqual([2025, 2026], [year for year, _ in series])

        for _year, points in series:
            self.assertEqual(date(_year, 1, 1), points[0][0])
            self.assertEqual(date(_year, 3, 1), points[59][0])

        # The current year stops at today, complete years run to Dec 31.
        self.assertEqual(date(2026, 11, 11), series[1][1][-1][0])
        self.assertEqual(date(2025, 12, 31), series[0][1][-1][0])

    def test_metric_values_are_daily(self):
        activities = [
            activity(id="a", date=date(2026, 1, 2), distance_m=10000),
            activity(id="b", date=date(2026, 1, 2), distance_m=5000),
        ]

        series = compare_year_ewma(
            activities,
            "volume",
            7,
            today=date(2026, 1, 3),
        )
        points = dict(series[0][1])
        alpha = 1 - math.exp(-1 / 7)

        seed = 15.0 / 3
        jan1 = (1 - alpha) * seed
        jan2 = alpha * 15.0 + (1 - alpha) * jan1

        self.assertAlmostEqual(jan1, points[date(2026, 1, 1)])
        self.assertAlmostEqual(jan2, points[date(2026, 1, 2)])

    def test_load_metric_ignores_cross_training(self):
        activities = [
            activity(
                id="run",
                date=date(2026, 1, 2),
                training_load=100,
            ),
            activity(
                id="ride",
                date=date(2026, 1, 2),
                type="ride",
                training_load=50,
            ),
        ]

        series = compare_year_ewma(
            activities,
            "load",
            7,
            today=date(2026, 1, 3),
        )
        points = dict(series[0][1])
        alpha = 1 - math.exp(-1 / 7)
        seed = 100 / 3
        jan1 = (1 - alpha) * seed
        jan2 = alpha * 100 + (1 - alpha) * jan1

        self.assertAlmostEqual(jan1, points[date(2026, 1, 1)])
        self.assertAlmostEqual(jan2, points[date(2026, 1, 2)])

    def test_fast_metric_sums_z3_and_z4_hours(self):
        activities = [
            activity(
                id="a",
                date=date(2026, 1, 2),
                duration_s=2400,
                pace_zone_times=[600, 300, 900, 600],
            )
        ]

        daily = dict(
            _daily_metric(
                activities,
                "fast",
                date(2026, 1, 1),
                date(2026, 1, 3),
            )
        )

        self.assertAlmostEqual(1500 / 3600, daily[date(2026, 1, 2)])
        self.assertEqual(0.0, daily[date(2026, 1, 1)])

    def test_fast_share_uses_the_smoothed_fast_to_time_ratio(self):
        activities = [
            activity(
                id="a",
                date=date(2026, 1, 2),
                duration_s=3600,
                pace_zone_times=[1800, 0, 900, 900],
            )
        ]

        points = dict(
            compare_year_ewma(
                activities,
                "fast_share",
                7,
                today=date(2026, 1, 3),
            )[0][1]
        )

        # Both the fast and total series smooth the same single session, so
        # their ratio stays at the session's 50 % share.
        self.assertAlmostEqual(50.0, points[date(2026, 1, 2)], places=6)
        self.assertAlmostEqual(50.0, points[date(2026, 1, 3)], places=6)

    def test_fast_projection_uses_event_zones(self):
        today = date(2026, 1, 3)
        activities = [
            activity(
                id="a",
                date=date(2026, 1, 1),
                duration_s=2400,
                pace_zone_times=[600, 300, 900, 600],
            )
        ]
        events = [
            Event(
                id="hard",
                date=date(2026, 1, 4),
                type="run",
                zone_kind="pace",
                zone_times=[
                    EventZoneTime("Z1", 600, 1),
                    EventZoneTime("Z2", 600, 2),
                    EventZoneTime("Z3", 900, 3),
                    EventZoneTime("Z4", 600, 4),
                ],
            )
        ]

        projection = dict(
            compare_year_planned_ewma(
                activities,
                events,
                "fast",
                42,
                today=today,
            )[0][1]
        )

        self.assertGreater(projection[date(2026, 1, 4)], 0)

    def test_each_year_starts_where_the_previous_one_ended(self):
        activities = [
            activity(id="a", date=date(2025, 7, 1), distance_m=10000)
        ]

        series = compare_year_ewma(
            activities,
            "volume",
            42,
            today=date(2026, 6, 1),
        )
        last_2025 = series[0][1][-1][1]
        first_2026 = series[1][1][0][1]

        self.assertGreater(last_2025, 0)
        self.assertEqual(last_2025, first_2026)

    def test_efficiency_skips_rest_days_and_carries_forward(self):
        activities = [
            activity(
                id="a",
                date=date(2025, 3, 1),
                distance_m=10000,
                duration_s=3600,
                avg_hr=150,
            ),
            activity(
                id="b",
                date=date(2025, 3, 5),
                distance_m=10000,
                duration_s=3600,
                avg_hr=160,
            ),
        ]
        activities += [
            activity(
                id=f"f{index}",
                date=date(2025, 3, 6) + timedelta(days=index),
                distance_m=10000,
                duration_s=3600,
                avg_hr=150,
            )
            for index in range(20)
        ]

        series = compare_year_ewma(
            activities,
            "efficiency",
            1,
            today=date(2025, 3, 10),
            resting_hr=lambda _day: 50,
        )
        points = dict(series[0][1])

        first = 10000 / ((150 - 50) * 60)
        second = 10000 / ((160 - 50) * 60)
        alpha = 1 - math.exp(-1 / 1)
        self.assertAlmostEqual(first, points[date(2025, 3, 1)], places=4)
        # Rest days carry the previous value instead of dropping to zero.
        self.assertAlmostEqual(first, points[date(2025, 3, 4)], places=4)
        self.assertAlmostEqual(
            alpha * second + (1 - alpha) * first,
            points[date(2025, 3, 5)],
            places=4,
        )
        self.assertLess(points[date(2025, 3, 5)], points[date(2025, 3, 4)])
        self.assertEqual(date(2025, 3, 10), series[0][1][-1][0])

    def test_efficiency_line_starts_near_its_steady_state(self):
        start = date(2025, 1, 1)
        normal = 10000 / ((125 - 50) * 60)
        activities = [
            activity(
                id="spike",
                date=start,
                distance_m=10000,
                duration_s=3600,
                avg_hr=105.56,
                workout_methods=["continuous"],
                workout_targets=["base"],
            )
        ] + [
            activity(
                id=f"n{index}",
                date=start + timedelta(days=index),
                distance_m=10000,
                duration_s=3600,
                avg_hr=125,
                workout_methods=["continuous"],
                workout_targets=["base"],
            )
            for index in range(1, 60)
        ]

        series = compare_year_ewma(
            activities,
            "efficiency",
            42,
            today=start + timedelta(days=59),
            resting_hr=lambda _day: 50,
        )
        first = dict(series[0][1])[start]

        self.assertLess(abs(first - normal) / normal, 0.05)

    def test_efficiency_drops_years_with_too_little_hr_data(self):
        activities = [
            # 2014: only a handful of HR-backed runs.
            activity(
                id="a",
                date=date(2014, 4, 1),
                distance_m=10000,
                duration_s=3600,
                avg_hr=150,
            )
        ]
        activities += [
            activity(
                id=f"b{index}",
                date=date(2025, 1, 1) + timedelta(days=index),
                distance_m=10000,
                duration_s=3600,
                avg_hr=150,
            )
            for index in range(EFFICIENCY_MIN_RUNS)
        ]
        # A year with plenty of runs but no heart rate is dropped too.
        activities += [
            activity(
                id=f"c{index}",
                date=date(2026, 1, 1) + timedelta(days=index),
                distance_m=10000,
                duration_s=3600,
                avg_hr=None,
            )
            for index in range(EFFICIENCY_MIN_RUNS)
        ]

        series = compare_year_ewma(
            activities,
            "efficiency",
            42,
            today=date(2026, 2, 1),
            resting_hr=lambda _day: 50,
        )

        self.assertEqual([2025], [year for year, _ in series])

    def test_unknown_metric_is_rejected(self):
        with self.assertRaises(ValueError):
            compare_year_ewma([], "watts", 7)


class CompareRacePaceTests(unittest.TestCase):

    def test_the_threshold_chart_skips_a_trail_official_result(self):
        source = FakeSource(
            activities=[
                activity(
                    id="road",
                    date=D,
                    distance_m=10000,
                    duration_s=2400,
                ),
                activity(
                    id="trail",
                    date=D,
                    type="trail_run",
                    distance_m=25000,
                    duration_s=9000,
                ),
            ],
            race_results=[
                OfficialRaceResult(
                    activity_id="road",
                    date=D,
                    name="Road 10k",
                    official_distance_m=10000,
                    official_time_s=2400,
                ),
                OfficialRaceResult(
                    activity_id="trail",
                    date=D,
                    name="Trail race",
                    official_distance_m=25000,
                    official_time_s=9000,
                ),
            ],
        )

        section = build_compare_section(source, today=D, window=42)

        self.assertIn("Road 10k", section.threshold_html)
        self.assertNotIn("Trail race", section.threshold_html)


    def test_the_threshold_chart_adds_the_adjusted_long_race(self):
        source = FakeSource(
            activities=[
                activity(
                    id="hm",
                    date=D,
                    distance_m=21097.5,
                    duration_s=5700,
                    workout_methods=["race"],
                )
            ],
            race_results=[
                OfficialRaceResult(
                    activity_id="hm",
                    date=D,
                    name="HM race",
                    official_distance_m=21097.5,
                    official_time_s=5700,
                )
            ],
            laps={
                "hm": [
                    Lap(index=1, duration_s=2790, distance_m=10548.75),
                    Lap(index=2, duration_s=2910, distance_m=10548.75),
                ]
            },
            weather={"hm": ActivityWeather(temp_c=20.0)},
        )

        section = build_compare_section(source, today=D, window=42)

        self.assertIn("HM race", section.threshold_html)
        self.assertIn("Adjusted race pace", section.threshold_html)
        self.assertIn("Adjusted 60 min pace", section.threshold_html)


if __name__ == "__main__":
    unittest.main()
