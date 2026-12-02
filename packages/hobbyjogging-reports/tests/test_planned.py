import unittest
from datetime import date, timedelta

from hobbyjogging_core.model import Event, EventZoneTime
from hobbyjogging_report.planned import event_report, planned_report
from support import FakeSource, activity_factory

activity = activity_factory()

D1 = date(2026, 11, 6)
D2 = date(2026, 11, 8)
TODAY = date(2026, 11, 5)  # D1 is tomorrow


class PlannedReportTests(unittest.TestCase):

    def test_renders_one_row_per_planned_workout(self):
        source = FakeSource(
            events=[
                Event(
                    date=D2,
                    name="Long run",
                    type="run",
                    distance_m=21000,
                    duration_s=7200,
                    training_load=120,
                ),
                Event(
                    date=D1,
                    name="Easy",
                    type="run",
                    distance_m=8000,
                    duration_s=3000,
                    training_load=40,
                ),
            ]
        )

        report = planned_report(D1, D2, source, today=TODAY)

        self.assertIn("# Planned Workouts", report)
        self.assertIn(
            "| Date | Day | Workout | Sport | Distance | Time | Z3+4 | Load |",
            report,
        )
        self.assertIn(
            "| 2026-11-06 | Fri | Easy | Run | 8.0 km | 50:00 | - | 40 |",
            report,
        )
        self.assertIn(
            "| 2026-11-08 | Sun | Long run | Run | 21.0 km | 2:00:00 | - | 120 |",
            report,
        )
        self.assertLess(report.index("Easy"), report.index("Long run"))
        self.assertNotIn("Z3+4 uses", report)

    def test_skips_notes_without_a_sport(self):
        source = FakeSource(
            events=[Event(date=D1, name="Travel", description="Away")]
        )

        report = planned_report(D1, D1, source, today=TODAY)

        self.assertIn("- No planned sessions", report)
        self.assertNotIn("Travel", report)
        self.assertNotIn("| Date |", report)

    def test_empty_range_has_no_table(self):
        report = planned_report(D1, D2, FakeSource(), today=TODAY)

        self.assertIn("- No planned sessions", report)
        self.assertNotIn("| Date |", report)

    def test_missing_facts_are_dashes_and_pipes_are_escaped(self):
        source = FakeSource(
            events=[Event(date=D1, name="A | B", type="ride")]
        )

        report = planned_report(D1, D1, source, today=TODAY)

        self.assertIn(
            "| 2026-11-06 | Fri | A / B | Ride | - | - | - | - |",
            report,
        )

    def test_z3_plus_z4_column_sums_only_those_zones(self):
        source = FakeSource(
            events=[
                Event(
                    date=D1,
                    name="5x5 subT",
                    type="run",
                    zone_kind="pace",
                    zone_times=[
                        EventZoneTime("Z1", 600, 1),
                        EventZoneTime("Z3", 1500, 3),
                        EventZoneTime("Z4", 300, 4),
                        EventZoneTime("Z5", 900, 5),
                        EventZoneTime("SS", 120, None),
                    ],
                )
            ]
        )

        report = planned_report(D1, D1, source, today=TODAY)

        self.assertIn(
            "| 2026-11-06 | Fri | 5x5 subT | Run | - | - | 30:00 | - |",
            report,
        )
        self.assertIn(
            "Z3+4 uses each event's planned zone kind "
            "(pace, HR, or power).",
            report,
        )

    def test_always_starts_from_tomorrow(self):
        source = FakeSource(
            events=[
                Event(date=D1, name="Today", type="run"),
                Event(date=D2, name="Tomorrow", type="run"),
            ]
        )

        report = planned_report(D1, D2, source, today=D1)

        self.assertNotIn("Today", report)
        self.assertIn("Tomorrow", report)
        self.assertIn(f"{D1 + timedelta(days=1)} to {D2}", report)

    def test_summary_reports_weekly_totals(self):
        source = FakeSource(
            events=[
                Event(
                    date=D1,
                    name="A",
                    type="run",
                    duration_s=3000,
                    zone_kind="pace",
                    zone_times=[
                        EventZoneTime("Z1", 2400, 1),
                        EventZoneTime("Z3", 600, 3),
                    ],
                ),
                Event(
                    date=D2,
                    name="B",
                    type="run",
                    duration_s=4200,
                    zone_kind="pace",
                    zone_times=[
                        EventZoneTime("Z1", 3000, 1),
                        EventZoneTime("Z4", 1200, 4),
                    ],
                ),
            ]
        )

        report = planned_report(
            D1,
            D1 + timedelta(days=6),
            source,
            today=TODAY,
        )

        self.assertIn("- Total time: 2h00 / 7 days", report)
        self.assertIn("- Z3+4 time: 30min / 7 days", report)
        self.assertNotIn("Averaged over", report)

    def test_summary_normalizes_to_seven_days(self):
        source = FakeSource(
            events=[
                Event(date=D1, name="A", type="run", duration_s=7200),
            ]
        )

        report = planned_report(
            D1,
            D1 + timedelta(days=13),
            source,
            today=TODAY,
        )

        self.assertIn("- Total time: 1h00 / 7 days", report)
        self.assertIn("Averaged over 14 days.", report)

    def test_summary_has_no_zone_value_without_zone_data(self):
        source = FakeSource(
            events=[Event(date=D1, name="A", type="run", duration_s=3600)]
        )

        report = planned_report(D1, D1, source, today=TODAY)

        self.assertIn("- Z3+4 time: - / 7 days", report)

    def test_zone_column_shows_zero_when_z3_plus_z4_is_empty(self):
        source = FakeSource(
            events=[
                Event(
                    date=D1,
                    name="Easy",
                    type="run",
                    zone_kind="pace",
                    zone_times=[
                        EventZoneTime("Z1", 3000, 1),
                    ],
                )
            ]
        )

        report = planned_report(D1, D1, source, today=TODAY)

        self.assertIn(
            "| 2026-11-06 | Fri | Easy | Run | - | - | 0:00 | - |",
            report,
        )


class EventReportTests(unittest.TestCase):

    def _event(self, **overrides):
        values = dict(
            id="e1",
            date=D1,
            name="5x5 subT",
            type="run",
            duration_s=3000,
            distance_m=12000,
            training_load=60,
            workout_methods=["intervals"],
            workout_targets=["threshold"],
            zone_kind="pace",
            zone_times=[EventZoneTime("Z3", 1500, 3)],
            description="Hold threshold.",
        )
        values.update(overrides)
        return Event(**values)

    def test_id_shows_the_page_report_and_plan_vs_actual(self):
        source = FakeSource(
            activities=[
                activity(
                    id="a1",
                    date=D1,
                    duration_s=2700,
                    distance_m=11000,
                    training_load=55,
                )
            ],
            events=[self._event()],
        )

        report = event_report("e1", source)

        self.assertIn("# Planned Workout 2026-11-06", report)
        self.assertIn("## 5x5 subT", report)
        self.assertIn("- Methods: Intervals", report)
        self.assertIn("- Targets: Threshold", report)
        self.assertIn("- Planned pace times: Z3 25:00", report)
        self.assertIn("Hold threshold.", report)
        self.assertIn("### Plan vs actual", report)
        self.assertIn("| Time | 50:00 | 45:00 | -5:00 |", report)
        self.assertIn(
            "| Distance | 12.0 km | 11.0 km | -1.0 km |",
            report,
        )
        self.assertIn("| Load | 60 | 55 | -5 |", report)

    def test_date_renders_every_typed_event_and_skips_notes(self):
        source = FakeSource(
            events=[
                self._event(id="e1", name="Easy"),
                self._event(id="e2", name="Weekly", type="ride"),
                self._event(
                    id="e3",
                    name="Travel",
                    type="",
                    description="Away",
                ),
                self._event(
                    id="e4",
                    date=D2,
                    name="Long run",
                ),
            ]
        )

        report = event_report(str(D1), source)

        self.assertIn("# Planned Workouts 2026-11-06", report)
        self.assertIn("## Easy", report)
        self.assertIn("## Weekly", report)
        self.assertNotIn("Travel", report)
        self.assertNotIn("Long run", report)

    def test_same_day_events_each_take_one_activity_of_their_sport(self):
        source = FakeSource(
            activities=[
                activity(id="a1", date=D1, name="First run"),
                activity(id="a2", date=D1, name="Second run"),
                activity(id="b1", date=D1, type="ride", name="Ride"),
            ],
            events=[
                self._event(id="e1", name="Easy", type="run"),
                self._event(id="e2", name="Weekly", type="ride"),
            ],
        )

        report = event_report(str(D1), source)

        self.assertIn("First run", report)
        self.assertNotIn("Second run", report)
        self.assertIn("Ride", report)

    def test_date_without_a_typed_event_reports_none(self):
        source = FakeSource(
            events=[self._event(id="e1", name="Travel", type="")]
        )

        report = event_report(str(D1), source)

        self.assertIn("- No planned workout on 2026-11-06.", report)
        self.assertNotIn("Travel", report)

    def test_unknown_id_reports_no_match(self):
        report = event_report("missing", FakeSource())

        self.assertIn("- No planned workout matches `missing`.", report)

    def test_reviewed_activity_is_not_matched_by_default(self):
        source = FakeSource(
            activities=[
                activity(
                    id="a1",
                    date=D1,
                    needs_review=True,
                )
            ],
            events=[self._event()],
        )

        self.assertNotIn("Plan vs actual", event_report("e1", source))
        self.assertIn(
            "Plan vs actual",
            event_report("e1", source, include_review=True),
        )


if __name__ == "__main__":
    unittest.main()
