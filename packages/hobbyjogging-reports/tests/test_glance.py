import unittest
from datetime import date

from hobbyjogging_core.model import Event
from hobbyjogging_report.dashboard.glance import overview_glance
from hobbyjogging_report.model import RecoveryPoint, WeightPoint
from support import activity_factory

TODAY = date(2026, 12, 10)
run = activity_factory()


class OverviewGlanceTests(unittest.TestCase):

    def test_current_and_next_week_and_recovery(self):
        activities = [
            run(
                id="old",
                date=date(2026, 11, 30),
                distance_m=20000,
                duration_s=7200,
                training_load=100,
            ),
            run(
                id="current",
                date=date(2026, 12, 8),
                distance_m=10000,
                duration_s=3600,
                training_load=50,
                pace_zone_times=[600, 600, 600, 600],
            ),
        ]
        events = [
            Event(
                id="next",
                date=date(2026, 12, 15),
                type="run",
                distance_m=20000,
                duration_s=7200,
                training_load=100,
            )
        ]
        recovery = [
            RecoveryPoint(
                date(2026, 12, 9),
                resting_hr=47,
                resting_hr_avg=48.0,
            ),
            RecoveryPoint(date(2026, 12, 10)),
        ]
        weight = [
            WeightPoint(
                date(2026, 12, 9),
                weight_kg=78.0,
                average_kg=78.2,
            )
        ]

        stats = dict(
            (label, value)
            for label, value, _delta in overview_glance(
                activities,
                events,
                recovery,
                weight,
                TODAY,
            )
        )

        self.assertEqual("10 km", stats["This week · km"])
        self.assertEqual("1h00", stats["This week · time"])
        self.assertEqual("20min", stats["This week · hard"])
        self.assertEqual("50", stats["This week · load"])
        self.assertEqual("20 km", stats["Next week · km"])
        self.assertEqual("2h00", stats["Next week · time"])
        self.assertEqual("100", stats["Next week · load"])
        self.assertEqual("48 bpm", stats["Resting HR · 7d"])
        self.assertEqual("78.2 kg", stats["Weight · 7d"])

    def test_missing_values_are_zero_or_dashes(self):
        stats = dict(
            (label, value)
            for label, value, _delta in overview_glance(
                [],
                [],
                [],
                [],
                TODAY,
            )
        )

        self.assertEqual("0 km", stats["This week · km"])
        self.assertEqual("-", stats["This week · time"])
        self.assertEqual("-", stats["Next week · time"])
        self.assertEqual("-", stats["Resting HR · 7d"])
        self.assertEqual("-", stats["Weight · 7d"])


if __name__ == "__main__":
    unittest.main()
