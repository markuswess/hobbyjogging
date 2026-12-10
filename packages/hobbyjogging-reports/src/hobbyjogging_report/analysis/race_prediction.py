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
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta

from hobbyjogging_core.model import (
    Activity,
    ActivityMetrics,
    ActivityWeather,
    Lap,
)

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
    ("7k", 7.0),
    ("10k", 10.0),
    ("HM", 21.0975),
    ("M", 42.195),
)
PREDICTION_TIME_TARGETS = (
    ("60min", 3600.0),
)
EXECUTION_LONG_KM = 15.0
EXECUTION_PACING_CLOSE = 0.75
EXECUTION_TEMP_RATE_LONG = 0.0027
EXECUTION_TEMP_RATE_SHORT = 0.0015
EXECUTION_TEMP_CAP = 0.05
EXECUTION_IDEAL_C = 15.0
EXECUTION_GAIN_FACTOR = 4.5
EXECUTION_GAIN_SHEET_SHRINK = 0.5
EXECUTION_ROUTE_MIN = 0.85
EXECUTION_ROUTE_MAX = 1.10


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

    def distance_for_s(self, time_s: float) -> float:
        """The distance, in km, covered at current potential in ``time_s``."""
        return ANCHOR_KM * (
            time_s / self.anchor_10k_s
        ) ** (1.0 / self.exponent)

    def band_distance_for_s(
        self,
        time_s: float,
    ) -> tuple[float, float]:
        """The best-to-last distance band for a fixed time, in km."""
        best = ANCHOR_KM * (
            time_s / self.best_10k_s
        ) ** (1.0 / self.exponent)
        last = ANCHOR_KM * (
            time_s / self.last_10k_s
        ) ** (1.0 / self.exponent)

        return min(best, last), max(best, last)


@dataclass(frozen=True)
class _PredictionRace:
    date: date
    started_at_utc: str
    km: float
    time_s: float
    kind: str


def _laps_cover(laps: list[Lap], km: float) -> bool:
    return (
        len(laps) >= 2
        and sum(lap.distance_m for lap in laps) / 1000.0 >= 0.95 * km
    )


def _split_at(laps: list[Lap], target_km: float) -> float | None:
    """Elapsed minutes at ``target_km``, interpolating inside a lap."""
    distance = 0.0
    minutes = 0.0

    for lap in laps:
        km = lap.distance_m / 1000.0

        if km <= 0:
            continue

        if distance + km >= target_km:
            return minutes + (target_km - distance) / km * lap.duration_s / 60

        distance += km
        minutes += lap.duration_s / 60

    return None


def _execution_route_factor(
    activity: Activity,
    gap_mps: float | None,
    sheet: bool,
) -> float:
    """GAP when recorded, else a half-weighted gain correction for sheet laps."""
    if gap_mps and activity.duration_s > 0:
        activity_km = activity.distance_m / 1000.0
        gap_minutes = activity_km * 1000.0 / gap_mps / 60.0
        factor = gap_minutes / (activity.duration_s / 60.0)
        return min(
            EXECUTION_ROUTE_MAX,
            max(EXECUTION_ROUTE_MIN, factor),
        )

    gain = activity.elevation_gain_m

    if gain and gain > 0:
        activity_km = activity.distance_m / 1000.0
        if sheet:
            gain *= EXECUTION_GAIN_SHEET_SHRINK
        factor = activity_km / (
            activity_km + EXECUTION_GAIN_FACTOR * gain / 1000.0
        )
        return max(EXECUTION_ROUTE_MIN, factor)

    return 1.0


def _execution_weather_factor(km: float, temp_c: float | None) -> float:
    if temp_c is None:
        return 1.0

    rate = (
        EXECUTION_TEMP_RATE_LONG
        if km >= EXECUTION_LONG_KM
        else EXECUTION_TEMP_RATE_SHORT
    )
    penalty = min(
        EXECUTION_TEMP_CAP,
        rate * max(0.0, temp_c - EXECUTION_IDEAL_C),
    )
    return 1.0 - penalty


def execution_adjusted_time(
    activity: Activity,
    device_laps: list[Lap],
    sheet_splits: list[Lap],
    metrics: ActivityMetrics | None,
    weather: ActivityWeather | None,
    *,
    distance_m: float,
    time_s: float,
    pacing_close: float = EXECUTION_PACING_CLOSE,
) -> float | None:
    """Remove pacing, route and temperature from one long race.

    Only the split source matters for the pacing layer: device laps when they
    cover the race, else the sheet splits. GAP is used when recorded, otherwise
    a gain correction (half weight on sheet races). Returns seconds, or
    ``None`` when no split covers the race.
    """
    if distance_m <= 0 or time_s <= 0:
        return None
    if not 0.0 <= pacing_close <= 1.0:
        raise ValueError("pacing_close must be between 0 and 1")

    km = distance_m / 1000.0

    if _laps_cover(device_laps, km):
        laps = device_laps
        sheet = False
    elif _laps_cover(sheet_splits, km):
        laps = sheet_splits
        sheet = True
    else:
        return None

    lap_minutes = sum(lap.duration_s for lap in laps) / 60.0

    if lap_minutes <= 0:
        return None

    actual_minutes = time_s / 60.0
    first = _split_at(laps, km / 2.0)

    if first is None:
        return None

    first *= actual_minutes / lap_minutes
    second = actual_minutes - first
    positive_gap = max(0.0, second - first)
    pacing = actual_minutes - pacing_close * positive_gap
    route = _execution_route_factor(
        activity,
        metrics.gap_mps if metrics else None,
        sheet,
    )
    temperature = _execution_weather_factor(
        km,
        weather.temp_c if weather else None,
    )

    return pacing * route * temperature * 60.0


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
    adjusted_times: Mapping[str, float] | None = None,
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

        km = result.distance_m / 1000.0
        time_s = result.time_s

        if adjusted_times is not None and km >= EXECUTION_LONG_KM:
            time_s = adjusted_times.get(result.activity.id, time_s)

        races.append(
            _PredictionRace(
                date=result.activity.date,
                started_at_utc=result.activity.started_at_utc,
                km=km,
                time_s=time_s,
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
    adjusted_times: Mapping[str, float] | None = None,
) -> RacePrediction | None:
    """Predict current race potential from prior road races.

    ``as_of`` excludes races on or after that date, which makes the same
    function usable for a walk-forward backtest. ``adjusted_times`` replaces
    the time of HM/M history with an execution-adjusted one; 5k/10k stay
    actual. At least six eligible road races and one short plus one long race
    are required; otherwise the model returns ``None``.
    """
    races = _prediction_races(results, as_of, adjusted_times)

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
    adjusted_times: Mapping[str, float] | None = None,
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
        model = race_prediction(
            results,
            as_of=day + timedelta(days=1),
            adjusted_times=adjusted_times,
        )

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
    *,
    adjusted_times: Mapping[str, float] | None = None,
) -> list[PredictionError]:
    """Predict each eligible race from the races before it.

    This is the acceptance backtest: no race sees its own result or a later
    one.
    """
    targets = _prediction_races(results, None)
    errors = []

    for target in targets:
        model = race_prediction(
            results,
            as_of=target.date,
            adjusted_times=adjusted_times,
        )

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
