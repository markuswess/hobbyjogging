import unittest
from datetime import date, timedelta

from hobbyjogging_report.analysis import (
    PredictionPoint,
    prediction_series,
    race_prediction,
    race_results,
)
from hobbyjogging_report.analysis.race_prediction import walk_forward_errors
from support import activity_factory

activity = activity_factory()
D = date(2020, 1, 1)


def _race(ident, day, distance_m, duration_s, **overrides):
    values = {
        "id": ident,
        "date": day,
        "distance_m": distance_m,
        "duration_s": duration_s,
        "type": "run",
        "workout_methods": ["race"],
        "workout_targets": ["speed"],
    }
    values.update(overrides)
    return activity(**values)


def _model_race(ident, day, km, anchor_s=2400.0, exponent=1.06):
    return _race(
        ident,
        day,
        km * 1000.0,
        anchor_s * (km / 10.0) ** exponent,
    )


def _synthetic(count=8, anchor_s=2400.0):
    distances = (5.0, 10.0, 21.0975, 42.195)
    return [
        _model_race(
            f"synthetic-{index}",
            D + timedelta(days=90 * index),
            distances[index % len(distances)],
            anchor_s=anchor_s,
        )
        for index in range(count)
    ]


class RacePredictionTests(unittest.TestCase):

    def test_synthetic_set_recovers_the_exponent_and_anchor(self):
        model = race_prediction(race_results(_synthetic()))

        self.assertIsNotNone(model)
        self.assertEqual(8, model.races)
        self.assertAlmostEqual(1.06, model.exponent, places=3)
        self.assertAlmostEqual(2400.0, model.anchor_10k_s, places=3)
        self.assertAlmostEqual(
            2400.0 * 0.5 ** 1.06,
            model.predicted_s(5.0),
            places=3,
        )

    def test_anchor_band_orders_best_anchor_and_last(self):
        races = _synthetic(6)
        races.append(
            _model_race(
                "latest-slower",
                D + timedelta(days=600),
                10.0,
                anchor_s=2500.0,
            )
        )
        model = race_prediction(race_results(races))

        self.assertIsNotNone(model)
        self.assertLess(model.best_10k_s, model.anchor_10k_s)
        self.assertLess(model.anchor_10k_s, model.last_10k_s)
        low, high = model.band_s(5.0)
        self.assertLess(low, model.predicted_s(5.0))
        self.assertLess(model.predicted_s(5.0), high)

    def test_sparse_history_has_no_prediction(self):
        self.assertIsNone(race_prediction(race_results(_synthetic(5))))

    def test_no_long_race_has_no_prediction(self):
        races = [
            _model_race(
                f"short-{index}",
                D + timedelta(days=30 * index),
                5.0 if index % 2 else 10.0,
            )
            for index in range(8)
        ]

        self.assertIsNone(race_prediction(race_results(races)))

    def test_trail_ultra_relay_and_hill_races_are_excluded(self):
        baseline = race_prediction(race_results(_synthetic(6)))
        extra = [
            _race(
                "trail",
                D + timedelta(days=700),
                10000,
                10000,
                type="trail_run",
                elevation_gain_m=300,
            ),
            _race(
                "ultra",
                D + timedelta(days=701),
                60000,
                20000,
                elevation_gain_m=500,
            ),
            _race(
                "relay",
                D + timedelta(days=702),
                10000,
                10000,
                name="VCM Staffel",
                elevation_gain_m=20,
            ),
            _race(
                "hill",
                D + timedelta(days=703),
                10000,
                10000,
                elevation_gain_m=300,
            ),
        ]

        model = race_prediction(race_results(_synthetic(6) + extra))

        self.assertIsNotNone(model)
        self.assertEqual(baseline.races, model.races)
        self.assertAlmostEqual(baseline.exponent, model.exponent)
        self.assertAlmostEqual(
            baseline.anchor_10k_s,
            model.anchor_10k_s,
        )

    def test_unknown_elevation_is_kept(self):
        races = _synthetic(8)
        for race in races:
            race.elevation_gain_m = None

        model = race_prediction(race_results(races))

        self.assertIsNotNone(model)
        self.assertEqual(8, model.races)

    def test_prediction_series_starts_when_the_model_is_available(self):
        series = prediction_series(race_results(_synthetic(8)))

        point = series["5k"][0]
        self.assertEqual(D + timedelta(days=90 * 5), point.date)
        self.assertLessEqual(point.best_s, point.anchor_s)
        self.assertLessEqual(point.anchor_s, point.last_s)
        self.assertEqual(8 - 5, len(series["5k"]))

    def test_walk_forward_starts_after_six_prior_races(self):
        errors = walk_forward_errors(race_results(_synthetic(8)))

        self.assertEqual(
            D + timedelta(days=90 * 6),
            errors[0].date,
        )
        self.assertAlmostEqual(
            errors[0].predicted_s - errors[0].actual_s,
            errors[0].error_s,
        )

    def test_a_5k_pb_moves_the_exponent_up_and_the_anchor_down(self):
        races = _synthetic(8)
        before = race_prediction(race_results(races))
        races.append(
            _race(
                "synthetic-5k-pb",
                D + timedelta(days=800),
                5000,
                930,
            )
        )
        after = race_prediction(race_results(races))

        self.assertIsNotNone(before)
        self.assertIsNotNone(after)
        self.assertGreater(after.exponent, before.exponent)
        self.assertLess(after.anchor_10k_s, before.anchor_10k_s)


if __name__ == "__main__":
    unittest.main()
