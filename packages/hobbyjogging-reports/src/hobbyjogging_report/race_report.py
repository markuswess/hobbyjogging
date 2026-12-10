"""Race results report and single-race execution report."""

from __future__ import annotations

from datetime import date, timedelta

from hobbyjogging_core.datasource import DataSource

from .analysis import (
    EXECUTION_PACING_CLOSE,
    TRAIL_BUCKET,
    bucket_label,
    equivalent_times,
    fit_riegel,
    half_split,
    official_by_activity,
    normalized_zone_times,
    official_pair,
    pace_s_per_km,
    personal_bests,
    race_vdot,
    race_prediction,
    race_results,
    riegel_reference,
    upcoming_races,
)
from .command_support import activity_start, resting_hr_lookup
from .execution import execution_adjusted_times
from .format import (
    activity_display_name,
    fmt_clock,
    format_pace,
    format_place,
    format_vdot,
    table_text,
)
from .prediction_table import prediction_rows, upcoming_prediction
from .review import exclude_review, review_note
from .sessions import (
    SessionRenderContext,
    select_session,
    session_activity_lines,
)


VDOT_BUCKETS = frozenset({"5k", "10k", "HM", "M"})


def _pace(value: float | None) -> str:
    return "-" if value is None else f"{format_pace(value)}/km"


def _pb_vdot(result) -> str:
    """PB VDOT for a standard road bucket; Trail and Other stay blank."""
    if result.bucket not in VDOT_BUCKETS:
        return "-"
    return format_vdot(race_vdot(result.distance_m, result.time_s))


def _distance(distance_m: float | None) -> str:
    return "-" if not distance_m else f"{distance_m / 1000:.2f} km"


def _load(value: float | None) -> str:
    return "-" if value is None else f"{value:.0f}"


def _measured(value: str, *, official: bool) -> str:
    """Italicise a measured value; an official value stays plain."""
    return value if official else f"*{value}*"


def _prediction_lines(
    prediction,
    pb_by_bucket,
    *,
    adjusted: bool = False,
) -> list[str]:
    """Markdown for one actual or execution-adjusted prediction block."""
    heading = (
        "## Race prediction (execution-adjusted)"
        if adjusted
        else "## Race prediction"
    )
    lines = [
        "",
        heading,
        "",
        f"`time = 10k anchor * (distance / 10k)^"
        f"{prediction.exponent:.3f}` from {prediction.races} "
        "prior road races; current potential, not expected pacing.",
        f"- Exponent: {prediction.exponent:.3f} "
        f"({prediction.tau_days}-day kernel)",
        f"- 10k anchor: {fmt_clock(prediction.anchor_10k_s)} "
        f"(range {fmt_clock(prediction.best_10k_s)}"
        f"–{fmt_clock(prediction.last_10k_s)})",
        "- Trail, ultra, relay and hill races are excluded; "
        "unknown elevation is kept.",
    ]

    if adjusted:
        lines.append(
            "- Execution-adjusted HM/M history: "
            f"{EXECUTION_PACING_CLOSE:.0%} positive half-split closure, "
            "GAP or half-weight gain, 0.27%/°C above 15 °C; 5k/10k actual."
        )

    lines.extend(
        [
            "",
            "| Distance | Predicted | Pace | Range | PB | "
            "VDOT (pred / PB) |",
            "|---|---:|---:|---|---:|---:|",
        ]
    )

    for row in prediction_rows(prediction, list(pb_by_bucket.values())):
        if row.time_target:
            distance = f"{row.distance_km:.1f} km"
            band = (
                f"{row.range_km[0]:.1f}–{row.range_km[1]:.1f} km"
            )
        else:
            distance = row.label
            band = f"{fmt_clock(row.range_s[0])}–{fmt_clock(row.range_s[1])}"

        lines.append(
            f"| {distance} | {fmt_clock(row.predicted_s)} | "
            f"{_pace(row.predicted_s / row.distance_km)} | {band} | "
            f"{'-' if row.pb_s is None else fmt_clock(row.pb_s)} | "
            f"{format_vdot(row.predicted_vdot)} / "
            f"{format_vdot(row.pb_vdot)} |"
        )

    return lines


def races_report(
    source: DataSource,
    *,
    bucket: str | None = None,
    start: date | None = None,
    end: date | None = None,
    limit: int | None = None,
    today: date | None = None,
    include_review: bool = False,
    future_days: int = 180,
    execution_adjusted: bool = False,
) -> str:
    """Render race results, PBs, upcoming races, and a race prediction.

    The trial race model uses every prior road race, even when the tables are
    filtered; ``end`` also freezes the model and the PB comparison at that
    date. Without enough history the incumbent Riegel estimate is used.
    ``bucket``, ``start``/``end`` and ``limit`` scope the results and PB
    tables. A date filter also scopes the upcoming list, because it is an
    explicit range; bucket and limit never do.
    """
    today = today or date.today()
    activities, excluded = exclude_review(
        source.activities(activity_start(source, today), today),
        include_review=include_review,
    )
    all_results = race_results(
        activities,
        official_by_activity(source.race_results()),
    )
    results = [
        result
        for result in all_results
        if (bucket is None or result.bucket == bucket)
        and (start is None or result.activity.date >= start)
        and (end is None or result.activity.date <= end)
    ]
    shown = results if limit is None else results[:limit]

    adjusted_times = (
        execution_adjusted_times(source, all_results)
        if execution_adjusted and bucket != TRAIL_BUCKET
        else None
    )
    prediction = (
        race_prediction(
            all_results,
            as_of=end + timedelta(days=1) if end is not None else None,
        )
        if bucket != TRAIL_BUCKET
        else None
    )
    adjusted_prediction = (
        race_prediction(
            all_results,
            as_of=end + timedelta(days=1) if end is not None else None,
            adjusted_times=adjusted_times,
        )
        if adjusted_times
        else None
    )
    fit = fit_riegel(results) if prediction is None else None
    predictions = (
        equivalent_times(results, fit)
        if prediction is None
        else []
    )
    upcoming = upcoming_races(
        source.events(today, today + timedelta(days=future_days)),
        today,
        days=future_days,
    )

    if start is not None or end is not None:
        upcoming = [
            event
            for event in upcoming
            if (start is None or event.date >= start)
            and (end is None or event.date <= end)
        ]

    lines = ["# Races", f"Through {today}"]
    filters = []

    if bucket is not None:
        filters.append(f"bucket {bucket}")
    if start is not None and end is not None:
        filters.append(f"{start} → {end}")
    elif start is not None:
        filters.append(f"from {start}")
    elif end is not None:
        filters.append(f"through {end}")
    if limit is not None:
        filters.append(f"latest {limit}")

    if filters:
        lines.append(f"Filter: {' · '.join(filters)}")

    note = review_note(excluded)
    if note:
        lines.append(f"\n> {note}")

    if not results and not upcoming:
        lines.extend(["", "- No races found"])
        return "\n".join(lines)

    if upcoming:
        lines.extend([
            "",
            "## Upcoming",
            "",
            "| Date | Days | Race | Distance | Prediction | Pace | Load |",
            "|---|---:|---|---:|---:|---:|---:|",
        ])
        for event in upcoming:
            predicted = upcoming_prediction(
                event,
                prediction,
                fit,
                results,
            )
            km = (event.distance_m or 0) / 1000.0
            prediction_cell = (
                "-" if predicted is None else fmt_clock(predicted)
            )
            pace_cell = (
                _pace(predicted / km)
                if predicted is not None and km
                else "-"
            )
            lines.append(
                f"| {event.date} | {(event.date - today).days} | "
                f"{table_text(event.name) or '-'} | "
                f"{_distance(event.distance_m)} | "
                f"{prediction_cell} | {pace_cell} | "
                f"{_load(event.training_load)} |"
            )

    if results:
        lines.extend([
            "",
            "## Results",
            "",
            "| Date | Session | Race | Bucket | Distance | Time | Pace | "
            "Place | AG |",
            "|---|---|---|---|---:|---:|---:|---:|---:|",
        ])
        for result in shown:
            activity = result.activity
            official = result.official_used
            overall = format_place(
                result.place_overall,
                result.participants_overall,
            )
            ageclass = format_place(
                result.place_ageclass,
                result.participants_ageclass,
            )
            lines.append(
                f"| {activity.date} | "
                f"{table_text(activity_display_name(activity))} | "
                f"{table_text(result.official_name) or '-'} | "
                f"{result.bucket} | "
                f"{_measured(_distance(result.distance_m), official=official)} | "
                f"{_measured(fmt_clock(result.time_s), official=official)} | "
                f"{_pace(result.pace_s_per_km)} | "
                f"{overall} | {ageclass} |"
            )

        if any(not result.official_used for result in shown):
            lines.extend([
                "",
                "Values in italics are measured, not official; the rest use "
                "the official race result.",
            ])

        if len(shown) < len(results):
            lines.extend([
                "",
                f"Showing the latest {len(shown)} of "
                f"{len(results)} matching races.",
            ])

        groups = personal_bests(results)
        lines.extend([
            "",
            "## Personal bests",
            "",
            "| Bucket | Date | Session | Race | Distance | Time | Pace | "
            "VDOT |",
            "|---|---|---|---|---:|---:|---:|---:|",
        ])
        for result in groups:
            official = result.official_used
            lines.append(
                f"| {bucket_label(result.bucket)} | "
                f"{result.activity.date} | "
                f"{table_text(activity_display_name(result.activity))} | "
                f"{table_text(result.official_name) or '-'} | "
                f"{_measured(_distance(result.distance_m), official=official)} | "
                f"{_measured(fmt_clock(result.time_s), official=official)} | "
                f"{_pace(result.pace_s_per_km)} | {_pb_vdot(result)} |"
            )

        if any(not result.official_used for result in groups):
            lines.extend([
                "",
                "Values in italics are measured, not official.",
            ])
    else:
        lines.extend([
            "",
            "## Results",
            "",
            "- No race results found.",
        ])

    if prediction is not None or adjusted_prediction is not None:
        pb_results = [
            result
            for result in all_results
            if end is None or result.activity.date <= end
        ]
        pb_by_bucket = {
            result.bucket: result
            for result in personal_bests(pb_results)
        }

        if prediction is not None:
            lines.extend(_prediction_lines(prediction, pb_by_bucket))

        if adjusted_prediction is not None:
            lines.extend(
                _prediction_lines(
                    adjusted_prediction,
                    pb_by_bucket,
                    adjusted=True,
                )
            )

        lines.extend(
            [
                "",
                "The range is the best-to-last 10k equivalent scaled to "
                "each distance; the point is its geometric midpoint. "
                + (
                    "The Performance tab shows both the actual and "
                    "execution-adjusted predictions."
                    if adjusted_prediction is not None
                    else "The Performance tab uses the same actual model."
                ),
            ]
        )

    if fit is not None:
        lines.extend([
            "",
            "## Riegel estimate",
            "",
            (
                f"`time = a * distance^{fit.exponent:.2f}` over "
                f"{fit.points} road races (R² = {fit.r2:.2f})."
            ),
            "Trail results are excluded from the fit and the predictions.",
        ])
        reference = riegel_reference(results)

        if reference is not None:
            lines.extend([
                "",
                f"Predictions are anchored to the {reference.bucket} on "
                f"{reference.activity.date}.",
            ])

    if predictions:
        lines.extend([
            "",
            "| Distance | Predicted | Pace | PB | PB pace |",
            "|---|---:|---:|---:|---:|",
        ])
        for row in predictions:
            lines.append(
                f"| {row.label} | {fmt_clock(row.predicted_s)} | "
                f"{_pace(row.predicted_pace_s_per_km)} | "
                f"{'-' if row.pb_s is None else fmt_clock(row.pb_s)} | "
                f"{_pace(row.pb_pace_s_per_km)} |"
            )

        lines.extend([
            "",
            "PB paces use the official distance where a race result provides "
            "one, otherwise the measured activity distance.",
        ])

    return "\n".join(lines)


def _event_match(source: DataSource, activity) -> list:
    events = source.events(activity.date, activity.date)

    return [
        event
        for event in events
        if "race" in set(event.workout_methods)
        | set(event.workout_targets)
    ]


def _zone_rows(activity, events, zone_config=None) -> list[str]:
    if not events:
        return []

    event = events[0]
    planned = {
        zone.zone_label: zone.seconds
        for zone in event.zone_times
    }

    if not planned:
        return []

    actual_kind = "hr" if event.zone_kind == "hr" else "pace"
    actual_times = normalized_zone_times(
        activity,
        len(planned),
        kind=actual_kind,
        zone_config=zone_config,
    )

    if not any(actual_times):
        return []
    lines = [
        "\n### Planned vs actual zones",
        "",
        "| Zone | Planned | Actual | Delta |",
        "|---|---:|---:|---:|",
    ]

    for index, seconds in enumerate(actual_times, start=1):
        label = f"Z{index}"
        planned_s = planned.get(label, 0.0)
        delta = seconds - planned_s
        lines.append(
            f"| {label} | {fmt_clock(planned_s)} | {fmt_clock(seconds)} | "
            f"{'+' if delta >= 0 else '-'}{fmt_clock(abs(delta))} |"
        )

    return lines


def _plan_lines(activity, events) -> list[str]:
    if not events:
        return []

    event = events[0]
    lines = ["\n### Plan"]
    if event.duration_s:
        delta = activity.duration_s - event.duration_s
        lines.append(
            f"- Duration: planned {fmt_clock(event.duration_s)}, "
            f"actual {fmt_clock(activity.duration_s)} "
            f"({'+' if delta >= 0 else '-'}{fmt_clock(abs(delta))})"
        )
    if event.distance_m:
        delta = (activity.distance_m or 0) - event.distance_m
        lines.append(
            f"- Distance: planned {_distance(event.distance_m)}, "
            f"actual {_distance(activity.distance_m)} "
            f"({'+' if delta >= 0 else '-'}"
            f"{abs(delta) / 1000:.2f} km)"
        )

    return lines


def race_report(
    selector,
    source: DataSource,
    *,
    include_review: bool = False,
    today: date | None = None,
) -> str:
    """Render one race, including splits, plan delta, and zone execution."""
    day, activities, excluded = select_session(
        source,
        selector,
        include_review=include_review,
        today=today,
    )
    activity = next(
        (activity for activity in activities if activity.id == selector),
        None,
    )

    if activity is None or "race" not in set(activity.workout_methods) | set(
        activity.workout_targets
    ):
        return f"# Race\n\n- No race found for `{selector}`"

    intervals = source.activity_intervals(activity.id)
    laps = source.activity_laps(activity.id)
    events = _event_match(source, activity)
    review_items = [
        item
        for item in source.review_items(status="open")
        if item.activity_id == activity.id
    ]
    official = next(
        (
            result
            for result in source.race_results()
            if result.activity_id == activity.id
        ),
        None,
    )

    lines = [f"# Race {activity.date}"]

    if official is not None and official.name and official.name != activity.name:
        lines.append(f"- Race: {official.name}")

    if official_pair(official):
        time_s = official.official_time_s or activity.duration_s
        distance_m = official.official_distance_m or (activity.distance_m or 0)
        time_note = (
            " (official)"
            if abs(time_s - activity.duration_s) < 1
            else f" (official; measured {fmt_clock(activity.duration_s)})"
        )
        distance_note = (
            " (official)"
            if abs(distance_m - (activity.distance_m or 0)) < 10
            else f" (official; measured {_distance(activity.distance_m)})"
        )
        lines.extend([
            f"- Time: {fmt_clock(time_s)}{time_note}",
            f"- Distance: {_distance(distance_m)}{distance_note}",
            f"- Pace: {_pace(pace_s_per_km(time_s, distance_m))}",
        ])
    else:
        lines.extend([
            f"- Time: {fmt_clock(activity.duration_s)} (measured)",
            f"- Distance: {_distance(activity.distance_m)} (measured)",
            f"- Pace: {_pace(pace_s_per_km(activity.duration_s, activity.distance_m))}",
        ])

    if official is not None:
        overall = format_place(
            official.place_total,
            official.participants_total,
        )
        ageclass = format_place(
            official.place_ageclass,
            official.participants_ageclass,
        )

        if overall != "-":
            lines.append(f"- Place: {overall} overall")
        if ageclass != "-":
            lines.append(f"- Age group: {ageclass}")

    note = review_note(excluded)
    if note:
        lines.append(f"\n> {note}")

    baseline = resting_hr_lookup(
        source,
        day or activity.date,
        day or activity.date,
        backfill=True,
    )
    context = SessionRenderContext(
        baseline=baseline,
        open_review=review_items,
        devices={device.id: device for device in source.devices()},
    )
    lines.extend(
        session_activity_lines(
            source,
            activity,
            context,
            intervals=intervals,
            laps=laps,
            test_splits=source.activity_test_splits(activity.id),
            planned_events=events,
        )
    )

    split = half_split(laps)
    if split is not None:
        lines.append("\n### Race execution")
        lines.append(
            f"- First half: {_pace(split.first_pace_s_per_km)}; "
            f"second half: {_pace(split.second_pace_s_per_km)}"
        )
        delta = split.delta_s_per_km
        if delta is not None:
            lines.append(
                "- Split: "
                + ("negative" if delta < 0 else "positive")
                + f" ({'+' if delta >= 0 else '-'}"
                f"{format_pace(abs(delta))}/km)"
            )

    lines.extend(_plan_lines(activity, events))
    lines.extend(_zone_rows(activity, events, source.zone_config))

    return "\n".join(lines)
