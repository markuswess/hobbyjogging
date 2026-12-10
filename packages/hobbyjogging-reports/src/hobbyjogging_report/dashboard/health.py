"""Data-health summary for the dashboard."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from hobbyjogging_core.model import Activity, WellnessDay

from ..analysis import RUN_TYPES


@dataclass(frozen=True)
class DataHealth:
    start: date
    end: date
    activities: int
    review_hidden: int
    review_flagged: list[Activity]
    runs_without_pace_zones: int
    runs_without_hr_zones: int
    runs_without_distance: int
    runs_without_hr: int
    activities_without_load: int
    wellness_days: int = 0
    resting_hr_days: int = 0
    weight_days: int = 0

    @property
    def missing_total(self) -> int:
        return (
            self.runs_without_pace_zones
            + self.runs_without_hr_zones
            + self.runs_without_distance
            + self.runs_without_hr
            + self.activities_without_load
        )

    @property
    def is_ok(self) -> bool:
        return self.review_hidden == 0 and self.missing_total == 0


def collect_health(
    raw_activities: list[Activity],
    display_activities: list[Activity],
    *,
    start: date,
    end: date,
    include_review: bool,
    wellness: list[WellnessDay] | None = None,
) -> DataHealth:
    """Build health counts from the raw and review-filtered window."""
    wellness = wellness or []
    review_flagged = [
        activity for activity in raw_activities if activity.needs_review
    ]
    runs = [
        activity
        for activity in display_activities
        if activity.type in RUN_TYPES
    ]

    return DataHealth(
        start=start,
        end=end,
        activities=len(display_activities),
        review_hidden=0 if include_review else len(review_flagged),
        review_flagged=review_flagged,
        runs_without_pace_zones=sum(
            1 for activity in runs if not activity.pace_zone_times
        ),
        # A run without HR has no HR split to miss; the HR check reports it.
        runs_without_hr_zones=sum(
            1
            for activity in runs
            if activity.avg_hr is not None and not activity.hr_zone_times
        ),
        runs_without_distance=sum(
            1 for activity in runs if not activity.distance_m
        ),
        runs_without_hr=sum(
            1 for activity in runs if activity.avg_hr is None
        ),
        activities_without_load=sum(
            1
            for activity in display_activities
            if activity.training_load is None
        ),
        wellness_days=len({day.date for day in wellness}),
        resting_hr_days=len({
            day.date
            for day in wellness
            if day.resting_hr is not None
        }),
        weight_days=len({
            day.date
            for day in wellness
            if day.weight_kg is not None
        }),
    )


def banner(
    health: DataHealth,
    *,
    root: str = "",
    include_review: bool = False,
) -> str:
    """Render one compact status line; details live on the health tab."""
    parts = []

    if health.review_hidden:
        parts.append(f"{health.review_hidden} hidden by review")
    elif health.review_flagged and include_review:
        parts.append(
            f"{len(health.review_flagged)} included with review items"
        )

    missing = sum(
        1
        for count in (
            health.runs_without_pace_zones,
            health.runs_without_hr_zones,
            health.activities_without_load,
            health.runs_without_hr,
            health.runs_without_distance,
        )
        if count
    )

    if missing:
        unit = "check" if missing == 1 else "checks"
        parts.append(f"{missing} missing-data {unit}")

    if not parts:
        return (
            '<div class="banner ok">Data health OK for this window.</div>'
        )

    severity = "bad" if health.review_hidden else "warn"
    details = (
        f'<a href="{root}health.html">Details → Data Health</a>'
    )

    return (
        f'<div class="banner {severity}">'
        + f"<span>{' · '.join(parts)}</span>"
        + details
        + "</div>"
    )
