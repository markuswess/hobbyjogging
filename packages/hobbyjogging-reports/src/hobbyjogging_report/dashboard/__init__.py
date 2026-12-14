"""Static HTML dashboard generation."""

from __future__ import annotations

import os
import shutil
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from time import perf_counter

from hobbyjogging_core.datasource import DataSource

from ..activity_list import select_activities
from ..analysis import (
    BASELINE_WINDOW_DAYS,
    average_warmup_days,
    recovery_trends,
    vo2max_points,
    vo2max_samples,
    weekly_compare_range,
    weight_points,
    yearly_coverage,
)
from ..command_support import activity_start, resting_hr_lookup
from ..compare import compare_report
from ..defaults import ANALYSIS_DAYS, NSA_DAYS, RACE_DAYS, RECOVERY_DAYS
from ..format import format_event
from ..html import collapse_tables, mark_current_rows, markdown_to_html
from ..model import AverageWindows
from ..overview import overview_report
from ..planned import match_planned_events
from ..race_report import race_report
from ..recovery_report import WINDOWS as RECOVERY_WINDOWS, recovery_report
from ..sickness_report import sickness_report
from ..review import exclude_review
from ..sessions import (
    SessionRenderContext,
    session_activity_inputs,
    session_activity_lines_from_inputs,
)
from .cache import (
    FragmentCache,
    fragment_cache_path,
    fragment_fingerprint,
)
from .charts import plotly_js
from .analysis import build_analysis_section
from .archive import activity_archive_pages
from .builds import build_builds_section
from .compare import build_compare_section
from .glance import overview_glance
from .nsa import build_nsa_section
from .health import collect_health
from .pages import (
    activity_filename,
    activity_href,
    activity_page,
    activities_page,
    event_filename,
    event_page,
    analysis_page,
    build_page,
    builds_page,
    compare_page,
    health_page,
    nsa_page,
    performance_page,
    race_page,
    overview_page,
    recovery_page,
    docs_page,
    gear_item_page,
    gear_page,
    lab_page,
)
from .docs import build_docs_section
from .gear import build_gear_section
from .performance import build_performance_section
from .lab import build_lab_section
from .reports import REPORT_NAMES, build_report
from ..zone_groups import (
    daily_zone_groups,
    planned_bars_without_actual,
    zone_group_series,
)

MARKER = ".hobbyjogging-dashboard"


def resolve_output_dir(output: str | Path | None = None) -> Path:
    """Resolve the dashboard site directory.

    ``--output`` is exact. ``HOBBYJOGGING_DASHBOARD_DIR`` names a parent
    directory and the dashboard is written to its ``dashboard`` subfolder.
    Otherwise the repo-local ``data/dashboard`` is used.
    """
    if output is not None:
        return Path(output).expanduser()

    configured = os.environ.get("HOBBYJOGGING_DASHBOARD_DIR")

    if configured:
        return Path(configured).expanduser() / "dashboard"

    return Path("data/dashboard")


def build_dashboard(
    source: DataSource,
    output: str | Path | None = None,
    *,
    days: int = 14,
    activity_limit: int = 42,
    chart_days: int = 70,
    future_days: int = 14,
    recovery_days: int = RECOVERY_DAYS,
    analysis_days: int = ANALYSIS_DAYS,
    compare_window: int = 182,
    reports: tuple[str, ...] = (),
    include_review: bool = False,
    today: date | None = None,
    demo_label: str | None = None,
    timings: dict[str, float] | None = None,
    cache_dir: str | Path | None = None,
    no_cache: bool = False,
    rebuild: bool = False,
    cache_key: str | None = None,
    cache_stats: dict[str, int] | None = None,
) -> Path:
    """Build the static dashboard and return its directory.

    ``timings`` is filled with per-phase wall-clock seconds when supplied.
    """
    if days <= 0:
        raise ValueError("days must be positive")
    if activity_limit <= 0:
        raise ValueError("activity limit must be positive")
    if chart_days <= 0:
        raise ValueError("chart days must be positive")
    if future_days < 0:
        raise ValueError("future days must be zero or greater")
    if recovery_days <= 0:
        raise ValueError("recovery days must be positive")
    if analysis_days <= 0:
        raise ValueError("analysis days must be positive")
    if compare_window <= 0:
        raise ValueError("compare window must be positive")

    unknown_reports = [
        name for name in reports if name not in REPORT_NAMES
    ]
    if unknown_reports:
        raise ValueError(
            f"unknown report(s): {', '.join(unknown_reports)} "
            f"(available: {', '.join(REPORT_NAMES)})"
        )

    today = today or date.today()
    start = today - timedelta(days=days - 1)
    recovery_start = today - timedelta(days=recovery_days - 1)
    analysis_start = today - timedelta(days=analysis_days - 1)
    nsa_start = today - timedelta(days=NSA_DAYS - 1)

    def mark(name: str, started: float) -> None:
        if timings is not None:
            timings[name] = perf_counter() - started

    phase = perf_counter()
    raw_activities = source.activities(start, today)
    activities, _ = exclude_review(
        raw_activities,
        include_review=include_review,
    )

    chart_start = today - timedelta(days=chart_days - 1)
    chart_end = today + timedelta(days=future_days)
    windows = AverageWindows(base=182, fitness=42, fatigue=7)
    warmup_days = average_warmup_days(windows)
    chart_activities, _ = exclude_review(
        source.activities(
            chart_start - timedelta(days=warmup_days),
            today,
        ),
        include_review=include_review,
    )
    chart_events = [
        event
        for event in source.events(today, chart_end)
        if event.type
    ]
    volume_bars = daily_zone_groups(
        chart_activities,
        chart_start,
        today,
        zone_config=source.zone_config,
    )
    planned_bars = planned_bars_without_actual(
        chart_events,
        volume_bars,
        today,
        chart_end,
    )
    volume_series = zone_group_series(
        chart_activities,
        chart_events,
        chart_start - timedelta(days=warmup_days),
        chart_end,
        chart_start=chart_start,
        projection_start=today,
        windows=windows,
        zone_config=source.zone_config,
    )

    vo2max = vo2max_points(
        vo2max_samples(chart_activities, source.athlete_thresholds()),
        chart_start - timedelta(days=warmup_days),
        chart_end,
    )
    mark("data", phase)

    phase = perf_counter()
    baseline_start = today - timedelta(days=BASELINE_WINDOW_DAYS - 1)
    trend_start = min(recovery_start, baseline_start)
    wellness = source.wellness(
        trend_start - timedelta(days=6),
        today,
    )
    trend_points = recovery_trends(
        wellness,
        trend_start,
        today,
        window_days=7,
    )
    baseline_points = [
        point
        for point in trend_points
        if baseline_start <= point.date <= today
    ]
    recovery = [
        point
        for point in trend_points
        if recovery_start <= point.date <= today
    ]
    weight = weight_points(source.wellness(recovery_start, today))
    recovery_html = markdown_to_html(
        recovery_report(source, today=today),
        demote=1,
    )
    sickness_html = markdown_to_html(
        sickness_report(
            source,
            start=recovery_start,
            end=today,
        ),
        demote=1,
    )
    mark("recovery", phase)

    phase = perf_counter()
    analysis_section = build_analysis_section(
        source,
        start=analysis_start,
        end=today,
        include_review=include_review,
    )
    mark("analysis", phase)

    phase = perf_counter()
    nsa_section = build_nsa_section(
        source,
        start=nsa_start,
        end=today,
        include_review=include_review,
    )
    mark("nsa", phase)

    phase = perf_counter()
    compare_section = build_compare_section(
        source,
        today=today,
        window=compare_window,
        include_review=include_review,
    )
    mark("compare", phase)

    phase = perf_counter()
    performance_section = build_performance_section(
        source,
        today=today,
        include_review=include_review,
    )
    mark("performance", phase)

    phase = perf_counter()
    builds_section = build_builds_section(
        source,
        today=today,
        include_review=include_review,
    )
    mark("builds", phase)

    phase = perf_counter()
    overview_html = markdown_to_html(
        overview_report(
            source,
            future_days=future_days,
            today=today,
            include_review=include_review,
        ),
        demote=1,
    )
    daily_html = markdown_to_html(
        build_report(
            "daily",
            source,
            today=today,
            include_review=include_review,
        ),
        demote=1,
    )
    weekly_html = mark_current_rows(
        collapse_tables(
            markdown_to_html(
                compare_report(
                    "weeks",
                    *weekly_compare_range(today),
                    source,
                    today=today,
                    include_review=include_review,
                ),
                demote=1,
            ),
            prefix="weekly",
            rows_visible=10,
        )
    )
    mark("reports", phase)

    phase = perf_counter()
    health = collect_health(
        raw_activities,
        activities,
        start=start,
        end=today,
        include_review=include_review,
        wellness=source.wellness(start, today),
    )

    listed_activities, listed_excluded = select_activities(
        source,
        limit=activity_limit,
        include_review=include_review,
        today=today,
    )
    plan_events = [
        event
        for event in source.events(
            min(
                (activity.date for activity in listed_activities),
                default=today - timedelta(days=14),
            ),
            today + timedelta(days=14),
        )
        if event.type
    ]
    planned_matches = match_planned_events(listed_activities, plan_events)

    open_review = source.review_items(status="open")
    coverage_start = activity_start(source, today)
    coverage_raw = source.activities(coverage_start, today)
    coverage_activities, _ = exclude_review(
        coverage_raw,
        include_review=include_review,
    )
    detail_activities = {
        activity.id: activity
        for activity in coverage_activities
    }
    review_targets = {
        item.activity_id for item in open_review if item.activity_id
    }

    for item in open_review:
        candidates = item.context.get("candidates")

        if not isinstance(candidates, list):
            continue

        for candidate in candidates:
            if isinstance(candidate, dict) and candidate.get("activity_id"):
                review_targets.add(str(candidate["activity_id"]))

    detail_activities.update(
        {
            activity.id: activity
            for activity in coverage_raw
            if activity.id in review_targets
        }
    )
    detail_ids = set(detail_activities)
    coverage = yearly_coverage(
        coverage_activities,
        {
            activity.id
            for activity in coverage_activities
            if (
                (weather := source.activity_weather(activity.id)) is not None
                and weather.temp_c is not None
            )
        },
    )
    # The health tab reports data completeness over all history; the banner
    # on the other pages keeps the short dashboard window.
    health_all = collect_health(
        coverage_raw,
        coverage_activities,
        start=coverage_start,
        end=today,
        include_review=include_review,
        wellness=source.wellness(coverage_start, today),
    )

    generated_at = datetime.now().astimezone().strftime(
        "%Y-%m-%d %H:%M %Z"
    )

    gear_section = build_gear_section(
        source,
        today=today,
        include_review=include_review,
        linked_ids=detail_ids,
    )
    mark("health+gear", phase)

    summary_stats = overview_glance(
        activities,
        chart_events,
        recovery,
        weight,
        today,
        zone_config=source.zone_config,
    )

    phase = perf_counter()
    pages = {
        "index.html": overview_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            end=today,
            overview_html=overview_html,
            summary_stats=summary_stats,
            daily_html=daily_html,
            weekly_html=weekly_html,
            volume_bars=volume_bars,
            planned_bars=planned_bars,
            volume_series=volume_series,
            chart_start=chart_start,
            chart_end=chart_end,
            vo2max_points=vo2max,
        ),
        "activities.html": activities_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            activities=listed_activities,
            excluded=listed_excluded,
            events=plan_events,
            today=today,
        ),
        **activity_archive_pages(
            coverage_activities,
            generated_at=generated_at,
            health=health,
            include_review=include_review,
            demo_label=demo_label,
        ),
        "analysis.html": analysis_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            section=analysis_section,
            start=analysis_start,
            end=today,
        ),
        "nsa.html": nsa_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            section=nsa_section,
            start=nsa_start,
            end=today,
        ),
        "compare.html": compare_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            section=compare_section,
        ),
        "recovery.html": recovery_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            points=recovery,
            baseline_points=baseline_points,
            periods=source.training_periods(),
            report_html=recovery_html,
            sickness_html=sickness_html,
            start=recovery_start,
            end=today,
            weight=weight,
        ),
        "performance.html": performance_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            section=performance_section,
        ),
        "builds.html": builds_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            section=builds_section,
        ),
        "gear.html": gear_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            section=gear_section,
        ),
        "docs.html": docs_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            section=build_docs_section(),
        ),
        "lab.html": lab_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            section=build_lab_section(demo=demo_label is not None),
        ),
        "health.html": health_page(
            generated_at=generated_at,
            health=health_all,
            demo_label=demo_label,
            include_review=include_review,
            detail_ids=detail_ids,
            review_items=open_review,
            coverage=coverage,
        ),
    }

    detail_pages = {}
    baseline = (
        resting_hr_lookup(
            source,
            min(activity.date for activity in detail_activities.values()),
            today,
            backfill=True,
        )
        if detail_activities
        else (lambda _day: None)
    )

    context = SessionRenderContext(
        baseline=baseline,
        open_review=open_review,
        devices={device.id: device for device in source.devices()},
    )
    context.preload(source, coverage_start, today)

    use_cache = not no_cache and demo_label is None
    cache_path = (
        fragment_cache_path(
            source,
            cache_dir=cache_dir,
            cache_key=cache_key,
        )
        if use_cache
        else None
    )
    cache = FragmentCache(cache_path) if cache_path else None
    cache_hits = 0
    cache_misses = 0
    phase = perf_counter()

    if cache is None and cache_stats is not None:
        cache_stats["disabled"] = 1

    try:
        for activity in detail_activities.values():
            try:
                intervals = source.activity_intervals(activity.id)
            except Exception:
                intervals = []

            try:
                laps = source.activity_laps(activity.id)
            except Exception:
                laps = []

            try:
                test_splits = source.activity_test_splits(activity.id)
            except Exception:
                test_splits = []

            planned_events = context.events_for(source, activity.date)
            planned_hrefs = {
                event.id: f"../event/{event_filename(event.id)}"
                for event in planned_events
                if event.id and event.type
            }
            inputs = session_activity_inputs(
                source,
                activity,
                context,
                intervals=intervals,
                laps=laps,
                test_splits=test_splits,
                planned_events=planned_events,
                planned_hrefs=planned_hrefs,
                review_hrefs={
                    item.id: "../../health.html"
                    for item in open_review
                    if item.activity_id == activity.id
                },
            )
            fingerprint = fragment_fingerprint(inputs)
            report_html = (
                cache.get(activity.id, fingerprint)
                if cache is not None and not rebuild
                else None
            )

            if report_html is not None:
                cache_hits += 1
            else:
                cache_misses += 1
                report = "\n".join(
                    session_activity_lines_from_inputs(inputs)
                )
                report_html = collapse_tables(
                    markdown_to_html(report, demote=1),
                    prefix=f"activity-{activity_filename(activity.id)}",
                )

                if cache is not None:
                    cache.put(activity.id, fingerprint, report_html)

            detail_pages[
                f"activity/{activity_filename(activity.id)}"
            ] = activity_page(
                generated_at=generated_at,
                health=health,
                demo_label=demo_label,
                include_review=include_review,
                activity=activity,
                report_html=report_html,
            )

        if cache is not None:
            cache.prune(detail_activities.keys())
    finally:
        if cache is not None:
            fragments = cache.count()
            cache.close()

            if cache_stats is not None:
                cache_stats.update({
                    "hits": cache_hits,
                    "misses": cache_misses,
                    "fragments": fragments,
                    "size_bytes": cache.size_bytes(),
                })

    mark("activity pages", phase)

    page_events = {
        event.id: event
        for event in plan_events
        if event.id
    }

    for day_events in context.day_events.values():
        for event in day_events:
            if event.id and event.type:
                page_events.setdefault(event.id, event)

    event_pages = {}

    for event in page_events.values():
        matched = planned_matches.get(event.id)
        event_pages[f"event/{event_filename(event.id)}"] = event_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            event=event,
            report_html=markdown_to_html(
                "\n".join(
                    format_event(
                        event,
                        matched=matched,
                        matched_href=(
                            f"../{activity_href(matched.id)}"
                            if matched is not None
                            else None
                        ),
                    )
                ),
                demote=1,
            ),
        )

    race_pages = {}

    for activity_id in performance_section.race_ids:
        race_pages[f"race/{activity_filename(activity_id)}"] = race_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            report_html=markdown_to_html(
                race_report(
                    activity_id,
                    source,
                    include_review=include_review,
                    today=today,
                ),
                demote=1,
            ),
        )

    build_pages = {
        card.href: build_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            build=card,
        )
        for card in builds_section.cards
    }

    gear_pages = {
        f"gear/{item.filename}": gear_item_page(
            generated_at=generated_at,
            health=health,
            demo_label=demo_label,
            include_review=include_review,
            item=item,
        )
        for item in gear_section.items
    }

    target = resolve_output_dir(output)
    _write_site(
        target,
        pages
        | detail_pages
        | race_pages
        | event_pages
        | gear_pages
        | build_pages,
    )
    mark("pages", phase)

    return target


def format_build_timing(
    timings: dict[str, float],
    query_counts,
    cache_stats: dict[str, int] | None = None,
) -> str:
    """Render the per-phase timing and cache-miss summary."""
    lines = ["", "Dashboard timing:"]

    for name, seconds in timings.items():
        lines.append(f"- {name}: {seconds:.2f}s")

    lines.append(f"- total: {sum(timings.values()):.2f}s")
    counts = ", ".join(
        f"{name}={count}"
        for name, count in sorted(query_counts.items())
    )
    lines.append(f"- query misses: {counts or 'none'}")

    if cache_stats is not None:
        if cache_stats.get("disabled"):
            lines.append("- fragment cache: disabled")
        else:
            size_kib = cache_stats.get("size_bytes", 0) / 1024
            lines.append(
                "- fragment cache: "
                f"{cache_stats.get('hits', 0)} hits, "
                f"{cache_stats.get('misses', 0)} misses, "
                f"{cache_stats.get('fragments', 0)} fragments, "
                f"{size_kib:.0f} KiB"
            )

    return "\n".join(lines)


def _check_target(target: Path) -> None:
    if target.resolve() in {
        Path.cwd().resolve(),
        Path.home().resolve(),
    }:
        raise ValueError(
            "refusing to replace the current or home directory"
        )

    if target.exists() and not target.is_dir():
        raise ValueError(f"{target} exists and is not a directory")

    if target.exists() and not (target / MARKER).exists():
        if any(target.iterdir()):
            raise ValueError(
                f"{target} is not empty and is not a dashboard directory; "
                "remove it or choose another output"
            )


def _write_site(target: Path, pages: dict[str, str]) -> None:
    _check_target(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(
        tempfile.mkdtemp(
            prefix=f".{target.name}-",
            dir=target.parent,
        )
    )
    backup = target.with_name(f".{target.name}.old")
    moved = False

    try:
        (temporary / "activity").mkdir()
        (temporary / MARKER).write_text(
            "hobbyjogging static dashboard\n",
            encoding="utf-8",
        )
        (temporary / "plotly.min.js").write_text(
            plotly_js(),
            encoding="utf-8",
        )

        for relative, content in pages.items():
            path = temporary / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

        if target.exists():
            if backup.exists():
                shutil.rmtree(backup)
            target.rename(backup)
            moved = True

        temporary.rename(target)

        if moved and backup.exists():
            shutil.rmtree(backup)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)

        if moved and backup.exists() and not target.exists():
            backup.rename(target)

        raise
