"""All-history chart command handlers.

These charts span the whole log, so they take only an output path; the
range charts stay in :mod:`hobbyjogging_report.chart_commands`.
"""

from __future__ import annotations

from datetime import date

from hobbyjogging_core.datasource import DataSource

from .command_support import activity_start, reviewed_range, reviewed_results


def run_equipment_chart(
    output: str,
    source: DataSource,
    *,
    include_review: bool = False,
    item: str | None = None,
) -> None:
    """Render the gear mileage chart, or one item's mileage over time."""
    from .analysis import (
        equipment_detail,
        equipment_usage,
        select_equipment,
    )
    from .charts import plot_equipment, plot_gear_mileage

    today = date.today()
    activities = reviewed_range(
        source,
        activity_start(source, today),
        today,
        include_review,
    )
    equipment = source.equipment()

    if item:
        chosen = select_equipment(equipment, item)
        stat = equipment_usage([chosen], activities)[0]
        print(
            plot_gear_mileage(
                equipment_detail(stat, activities, equipment),
                output,
            )
        )
        return

    stats = equipment_usage(equipment, activities)
    print(plot_equipment(stats, output))


def run_devices_chart(
    output: str,
    source: DataSource,
    *,
    include_review: bool = False,
) -> None:
    """Render the recording-device timeline for all history."""
    from .analysis import device_usage
    from .charts import plot_devices

    today = date.today()
    activities = reviewed_range(
        source,
        activity_start(source, today),
        today,
        include_review,
    )
    stats = device_usage(source.devices(), activities)
    print(plot_devices(stats, output))


def run_threshold_chart(output: str, source: DataSource) -> None:
    """Render the run threshold snapshots and official race paces."""
    from .analysis import running_thresholds
    from .charts import plot_thresholds
    from .execution import race_pace_pair

    today = date.today()
    activities = source.activities(activity_start(source, today), today)
    trail_ids = {
        activity.id
        for activity in activities
        if activity.type == "trail_run"
    }
    official = source.race_results()
    thresholds = running_thresholds(source.athlete_thresholds())
    races, adjusted_races = race_pace_pair(
        source,
        activities,
        official,
        trail_ids,
    )
    print(
        plot_thresholds(
            thresholds,
            races,
            output,
            today=today,
            adjusted_races=adjusted_races,
        )
    )


def run_races_chart(
    output: str,
    source: DataSource,
    *,
    include_review: bool = False,
) -> None:
    """Render the log-log race chart for all history."""
    from .analysis import fit_riegel, race_prediction
    from .charts import plot_races
    from .execution import execution_adjusted_times

    results = reviewed_results(source, include_review)
    adjusted = execution_adjusted_times(source, results)
    print(
        plot_races(
            results,
            fit_riegel(results),
            output,
            prediction=race_prediction(results),
            adjusted_times=adjusted,
            adjusted_prediction=(
                race_prediction(results, adjusted_times=adjusted)
                if adjusted
                else None
            ),
        )
    )


def run_pb_chart(
    output: str,
    source: DataSource,
    *,
    include_review: bool = False,
) -> None:
    """Render the PB progression chart for all history."""
    from .analysis import pb_progressions, prediction_series
    from .charts import plot_pb_progressions
    from .execution import execution_adjusted_times

    results = reviewed_results(source, include_review)
    adjusted = execution_adjusted_times(source, results)
    print(
        plot_pb_progressions(
            pb_progressions(results),
            output,
            prediction_series=prediction_series(
                results,
                today=date.today(),
            ),
            adjusted_series=(
                prediction_series(
                    results,
                    today=date.today(),
                    adjusted_times=adjusted,
                )
                if adjusted
                else None
            ),
            adjusted_times=adjusted,
        )
    )


def run_marathon_builds_chart(
    output: str,
    source: DataSource,
    metric: str = "volume",
    build_date: date | None = None,
    *,
    include_review: bool = False,
) -> None:
    """Render the all-build comparison, or one build's weekly chart."""
    from .builds_report import source_marathon_builds
    from .charts import plot_build_comparison, plot_marathon_builds

    builds, _excluded = source_marathon_builds(
        source,
        include_review=include_review,
    )

    if build_date is not None:
        build = next(
            (build for build in builds if build.date == build_date),
            None,
        )

        if build is None:
            raise ValueError(f"no marathon build ends on {build_date}")

        print(plot_marathon_builds([build], output))
        return

    print(plot_build_comparison(builds, output, metric=metric))


def run_compare_vo2max_chart(
    output: str,
    source: DataSource,
    *,
    include_review: bool = False,
) -> None:
    """Render the year-by-year raw VO2max chart for all history."""
    from .analysis import vo2max_measurements
    from .charts import plot_compare_vo2max

    today = date.today()
    start = activity_start(source, today)
    activities = reviewed_range(source, start, today, include_review)
    print(plot_compare_vo2max(vo2max_measurements(activities, start, today), output))


def run_compare_pace_hr_chart(
    output: str,
    source: DataSource,
    *,
    include_review: bool = False,
) -> None:
    """Render the year-coloured pace/HR scatter for all history."""
    from .analysis import RUN_TYPES, pace_hr_points
    from .charts import plot_compare_pace_hr
    from .command_support import resting_hr_lookup

    today = date.today()
    start = activity_start(source, today)
    activities = reviewed_range(source, start, today, include_review)
    baseline = resting_hr_lookup(
        source,
        start,
        today,
        fallback=None,
    )
    points = pace_hr_points(
        activities,
        start,
        today,
        resting_hr_baseline=baseline,
        intervals_by_id={
            activity.id: source.activity_intervals(activity.id)
            for activity in activities
            if activity.type in RUN_TYPES
        },
        weather_lookup=source.activity_weather,
    )
    print(plot_compare_pace_hr(points, output))


def run_equipment_chart_command(parsed, source, include_review):
    output, item = parsed
    run_equipment_chart(
        output,
        source,
        include_review=include_review,
        item=item,
    )
    return None


def run_devices_chart_command(parsed, source, include_review):
    run_devices_chart(parsed, source, include_review=include_review)
    return None


def run_threshold_chart_command(parsed, source, include_review):
    run_threshold_chart(parsed, source)
    return None


def run_races_chart_command(parsed, source, include_review):
    run_races_chart(parsed, source, include_review=include_review)
    return None


def run_pb_chart_command(parsed, source, include_review):
    run_pb_chart(parsed, source, include_review=include_review)
    return None


def run_marathon_builds_chart_command(parsed, source, include_review):
    output, metric, build_date = parsed
    run_marathon_builds_chart(
        output,
        source,
        metric,
        build_date,
        include_review=include_review,
    )
    return None


def run_compare_vo2max_chart_command(parsed, source, include_review):
    run_compare_vo2max_chart(parsed, source, include_review=include_review)
    return None


def run_compare_pace_hr_chart_command(parsed, source, include_review):
    run_compare_pace_hr_chart(parsed, source, include_review=include_review)
    return None
