"""Report command handlers."""

from __future__ import annotations

import sys

from .activity_list import activities_report
from .builds_report import marathon_build_report, marathon_builds_report
from .command_support import reviewed_range
from .compare import compare_report
from .corrections import corrections_report
from .daily import daily
from .elevation_report import elevation_report
from .equipment_report import equipment_report, gear_report
from .health_report import health_report
from .dashboard import build_dashboard
from .debug import debug
from .format import activity_display_name
from .overview import overview_report
from .period_report import period_report, summary
from .planned import event_report, planned_report
from .race_report import race_report, races_report
from .recovery_report import recovery_report
from .sickness_report import DEFAULT_SICKNESS_DAYS, sickness_report
from .subt_ewma_report import subt_ewma_report
from .streak_report import streaks_report
from .subt_report import subt_report
from .sessions import session_report


def run_demo_command(parsed, source, include_review):
    from .demo import generate_demo_database

    out, months, seed, today, with_review_items, force = parsed
    summary = generate_demo_database(
        out,
        months=months,
        seed=seed,
        today=today,
        with_review_items=with_review_items,
        force=force,
    )
    review_note = "2 demo review items" if with_review_items else "none"
    return "\n".join(
        [
            "# Demo database",
            "",
            f"- Path: `{summary.path}`",
            f"- Activities: {summary.activities}",
            f"- Wellness days: {summary.wellness_days}",
            f"- Planned events: {summary.events}",
            f"- Equipment: {summary.equipment}",
            f"- Training periods: {summary.periods}",
            f"- Open review items: {review_note}",
            "",
            "Build the demo dashboard with:",
            "",
            "    python -m hobbyjogging_report dashboard --demo-label "
            '"Synthetic demo data — not a real athlete"',
        ]
    )


def run_daily_command(parsed, source, include_review):
    return daily(source, include_review=include_review)


def run_overview_command(parsed, source, include_review):
    future_days, today = parsed
    return overview_report(
        source,
        future_days=future_days,
        today=today,
        include_review=include_review,
    )


def summary_handler(period):
    def run(parsed, source, include_review):
        return summary(
            period,
            source,
            include_review=include_review,
        )

    return run


def run_all_command(parsed, source, include_review):
    report = daily(source, include_review=include_review)
    report += "\n\n"
    report += summary("weekly", source, include_review=include_review)
    report += "\n\n"
    report += summary("monthly", source, include_review=include_review)
    report += "\n\n"
    report += summary("yearly", source, include_review=include_review)
    return report


def run_session_command(parsed, source, include_review):
    return session_report(
        parsed,
        source,
        include_review=include_review,
    )


def run_corrections_command(parsed, source, include_review):
    start, end, fmt = parsed
    return corrections_report(
        source,
        start,
        end,
        fmt=fmt,
    )


def run_report_command(parsed, source, include_review):
    start, end = parsed
    return period_report(
        start,
        end,
        "Custom Training Report",
        source,
        include_review=include_review,
    )


def run_compare_command(parsed, source, include_review):
    mode, start, end = parsed
    return compare_report(
        mode,
        start,
        end,
        source,
        include_review=include_review,
    )


def run_dashboard_command(parsed, source, include_review):
    (
        output,
        days,
        activity_limit,
        chart_days,
        future_days,
        recovery_days,
        analysis_days,
        compare_window,
        timing,
        reports,
        demo_label,
        cache_dir,
        no_cache,
        rebuild,
    ) = parsed
    from .sources.cache import CachedDataSource

    cached = CachedDataSource(source)
    phases: dict[str, float] = {}
    cache_stats: dict[str, int] = {}
    path = build_dashboard(
        cached,
        output,
        days=days,
        activity_limit=activity_limit,
        chart_days=chart_days,
        future_days=future_days,
        recovery_days=recovery_days,
        analysis_days=analysis_days,
        compare_window=compare_window,
        reports=reports,
        include_review=include_review,
        demo_label=demo_label,
        timings=phases if timing else None,
        cache_dir=cache_dir,
        no_cache=no_cache,
        rebuild=rebuild,
        cache_stats=cache_stats,
    )
    print(path)

    if timing:
        from .dashboard import format_build_timing

        print(
            format_build_timing(phases, cached.query_counts, cache_stats),
            file=sys.stderr,
        )

    return None


def run_subt_report_command(parsed, source, include_review):
    start, end = parsed
    return subt_report(
        start,
        end,
        "subT Report",
        source,
        include_review=include_review,
    )


def run_races_command(parsed, source, include_review):
    bucket, start, end, limit, execution_adjusted = parsed
    return races_report(
        source,
        bucket=bucket,
        start=start,
        end=end,
        limit=limit,
        include_review=include_review,
        execution_adjusted=execution_adjusted,
    )


def run_race_command(parsed, source, include_review):
    return race_report(parsed, source, include_review=include_review)


def run_streaks_command(parsed, source, include_review):
    return streaks_report(
        source,
        limit=parsed,
        include_review=include_review,
    )


def run_marathon_builds_command(parsed, source, include_review):
    return marathon_builds_report(
        source,
        weeks=parsed,
        include_review=include_review,
    )


def run_marathon_build_command(parsed, source, include_review):
    return marathon_build_report(
        source,
        build_date=parsed,
        include_review=include_review,
    )


def run_health_command(parsed, source, include_review):
    return health_report(source, include_review=include_review)


def run_sickness_command(parsed, source, include_review):
    start, end = parsed
    return sickness_report(
        source,
        start=start,
        end=end,
        include_review=include_review,
    )


def run_equipment_command(parsed, source, include_review):
    if parsed:
        return gear_report(
            source,
            parsed,
            include_review=include_review,
        )

    return equipment_report(source, include_review=include_review)


def run_elevation_command(parsed, source, include_review):
    return elevation_report(source, include_review=include_review)


def run_recovery_report_command(parsed, source, include_review):
    return recovery_report(source)


def run_subt_ewma_report_command(parsed, source, include_review):
    return subt_ewma_report(source, include_review=include_review)


def run_planned_command(parsed, source, include_review):
    start, end = parsed
    return planned_report(start, end, source)


def run_event_command(parsed, source, include_review):
    return event_report(
        parsed,
        source,
        include_review=include_review,
    )


def run_classify_command(parsed, source, include_review):
    """Print the category of activities in the given range."""
    from .analysis import activity_sort_key, is_subt_activity
    from .classify import classify

    start, end = parsed
    activities = reviewed_range(
        source,
        start,
        end,
        include_review,
    )

    for activity in sorted(activities, key=activity_sort_key):
        intervals = []

        if is_subt_activity(activity):
            intervals = source.activity_intervals(activity.id)

        category = classify(activity, intervals)
        rpe = "-" if activity.rpe is None else f"{activity.rpe:g}"

        print(
            f"{activity.date} "
            f"{activity.duration_s / 60:5.0f}min "
            f"rpe={rpe} "
            f"{category.path:36s} "
            f"{activity_display_name(activity)}"
        )

    return None


def run_debug_command(parsed, source, include_review):
    debug(parsed or "all")
    return None


def run_activities_command(parsed, source, include_review):
    return activities_report(
        source,
        parsed,
        include_review=include_review,
    )
