"""Data for the dashboard Analysis tab: volume, time, and load charts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from hobbyjogging_core.datasource import DataSource
from hobbyjogging_core.model import Activity

from ..analysis import (
    MIN_STREAK_RUN_S,
    RESTING_HR_WINDOW_DAYS,
    ROUTE_MIN_SESSIONS,
    RUN_TYPES,
    RUNALYZE_STORED_CORRECTION,
    TRAIL_M_PER_KM,
    VO2MAX_DISPLAY_START,
    average_warmup_days,
    climb_summary,
    daily_planned_load_split,
    distance_averages,
    load_metrics,
    official_by_activity,
    pace_hr_points,
    race_results,
    resting_hr_baselines,
    route_difficulty,
    rpe_metrics,
    streak_summary,
    streak_table_rows,
    time_averages,
    trail_suggestions,
    vo2max_methods,
    week_bounds,
    weekly_planned_distance,
    weekly_planned_time,
    weekly_planned_time_by_zone,
    weekly_run_distance,
    weekly_time_by_zone,
    zone_time_averages,
)
from ..charts import (
    plot_load,
    plot_pace_hr,
    plot_time,
    plot_volume,
    plot_vo2max_methods,
)
from ..command_support import activity_start
from ..format import activity_display_name, fmt_time, sport_label
from ..html import esc, table
from ..model import AverageWindows
from ..review import exclude_review

ZONE_COUNT = 4
ANALYSIS_FUTURE_DAYS = 42
NO_VOLUME = '<p class="muted">No running volume in this window.</p>'
NO_TIME = '<p class="muted">No running time in this window.</p>'
NO_LOAD = '<p class="muted">No training load in this window.</p>'
NO_PACE_HR = (
    '<p class="muted">No runs with pace and heart rate in this window.</p>'
)


@dataclass(frozen=True)
class AnalysisSection:
    """Rendered analysis cards for the dashboard."""

    volume_html: str
    time_html: str
    load_html: str
    pace_hr_html: str
    vo2max_html: str
    streaks_html: str
    elevation_html: str


def build_analysis_section(
    source: DataSource,
    *,
    start: date,
    end: date,
    include_review: bool = False,
    future_days: int = ANALYSIS_FUTURE_DAYS,
) -> AnalysisSection:
    """Build the volume, time, and load charts, plus any future plan."""
    windows = AverageWindows()
    warmup_days = average_warmup_days(windows)
    all_activities, _ = exclude_review(
        source.activities(activity_start(source, end), end),
        include_review=include_review,
    )
    activities = [
        activity
        for activity in all_activities
        if start - timedelta(days=warmup_days) <= activity.date <= end
    ]
    streaks = streak_summary(all_activities, end, limit=5)
    display = [
        activity
        for activity in activities
        if start <= activity.date <= end
    ]
    week_start, week_end = week_bounds(start, end)
    runs = [
        activity for activity in display if activity.type in RUN_TYPES
    ]
    # Weekly bars start with the next full week; the EWMA projections use the
    # daily plan from tomorrow, so the rest of the current week is not lost.
    plan_start = end + timedelta(days=1)
    plan_end = end + timedelta(days=future_days)
    events = (
        source.events(end, plan_end) if future_days > 0 else []
    )
    periods = source.training_periods()
    planned_distance = weekly_planned_distance(
        events,
        plan_start,
        plan_end,
    )
    planned_time = weekly_planned_time(events, plan_start, plan_end)
    planned_zone_weeks = weekly_planned_time_by_zone(
        events,
        plan_start,
        plan_end,
        kind="pace",
        zone_count=ZONE_COUNT,
    )
    planned_run_load, planned_cross_load = daily_planned_load_split(
        events,
        end,
        plan_end,
    )

    weekly_distance = weekly_run_distance(display)
    distance_points = distance_averages(
        activities,
        week_start,
        week_end,
        windows=windows,
        warmup_days=warmup_days,
        events=events,
        projected_end=plan_end,
        projection_start=end,
        today=end,
    )
    volume_html = (
        plot_volume(
            weekly_distance,
            "",
            distance_points=distance_points,
            planned_distance=planned_distance,
            periods=periods,
            as_html=True,
        )
        if any(activity.distance_m for activity in runs)
        else NO_VOLUME
    )

    weeks = weekly_time_by_zone(
        display,
        week_start,
        week_end,
        zone_count=ZONE_COUNT,
        zone_config=source.zone_config,
    )
    time_points = time_averages(
        activities,
        week_start,
        week_end,
        windows=windows,
        warmup_days=warmup_days,
        events=events,
        projected_end=plan_end,
        projection_start=end,
        today=end,
        zone_config=source.zone_config,
    )
    hard_points = time_averages(
        activities,
        week_start,
        week_end,
        windows=windows,
        warmup_days=warmup_days,
        events=events,
        projected_end=plan_end,
        projection_start=end,
        zones=(3, 4),
        today=end,
        zone_config=source.zone_config,
    )
    time_html = (
        plot_time(
            weeks,
            "",
            time_points=time_points,
            hard_points=hard_points,
            zone_points=zone_time_averages(
                activities,
                week_start,
                week_end,
                window_days=windows.base,
                warmup_days=warmup_days,
                zone_count=ZONE_COUNT,
                events=events,
                projected_end=plan_end,
                projection_start=end,
                today=end,
                zone_config=source.zone_config,
            ),
            zone_window_days=windows.base,
            planned_time=planned_time,
            planned_zone_weeks=planned_zone_weeks,
            windows=windows,
            periods=periods,
            as_html=True,
        )
        if any((activity.duration_s or 0) for activity in runs)
        else NO_TIME
    )

    load_points = load_metrics(
        activities,
        start,
        end,
        windows=windows,
        warmup_days=warmup_days,
        events=events,
        projected_end=plan_end,
        projection_start=end,
        today=end,
    )
    load_html = (
        plot_load(
            load_points,
            "",
            windows=windows,
            rpe_points=rpe_metrics(
                activities,
                start,
                end,
                windows=windows,
                warmup_days=warmup_days,
            ),
            planned_load=planned_run_load,
            planned_cross_load=planned_cross_load,
            periods=periods,
            as_html=True,
        )
        if any(
            point.load > 0 or point.cross_load > 0
            for point in load_points
        )
        else NO_LOAD
    )

    baseline = resting_hr_baselines(
        source.wellness(
            start - timedelta(days=RESTING_HR_WINDOW_DAYS),
            end,
        )
    )
    points = pace_hr_points(
        display,
        start,
        end,
        resting_hr_baseline=baseline,
        intervals_by_id={
            activity.id: source.activity_intervals(activity.id)
            for activity in display
            if activity.type in RUN_TYPES
        },
        weather_lookup=source.activity_weather,
    )
    pace_hr_html = (
        plot_pace_hr(points, "", as_html=True)
        if points
        else NO_PACE_HR
    )
    chart_start = max(activity_start(source, end), VO2MAX_DISPLAY_START)
    methods = vo2max_methods(
        all_activities,
        source.athlete_thresholds(),
        source.devices(),
        race_results(
            all_activities,
            official_by_activity(source.race_results()),
        ),
        chart_start,
        end,
    )
    has_vo2max = any(
        (
            methods.all_runs,
            methods.garmin,
            methods.runalyze,
            methods.races,
        )
    )
    vo2max_html = (
        plot_vo2max_methods(methods, "", as_html=True)
        + (
            '<p class="muted">All runs use pace and HR/max HR. Every method '
            "is a 42-day solid and a 182-day dash-dot EWMA; Garmin keeps its "
            "raw readings, one series per recording device, and the latest "
            "device (the Enduro) also carries both lines. Runalyze keeps its "
            f"stored {RUNALYZE_STORED_CORRECTION:.2f} correction, and race "
            "VDOT uses official road results. The chart starts in 2023.</p>"
        )
        if has_vo2max
        else (
            '<p class="muted">No pace and heart-rate data for the '
            "estimate.</p>"
        )
    )

    return AnalysisSection(
        volume_html=volume_html,
        time_html=time_html,
        load_html=load_html,
        pace_hr_html=pace_hr_html,
        vo2max_html=vo2max_html,
        streaks_html=_streaks_card(streaks),
        elevation_html=_elevation_card(all_activities),
    )


def _elevation_card(activities: list[Activity]) -> str:
    """Climb coverage, trail evidence and route difficulty, all history."""
    summary = climb_summary(activities)
    parts = []

    if summary.measured:
        climb = summary.m_per_km or 0.0
        parts.append(
            f"<p><strong>{summary.measured}</strong> of {summary.runs} runs "
            f"have stored climb: {summary.gain_m:,.0f} m over "
            f"{summary.distance_m / 1000:,.0f} km ({climb:.1f} m/km). "
            "Across all history.</p>"
        )
    else:
        parts.append(
            '<p class="muted">No stored climb on these runs.</p>'
        )

    suggestions = trail_suggestions(activities)
    parts.append(
        "<p><strong>Trail suggestions</strong> — runs that are not "
        f"<code>trail_run</code> but climb at least {TRAIL_M_PER_KM:.0f} "
        "m/km, newest first.</p>"
    )
    parts.append(
        table(
            ["Date", "Sport", "Name", "km", "m/km"],
            [
                [
                    esc(str(suggestion.activity.date)),
                    esc(sport_label(suggestion.activity)),
                    esc(activity_display_name(suggestion.activity)),
                    f"{suggestion.activity.distance_m / 1000:.1f}",
                    f"{suggestion.m_per_km:.0f}",
                ]
                for suggestion in suggestions
            ],
            numeric=(3, 4),
            empty="No trail suggestions.",
        )
    )

    routes = route_difficulty(activities)
    parts.append(
        "<p><strong>Route difficulty</strong> — run routes with at least "
        f"{ROUTE_MIN_SESSIONS} sessions that stored climb, highest first.</p>"
    )
    route_rows = []

    for route in routes:
        sessions = (
            str(route.measured_sessions)
            if route.measured_sessions == route.sessions
            else f"{route.measured_sessions}/{route.sessions}"
        )
        route_rows.append(
            [
                esc(route.name),
                sessions,
                f"{route.avg_km:.1f}",
                f"{route.gain_m:.0f} m",
                f"{route.m_per_km:.0f}",
            ]
        )

    parts.append(
        table(
            ["Route", "Sessions", "Avg km", "Climb", "m/km"],
            route_rows,
            numeric=(1, 2, 3, 4),
            empty=(
                f"No run route has {ROUTE_MIN_SESSIONS} measured sessions."
            ),
            collapse="analysis-routes",
            rows_visible=10,
        )
    )
    parts.append(
        '<p class="muted">Climb uses the stored activity gain; the route '
        "averages leave out sessions without it.</p>"
    )

    return "".join(parts)


def _streak_row(
    streak,
    *,
    current: bool = False,
    rank: int | None = None,
) -> list[str]:
    cells = [
        str(rank) if rank is not None else "",
        esc(str(streak.start)),
        "?" if current else esc(str(streak.end)),
        str(streak.days),
        f"{streak.distance_m / 1000:.1f} km",
        esc(fmt_time(streak.duration_s)),
    ]

    return cells


def _streaks_card(streaks) -> str:
    """Compact current + longest streaks for the Analysis tab."""
    parts = []
    current = streaks.current

    if current is None:
        last = (
            f" (last run {streaks.last_run})"
            if streaks.last_run
            else ""
        )
        parts.append(f'<p>No current streak{esc(last)}.</p>')
    else:
        state = (
            "today run" if streaks.today_run else "today not run yet"
        )
        parts.append(
            f'<p><strong>Current:</strong> {current.days} days '
            f"({state})</p>"
        )

    parts.append(
        f'<p class="muted">{streaks.streak_count} streaks, '
        f'{streaks.run_days} run days across all history.</p>'
    )

    streak_rows = list(streak_table_rows(streaks))
    rows = [
        ["⋮", "", "", "", "", ""]
        if row.streak is None
        else _streak_row(
            row.streak,
            current=row.current,
            rank=row.rank,
        )
        for row in streak_rows
    ]
    current_rows = {
        index
        for index, row in enumerate(streak_rows)
        if row.current
    }

    parts.append(
        table(
            ["#", "Start", "End", "Days", "Distance", "Time"],
            rows,
            numeric=(0, 3, 4, 5),
            empty="No streaks yet.",
            current_rows=current_rows,
        )
    )
    minutes = MIN_STREAK_RUN_S // 60
    parts.append(
        f'<p class="muted">A streak day needs one run of at least '
        f"{minutes} minutes; a rest day ends the streak and a ride never "
        "extends it. The longest list uses all history, not the analysis "
        "window; the shaded row marks the current streak.</p>"
    )

    return "".join(parts)
