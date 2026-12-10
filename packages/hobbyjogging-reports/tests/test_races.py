import math
import unittest
from datetime import date, timedelta

from hobbyjogging_core.model import (
    ActivityWeather,
    Event,
    EventZoneTime,
    Lap,
    RaceResult as OfficialRaceResult,
)
from hobbyjogging_report.analysis import (
    PREDICTION_DISTANCES,
    bucket_label,
    equivalent_times,
    fit_riegel,
    half_split,
    official_by_activity,
    pb_progressions,
    personal_bests,
    race_bucket,
    race_prediction,
    race_results,
    race_vdot,
    riegel_reference,
    riegel_time,
    upcoming_races,
)
from hobbyjogging_report.format import (
    fmt_clock,
    format_pace,
    format_place,
    format_vdot,
)
from hobbyjogging_report.race_report import race_report, races_report
from support import FakeSource, activity_factory

D = date(2026, 10, 1)
activity = activity_factory()


def _race(**overrides):
    values = {
        "type": "run",
        "workout_methods": ["race"],
        "workout_targets": ["speed"],
    }
    values.update(overrides)
    return activity(**values)


def _official(activity_id, **overrides):
    values = {
        "name": "Official 5k",
        "official_distance_m": 5000.0,
        "official_time_s": 1200.0,
        "officially_measured": True,
        "status": "completed",
    }
    values.update(overrides)
    return OfficialRaceResult(activity_id=activity_id, **values)


class RaceAnalysisTests(unittest.TestCase):

    def test_race_detection_uses_methods_or_targets(self):
        results = race_results(
            [
                _race(id="a", date=D, distance_m=5000, duration_s=1200),
                activity(id="b", date=D, distance_m=5000),
            ]
        )

        self.assertEqual(["a"], [result.activity.id for result in results])

    def test_distance_buckets_accept_short_courses(self):
        self.assertEqual(
            "5k",
            race_bucket(_race(distance_m=4200)),
        )
        self.assertEqual(
            "5k",
            race_bucket(_race(distance_m=4910)),
        )
        self.assertEqual(
            "10k",
            race_bucket(_race(distance_m=9880)),
        )
        self.assertEqual(
            "Trail",
            race_bucket(_race(type="trail_run", distance_m=6360)),
        )

    def test_personal_bests_pick_the_fastest_per_bucket(self):
        results = race_results(
            [
                _race(id="slow", date=D, distance_m=5000, duration_s=1300),
                _race(
                    id="fast",
                    date=D + timedelta(days=1),
                    distance_m=5000,
                    duration_s=1200,
                ),
            ]
        )

        pbs = personal_bests(results)

        self.assertEqual(["5k"], [result.bucket for result in pbs])
        self.assertEqual("fast", pbs[0].activity.id)

    def test_upcoming_races_are_future_and_bounded(self):
        events = [
            Event(date=D, name="Today", workout_methods=["race"]),
            Event(
                date=D + timedelta(days=10),
                name="Soon",
                workout_methods=["race"],
            ),
            Event(
                date=D + timedelta(days=400),
                name="Far",
                workout_methods=["race"],
            ),
            Event(date=D + timedelta(days=11), name="Training"),
        ]

        upcoming = upcoming_races(events, D, days=180)

        self.assertEqual(["Today", "Soon"], [event.name for event in upcoming])

    def test_riegel_fit_recovers_a_synthetic_exponent(self):
        results = race_results(
            [
                _race(
                    id=str(distance),
                    date=D,
                    distance_m=distance,
                    duration_s=60 * (distance / 1000) ** 1.06 * 4,
                )
                for distance in (5000, 10000, 21097, 42195)
            ]
        )

        fit = fit_riegel(results)

        self.assertIsNotNone(fit)
        self.assertAlmostEqual(1.06, fit.exponent, places=2)
        self.assertAlmostEqual(1.0, fit.r2, places=3)

        # Every synthetic race lies on the line, so the anchored prediction
        # through any of them reproduces the others.
        reference = next(
            result
            for result in results
            if result.activity.id == "5000"
        )
        self.assertAlmostEqual(
            60 * (21.097 ** 1.06) * 4,
            riegel_time(reference, fit, 21097),
            places=4,
        )

    def test_riegel_fit_drops_trail_races(self):
        results = race_results(
            [
                _race(
                    id=f"road-{distance}",
                    date=D,
                    distance_m=distance,
                    duration_s=60 * (distance / 1000) ** 1.06 * 4,
                )
                for distance in (5000, 10000, 21097)
            ]
            + [
                _race(
                    id="trail",
                    date=D,
                    type="trail_run",
                    distance_m=25000,
                    duration_s=20000,
                )
            ]
        )

        fit = fit_riegel(results)

        self.assertIsNotNone(fit)
        self.assertEqual(3, fit.points)
        self.assertAlmostEqual(1.06, fit.exponent, places=2)

    def test_other_non_trail_races_stay_in_the_fit(self):
        results = race_results(
            [
                _race(
                    id=f"race-{distance}",
                    date=D,
                    distance_m=distance,
                    duration_s=60 * (distance / 1000) ** 1.06 * 4,
                )
                for distance in (5000, 10000, 21097, 25000)
            ]
        )

        fit = fit_riegel(results)

        self.assertIsNotNone(fit)
        self.assertEqual(4, fit.points)

    def test_trail_only_results_have_no_fit(self):
        results = race_results([
            _race(
                id="trail",
                date=D,
                type="trail_run",
                distance_m=25000,
                duration_s=9000,
            )
        ])

        self.assertIsNone(fit_riegel(results))

    def test_equivalent_times_use_the_latest_10k(self):
        results = race_results(
            [
                _race(
                    id="10k",
                    date=D,
                    distance_m=10000,
                    duration_s=2400,
                ),
                _race(
                    id="5k",
                    date=D,
                    distance_m=5000,
                    duration_s=1200,
                ),
                _race(
                    id="hm",
                    date=D - timedelta(days=10),
                    distance_m=21097,
                    duration_s=5400,
                ),
            ]
        )
        fit = fit_riegel(results)

        rows = equivalent_times(results, fit)

        self.assertEqual(
            ["5k", "7k", "10k", "15k", "HM", "30k", "M"],
            [row.label for row in rows],
        )
        self.assertAlmostEqual(
            2400 * (0.5) ** fit.exponent,
            rows[0].predicted_s,
        )
        # The in-between projections carry no PB bucket.
        self.assertIsNone(rows[1].pb_s)
        self.assertIsNone(rows[3].pb_s)
        self.assertIsNone(rows[5].pb_s)

    def test_personal_bests_require_a_standard_distance(self):
        results = race_results(
            [
                _race(id="short", date=D, distance_m=4200, duration_s=1000),
                _race(
                    id="proper",
                    date=D + timedelta(days=1),
                    distance_m=5000,
                    duration_s=1300,
                ),
            ]
        )

        pbs = personal_bests(results)

        self.assertEqual(["proper"], [result.activity.id for result in pbs])

    def test_personal_bests_accept_the_two_percent_tolerance(self):
        results = race_results(
            [
                _race(id="edge", date=D, distance_m=4900, duration_s=1200),
                _race(
                    id="outside",
                    date=D,
                    distance_m=4899,
                    duration_s=1100,
                ),
            ]
        )

        pbs = personal_bests(results)

        self.assertEqual(["edge"], [result.activity.id for result in pbs])

    def test_pb_progressions_only_advance_on_improvements(self):
        results = race_results(
            [
                _race(
                    id=str(index),
                    date=D + timedelta(days=index),
                    distance_m=5000,
                    duration_s=duration,
                )
                for index, duration in enumerate(
                    (1300, 1250, 1250, 1280, 1200, 1300)
                )
            ]
        )

        progressions = pb_progressions(results)

        self.assertEqual(["5k"], [p.bucket for p in progressions])
        self.assertEqual(
            [1300, 1250, 1200],
            [step.activity.duration_s for step in progressions[0].steps],
        )

    def test_pb_progressions_keep_buckets_separate(self):
        results = race_results(
            [
                _race(id="5a", date=D, distance_m=5000, duration_s=1200),
                _race(
                    id="10a",
                    date=D + timedelta(days=1),
                    distance_m=10000,
                    duration_s=2400,
                ),
                _race(
                    id="5b",
                    date=D + timedelta(days=2),
                    distance_m=5000,
                    duration_s=1100,
                ),
            ]
        )

        progressions = pb_progressions(results)

        self.assertEqual(["5k", "10k"], [p.bucket for p in progressions])
        self.assertEqual(
            [1200, 1100],
            [step.activity.duration_s for step in progressions[0].steps],
        )
        self.assertEqual(
            [2400],
            [step.activity.duration_s for step in progressions[1].steps],
        )

    def test_pb_progressions_keep_non_pb_races_in_others(self):
        results = race_results(
            [
                _race(id="first", date=D, distance_m=5000, duration_s=1200),
                _race(
                    id="slower",
                    date=D + timedelta(days=1),
                    distance_m=5000,
                    duration_s=1300,
                ),
                _race(
                    id="tie",
                    date=D + timedelta(days=2),
                    distance_m=5000,
                    duration_s=1200,
                ),
                _race(
                    id="faster",
                    date=D + timedelta(days=3),
                    distance_m=5000,
                    duration_s=1100,
                ),
            ]
        )

        progression = pb_progressions(results)[0]

        self.assertEqual(
            ["first", "faster"],
            [step.activity.id for step in progression.steps],
        )
        self.assertEqual(
            ["slower", "tie"],
            [step.activity.id for step in progression.others],
        )

    def test_pb_progressions_skip_trail_and_other(self):
        results = race_results(
            [
                _race(
                    id="trail",
                    date=D,
                    type="trail_run",
                    distance_m=21000,
                    duration_s=9000,
                ),
                _race(
                    id="other",
                    date=D,
                    distance_m=15000,
                    duration_s=4000,
                ),
                _race(id="5k", date=D, distance_m=5000, duration_s=1200),
            ]
        )

        self.assertEqual(["5k"], [p.bucket for p in pb_progressions(results)])

    def test_bucket_label_marks_raw_buckets(self):
        self.assertEqual("5k", bucket_label("5k"))
        self.assertEqual("M", bucket_label("M"))
        self.assertEqual("Trail (raw)", bucket_label("Trail"))
        self.assertEqual("Other (raw)", bucket_label("Other"))

    def test_pb_progressions_ignore_short_course_times(self):
        results = race_results(
            [
                _race(
                    id="short",
                    date=D,
                    distance_m=4200,
                    duration_s=1000,
                )
            ]
        )

        self.assertEqual([], pb_progressions(results))

    def test_half_split_uses_lap_midpoint(self):
        split = half_split(
            [
                Lap(index=1, duration_s=600, distance_m=2500),
                Lap(index=2, duration_s=660, distance_m=2500),
            ]
        )

        self.assertAlmostEqual(240, split.first_pace_s_per_km)
        self.assertAlmostEqual(264, split.second_pace_s_per_km)
        self.assertAlmostEqual(24, split.delta_s_per_km)


class OfficialRaceResultTests(unittest.TestCase):

    def test_official_pair_changes_bucket_and_pb_qualification(self):
        measured = _race(
            id="short",
            date=D,
            distance_m=4200,
            duration_s=1000,
        )

        without = race_results([measured])
        self.assertEqual([], personal_bests(without))

        results = race_results(
            [measured],
            official_by_activity([
                _official("short", official_distance_m=5000.0, official_time_s=1260.0),
            ]),
        )
        result = results[0]

        self.assertTrue(result.official_used)
        self.assertEqual("5k", result.bucket)
        self.assertEqual(5000.0, result.distance_m)
        self.assertEqual(1260.0, result.time_s)
        self.assertAlmostEqual(252.0, result.pace_s_per_km)
        self.assertEqual(
            ["short"],
            [pb.activity.id for pb in personal_bests(results)],
        )

    def test_official_time_ranks_the_podium(self):
        results = race_results(
            [
                _race(id="measured", date=D, distance_m=5000, duration_s=1260),
                _race(
                    id="official",
                    date=D - timedelta(days=1),
                    distance_m=5000,
                    duration_s=1300,
                ),
            ],
            official_by_activity([
                _official("official", official_time_s=1200.0),
            ]),
        )

        pbs = personal_bests(results)

        self.assertEqual(["official"], [pb.activity.id for pb in pbs])
        self.assertAlmostEqual(240.0, pbs[0].pace_s_per_km)

    def test_incomplete_official_pair_falls_back_to_measured(self):
        results = race_results(
            [
                _race(id="a", date=D, distance_m=4200, duration_s=1000),
            ],
            official_by_activity([
                _official("a", official_time_s=None),
            ]),
        )

        self.assertFalse(results[0].official_used)
        self.assertEqual(4200.0, results[0].distance_m)
        self.assertEqual(1000.0, results[0].time_s)

    def test_placements_come_from_the_official_row(self):
        results = race_results(
            [_race(id="a", date=D)],
            official_by_activity([
                _official(
                    "a",
                    place_total=12,
                    participants_total=340,
                    place_ageclass=3,
                    participants_ageclass=54,
                ),
            ]),
        )
        result = results[0]

        self.assertEqual(12, result.place_overall)
        self.assertEqual(340, result.participants_overall)
        self.assertEqual(3, result.place_ageclass)
        self.assertEqual(54, result.participants_ageclass)

    def test_place_format_handles_ordinals_and_unknown_fields(self):
        self.assertEqual("1st", format_place(1))
        self.assertEqual("2nd", format_place(2))
        self.assertEqual("3rd/340", format_place(3, 340))
        self.assertEqual("4th", format_place(4))
        self.assertEqual("11th", format_place(11))
        self.assertEqual("21st/500", format_place(21, 500))
        self.assertEqual("22nd", format_place(22))
        self.assertEqual("23rd", format_place(23))
        self.assertEqual("-", format_place(None))
        self.assertEqual("-", format_place(0))


class RiegelLineTests(unittest.TestCase):

    def _results(self):
        return race_results(
            [
                _race(id="5k", date=D, distance_m=5000, duration_s=1200),
                _race(
                    id="10k",
                    date=D - timedelta(days=10),
                    distance_m=10000,
                    duration_s=2500,
                ),
                _race(
                    id="hm",
                    date=D - timedelta(days=20),
                    distance_m=21097,
                    duration_s=5600,
                ),
                _race(
                    id="trail",
                    date=D - timedelta(days=30),
                    type="trail_run",
                    distance_m=25000,
                    duration_s=9000,
                ),
            ]
        )

    def test_reference_is_the_latest_road_10k(self):
        reference = riegel_reference(self._results())

        self.assertEqual("10k", reference.activity.id)

    def test_line_passes_through_the_reference_race(self):
        results = self._results()
        fit = fit_riegel(results)
        reference = riegel_reference(results)

        self.assertAlmostEqual(
            reference.activity.duration_s,
            riegel_time(
                reference,
                fit,
                reference.activity.distance_m,
            ),
        )

    def test_equivalent_times_carry_paces(self):
        results = self._results()
        fit = fit_riegel(results)
        rows = {row.label: row for row in equivalent_times(results, fit)}

        five = rows["5k"]
        self.assertAlmostEqual(
            five.predicted_s / 5.0,
            five.predicted_pace_s_per_km,
        )
        self.assertAlmostEqual(
            2500 / 10.0,
            rows["10k"].pb_pace_s_per_km,
        )
        self.assertIsNone(rows["7k"].pb_pace_s_per_km)

    def test_equivalent_times_are_the_reference_line(self):
        results = self._results()
        fit = fit_riegel(results)
        reference = riegel_reference(results)
        for row in equivalent_times(results, fit):
            self.assertAlmostEqual(
                riegel_time(reference, fit, row.distance_m),
                row.predicted_s,
            )


class RaceReportTests(unittest.TestCase):

    def _source(self):
        return FakeSource(
            [
                _race(
                    id="a",
                    date=D,
                    name="Spring 5k",
                    distance_m=5000,
                    duration_s=1200,
                    avg_hr=175,
                    pace_zone_times=[0, 0, 300, 900],
                ),
                _race(
                    id="b",
                    date=D - timedelta(days=5),
                    name="Autumn 10k",
                    distance_m=10000,
                    duration_s=2400,
                ),
                _race(
                    id="c",
                    date=D - timedelta(days=15),
                    name="Half",
                    distance_m=21097,
                    duration_s=5400,
                ),
                _race(
                    id="d",
                    date=date(2025, 10, 1),
                    name="Old 5k",
                    distance_m=5000,
                    duration_s=1250,
                ),
            ],
            events=[
                Event(
                    date=D,
                    name="Future 5k",
                    type="run",
                    duration_s=1150,
                    distance_m=5000,
                    workout_methods=["race"],
                    zone_kind="pace",
                    zone_times=[
                        EventZoneTime("Z1", 0, 1),
                        EventZoneTime("Z2", 0, 2),
                        EventZoneTime("Z3", 300, 3),
                        EventZoneTime("Z4", 900, 4),
                    ],
                )
            ],
        )

    def test_races_report_renders_bests_and_estimates(self):
        report = races_report(self._source(), today=D)

        self.assertIn("# Races", report)
        self.assertIn("## Results", report)
        self.assertIn("Spring 5k", report)
        self.assertIn("| Spring 5k | - |", report)
        self.assertIn("20:00", report)
        self.assertIn("## Personal bests", report)
        self.assertIn("Riegel estimate", report)
        self.assertIn("road races", report)
        self.assertIn(
            "Trail results are excluded from the fit and the predictions.",
            report,
        )
        self.assertIn(
            "| Distance | Predicted | Pace | PB | PB pace |",
            report,
        )
        source = self._source()
        results = race_results(source.activities(date(2000, 1, 1), D))
        fit = fit_riegel(results)
        predicted = riegel_time(
            riegel_reference(results),
            fit,
            5000,
        )
        self.assertIn(
            "| Date | Days | Race | Distance | Prediction | Pace | Load |",
            report,
        )
        self.assertIn(
            f"| Future 5k | 5.00 km | {fmt_clock(predicted)} |",
            report,
        )
        self.assertIn(
            f"{format_pace(predicted / 5.0)}/km",
            report,
        )

    def _rich_activities(self):
        return [
                _race(
                    id="r5",
                    date=date(2025, 1, 1),
                    distance_m=5000,
                    duration_s=1200,
                ),
                _race(
                    id="r10",
                    date=date(2025, 3, 1),
                    distance_m=10000,
                    duration_s=2520,
                ),
                _race(
                    id="rhm",
                    date=date(2025, 5, 1),
                    distance_m=21097,
                    duration_s=5700,
                ),
                _race(
                    id="rm",
                    date=date(2025, 7, 1),
                    distance_m=42195,
                    duration_s=12000,
                ),
                _race(
                    id="r5b",
                    date=date(2025, 9, 1),
                    distance_m=5000,
                    duration_s=1170,
                ),
                _race(
                    id="r10b",
                    date=date(2026, 1, 1),
                    distance_m=10000,
                    duration_s=2400,
                ),
                _race(
                    id="rhmb",
                    date=date(2026, 3, 1),
                    distance_m=21097,
                    duration_s=5400,
                ),
            ]

    def _rich_source(self):
        return FakeSource(self._rich_activities())

    def _adjusted_source(self):
        return FakeSource(
            self._rich_activities(),
            laps={
                "rhm": [
                    Lap(index=1, duration_s=2790, distance_m=10548.5),
                    Lap(index=2, duration_s=2910, distance_m=10548.5),
                ]
            },
            weather={"rhm": ActivityWeather(temp_c=20.0)},
        )

    def test_rich_history_uses_the_trial_prediction(self):
        source = self._rich_source()
        report = races_report(source, today=D)
        results = race_results(
            source.activities(date(2000, 1, 1), D)
        )
        model = race_prediction(results)
        hour_km = model.distance_for_s(3600.0)

        self.assertIn("## Race prediction", report)
        self.assertIn("current potential", report)
        self.assertIn(
            "| Distance | Predicted | Pace | Range | PB |",
            report,
        )
        self.assertIn("| 7k |", report)
        self.assertIn(
            f"| {hour_km:.1f} km | 1:00:00 |",
            report,
        )
        self.assertIn("Trail, ultra, relay and hill races are excluded", report)
        self.assertNotIn("## Riegel estimate", report)

        from hobbyjogging_report.dashboard.performance import (
            build_performance_section,
        )

        section = build_performance_section(source, today=D)

        self.assertIn("<td>7k</td>", section.equivalent_html)
        self.assertIn(
            f"<td>{hour_km:.1f} km</td>"
            '<td class="num">1:00:00</td>',
            section.equivalent_html,
        )

    def test_execution_adjusted_flag_notes_long_adjustments(self):
        base = races_report(self._adjusted_source(), today=D)
        adjusted = races_report(
            self._adjusted_source(),
            today=D,
            execution_adjusted=True,
        )

        self.assertNotIn("Execution-adjusted", base)
        self.assertIn("Execution-adjusted HM/M history", adjusted)
        self.assertIn("75% positive half-split", adjusted)
        base_hm = next(
            line
            for line in base.split("## Race prediction")[1].splitlines()
            if line.startswith("| HM |")
        )
        adjusted_hm = next(
            line
            for line in adjusted.split(
                "## Race prediction (execution-adjusted)"
            )[1].splitlines()
            if line.startswith("| HM |")
        )
        self.assertNotEqual(base_hm, adjusted_hm)

    def test_vdot_columns_match_between_report_and_dashboard(self):
        from hobbyjogging_report.dashboard.performance import (
            build_performance_section,
        )

        source = self._rich_source()
        results = race_results(
            source.activities(date(2000, 1, 1), D)
        )
        model = race_prediction(results)
        pbs = {
            result.bucket: result
            for result in personal_bests(results)
        }
        expected = []
        pb_values = []

        for label, km in PREDICTION_DISTANCES:
            predicted = format_vdot(
                race_vdot(km * 1000.0, model.predicted_s(km))
            )
            pb = pbs.get(label)
            pb_text = (
                "-"
                if pb is None
                else format_vdot(
                    race_vdot(pb.distance_m, pb.time_s)
                )
            )
            expected.append(f"{predicted} / {pb_text}")

            if pb is not None:
                pb_values.append(pb_text)

        report = races_report(source, today=D)
        section = build_performance_section(source, today=D)

        self.assertIn("VDOT (pred / PB)", report)
        self.assertIn("VDOT (pred / PB)", section.equivalent_html)
        for value in expected:
            self.assertIn(value, report)
            self.assertIn(value, section.equivalent_html)
        for value in pb_values:
            self.assertIn(value, section.pbs_html)

    def test_performance_results_preview_ten_rows(self):
        from hobbyjogging_report.dashboard.performance import (
            build_performance_section,
        )

        activities = [
            _race(
                id=f"race-{index}",
                date=D - timedelta(days=index),
                distance_m=5000,
                duration_s=1200 + index * 10,
            )
            for index in range(12)
        ]
        section = build_performance_section(
            FakeSource(activities),
            today=D,
        )

        self.assertIn("Showing the first 10 of 12 rows.", section.results_html)
        self.assertIn("Show all 12 rows", section.results_html)

    def test_dashboard_links_marathon_results_to_their_build(self):
        from hobbyjogging_report.dashboard.performance import (
            build_performance_section,
        )

        section = build_performance_section(self._rich_source(), today=D)

        self.assertIn('href="build/2025-07-01.html"', section.results_html)
        self.assertIn(">Build</a>", section.results_html)

    def test_pb_table_blanks_vdot_for_raw_buckets(self):
        source = FakeSource([
            _race(id="road", date=D, distance_m=5000, duration_s=1200),
            _race(
                id="trail",
                date=D - timedelta(days=10),
                type="trail_run",
                distance_m=25000,
                duration_s=9000,
            ),
            _race(
                id="other",
                date=D - timedelta(days=20),
                distance_m=7000,
                duration_s=1800,
            ),
        ])

        report = races_report(source, today=D)

        for label in ("Trail (raw)", "Other (raw)"):
            row = next(
                line
                for line in report.splitlines()
                if line.startswith(f"| {label} |")
            )
            self.assertTrue(row.endswith("| - |"), row)

    def test_dashboard_uses_the_trial_model_in_both_plots(self):
        from hobbyjogging_report.dashboard.performance import (
            build_performance_section,
        )

        section = build_performance_section(
            self._adjusted_source(),
            today=D,
        )

        self.assertIn("actual prediction", section.chart_html)
        self.assertIn("adjusted prediction", section.chart_html)
        self.assertIn("corrected races", section.chart_html)
        self.assertIn("5k actual", section.pb_html)
        self.assertIn("5k adjusted", section.pb_html)
        self.assertIn("tonexty", section.pb_html)
        self.assertIn("band ", section.pb_html)
        self.assertIn("Actual history", section.equivalent_html)
        self.assertIn(
            "Show the execution-adjusted prediction",
            section.equivalent_html,
        )
        self.assertIn(
            "Execution-adjusted HM/M history",
            section.equivalent_html,
        )
        self.assertIn('<details class="fold">', section.equivalent_html)
        self.assertIn("Range", section.equivalent_html)
        self.assertNotIn("Riegel exponent", section.equivalent_html)

    def test_trail_only_filter_prints_no_riegel_block(self):
        source = FakeSource([
            _race(
                id="trail",
                date=D,
                type="trail_run",
                distance_m=25000,
                duration_s=9000,
            )
        ])

        report = races_report(source, bucket="Trail", today=D)

        self.assertIn("Trail (raw)", report)
        self.assertNotIn("Riegel estimate", report)
        self.assertNotIn("Predictions are anchored", report)
        self.assertNotIn("| Distance | Predicted |", report)

    def test_report_predictions_match_the_table(self):
        source = self._source()
        report = races_report(source, today=D)
        results = race_results(source.activities(date(2000, 1, 1), D))
        fit = fit_riegel(results)

        for row in equivalent_times(results, fit):
            self.assertIn(
                f"| {row.label} | {fmt_clock(row.predicted_s)} |",
                report,
            )

    def test_report_and_performance_tab_show_the_same_predictions(self):
        from hobbyjogging_report.dashboard.performance import (
            build_performance_section,
        )

        source = self._source()
        report = races_report(source, today=D)
        section = build_performance_section(source, today=D)
        results = race_results(source.activities(date(2000, 1, 1), D))
        fit = fit_riegel(results)

        self.assertIn("road races", section.equivalent_html)
        self.assertIn(
            "Trail results are excluded from the fit and the predictions.",
            section.equivalent_html,
        )

        for row in equivalent_times(results, fit):
            text = fmt_clock(row.predicted_s)
            self.assertIn(f"| {row.label} | {text} |", report)
            self.assertIn(text, section.equivalent_html)

    def test_official_pair_and_placements_in_the_report(self):
        source = FakeSource(
            [
                _race(
                    id="a",
                    date=D,
                    name="Spring 5k",
                    distance_m=4200,
                    duration_s=1000,
                )
            ],
            race_results=[
                _official(
                    "a",
                    official_distance_m=5000.0,
                    official_time_s=1200.0,
                    place_total=12,
                    participants_total=340,
                    place_ageclass=3,
                    participants_ageclass=54,
                )
            ],
        )

        report = races_report(source, today=D)

        self.assertIn("| Spring 5k | Official 5k |", report)
        self.assertIn("| 12th/340 | 3rd/54 |", report)
        self.assertIn("| 5.00 km | 20:00 |", report)
        self.assertNotIn("*5.00 km*", report)
        self.assertNotIn("Values in italics", report)
        self.assertIn("| 5k | 2026-10-01 | Spring 5k | Official 5k |", report)

    def test_dashboard_performance_shows_official_pair_and_placements(self):
        from hobbyjogging_report.dashboard.performance import (
            build_performance_section,
        )

        source = FakeSource(
            [
                _race(
                    id="a",
                    date=D,
                    name="Spring 5k",
                    distance_m=4200,
                    duration_s=1000,
                )
            ],
            race_results=[
                _official(
                    "a",
                    official_distance_m=5000.0,
                    official_time_s=1200.0,
                    place_total=12,
                    participants_total=340,
                    place_ageclass=3,
                    participants_ageclass=54,
                )
            ],
        )

        section = build_performance_section(source, today=D)

        self.assertIn("Spring 5k", section.results_html)
        self.assertIn("Official 5k", section.results_html)
        self.assertIn("12th/340", section.results_html)
        self.assertIn("3rd/54", section.results_html)
        self.assertIn("5.00 km", section.results_html)
        self.assertIn("20:00", section.pbs_html)
        self.assertIn("Official 5k", section.pbs_html)
        self.assertNotIn("<em>5.00 km</em>", section.results_html)
        self.assertNotIn("Values in italics", section.results_html)

    def test_measured_values_are_italic_with_a_note(self):
        from hobbyjogging_report.dashboard.performance import (
            build_performance_section,
        )

        report = races_report(self._source(), today=D)
        section = build_performance_section(self._source(), today=D)

        self.assertIn("| *5.00 km* | *20:00* |", report)
        self.assertIn("Values in italics are measured, not official", report)
        self.assertIn(
            "| Date | Session | Race | Bucket | Distance | Time | Pace | "
            "Place | AG |",
            report,
        )
        self.assertIn("<em>5.00 km</em>", section.results_html)
        self.assertIn("<em>5.00 km</em>", section.pbs_html)
        self.assertIn("Values in italics are measured", section.results_html)

    def test_race_report_header_uses_official_result(self):
        source = FakeSource(
            [
                _race(
                    id="a",
                    date=D,
                    name="Spring 5k",
                    distance_m=4200,
                    duration_s=1000,
                )
            ],
            race_results=[
                _official(
                    "a",
                    official_distance_m=5000.0,
                    official_time_s=1200.0,
                    place_total=12,
                    participants_total=340,
                    place_ageclass=3,
                    participants_ageclass=54,
                )
            ],
        )

        report = race_report("a", source, today=D)

        self.assertIn("- Race: Official 5k", report)
        self.assertIn(
            "- Time: 20:00 (official; measured 16:40)",
            report,
        )
        self.assertIn(
            "- Distance: 5.00 km (official; measured 4.20 km)",
            report,
        )
        self.assertIn("- Place: 12th/340 overall", report)
        self.assertIn("- Age group: 3rd/54", report)

    def test_raw_bucket_pb_is_labelled(self):
        source = FakeSource(
            [
                _race(
                    id="trail",
                    date=D,
                    type="trail_run",
                    distance_m=21000,
                    duration_s=9000,
                )
            ]
        )

        report = races_report(source, today=D)

        self.assertIn("| Trail (raw) |", report)

    def test_bucket_filter_applies_to_results_and_pbs(self):
        report = races_report(self._source(), bucket="10k", today=D)
        results = report.split("## Personal bests")[0]
        pbs = report.split("## Personal bests")[1]

        self.assertIn("Filter: bucket 10k", report)
        self.assertIn("Autumn 10k", results)
        self.assertNotIn("Spring 5k", results)
        self.assertNotIn("Half", results)
        self.assertIn("| 10k |", pbs)
        self.assertNotIn("| 5k |", pbs)
        # The upcoming list is not bucket-filtered.
        self.assertIn("Future 5k", results)

    def test_year_filter_scopes_results_and_upcoming(self):
        report = races_report(
            self._source(),
            start=date(2025, 1, 1),
            end=date(2025, 12, 31),
            today=D,
        )

        self.assertIn("Old 5k", report)
        self.assertNotIn("Autumn 10k", report)
        self.assertNotIn("Future 5k", report)
        self.assertIn("Filter: 2025-01-01 → 2025-12-31", report)

    def test_limit_caps_rows_but_pbs_use_all_matches(self):
        report = races_report(self._source(), limit=2, today=D)
        results = report.split("## Personal bests")[0]
        pbs = report.split("## Personal bests")[1]

        self.assertIn("Spring 5k", results)
        self.assertIn("Autumn 10k", results)
        self.assertNotIn("Half", results)
        self.assertIn("Showing the latest 2 of 4 matching races.", report)
        self.assertIn("| HM |", pbs)

    def test_empty_filter_still_shows_upcoming(self):
        report = races_report(self._source(), bucket="M", today=D)

        self.assertIn("Filter: bucket M", report)
        self.assertIn("No race results found.", report)
        self.assertNotIn("## Personal bests", report)
        self.assertIn("Future 5k", report)

    def test_empty_year_filter_hides_upcoming(self):
        report = races_report(
            self._source(),
            start=date(2024, 1, 1),
            end=date(2024, 12, 31),
            today=D,
        )

        self.assertIn("- No races found", report)
        self.assertNotIn("Future 5k", report)

    def test_race_report_includes_plan_and_execution(self):
        report = race_report("a", self._source(), today=D)

        self.assertIn("# Race 2026-10-01", report)
        self.assertIn("Spring 5k", report)
        self.assertIn("- Time: 20:00", report)
        self.assertIn("### Planned vs actual zones", report)
        self.assertIn("### Plan", report)


if __name__ == "__main__":
    unittest.main()
