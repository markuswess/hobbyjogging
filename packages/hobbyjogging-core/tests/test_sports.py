import unittest

from hobbyjogging_core.sports import (
    CANONICAL_SPORTS,
    PACE_SPORTS,
    RIDE_SPORTS,
    RUN_SPORTS,
    SPORT_LABELS,
    WATER_SPORTS,
    canonical_sport,
    is_known_sport,
    normalize_token,
    sport_precedence,
)


class CanonicalSportTests(unittest.TestCase):

    def test_fit_sport_names(self):
        self.assertEqual("run", canonical_sport("running"))
        self.assertEqual("ride", canonical_sport("cycling"))
        self.assertEqual("swim", canonical_sport("swimming"))
        self.assertEqual("sup", canonical_sport("stand_up_paddleboarding"))
        self.assertEqual("alpine_skiing", canonical_sport("alpine_skiing"))
        self.assertEqual(
            "cross_country_skiing",
            canonical_sport("cross_country_skiing"),
        )

    def test_fit_sub_sports_carry_specificity(self):
        self.assertEqual("trail_run", canonical_sport("running", "trail"))
        self.assertEqual(
            "treadmill_run",
            canonical_sport("running", "treadmill"),
        )
        self.assertEqual("track_run", canonical_sport("running", "track"))
        self.assertEqual("run", canonical_sport("running", "generic"))
        self.assertEqual(
            "gravel_ride",
            canonical_sport("cycling", "gravel_cycling"),
        )
        self.assertEqual("mtb_ride", canonical_sport("cycling", "mountain"))
        self.assertEqual("ride", canonical_sport("cycling", "road"))
        self.assertEqual(
            "virtual_ride",
            canonical_sport("cycling", "virtual_activity"),
        )
        self.assertEqual(
            "virtual_run",
            canonical_sport("running", "virtual_activity"),
        )
        self.assertEqual("swim", canonical_sport("swimming", "lap_swimming"))
        self.assertEqual(
            "openwaterswim",
            canonical_sport("swimming", "open_water"),
        )
        self.assertEqual(
            "training",
            canonical_sport("training", "strength_training"),
        )

    def test_intervals_type_names(self):
        self.assertEqual("run", canonical_sport("Run"))
        self.assertEqual("trail_run", canonical_sport("TrailRun"))
        self.assertEqual("gravel_ride", canonical_sport("GravelRide"))
        self.assertEqual("alpine_skiing", canonical_sport("AlpineSki"))
        self.assertEqual("soccer", canonical_sport("Soccer"))
        self.assertEqual("other", canonical_sport("Other"))
        self.assertEqual("mtb_ride", canonical_sport("MountainBikeRide"))
        self.assertEqual("virtual_ride", canonical_sport("VirtualRide"))
        self.assertEqual("racket", canonical_sport("Padel"))
        self.assertEqual("soccer", canonical_sport("Football"))
        self.assertEqual("sup", canonical_sport("StandUpPaddling"))
        self.assertEqual(
            "cross_country_skiing",
            canonical_sport("NordicSki"),
        )
        self.assertEqual(
            "openwaterswim",
            canonical_sport("OpenWaterSwim"),
        )

    def test_german_spreadsheet_labels(self):
        self.assertEqual("soccer", canonical_sport("Kicken"))
        self.assertEqual("racket", canonical_sport("Badminton"))
        self.assertEqual("racket", canonical_sport("Tischtennis"))
        self.assertEqual("ride", canonical_sport("Radfahren"))
        self.assertEqual("ride", canonical_sport("Lastenrad"))
        self.assertEqual("mtb_ride", canonical_sport("Mountainbike"))
        self.assertEqual("swim", canonical_sport("Schwimmen"))
        self.assertEqual("hike", canonical_sport("Wandern"))
        self.assertEqual("treadmill_run", canonical_sport("Laufband"))
        self.assertEqual("training", canonical_sport("Kraft"))
        self.assertEqual("sup", canonical_sport("SUP"))
        # Unrecognized labels pass through normalized; the sheet importer
        # falls back to "other" for them.
        self.assertEqual("einrad", canonical_sport("Einrad"))
        self.assertEqual("sail", canonical_sport("Sail"))

    def test_german_strava_activity_nouns(self):
        self.assertEqual("run", canonical_sport("Lauf"))
        self.assertEqual("ride", canonical_sport("Radfahrt"))
        self.assertEqual("virtual_run", canonical_sport("Virtueller Lauf"))
        self.assertEqual("walk", canonical_sport("Spaziergang"))
        self.assertEqual("training", canonical_sport("Gewichtstraining"))
        self.assertEqual("training", canonical_sport("Crossfit"))
        self.assertEqual("snowboarding", canonical_sport("Snowboarden"))
        self.assertEqual("row", canonical_sport("Rudern"))
        self.assertEqual("soccer", canonical_sport("Fußball"))
        self.assertEqual("soccer", canonical_sport("Fussball"))
        self.assertEqual("kayaking", canonical_sport("Kajak fahren"))
        self.assertEqual("kayaking", canonical_sport("Wassersport"))
        self.assertEqual("alpine_skiing", canonical_sport("Ski Alpin"))
        self.assertEqual(
            "cross_country_skiing",
            canonical_sport("Skilanglaufen"),
        )
        self.assertEqual("sup", canonical_sport("Stand-up-Paddeln"))
        self.assertEqual("surfing", canonical_sport("Surfen"))

    def test_generic_becomes_other(self):
        self.assertEqual("other", canonical_sport("generic"))
        self.assertEqual("other", canonical_sport("generic", "generic"))
        self.assertEqual("other", canonical_sport("unknown"))

    def test_unknown_tokens_pass_through_normalized(self):
        self.assertEqual("golf", canonical_sport("Golf"))
        self.assertEqual("weird_sport", canonical_sport("Weird Sport"))
        self.assertEqual("", canonical_sport(""))

    def test_normalize_token(self):
        self.assertEqual("trail_run", normalize_token(" Trail-Run "))
        self.assertEqual("", normalize_token(None))

    def test_is_known_sport(self):
        self.assertTrue(is_known_sport("run"))
        self.assertTrue(is_known_sport("golf"))  # specific, just unmapped
        self.assertFalse(is_known_sport("other"))
        self.assertFalse(is_known_sport("generic"))
        self.assertFalse(is_known_sport(""))
        self.assertFalse(is_known_sport(None))

    def test_sport_groups(self):
        self.assertIn("run", RUN_SPORTS)
        self.assertIn("treadmill_run", RUN_SPORTS)
        self.assertIn("gravel_ride", RIDE_SPORTS)
        self.assertIn("openwaterswim", WATER_SPORTS)
        self.assertIn("sail", WATER_SPORTS)
        self.assertEqual(RUN_SPORTS | RIDE_SPORTS, PACE_SPORTS)
        self.assertNotIn("walk", PACE_SPORTS)

    def test_every_canonical_sport_has_a_label(self):
        self.assertTrue(CANONICAL_SPORTS <= set(SPORT_LABELS))


class SportPrecedenceTests(unittest.TestCase):

    def test_a_generic_incoming_never_displaces_a_specific_owner(self):
        for current, incoming in (
            ("yoga", "training"),
            ("soccer", "training"),
            ("run", "other"),
            ("ride", "workout"),
            ("run", "generic"),
        ):
            with self.subTest(current=current, incoming=incoming):
                self.assertEqual(
                    "current", sport_precedence(current, incoming)
                )

    def test_a_specific_sport_fills_a_placeholder(self):
        self.assertEqual("incoming", sport_precedence("other", "run"))
        self.assertEqual("incoming", sport_precedence("", "run"))

    def test_a_child_refines_its_family_base(self):
        self.assertEqual("incoming", sport_precedence("ride", "virtual_ride"))
        self.assertEqual("incoming", sport_precedence("ride", "mtb_ride"))
        self.assertEqual("incoming", sport_precedence("run", "treadmill_run"))
        self.assertEqual("incoming", sport_precedence("run", "track_run"))

    def test_a_base_never_replaces_its_child(self):
        self.assertEqual("current", sport_precedence("virtual_ride", "ride"))
        self.assertEqual("current", sport_precedence("track_run", "run"))

    def test_cross_family_stays_a_conflict(self):
        self.assertEqual("conflict", sport_precedence("ride", "run"))
        self.assertEqual("conflict", sport_precedence("hike", "walk"))
        self.assertEqual("conflict", sport_precedence("soccer", "yoga"))

    def test_a_stored_training_still_conflicts_with_a_run(self):
        self.assertEqual("conflict", sport_precedence("training", "run"))

    def test_a_pure_placeholder_never_displaces_a_real_bucket(self):
        for current, incoming in (
            ("training", "other"),
            ("workout", "generic"),
            ("training", "unknown"),
            ("training", ""),
        ):
            with self.subTest(current=current, incoming=incoming):
                self.assertEqual(
                    "current", sport_precedence(current, incoming)
                )

    def test_a_real_bucket_fills_a_pure_placeholder(self):
        self.assertEqual("incoming", sport_precedence("other", "training"))

    def test_a_non_canonical_incoming_never_wins(self):
        self.assertEqual(
            "conflict", sport_precedence("hike", "mountaineering")
        )
        self.assertEqual("conflict", sport_precedence("ride", "klettern"))
        self.assertEqual("conflict", sport_precedence("run", "einrad"))


if __name__ == "__main__":
    unittest.main()
