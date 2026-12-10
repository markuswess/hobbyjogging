import unittest
from datetime import date

from hobbyjogging_core.model import Event, EventZoneTime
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
                id="current-plan",
                date=date(2026, 12, 12),
                type="run",
                distance_m=5000,
                duration_s=1800,
                training_load=30,
                zone_kind="pace",
                zone_times=[
                    EventZoneTime("Z1", 300, 1),
                    EventZoneTime("Z2", 300, 2),
                    EventZoneTime("Z3", 600, 3),
                    EventZoneTime("Z4", 600, 4),
                ],
            ),
            Event(
                id="next",
                date=date(2026, 12, 15),
                type="run",
                distance_m=20000,
                duration_s=7200,
                training_load=100,
                zone_kind="pace",
                zone_times=[
                    EventZoneTime("Z1", 0, 1),
                    EventZoneTime("Z2", 0, 2),
                    EventZoneTime("Z3", 900, 3),
                    EventZoneTime("Z4", 900, 4),
                ],
            ),
        ]
        recovery = [
            RecoveryPoint(
                date(2026, 12, 9),
                hrv=50,
                hrv_avg=52.0,
                resting_hr=47,
                resting_hr_avg=48.0,
                sleep_s=27000,
                sleep_avg=27600.0,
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

        stats = {
            stat.label: stat
            for stat in overview_glance(
                activities,
                events,
                recovery,
                weight,
                TODAY,
            )
        }

        self.assertEqual("10/15 km", stats["This week · km"].value)
        self.assertEqual("1h00/1h30", stats["This week · time"].value)
        self.assertEqual("20min/40min", stats["This week · hard"].value)
        self.assertEqual("50/80", stats["This week · load"].value)
        self.assertEqual("20 km", stats["Next week · km"].value)
        self.assertEqual("2h00", stats["Next week · time"].value)
        self.assertEqual("30min", stats["Next week · hard"].value)
        self.assertEqual("100", stats["Next week · load"].value)
        self.assertEqual("48 bpm", stats["Resting HR · 7d"].value)
        self.assertEqual("52 ms", stats["HRV · 7d"].value)
        self.assertEqual("7h40", stats["Sleep · 7d"].value)
        self.assertEqual("78.2 kg", stats["Weight · 7d"].value)
        self.assertEqual(
            "analysis.html#analysis-volume",
            stats["This week · km"].href,
        )
        self.assertAlmostEqual(10 / 15, stats["This week · km"].progress)
        self.assertEqual("Dec 7–13", stats["This week · km"].note)
        self.assertEqual(
            "recovery.html#recovery-weight",
            stats["Weight · 7d"].href,
        )

    def test_missing_values_are_zero_or_dashes(self):
        stats = {
            stat.label: stat
            for stat in overview_glance(
                [],
                [],
                [],
                [],
                TODAY,
            )
        }

        self.assertEqual("0/0 km", stats["This week · km"].value)
        self.assertEqual("-/-", stats["This week · time"].value)
        self.assertEqual("-/-", stats["This week · hard"].value)
        self.assertEqual("0/0", stats["This week · load"].value)
        self.assertEqual("-", stats["Next week · time"].value)
        self.assertEqual("-", stats["Next week · hard"].value)
        self.assertEqual("-", stats["Resting HR · 7d"].value)
        self.assertEqual("-", stats["HRV · 7d"].value)
        self.assertEqual("-", stats["Sleep · 7d"].value)
        self.assertEqual("-", stats["Weight · 7d"].value)
        self.assertIsNone(stats["This week · km"].progress)


if __name__ == "__main__":
    unittest.main()
