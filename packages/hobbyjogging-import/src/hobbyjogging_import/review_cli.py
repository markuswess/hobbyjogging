"""Review workflow CLI: list, inspect, and resolve import review items."""

from __future__ import annotations

import json

from hobbyjogging_core import TrainingWriter, open_database
from .causes import (
    UNCLASSIFIED,
    annotate_conflicts,
    cause_counts,
    item_cause,
    resolve_by_cause,
)
from .links import garmin_url, intervals_url
from .quality import (
    CONFLICT,
    MANUAL_FLAG,
    prune_field_conflicts,
    record_manual_flag,
)
from .scan import scan_quality
from .select import SelectionError, resolve_activity


def run_review(args, parser) -> int:
    action = args.review_action

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        writer = TrainingWriter(connection)

        if action == "exclude":
            return _run_exclude(args, writer, parser)
        if action == "restore":
            return _run_restore(args, writer, parser)
        if action == "edit":
            return _run_edit(args, writer, parser)
        if action == "triage":
            return _run_triage(args, writer, parser)
        if action == "list":
            return _run_list(args, writer)
        if action == "show":
            return _run_show(args, writer, parser)
        if action == "resolve":
            return _run_resolve(args, writer, parser)
        if action == "ignore":
            return _run_ignore(args, writer, parser)
        if action == "reopen":
            return _run_reopen(args, writer, parser)
        if action == "flag":
            return _run_flag(args, writer, parser)
        if action == "scan":
            return _run_scan(args, writer, parser)
        if action == "prune":
            return _run_prune(args, writer)
        if action == "causes":
            return _run_causes(args, writer)
        if action == "classify":
            return _run_classify(args, writer, parser)

        parser.error(f"unknown review action: {action}")
    finally:
        connection.close()


def _run_scan(args, writer: TrainingWriter, parser) -> int:
    """Apply the canonical quality rule set to existing activities."""

    def on_finding(row, finding) -> None:
        print(f"finding {finding.rule}: {row['id']} — {finding.detail}")

    try:
        summary = scan_quality(
            writer,
            activity_id=(
                _activity_id(writer, args.activity, parser)
                if args.activity is not None
                else None
            ),
            dry_run=args.dry_run,
            prune=args.prune,
            on_finding=on_finding,
        )
    except ValueError as exc:
        parser.error(str(exc))

    if args.dry_run:
        text = f"Scan dry run: {summary.findings} finding(s)"
    else:
        text = (
            f"Scan: {summary.findings} finding(s), "
            f"{summary.recorded} new review item(s)"
        )

    if args.prune:
        resolved = "would resolve" if args.dry_run else "pruned"
        text += (
            f"; prune: {summary.pruned} {resolved}, "
            f"{summary.kept} kept, {summary.checked} checked"
        )

    print(text)
    return 0


def _run_prune(args, writer: TrainingWriter) -> int:
    """Resolve field conflicts whose recorded values now agree."""
    summary = prune_field_conflicts(writer, dry_run=args.dry_run)
    label = "Prune dry run" if args.dry_run else "Prune"
    print(
        f"{label}: {summary.resolved} resolved, "
        f"{summary.kept} kept, {summary.checked} checked"
    )
    return 0


def _run_causes(args, writer: TrainingWriter) -> int:
    """Summarize open field conflicts by cause."""
    summaries = cause_counts(writer, status=args.status)

    if not summaries:
        print(f"No {args.status} field conflicts.")
        return 0

    for entry in summaries:
        fields = ", ".join(
            f"{name} {count}"
            for name, count in sorted(
                entry.fields.items(),
                key=lambda pair: (-pair[1], pair[0]),
            )
        )
        action = (
            "resolve --cause"
            if entry.resolvable
            else "triage per activity"
        )
        print(
            f"{entry.cause:<20} {entry.count:>4}  "
            f"{entry.severity:<4}  {entry.label:<18} "
            f"{fields}  ({action})"
        )

    total = sum(entry.count for entry in summaries)
    print(f"\n{total} {args.status} field conflict(s)")

    unclassified = sum(
        entry.count
        for entry in summaries
        if entry.cause == UNCLASSIFIED
    )
    if unclassified:
        print(
            f"{unclassified} unclassified: run "
            "`review classify` to annotate them"
        )

    return 0


def _run_classify(args, writer: TrainingWriter, parser) -> int:
    """Backfill causes onto existing field-conflict review items."""
    if args.activity is not None and writer.connection.execute(
        "SELECT 1 FROM activities WHERE id = ?",
        (args.activity,),
    ).fetchone() is None:
        parser.error(f"unknown activity: {args.activity}")

    summary = annotate_conflicts(
        writer,
        activity_id=args.activity,
        dry_run=args.dry_run,
    )
    label = "Classify dry run" if args.dry_run else "Classify"
    print(
        f"{label}: {summary.updated} updated, "
        f"{summary.unchanged} unchanged, {summary.checked} checked"
    )
    return 0


def _run_list(args, writer: TrainingWriter) -> int:
    items = writer.review_items(
        status=args.status,
        category=args.category,
    )

    if args.cause is not None:
        items = [
            item
            for item in items
            if item["category"] == CONFLICT
            and (item_cause(item) or UNCLASSIFIED) == args.cause
        ]

    if args.limit is not None:
        items = items[: args.limit]

    if not items:
        print(f"No {args.status} review items.")
        return 0

    for item in items:
        print(_format_summary_line(item))

    print(f"\n{len(items)} {args.status} review item(s)")
    return 0


def _run_show(args, writer: TrainingWriter, parser) -> int:
    item = writer.review_item(args.id)

    if item is None:
        parser.error(f"unknown review item: {args.id}")

    print(_format_summary_line(item))
    print(f"status: {item['status']}")
    print(f"activity: {item['activity_id'] or '-'}")
    print(f"source record: {item['source_record_id'] or '-'}")
    print(f"import run: {item['import_run_id'] or '-'}")
    print(f"fingerprint: {item['fingerprint'][:16]}...")
    print(f"reported: {item['reported_at']}")
    if item["resolved_at"]:
        print(f"resolved: {item['resolved_at']} ({item['resolved_note']})")

    links = [
        ("Intervals", intervals_url(writer.connection, item)),
        ("Garmin", garmin_url(writer.connection, item)),
    ]
    available = [(label, url) for label, url in links if url]
    if available:
        print("\nlinks:")
        for label, url in available:
            print(f"  {label}: {url}")

    print("\ndetail:")
    print(f"  {item['detail']}")

    context = json.loads(item["context_json"] or "{}")
    if context:
        print("context:")
        print(json.dumps(context, indent=2, ensure_ascii=False))

    return 0


def _run_resolve(args, writer: TrainingWriter, parser) -> int:
    if args.id is None:
        if args.cause is None:
            parser.error("review resolve needs an item id or --cause")
        if args.activity is not None:
            parser.error("--activity requires a review item id")

        try:
            summary = resolve_by_cause(
                writer,
                args.cause,
                dry_run=args.dry_run,
                note=args.note,
            )
        except ValueError as exc:
            parser.error(str(exc))

        if args.dry_run:
            print(
                f"Resolve dry run ({args.cause}): "
                f"{summary.resolved} item(s) would be resolved"
            )
        else:
            print(
                f"Resolved {summary.resolved} field conflict(s) "
                f"with cause {args.cause}"
            )
        return 0

    if args.cause is not None or args.dry_run:
        parser.error(
            "--cause and --dry-run are bulk options; omit the item id"
        )

    if writer.review_item(args.id) is None:
        parser.error(f"unknown review item: {args.id}")

    if args.activity is not None:
        activity_id = _activity_id(writer, args.activity, parser)
        try:
            writer.resolve_review_match(args.id, activity_id, note=args.note)
            connection = writer.connection
            connection.commit()
            print(f"Resolved #{args.id}: linked to {activity_id}")
            print(
                "Re-run the matching importer over the record "
                "(e.g. hobbyjogging-import fit <file>) to apply the record's "
                "field values to the chosen activity."
            )
        except ValueError as exc:
            parser.error(str(exc))
    else:
        writer.set_review_status(args.id, "resolved", note=args.note)
        writer.connection.commit()
        print(f"Resolved #{args.id}")

    return 0


def _run_ignore(args, writer: TrainingWriter, parser) -> int:
    if writer.review_item(args.id) is None:
        parser.error(f"unknown review item: {args.id}")

    writer.set_review_status(args.id, "ignored", note=args.note)
    writer.connection.commit()
    print(f"Ignored #{args.id}")
    return 0


def _run_reopen(args, writer: TrainingWriter, parser) -> int:
    from .actions import reopen_item

    item = writer.review_item(args.id)
    if item is None:
        parser.error(f"unknown review item: {args.id}")

    try:
        reopen_item(
            writer,
            item,
            note=args.note or "review: reopened",
        )
    except ValueError as exc:
        parser.error(str(exc))

    writer.connection.commit()
    print(f"Reopened #{args.id}")
    return 0


def _run_flag(args, writer: TrainingWriter, parser) -> int:
    detail = args.note or "manually flagged"
    activity_id = _activity_id(writer, args.activity_id, parser)
    created = record_manual_flag(
        writer,
        activity_id=activity_id,
        category=args.category,
        detail=detail,
        severity=args.severity,
    )
    writer.connection.commit()

    if created:
        print(f"Flagged {args.category}: {activity_id}")
    else:
        print(f"Already flagged ({args.category}): {activity_id}")

    return 0


def _run_exclude(args, writer: TrainingWriter, parser) -> int:
    activity_id = _activity_id(writer, args.activity, parser)
    resolved = writer.exclude_activity(activity_id, resolve_note=args.note)
    writer.connection.commit()
    print(f"Excluded {activity_id}")
    print(f"Review items resolved: {resolved}")
    return 0


def _run_edit(args, writer: TrainingWriter, parser) -> int:
    """Apply one or more manual field edits and re-run quality rules."""
    from .editing import apply_manual_edit
    from .values import parse_distance_m, parse_duration_s, parse_sport

    activity_id = _activity_id(writer, args.activity, parser)

    planned = []
    for text, field, parse in (
        (args.duration, "duration_s", parse_duration_s),
        (args.distance, "distance_m", parse_distance_m),
        (args.sport, "sport", parse_sport),
    ):
        if text is None:
            continue
        try:
            value = parse(text)
        except ValueError as exc:
            parser.error(str(exc))
        planned.append((field, value))

    if not planned:
        parser.error(
            "nothing to edit: use --duration, --distance, or --sport"
        )

    if args.item is not None and writer.review_item(args.item) is None:
        parser.error(f"unknown review item: {args.item}")

    try:
        for field, value in planned:
            try:
                application = apply_manual_edit(
                    writer,
                    activity_id=activity_id,
                    field=field,
                    value=value,
                    resolve_item_id=args.item,
                    note=args.note,
                    source="review-edit",
                )
            except ValueError as exc:
                writer.connection.rollback()
                parser.error(str(exc))

            print(application.describe())
            if args.item is not None:
                print(f"Resolved #{args.item}")
            if application.okay:
                print("quality: ok")
            else:
                print(
                    "quality: still flagged — "
                    f"{application.describe_findings()}"
                )
    finally:
        writer.connection.commit()

    return 0


def _run_restore(args, writer: TrainingWriter, parser) -> int:
    activity_id = _activity_id(
        writer, args.activity, parser, include_excluded=True
    )
    writer.restore_activity(activity_id)
    writer.connection.commit()
    print(f"Restored {activity_id} (review items stay resolved)")
    return 0


def _run_triage(args, writer: TrainingWriter, parser) -> int:
    """Interactive walk over open review items."""
    from .triage import TriageRunner

    activity_id = (
        _activity_id(writer, args.activity_id, parser)
        if args.activity_id is not None
        else None
    )
    runner = TriageRunner(writer)
    runner.run(
        limit=args.limit,
        category=args.category,
        severity=args.severity,
        activity_id=activity_id,
        cause=args.cause,
    )
    return 0


def _activity_id(
    writer: TrainingWriter,
    selector,
    parser,
    *,
    include_excluded: bool = False,
) -> str:
    try:
        return resolve_activity(
            writer.connection,
            selector,
            include_excluded=include_excluded,
        )
    except SelectionError as exc:
        parser.error(str(exc))


def _format_summary_line(item) -> str:
    record = ""
    if item["record_source"]:
        external = item["external_id"] or ""
        record = f" [{item['record_source']} {external[:32]}]"

    excluded = " [excluded]" if item["activity_excluded_at"] else ""
    cause = item_cause(item)
    suffix = f" [{cause}]" if cause else ""

    if item["local_date"]:
        name = item["activity_name"] or item["sport"] or ""
        return (
            f"#{item['id']} {item['severity']:<4} "
            f"{item['category']}/{item['status']}  "
            f"{item['local_date']}{record}  {name}{excluded}  "
            f"({item['detail'][:64]}){suffix}"
        )

    return (
        f"#{item['id']} {item['severity']:<4} "
        f"{item['category']}/{item['status']}  "
        f"{record}{excluded}  ({item['detail'][:64]}){suffix}"
    )
