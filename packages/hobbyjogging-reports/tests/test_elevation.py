import unittest
from datetime import date

from hobbyjogging_core.model import Lap, Route

from hobbyjogging_report.analysis import (
    climb_per_km,
    climb_summary,
    lap_gap_pace,
    route_difficulty,
    trail_suggestions,
)
from hobbyjogging_report.elevation_report import elevation_report
from support import FakeSource, activity_factory

make_activity = activity_factory()
TODAY = date(2026, 10, 30)


class ClimbTests(unittest.TestCase):

    def test_climb_per_km_needs_gain_and_distance(self):
        self.assertEqual(
            25.0,
            climb_per_km(
                make_activity(distance_m=10000, elevation_gain_m=250)
            ),
        )
        self.assertIsNone(climb_per_km(make_activity(distance_m=10000)))
        self.assertIsNone(
            climb_per_km(
                make_activity(distance_m=0, elevation_gain_m=250)
            )
        )

    def test_lap_gap_adds_the_equivalent_flat_distance(self):
        laps = [
            Lap(
                index=1,
                duration_s=1800,
                distance_m=5000,
                elevation_gain_m=25,
            ),
            Lap(index=2, duration_s=1800, distance_m=5000),
        ]

        # 5000 m + 4.5 * 25 m = 5112.5 m flat, plus 5000 m without gain.
        self.assertAlmostEqual(
            3600 / (5112.5 + 5000) * 1000,
            lap_gap_pace(laps),
        )

    def test_lap_gap_needs_a_measured_climb(self):
        self.assertIsNone(
            lap_gap_pace([Lap(index=1, duration_s=1800, distance_m=5000)])
        )
        self.assertIsNone(
            lap_gap_pace([
                Lap(
                    index=1,
                    duration_s=1800,
                    distance_m=5000,
                    elevation_gain_m=0,
                )
            ])
        )

    def test_lap_gap_caps_an_absurd_gain(self):
        laps = [
            Lap(
                index=1,
                duration_s=300,
                distance_m=1000,
                elevation_gain_m=1000,
            )
        ]

        # 1000 m at the 30 % cap becomes 2350 m of flat distance.
        self.assertAlmostEqual(300 / 2350 * 1000, lap_gap_pace(laps))


class TrailSuggestionTests(unittest.TestCase):

    def test_suggests_a_high_climb_run_but_not_a_stored_trail_run(self):
        source_activities = [
            make_activity(
                id="hill",
                date=date(2026, 10, 2),
                name="Hill road",
                distance_m=10000,
                elevation_gain_m=450,
            ),
            make_activity(
                id="trail",
                date=date(2026, 10, 3),
                type="trail_run",
                name="Forest",
                distance_m=10000,
                elevation_gain_m=600,
            ),
            make_activity(
                id="flat",
                date=date(2026, 10, 4),
                name="Flat",
                distance_m=10000,
                elevation_gain_m=100,
            ),
        ]

        suggestions = trail_suggestions(source_activities)

        self.assertEqual(["hill"], [s.activity.id for s in suggestions])
        self.assertEqual(45.0, suggestions[0].m_per_km)

    def test_the_threshold_is_inclusive(self):
        suggestions = trail_suggestions([
            make_activity(
                distance_m=10000,
                elevation_gain_m=400,
            )
        ])

        self.assertEqual(1, len(suggestions))

    def test_newest_suggestion_comes_first(self):
        suggestions = trail_suggestions([
            make_activity(
                id="older",
                date=date(2026, 9, 1),
                distance_m=10000,
                elevation_gain_m=500,
            ),
            make_activity(
                id="newer",
                date=date(2026, 10, 1),
                distance_m=10000,
                elevation_gain_m=500,
            ),
        ])

        self.assertEqual(
            ["newer", "older"],
            [s.activity.id for s in suggestions],
        )


class RouteDifficultyTests(unittest.TestCase):

    def _run(self, activity_id, route, gain, day=1, distance_m=10000):
        return make_activity(
            id=activity_id,
            date=date(2026, 10, day),
            distance_m=distance_m,
            elevation_gain_m=gain,
            routes=[route],
        )

    def test_averages_measured_sessions_and_sorts_by_climb(self):
        steep = Route(id="steep", name="Steep loop")
        flat = Route(id="flat", name="Flat loop")
        activities = [
            self._run("a", steep, 100, 1),
            self._run("b", steep, 200, 2),
            self._run("c", steep, 300, 3),
            self._run("d", flat, 50, 4),
            self._run("e", flat, 50, 5),
            self._run("f", flat, 50, 6),
        ]

        stats = route_difficulty(activities)

        self.assertEqual(["steep", "flat"], [s.route.id for s in stats])
        self.assertAlmostEqual(20.0, stats[0].m_per_km)
        self.assertAlmostEqual(10.0, stats[0].avg_km)
        self.assertAlmostEqual(5.0, stats[1].m_per_km)

    def test_a_route_needs_three_measured_sessions(self):
        route = Route(id="r", name="Loop")
        activities = [
            self._run("a", route, 100, 1),
            self._run("b", route, 100, 2),
            self._run("c", route, None, 3),
        ]

        self.assertEqual([], route_difficulty(activities))

    def test_sessions_counted_without_gain_but_averaged_out(self):
        route = Route(id="r", name="Loop")
        activities = [
            self._run("a", route, 100, 1),
            self._run("b", route, 200, 2),
            self._run("c", route, 300, 3),
            self._run("d", route, None, 4),
        ]

        stat = route_difficulty(activities)[0]

        self.assertEqual(4, stat.sessions)
        self.assertEqual(3, stat.measured_sessions)
        self.assertAlmostEqual(20.0, stat.m_per_km)

    def test_a_route_without_measurement_is_left_out(self):
        route = Route(id="r", name="Loop")
        activities = [
            self._run("a", route, None, 1),
            self._run("b", route, None, 2),
            self._run("c", route, None, 3),
        ]

        self.assertEqual([], route_difficulty(activities))

    def test_non_runs_do_not_count(self):
        route = Route(id="r", name="Loop")
        activities = [
            self._run("a", route, 100, 1),
            self._run("b", route, 100, 2),
            self._run("c", route, 100, 3),
            make_activity(
                id="ride",
                type="ride",
                distance_m=10000,
                elevation_gain_m=100,
                routes=[route],
            ),
        ]

        stat = route_difficulty(activities)[0]

        self.assertEqual(3, stat.sessions)


class ClimbSummaryTests(unittest.TestCase):

    def test_counts_runs_and_measured_distance(self):
        summary = climb_summary([
            make_activity(distance_m=10000, elevation_gain_m=100),
            make_activity(distance_m=5000),
            make_activity(type="ride", distance_m=20000),
        ])

        self.assertEqual(2, summary.runs)
        self.assertEqual(1, summary.measured)
        self.assertEqual(10000, summary.distance_m)
        self.assertEqual(100, summary.gain_m)
        self.assertAlmostEqual(10.0, summary.m_per_km)


class ElevationReportTests(unittest.TestCase):

    def _source(self):
        hill = Route(id="hill", name="Hill loop")
        return FakeSource(
            [
                make_activity(
                    id="hill-run",
                    date=date(2026, 10, 1),
                    name="Hill road",
                    distance_m=10000,
                    elevation_gain_m=450,
                    routes=[hill],
                ),
                make_activity(
                    id="h1",
                    date=date(2026, 10, 2),
                    name="Loop 1",
                    distance_m=10000,
                    elevation_gain_m=200,
                    routes=[hill],
                ),
                make_activity(
                    id="h2",
                    date=date(2026, 10, 3),
                    name="Loop 2",
                    distance_m=10000,
                    elevation_gain_m=200,
                    routes=[hill],
                ),
            ]
        )

    def test_report_shows_the_summary_and_both_tables(self):
        report = elevation_report(self._source(), today=TODAY)

        self.assertIn("# Elevation and routes", report)
        self.assertIn("Through 2026-10-30", report)
        self.assertIn("- Runs with stored climb: 3 of 3", report)
        self.assertIn("- Climb: 850 m", report)
        self.assertIn("## Trail suggestions", report)
        self.assertIn("| Hill road | 10.0 | 45 |", report)
        self.assertIn("## Route difficulty", report)
        self.assertIn("| Hill loop | 3 | 10.0 | 850 m | 28 |", report)

    def test_empty_report_has_clear_empty_states(self):
        source = FakeSource([
            make_activity(distance_m=10000, name="Flat")
        ])

        report = elevation_report(source, today=TODAY)

        self.assertIn("- No stored climb on 1 run", report)
        self.assertIn("- No trail suggestions.", report)
        self.assertIn(
            "- No run route has 3 measured sessions.",
            report,
        )

    def test_reviewed_activity_is_excluded_with_a_note(self):
        source = FakeSource([
            make_activity(
                distance_m=10000,
                elevation_gain_m=100,
                needs_review=True,
            )
        ])

        report = elevation_report(source, today=TODAY)

        self.assertIn("1 activity excluded (import review)", report)
        self.assertNotIn("Runs with stored climb", report)


if __name__ == "__main__":
    unittest.main()
