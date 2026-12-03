"""A time-weighted Riegel model with a best-to-last anchor band.

The model is one power law:

    time = anchor * (distance / 10k) ** exponent

The exponent is a time-weighted log-log fit over prior road races, with the
weight peaking at the midpoint of the latest short and latest long race. The
anchor is the geometric midpoint of the 10k-equivalent absolute best and the
10k-equivalent latest result; their range is the uncertainty band.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta

from .common import RUN_TYPES
from .races import TRAIL_BUCKET, RaceResult

MIN_RACES = 6
SHORT_KM = 10.5
LONG_KM = 19.0
ANCHOR_KM = 10.0
TAU_DAYS = (547, 730, 1095)
WEIGHT_FLOOR = 0.01
MIN_EXPONENT = 0.8
MAX_EXPONENT = 1.4
MAX_ULTRA_KM = 50.0
HILL_GAIN_PER_KM = 20.0
RELAY_WORDS = ("relay", "staffel")
EXCLUDED_KINDS = frozenset({"trail", "ultra", "relay", "hill"})
PREDICTION_DISTANCES = (
    ("5k", 5.0),
    ("10k", 10.0),
    ("HM", 21.0975),
    ("M", 42.195),
)


@dataclass(frozen=True)
class RacePrediction:
    """One current-potential prediction and its anchor band."""

    exponent: float
    tau_days: int
    races: int
    peak: date
    anchor_10k_s: float
    best_10k_s: float
    last_10k_s: float

    def predicted_s(self, distance_km: float) -> float:
        """Predicted time at ``distance_km``, in seconds."""
        return self.anchor_10k_s * (
            distance_km / ANCHOR_KM
        ) ** self.exponent

    def band_s(self, distance_km: float) -> tuple[float, float]:
        """Best-to-last band at ``distance_km``, in seconds."""
        factor = (distance_km / ANCHOR_KM) ** self.exponent
        return self.best_10k_s * factor, self.last_10k_s * factor


@dataclass(frozen=True)
class _PredictionRace:
    date: date
    started_at_utc: str
    km: float
    time_s: float
    kind: str


def _race_kind(result: RaceResult) -> str:
    """The lab's road filter: trail, ultra, relay and hilly races are out."""
    activity = result.activity
    km = result.distance_m / 1000.0

    if result.bucket == TRAIL_BUCKET or activity.type == "trail_run":
        return "trail"
    if km > MAX_ULTRA_KM:
        return "ultra"

    name = result.official_name or activity.name

    if any(word in name.lower() for word in RELAY_WORDS):
        return "relay"

    gain = activity.elevation_gain_m
    gain_per_km = gain / km if gain is not None and km else None

    if gain_per_km is None:
        return "unknown-elevation"
    if gain_per_km > HILL_GAIN_PER_KM:
        return "hill"

    return "road"


def _prediction_races(
    results: list[RaceResult],
    as_of: date | None,
) -> list[_PredictionRace]:
    races = []

    for result in results:
        if result.activity.type not in RUN_TYPES:
            continue
        if not result.distance_m or not result.time_s:
            continue
        if as_of is not None and result.activity.date >= as_of:
            continue

        kind = _race_kind(result)

        if kind in EXCLUDED_KINDS:
            continue

        races.append(
            _PredictionRace(
                date=result.activity.date,
                started_at_utc=result.activity.started_at_utc,
                km=result.distance_m / 1000.0,
                time_s=result.time_s,
                kind=kind,
            )
        )

    return sorted(
        races,
        key=lambda race: (
            race.date,
            race.started_at_utc,
            race.time_s,
        ),
    )


def _midpoint_peak(races: list[_PredictionRace]) -> date:
    shorts = [race for race in races if race.km <= SHORT_KM]
    longs = [race for race in races if race.km >= LONG_KM]
    short = max(race.date for race in shorts)
    long = max(race.date for race in longs)
    return long + timedelta(days=(short - long).days // 2)


def _weighted_exponent(
    races: list[_PredictionRace],
    peak: date,
    tau_days: int,
) -> float | None:
    xs = []
    ys = []
    weights = []

    for race in races:
        age = abs((race.date - peak).days)
        weight = math.exp(-0.5 * (age / tau_days) ** 2)

        if weight < WEIGHT_FLOOR:
            continue

        xs.append(math.log(race.km))
        ys.append(math.log(race.time_s))
        weights.append(weight)

    if len(xs) < MIN_RACES:
        return None

    total = sum(weights)
    mean_x = sum(weight * x for weight, x in zip(weights, xs)) / total
    mean_y = sum(weight * y for weight, y in zip(weights, ys)) / total
    variance = sum(
        weight * (x - mean_x) ** 2 for weight, x in zip(weights, xs)
    )

    if variance <= 0:
        return None

    exponent = sum(
        weight * (x - mean_x) * (y - mean_y)
        for weight, x, y in zip(weights, xs, ys)
    ) / variance

    if not MIN_EXPONENT <= exponent <= MAX_EXPONENT:
        return None

    return exponent


def race_prediction(
    results: list[RaceResult],
    *,
    as_of: date | None = None,
) -> RacePrediction | None:
    """Predict current race potential from prior road races.

    ``as_of`` excludes races on or after that date, which makes the same
    function usable for a walk-forward backtest. At least six eligible road
    races and one short plus one long race are required; otherwise the model
    returns ``None``.
    """
    races = _prediction_races(results, as_of)

    if len(races) < MIN_RACES:
        return None
    if not any(race.km <= SHORT_KM for race in races):
        return None
    if not any(race.km >= LONG_KM for race in races):
        return None

    peak = _midpoint_peak(races)
    exponent = None
    tau_days = None

    for tau in TAU_DAYS:
        exponent = _weighted_exponent(races, peak, tau)

        if exponent is not None:
            tau_days = tau
            break

    if exponent is None or tau_days is None:
        return None

    ten_k = [
        race.time_s * (ANCHOR_KM / race.km) ** exponent
        for race in races
    ]
    best = min(ten_k)
    last = ten_k[-1]
    anchor = math.sqrt(best * last)

    return RacePrediction(
        exponent=exponent,
        tau_days=tau_days,
        races=len(races),
        peak=peak,
        anchor_10k_s=anchor,
        best_10k_s=best,
        last_10k_s=last,
    )


@dataclass(frozen=True)
class PredictionPoint:
    """One dated model point: midpoint anchor and best-to-last band."""

    date: date
    anchor_s: float
    best_s: float
    last_s: float


def prediction_series(
    results: list[RaceResult],
    *,
    today: date | None = None,
) -> dict[str, list[PredictionPoint]]:
    """Walk-forward predicted times per distance bucket at each race date.

    Each point uses the model after that day's races, so the line shows how
    the current potential moved as results arrived. ``today`` adds a final
    point at the current model when it is later than the last race.
    """
    dates = sorted({result.activity.date for result in results})

    if today is not None and (not dates or today > dates[-1]):
        dates.append(today)

    series = {label: [] for label, _km in PREDICTION_DISTANCES}

    for day in dates:
        model = race_prediction(results, as_of=day + timedelta(days=1))

        if model is None:
            continue

        for label, km in PREDICTION_DISTANCES:
            best, last = model.band_s(km)
            series[label].append(
                PredictionPoint(
                    date=day,
                    anchor_s=model.predicted_s(km),
                    best_s=best,
                    last_s=last,
                )
            )

    return series


@dataclass(frozen=True)
class PredictionError:
    """One walk-forward race prediction and its error, in seconds."""

    date: date
    distance_km: float
    predicted_s: float
    actual_s: float
    error_s: float


def walk_forward_errors(
    results: list[RaceResult],
) -> list[PredictionError]:
    """Predict each eligible race from the races before it.

    This is the acceptance backtest: no race sees its own result or a later
    one.
    """
    targets = _prediction_races(results, None)
    errors = []

    for target in targets:
        model = race_prediction(results, as_of=target.date)

        if model is None:
            continue

        predicted = model.predicted_s(target.km)
        errors.append(
            PredictionError(
                date=target.date,
                distance_km=target.km,
                predicted_s=predicted,
                actual_s=target.time_s,
                error_s=predicted - target.time_s,
            )
        )

    return errors
