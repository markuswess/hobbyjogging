"""Yearly and monthly training comparisons."""

from __future__ import annotations

from datetime import date, timedelta

from hobbyjogging_core.model import Activity, Event

from ..model import ComparePeriod
from ..series import alpha_from_time_constant, ewma
from .common import RUN_TYPES, event_zone_seconds, week_start
from .efficiency import activity_efficiency, excess_beats, is_steady_run
from .planned import match_planned_events
from .zones import activity_fast_s

COMPARE_MODES = ("years", "months", "weeks")
WEEKLY_COMPARE_PAST_WEEKS = 12
WEEKLY_COMPARE_FUTURE_WEEKS = 4


def weekly_compare_range(today: date) -> tuple[date, date]:
    """The default weekly comparison: recent weeks plus the coming plan."""
    current = week_start(today)
    start = current - timedelta(weeks=WEEKLY_COMPARE_PAST_WEEKS - 1)
    end = current + timedelta(
        weeks=WEEKLY_COMPARE_FUTURE_WEEKS,
        days=6,
    )

    return start, end


def _period_starts(mode: str, start: date, end: date) -> list[date]:
    """Return the first day of every year or month in the range."""
    if start > end:
        return []

    if mode == "years":
        cursor = date(start.year, 1, 1)
        last = date(end.year, 1, 1)
        step = lambda day: date(day.year + 1, 1, 1)
    elif mode == "months":
        cursor = date(start.year, start.month, 1)
        last = date(end.year, end.month, 1)
        step = lambda day: (
            date(day.year + 1, 1, 1)
            if day.month == 12
            else date(day.year, day.month + 1, 1)
        )
    elif mode == "weeks":
        cursor = week_start(start)
        last = week_start(end)
        step = lambda day: day + timedelta(days=7)
    else:
        raise ValueError(f"unknown compare mode: {mode}")

    periods = []

    while cursor <= last:
        periods.append(cursor)
        cursor = step(cursor)

    return periods


def _period_key(day: date, mode: str) -> date:
    if mode == "years":
        return date(day.year, 1, 1)
    if mode == "months":
        return date(day.year, day.month, 1)
    if mode == "weeks":
        return week_start(day)
    raise ValueError(f"unknown compare mode: {mode}")


def _label(period: date, mode: str) -> str:
    if mode == "years":
        return str(period.year)
    if mode == "months":
        return f"{period.year:04d}-{period.month:02d}"

    iso = period.isocalendar()

    return f"{iso.year}-W{iso.week:02d}"


def compare_period_end(day: date, mode: str) -> date:
    """The last day of the year, month or week containing ``day``."""
    if mode == "years":
        return date(day.year, 12, 31)
    if mode == "months":
        return (
            date(day.year, 12, 31)
            if day.month == 12
            else date(day.year, day.month + 1, 1) - timedelta(days=1)
        )
    if mode == "weeks":
        return week_start(day) + timedelta(days=6)

    raise ValueError(f"unknown compare mode: {mode}")


def compare_periods(
    activities: list[Activity],
    mode: str,
    start: date,
    end: date,
    *,
    resting_hr_baseline=None,
    events: list[Event] | None = None,
    today: date | None = None,
) -> list[ComparePeriod]:
    """Aggregate basic run and cross-training data by year, month or week.

    In ``weeks`` mode, future weeks carry the plan and the current week also
    carries its expected total (logged plus the remaining plan).
    """
    rows = {
        period: {
            "runs": 0,
            "cross_sessions": 0,
            "run_time_s": 0.0,
            "cross_time_s": 0.0,
            "run_distance_m": 0.0,
            "pace_time_s": 0.0,
            "pace_distance_m": 0.0,
            "hr_sum": 0.0,
            "hr_count": 0,
            "efficiency_distance_m": 0.0,
            "efficiency_beats": 0.0,
            "vo2max_sum": 0.0,
            "vo2max_count": 0,
        }
        for period in _period_starts(mode, start, end)
    }

    for activity in activities:
        if not (start <= activity.date <= end):
            continue

        key = _period_key(activity.date, mode)
        row = rows.get(key)

        if row is None:
            continue

        duration = activity.duration_s or 0
        distance = activity.distance_m or 0

        if activity.type in RUN_TYPES:
            row["runs"] += 1
            row["run_time_s"] += duration
            row["run_distance_m"] += distance

            if duration > 0 and distance > 0:
                row["pace_time_s"] += duration
                row["pace_distance_m"] += distance

            if activity.avg_hr is not None:
                row["hr_sum"] += activity.avg_hr
                row["hr_count"] += 1

            beats = excess_beats(
                activity.duration_s,
                activity.avg_hr,
                (
                    resting_hr_baseline(activity.date)
                    if resting_hr_baseline is not None
                    else None
                ),
            )

            if (
                beats is not None
                and activity.distance_m
                and is_steady_run(activity)
            ):
                row["efficiency_distance_m"] += activity.distance_m
                row["efficiency_beats"] += beats

            if (
                activity.vo2max_garmin is not None
                and activity.vo2max_garmin > 0
            ):
                row["vo2max_sum"] += activity.vo2max_garmin
                row["vo2max_count"] += 1
        else:
            row["cross_sessions"] += 1
            row["cross_time_s"] += duration

    current_period = (
        _period_key(today, mode)
        if today is not None
        else None
    )
    planned = {
        period: {
            "runs": 0,
            "cross_sessions": 0,
            "run_time_s": 0.0,
            "cross_time_s": 0.0,
            "run_distance_m": 0.0,
        }
        for period in rows
    }

    if events and current_period is not None:
        matched = match_planned_events(
            activities,
            [event for event in events if event.date == today],
        )

        for event in events:
            if not event.type or event.date < today:
                continue
            if event.date == today and event.id in matched:
                continue

            target = planned.get(_period_key(event.date, mode))

            if target is None:
                continue

            if event.type in RUN_TYPES:
                target["runs"] += 1
                target["run_time_s"] += event.duration_s or 0
                target["run_distance_m"] += event.distance_m or 0
            else:
                target["cross_sessions"] += 1
                target["cross_time_s"] += event.duration_s or 0

    result = []

    for period in sorted(rows):
        row = rows[period]
        pace = (
            row["pace_time_s"] * 1000 / row["pace_distance_m"]
            if row["pace_distance_m"]
            else None
        )
        avg_hr = (
            row["hr_sum"] / row["hr_count"]
            if row["hr_count"]
            else None
        )

        efficiency = (
            row["efficiency_distance_m"] / row["efficiency_beats"]
            if row["efficiency_beats"] > 0
            else None
        )

        vo2max = (
            row["vo2max_sum"] / row["vo2max_count"]
            if row["vo2max_count"]
            else None
        )
        plan = planned.get(period)
        is_current = (
            current_period is not None and period == current_period
        )

        if (
            plan is not None
            and current_period is not None
            and period > current_period
            and any(plan.values())
        ):
            result.append(
                ComparePeriod(
                    label=_label(period, mode),
                    runs=int(plan["runs"]),
                    cross_sessions=int(plan["cross_sessions"]),
                    run_time_s=plan["run_time_s"],
                    cross_time_s=plan["cross_time_s"],
                    run_distance_m=plan["run_distance_m"],
                    planned=True,
                )
            )
            continue

        if is_current and plan is not None and any(plan.values()):
            result.append(
                ComparePeriod(
                    label=_label(period, mode),
                    runs=row["runs"],
                    cross_sessions=row["cross_sessions"],
                    run_time_s=row["run_time_s"],
                    cross_time_s=row["cross_time_s"],
                    run_distance_m=row["run_distance_m"],
                    pace_s_per_km=pace,
                    avg_hr=avg_hr,
                    efficiency=efficiency,
                    vo2max_garmin=vo2max,
                    current=True,
                    planned_runs=row["runs"] + int(plan["runs"]),
                    planned_cross_sessions=(
                        row["cross_sessions"]
                        + int(plan["cross_sessions"])
                    ),
                    planned_time_s=row["run_time_s"] + plan["run_time_s"],
                    planned_cross_time_s=(
                        row["cross_time_s"] + plan["cross_time_s"]
                    ),
                    planned_distance_m=(
                        row["run_distance_m"] + plan["run_distance_m"]
                    ),
                )
            )
            continue

        result.append(
            ComparePeriod(
                label=_label(period, mode),
                runs=row["runs"],
                cross_sessions=row["cross_sessions"],
                run_time_s=row["run_time_s"],
                cross_time_s=row["cross_time_s"],
                run_distance_m=row["run_distance_m"],
                pace_s_per_km=pace,
                avg_hr=avg_hr,
                efficiency=efficiency,
                vo2max_garmin=vo2max,
                current=is_current,
            )
        )

    return result


def _ewma_seed(values: list[float], window: int) -> float:
    """Seed an EWMA with the mean of its first time constant of data.

    Starting from ``values[0]`` makes the first plotted point a single day's
    carry-forward value, which can sit far from the steady state (the 2022
    efficiency line started ~10% high). The first window is a cheap burn-in
    estimate that works for zero-filled volume/load series too.
    """
    sample = values[:window]

    return sum(sample) / len(sample)


def compare_year_planned_ewma(
    activities: list[Activity],
    events: list[Event],
    metric: str,
    window: int,
    *,
    today: date | None = None,
    zone_config=None,
) -> list[tuple[int, list[tuple[date, float]]]]:
    """Projected volume/time/fast EWMA: actuals, then the plan.

    The line follows the actual EWMA through today and switches to planned
    values from tomorrow, unless today has no recorded run, in which case
    today's planned value is used too. The result is what the EWMA would be
    if the remaining plan were followed exactly. Only current and future
    years are returned; older event imports are often incomplete.
    """
    if metric not in ("volume", "time", "fast"):
        return []
    if window <= 0:
        raise ValueError("window must be positive")

    today = today or date.today()
    activity_dates = [
        activity.date
        for activity in activities
        if activity.type in RUN_TYPES
        and (
            activity_fast_s(activity, zone_config=zone_config) > 0
            if metric == "fast"
            else (
                (activity.distance_m or 0) > 0
                if metric == "volume"
                else (activity.duration_s or 0) > 0
            )
        )
    ]
    run_events = [
        event
        for event in events
        if event.type in RUN_TYPES
        and (
            event_zone_seconds(event, 4) is not None
            if metric == "fast"
            else (
                (event.distance_m or 0) > 0
                if metric == "volume"
                else (event.duration_s or 0) > 0
            )
        )
    ]

    if not activity_dates and not run_events:
        return []

    start_year = (
        min(day.year for day in activity_dates)
        if activity_dates
        else min(event.date.year for event in run_events)
    )
    start = date(start_year, 1, 1)

    actual_today = _daily_metric(
        activities,
        metric,
        today,
        today,
        zone_config=zone_config,
    )[0][1]
    actual_end = today if actual_today > 0 else today - timedelta(days=1)
    actual_daily = (
        _daily_metric(
            activities,
            metric,
            start,
            actual_end,
            zone_config=zone_config,
        )
        if start <= actual_end
        else []
    )
    planned_start = actual_end + timedelta(days=1)
    planned_end = max(
        (event.date for event in run_events),
        default=actual_end,
    )
    planned_daily = (
        _daily_event_metric(
            run_events,
            metric,
            planned_start,
            planned_end,
        )
        if planned_start <= planned_end
        else []
    )

    if not planned_daily:
        return []

    daily = actual_daily + planned_daily
    values = [value for _, value in daily]
    # Match compare_year_ewma's actual-only seed so the two lines agree
    # through today, even when today itself is carried as a zero.
    seed_daily = _daily_metric(
        activities,
        metric,
        start,
        today,
        zone_config=zone_config,
    )
    seed_values = [value for _, value in seed_daily] or values
    smoothed = ewma(
        values,
        alpha_from_time_constant(window),
        initial=_ewma_seed(seed_values, window),
    )
    by_year: dict[int, list[tuple[date, float]]] = {}

    for (day, _), value in zip(daily, smoothed):
        by_year.setdefault(day.year, []).append((day, value))

    series = []
    close = None

    for year, points in sorted(by_year.items()):
        if close is not None:
            points = [(points[0][0], close), *points[1:]]

        if year >= today.year:
            series.append((year, points))

        close = points[-1][1]

    return series


COMPARE_METRICS = (
    "volume",
    "time",
    "fast",
    "fast_share",
    "load",
    "runs",
    "efficiency",
)
# A year needs enough HR-backed runs for its efficiency line to mean
# something; sparse years would only show a carried-forward flat line.
EFFICIENCY_MIN_RUNS = 20


def _daily_event_metric(
    events: list[Event],
    metric: str,
    start: date,
    end: date,
) -> list[tuple[date, float]]:
    """Daily planned totals for volume, time or fast, zero-filled."""
    if metric not in ("volume", "time", "fast"):
        raise ValueError(f"no planned compare metric: {metric}")

    by_day: dict[date, float] = {}

    for event in events:
        if event.type not in RUN_TYPES:
            continue
        if not (start <= event.date <= end):
            continue

        if metric == "volume":
            value = (event.distance_m or 0.0) / 1000
        elif metric == "time":
            value = (event.duration_s or 0.0) / 3600
        else:
            zones = event_zone_seconds(event, 4)
            value = (
                sum(zones[2:4]) / 3600
                if zones is not None
                else 0.0
            )

        by_day[event.date] = by_day.get(event.date, 0.0) + value

    return [(day, by_day.get(day, 0.0)) for day in _date_range(start, end)]


def _daily_metric(
    activities: list[Activity],
    metric: str,
    start: date,
    end: date,
    *,
    zone_config=None,
) -> list[tuple[date, float]]:
    """Daily totals for one compare metric, zero-filled for rest days."""
    by_day: dict[date, float] = {}

    for activity in activities:
        if not (start <= activity.date <= end):
            continue

        if activity.type not in RUN_TYPES:
            continue

        if metric == "load":
            # Running load only; cross load does not transfer to running
            # fitness (experiments/README.md, cross-training load transfer).
            value = activity.training_load or 0.0
        elif metric == "runs":
            value = 1.0
        elif metric == "volume":
            value = (activity.distance_m or 0.0) / 1000
        elif metric == "time":
            value = (activity.duration_s or 0.0) / 3600
        elif metric == "fast":
            value = activity_fast_s(
                activity,
                zone_config=zone_config,
            ) / 3600
        else:
            raise ValueError(f"unknown compare metric: {metric}")

        by_day[activity.date] = by_day.get(activity.date, 0.0) + value

    return [(day, by_day.get(day, 0.0)) for day in _date_range(start, end)]


def _daily_efficiency(
    activities: list[Activity],
    start: date,
    end: date,
    resting_hr: Callable[[date], float | None],
) -> list[tuple[date, float | None]]:
    """Daily weighted m/excess beat with rest days carrying the last value."""
    by_day: dict[date, tuple[float, float]] = {}

    for activity in activities:
        if activity.type not in RUN_TYPES:
            continue
        if not is_steady_run(activity):
            continue
        if not (start <= activity.date <= end):
            continue

        total_beats = excess_beats(
            activity.duration_s,
            activity.avg_hr,
            resting_hr(activity.date),
        )

        if not activity.distance_m or total_beats is None:
            continue

        distance, day_beats = by_day.get(activity.date, (0.0, 0.0))
        by_day[activity.date] = (
            distance + activity.distance_m,
            day_beats + total_beats,
        )

    series = []
    carried = None

    for day in _date_range(start, end):
        if day in by_day:
            distance, day_beats = by_day[day]
            carried = distance / day_beats if day_beats > 0 else carried

        series.append((day, carried))

    return series


def _date_range(start: date, end: date) -> list[date]:
    return [
        start + timedelta(days=offset)
        for offset in range((end - start).days + 1)
    ]


def compare_year_ewma(
    activities: list[Activity],
    metric: str,
    window: int,
    *,
    today: date | None = None,
    resting_hr: Callable[[date], float | None] | None = None,
    zone_config=None,
) -> list[tuple[int, list[tuple[date, float]]]]:
    """One EWMA series per year, each from Jan 1 to Dec 31 (or today).

    The EWMA is computed once over the whole history and then sliced by
    year, so every year starts with the value the previous year ended on.
    The caller aligns the dates onto a single reference year for plotting.
    """
    if metric not in COMPARE_METRICS:
        raise ValueError(f"unknown compare metric: {metric}")
    if window <= 0:
        raise ValueError("window must be positive")

    today = today or date.today()
    years = sorted({activity.date.year for activity in activities})

    if not years:
        return []

    start = date(years[0], 1, 1)
    alpha = alpha_from_time_constant(window)

    if metric == "fast_share":
        fast_daily = _daily_metric(
            activities,
            "fast",
            start,
            today,
            zone_config=zone_config,
        )
        time_daily = _daily_metric(
            activities,
            "time",
            start,
            today,
            zone_config=zone_config,
        )
        fast_values = [value for _, value in fast_daily]
        time_values = [value for _, value in time_daily]

        if not time_values:
            return []

        fast_smoothed = ewma(
            fast_values,
            alpha,
            initial=_ewma_seed(fast_values, window),
        )
        time_smoothed = ewma(
            time_values,
            alpha,
            initial=_ewma_seed(time_values, window),
        )
        daily = time_daily
        smoothed = [
            fast / total * 100 if total else 0.0
            for fast, total in zip(fast_smoothed, time_smoothed)
        ]
    elif metric == "efficiency":
        daily = (
            [
                row
                for row in _daily_efficiency(
                    activities,
                    start,
                    today,
                    resting_hr,
                )
                if row[1] is not None
            ]
            if resting_hr is not None
            else []
        )

        if not daily:
            return []

        values = [value for _, value in daily]
        smoothed = ewma(
            values,
            alpha,
            initial=_ewma_seed(values, window),
        )
    else:
        daily = _daily_metric(
            activities,
            metric,
            start,
            today,
            zone_config=zone_config,
        )

        if not daily:
            return []

        values = [value for _, value in daily]
        smoothed = ewma(
            values,
            alpha,
            initial=_ewma_seed(values, window),
        )

    if not daily:
        return []
    by_year: dict[int, list[tuple[date, float]]] = {}

    for (day, _), value in zip(daily, smoothed):
        by_year.setdefault(day.year, []).append((day, value))

    # Start each year exactly on the previous year's closing value, so the
    # year lines meet at the axis edges. Carry through every year before
    # filtering, so dropped years still feed the next kept year's start.
    series = []
    close = None

    for year, points in sorted(by_year.items()):
        if close is not None:
            points = [(points[0][0], close), *points[1:]]

        series.append((year, points))
        close = points[-1][1]

    if metric == "efficiency":
        eligible = _efficiency_run_counts(activities, resting_hr)
        series = [
            (year, points)
            for year, points in series
            if eligible.get(year, 0) >= EFFICIENCY_MIN_RUNS
        ]

    return series


def _efficiency_run_counts(
    activities: list[Activity],
    resting_hr: Callable[[date], float | None],
) -> dict[int, int]:
    """Runs per year with the distance, duration, and HR efficiency needs."""
    counts: dict[int, int] = {}

    for activity in activities:
        if activity_efficiency(
            activity,
            resting_hr(activity.date),
        ) is None:
            continue

        counts[activity.date.year] = counts.get(activity.date.year, 0) + 1

    return counts
