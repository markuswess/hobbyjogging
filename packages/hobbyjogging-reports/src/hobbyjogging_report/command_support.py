"""Shared helpers for CLI command handlers."""

from __future__ import annotations

from datetime import date, timedelta

from hobbyjogging_core.datasource import DataSource
from hobbyjogging_core.model import Activity

from .defaults import DEFAULT_RESTING_HR
from .review import exclude_review, review_note


def print_review_note(excluded: int) -> None:
    note = review_note(excluded)
    if note:
        print(f"note: {note}")


def print_count_note(
    count: int,
    singular: str,
    plural: str,
    message: str,
) -> None:
    if not count:
        return

    unit = singular if count == 1 else plural
    verb = "has" if count == 1 else "have"

    print(f"note: {count} {unit} {verb} {message}")


def planned_zone_label(kinds: set[str]) -> str:
    """Legend label for a planned zone stack."""
    if len(kinds) == 1:
        kind = next(iter(kinds))
        name = {"hr": "HR"}.get(kind, kind)
        return f"planned {name} zones"

    return "planned zones"


def reviewed_results(source: DataSource, include_review: bool):
    """Reviewed race results with official pairs for the race charts."""
    from .analysis import official_by_activity, race_results

    today = date.today()
    activities = reviewed_range(
        source,
        activity_start(source, today),
        today,
        include_review,
    )
    return race_results(
        activities,
        official_by_activity(source.race_results()),
    )


def reviewed_range(
    source: DataSource,
    start: date,
    end: date,
    include_review: bool,
) -> list[Activity]:
    """Return reviewed activities in range and print the review note."""
    activities, excluded = exclude_review(
        source.activities(start, end),
        include_review=include_review,
    )
    print_review_note(excluded)
    return activities


def warmup_reviewed(
    source: DataSource,
    start: date,
    end: date,
    warmup_days: int,
    include_review: bool,
) -> tuple[list[Activity], list[Activity]]:
    """Return display activities and the reviewed warm-up history."""
    warm_start = start - timedelta(days=warmup_days)
    all_activities = source.activities(warm_start, end)

    display, excluded = exclude_review(
        [
            activity
            for activity in all_activities
            if start <= activity.date <= end
        ],
        include_review=include_review,
    )
    print_review_note(excluded)

    activities, _ = exclude_review(
        all_activities,
        include_review=include_review,
    )

    return display, activities


def resting_hr_lookup(
    source: DataSource,
    start: date,
    end: date,
    *,
    backfill: bool = False,
    fallback: float | None = DEFAULT_RESTING_HR,
):
    """Resting-HR baseline lookup with a year of wellness lead-in.

    A backfilled baseline needs the first wellness sample, which can be
    years after an old session, so that mode reads the whole table.
    """
    from .analysis import RESTING_HR_WINDOW_DAYS, resting_hr_baselines

    wellness = source.wellness(
        start - timedelta(days=RESTING_HR_WINDOW_DAYS),
        date.max if backfill else end,
    )

    return resting_hr_baselines(
        wellness,
        backfill=backfill,
        fallback=fallback,
    )


def subt_session_points(
    source: DataSource,
    activities: list[Activity],
):
    """Collect subT/LT1 work points from activities, oldest first."""
    from .analysis import (
        activity_sort_key,
        is_lt1_activity,
        is_subt_activity,
        subt_session_point,
    )

    if activities:
        baseline = resting_hr_lookup(
            source,
            min(activity.date for activity in activities),
            max(activity.date for activity in activities),
            fallback=None,
        )
    else:
        baseline = lambda _day: None  # noqa: E731

    points = []

    for activity in sorted(activities, key=activity_sort_key):
        if is_lt1_activity(activity):
            category = "lt1"
        elif is_subt_activity(activity):
            category = None
        else:
            continue

        point = subt_session_point(
            activity,
            source.activity_intervals(activity.id),
            category=category,
            resting_hr=baseline(activity.date),
        )

        if point is not None:
            points.append(point)

    return points


def activity_start(source: DataSource, today: date) -> date:
    """Return the first activity date, or a ten-year fallback."""
    getter = getattr(source, "earliest_activity_date", None)

    if getter is not None:
        earliest = getter()

        if earliest is not None:
            return min(earliest, today)

    return date(today.year - 10, 1, 1)
