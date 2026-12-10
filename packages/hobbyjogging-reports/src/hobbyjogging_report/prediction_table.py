"""Prediction-table rows shared by the dashboard and the races report."""

from __future__ import annotations

from dataclasses import dataclass

from .analysis import (
    PREDICTION_DISTANCES,
    PREDICTION_TIME_TARGETS,
    RacePrediction,
    RaceResult,
    race_vdot,
    riegel_reference,
    riegel_time,
)

PB_VDOT_BUCKETS = frozenset({"5k", "10k", "HM", "M"})


@dataclass(frozen=True)
class PredictionRow:
    """One distance target or a fixed-time target."""

    label: str
    distance_km: float
    predicted_s: float
    range_s: tuple[float, float] | None = None
    range_km: tuple[float, float] | None = None
    pb_s: float | None = None
    predicted_vdot: float | None = None
    pb_vdot: float | None = None
    time_target: bool = False


def prediction_rows(
    prediction: RacePrediction,
    pbs: list[RaceResult],
) -> list[PredictionRow]:
    """Distance rows followed by the fixed-time targets."""
    pb_by_bucket = {
        result.bucket: result
        for result in pbs
    }
    rows = []

    for label, km in PREDICTION_DISTANCES:
        predicted = prediction.predicted_s(km)
        low, high = prediction.band_s(km)
        pb = pb_by_bucket.get(label)
        rows.append(
            PredictionRow(
                label=label,
                distance_km=km,
                predicted_s=predicted,
                range_s=(low, high),
                pb_s=pb.time_s if pb is not None else None,
                predicted_vdot=race_vdot(km * 1000.0, predicted),
                pb_vdot=(
                    race_vdot(pb.distance_m, pb.time_s)
                    if pb is not None and pb.bucket in PB_VDOT_BUCKETS
                    else None
                ),
            )
        )

    for label, seconds in PREDICTION_TIME_TARGETS:
        km = prediction.distance_for_s(seconds)
        low_km, high_km = prediction.band_distance_for_s(seconds)
        rows.append(
            PredictionRow(
                label=label,
                distance_km=km,
                predicted_s=seconds,
                range_km=(low_km, high_km),
                predicted_vdot=race_vdot(km * 1000.0, seconds),
                time_target=True,
            )
        )

    return rows


def upcoming_prediction(
    event,
    prediction: RacePrediction | None,
    fit,
    results: list[RaceResult],
) -> float | None:
    """Predicted finish seconds for an upcoming race, or ``None``."""
    if not event.distance_m:
        return None

    if prediction is not None:
        return prediction.predicted_s(event.distance_m / 1000.0)

    if fit is None:
        return None

    reference = riegel_reference(results)

    if reference is None:
        return None

    return riegel_time(reference, fit, event.distance_m)
