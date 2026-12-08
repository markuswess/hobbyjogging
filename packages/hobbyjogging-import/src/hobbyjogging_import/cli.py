"""Command-line interface for hobbyjogging imports."""

from __future__ import annotations

import argparse
import json
from datetime import date, timedelta
from pathlib import Path

from hobbyjogging_core import default_database_path, open_database
from hobbyjogging_core.sources_config import load_sources

from .config import (
    default_fit_dir,
    default_garmin_dir,
    resolve_fit_path,
)
from .fit import fit_file_to_dict, format_fit_file, parse_fit_file
from .fit_import import FitImportAction, FitImporter, FitImportSummary
from .garmin import GarminFetcher, GarminFetchSummary
from .garmin_wellness import (
    GarminWellnessImporter,
    format_wellness_summary,
)
from .intervals import EventSyncSummary, IntervalsImporter
from .ods import OdsError, read_sheets
from .parsers import build_parser
from .review_cli import run_review
from .runalyze import (
    RunalyzeClient,
    RunalyzeRateLimitError,
    format_inventory,
    run_inventory,
)
from .runalyze_gear import (
    RunalyzeGearImporter,
    format_gear_summary,
)
from .runalyze_import import RunalyzeEnricher, format_enrich_summary
from .runalyze_races import RunalyzeRaceImporter, format_race_summary
from .runalyze_types import audit_types, format_type_audit
from .runalyze_vo2max import (
    RunalyzeVo2maxImporter,
    format_vo2max_summary,
)
from .sheet_import import SheetImporter, format_sheet_summary
from .sources_report import format_sources, settings_report
from .strava_import import StravaCsvImporter, format_strava_summary
from .sync import format_sync_summary, run_sync


def _sources(parser: argparse.ArgumentParser):
    try:
        return load_sources()
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


def resolve_range(
    days: int,
    start: date | None = None,
    end: date | None = None,
    today: date | None = None,
) -> tuple[date, date]:
    if days < 0:
        raise ValueError("--days must be zero or greater")

    today = today or date.today()

    if start is not None and end is not None:
        if start > end:
            raise ValueError("--from must not be after --to")
        return start, end

    if start is not None:
        if start > today:
            raise ValueError("--from must not be after today")
        return start, today

    if end is not None:
        return end - timedelta(days=days), end

    return today - timedelta(days=days), today


def resolve_event_range(
    start: date | None,
    end: date | None,
    plan_days: int,
    today: date | None = None,
) -> tuple[date, date]:
    if plan_days < 0:
        raise ValueError("--plan-days must be zero or greater")

    today = today or date.today()
    start = start or today
    if end is None:
        end = max(start, today + timedelta(days=plan_days))
    if start > end:
        raise ValueError("--from must not be after --to")
    return start, end


def resolve_sync_range(
    days: int,
    since: date | None,
    today: date | None = None,
) -> tuple[date, date]:
    if days < 0:
        raise ValueError("--days must be zero or greater")

    today = today or date.today()
    start = since or today - timedelta(days=days)
    if start > today:
        raise ValueError("--since must not be after today")
    return start, today


def run_fit(args, parser: argparse.ArgumentParser) -> int:
    if args.inspect is not None:
        if args.paths:
            parser.error("--inspect accepts one file")
        return _run_fit_inspect(args, parser)

    if args.json:
        parser.error("--json requires --inspect")

    return _run_fit_import(args, parser)


def _run_fit_inspect(args, parser: argparse.ArgumentParser) -> int:
    path = resolve_fit_path(args.inspect)

    if not path.is_file():
        parser.error(f"FIT file not found: {path}")

    try:
        summary = parse_fit_file(path)
    except Exception as exc:
        raise SystemExit(f"could not parse {path}: {exc}") from exc

    if args.json:
        print(
            json.dumps(
                fit_file_to_dict(summary),
                indent=2,
                ensure_ascii=False,
            )
        )
    else:
        print(format_fit_file(summary))

    return 0


def _run_fit_import(args, parser: argparse.ArgumentParser) -> int:
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be greater than zero")

    if (
        args.start is not None
        and args.end is not None
        and args.start > args.end
    ):
        parser.error("--from must not be after --to")

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    paths = args.paths or [default_fit_dir()]

    try:
        importer = FitImporter(connection)
        summary = importer.import_paths(
            paths,
            recursive=args.recursive,
            start=args.start,
            end=args.end,
            limit=args.limit,
            dry_run=args.dry_run,
        )
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    finally:
        connection.close()

    _print_fit_summary(
        summary,
        args.database or default_database_path(),
        dry_run=args.dry_run,
    )
    return 0


def run_sheet(args, parser: argparse.ArgumentParser) -> int:
    if args.inspect is not None:
        return _run_sheet_inspect(args, parser)

    if not args.sheet_name:
        parser.error("--sheet is required (or use --inspect)")

    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be greater than zero")

    if args.start is not None and args.end is not None and args.start > args.end:
        parser.error("--from must not be after --to")

    path = args.path or Path("data/laufen.ods")
    if not path.is_file():
        parser.error(f"ODS file not found: {path}")

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        try:
            importer = SheetImporter(
                connection,
                timezone_name=args.timezone,
            )
            summary = importer.import_sheet(
                path,
                args.sheet_name,
                start=args.start,
                end=args.end,
                limit=args.limit,
                dry_run=args.dry_run,
            )
        except (ValueError, OdsError) as exc:
            raise SystemExit(str(exc)) from exc
    finally:
        connection.close()

    print(
        format_sheet_summary(
            summary,
            args.database or default_database_path(),
        )
    )
    return 0


def _run_sheet_inspect(args, parser: argparse.ArgumentParser) -> int:
    path = args.inspect
    if not path.is_file():
        parser.error(f"ODS file not found: {path}")

    try:
        sheets = read_sheets(path)
    except OdsError as exc:
        raise SystemExit(str(exc)) from exc

    for sheet in sheets:
        print(f"{sheet.name}: {len(sheet.rows)} rows")
        for row in sheet.rows[:3]:
            values = [str(value) for value in row if value is not None]
            if values:
                print("  " + " | ".join(values))

    return 0


def run_sources(args, parser: argparse.ArgumentParser) -> int:
    try:
        config = load_sources(args.config)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(format_sources(config))
    return 0


def run_settings(args, parser: argparse.ArgumentParser) -> int:
    try:
        config = load_sources(args.config)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(settings_report(config), end="")
    return 0


def run_strava(args, parser: argparse.ArgumentParser) -> int:
    path = args.path
    if path is None:
        parser.error("a Strava export ZIP or directory is required")
    if not path.exists():
        parser.error(f"Strava export not found: {path}")
    if args.start is not None and args.end is not None and args.start > args.end:
        parser.error("--from must not be after --to")

    config = _sources(parser)
    policy = config.policy("strava")
    if not policy.enabled:
        parser.error("strava is disabled in sources.toml")

    create = policy.create
    if getattr(args, "create", False):
        create = "create"
    elif getattr(args, "no_create", False):
        create = "ignore"

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        try:
            summary = StravaCsvImporter(
                connection,
                create=create,
                title=policy.title,
                description=policy.description,
            ).import_export(
                path,
                dry_run=args.dry_run,
                distance_unit=args.distance_unit,
                date_zone=args.date_zone,
                timezone=args.timezone,
                start=args.start,
                end=args.end,
            )
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
    finally:
        connection.close()

    print(format_strava_summary(summary, str(path)))
    return 0


def run_runalyze(args, parser: argparse.ArgumentParser) -> int:
    if args.runalyze_action == "inventory":
        return _run_runalyze_inventory(args, parser)
    if args.runalyze_action == "enrich":
        return _run_runalyze_enrich(args, parser)
    if args.runalyze_action == "gear":
        return _run_runalyze_gear(args, parser)
    if args.runalyze_action == "vo2max":
        return _run_runalyze_vo2max(args, parser)
    if args.runalyze_action == "types":
        return _run_runalyze_types(args, parser)
    if args.runalyze_action == "races":
        return _run_runalyze_races(args, parser)

    parser.error(f"unknown runalyze command: {args.runalyze_action}")


def _run_runalyze_inventory(args, parser: argparse.ArgumentParser) -> int:
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be greater than zero")
    if args.per_page <= 0:
        parser.error("--per-page must be greater than zero")
    if (
        args.start is not None
        and args.end is not None
        and args.start > args.end
    ):
        parser.error("--since must not be after --to")

    try:
        client = RunalyzeClient(base_url=args.base_url)
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from exc

    try:
        summary = run_inventory(
            client,
            start=args.start,
            end=args.end,
            limit=args.limit,
            per_page=args.per_page,
            dry_run=args.dry_run,
            base_url=client.base_url,
        )
    except RunalyzeRateLimitError as exc:
        raise SystemExit(str(exc)) from exc

    print(format_inventory(summary))
    return 0


def _run_runalyze_enrich(args, parser: argparse.ArgumentParser) -> int:
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be greater than zero")
    if args.per_page <= 0:
        parser.error("--per-page must be greater than zero")
    if (
        args.start is not None
        and args.end is not None
        and args.start > args.end
    ):
        parser.error("--since must not be after --to")
    if args.wait and args.dry_run:
        parser.error("--wait cannot be combined with --dry-run")
    if args.wait and args.refresh:
        parser.error(
            "--wait cannot be combined with --refresh; "
            "use --refresh-before for a sweep"
        )
    if args.refresh and args.refresh_before:
        parser.error("--refresh and --refresh-before are exclusive")
    if args.ids and args.refresh_before:
        parser.error("--ids cannot be combined with --refresh-before")

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        try:
            config = _sources(parser)
            policy = config.policy("runalyze")
            if not policy.enabled:
                parser.error("runalyze is disabled in sources.toml")
            create = policy.create
            if getattr(args, "create", False):
                create = "create"
            elif getattr(args, "no_create", False):
                create = "ignore"

            client = RunalyzeClient(base_url=args.base_url)
            summary = RunalyzeEnricher(
                connection,
                client=client,
                create=create,
                workout_type=config.capability(
                    "runalyze",
                    "workout_type",
                ),
                trimp=config.capability("runalyze", "trimp"),
            ).enrich(
                start=args.start,
                end=args.end,
                limit=args.limit,
                per_page=args.per_page,
                dry_run=args.dry_run,
                refresh=args.refresh,
                refresh_before=args.refresh_before,
                wait=args.wait,
                output=args.output,
                ids=args.ids,
            )
        except (RuntimeError, ValueError) as exc:
            raise SystemExit(str(exc)) from exc
    finally:
        connection.close()

    print(format_enrich_summary(summary))
    print(f"Database: {args.database or default_database_path()}")
    return 0


def _run_runalyze_gear(args, parser: argparse.ArgumentParser) -> int:
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be greater than zero")
    if (
        args.start is not None
        and args.end is not None
        and args.start > args.end
    ):
        parser.error("--since must not be after --to")

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        summary = RunalyzeGearImporter(connection).import_gear(
            start=args.start,
            end=args.end,
            limit=args.limit,
            dry_run=args.dry_run,
            output=args.output,
        )
    finally:
        connection.close()

    print(format_gear_summary(summary))
    print(f"Database: {args.database or default_database_path()}")
    return 0


def _run_runalyze_vo2max(args, parser: argparse.ArgumentParser) -> int:
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be greater than zero")
    if (
        args.start is not None
        and args.end is not None
        and args.start > args.end
    ):
        parser.error("--since must not be after --to")

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        summary = RunalyzeVo2maxImporter(connection).import_vo2max(
            start=args.start,
            end=args.end,
            limit=args.limit,
            dry_run=args.dry_run,
        )
    finally:
        connection.close()

    print(format_vo2max_summary(summary))
    print(f"Database: {args.database or default_database_path()}")
    return 0


def _run_runalyze_types(args, parser: argparse.ArgumentParser) -> int:
    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        rows = audit_types(connection)
    finally:
        connection.close()

    print(format_type_audit(rows))
    print(f"Database: {args.database or default_database_path()}")
    return 0


def _run_runalyze_races(args, parser: argparse.ArgumentParser) -> int:
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be greater than zero")

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        try:
            client = RunalyzeClient(base_url=args.base_url)
            summary = RunalyzeRaceImporter(
                connection,
                client,
            ).import_races(
                limit=args.limit,
                dry_run=args.dry_run,
                output=args.output,
            )
        except RuntimeError as exc:
            raise SystemExit(str(exc)) from exc
    finally:
        connection.close()

    print(format_race_summary(summary))
    print(f"Database: {args.database or default_database_path()}")
    return 0


def _run_garmin_wellness(args, parser: argparse.ArgumentParser) -> int:
    try:
        start, end = resolve_range(args.days, args.start, args.end)
    except ValueError as exc:
        parser.error(str(exc))

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        try:
            summary = GarminWellnessImporter(connection).import_range(
                start,
                end,
            )
        except RuntimeError as exc:
            raise SystemExit(str(exc)) from exc
    finally:
        connection.close()

    print(format_wellness_summary(summary))
    print(f"Database: {args.database or default_database_path()}")
    return 0


def run_garmin(args, parser: argparse.ArgumentParser) -> int:
    if args.garmin_action == "wellness":
        return _run_garmin_wellness(args, parser)
    if args.garmin_action != "fetch":
        parser.error(f"unknown garmin command: {args.garmin_action}")

    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be greater than zero")

    try:
        start, end = resolve_range(args.days, args.start, args.end)
    except ValueError as exc:
        parser.error(str(exc))

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    fit_dir = args.fit_dir or default_garmin_dir()

    try:
        try:
            fetcher = GarminFetcher(connection, fit_dir=fit_dir)
            summary = fetcher.fetch(
                start,
                end,
                dry_run=args.dry_run,
                limit=args.limit,
                force=args.force,
            )
        except RuntimeError as exc:
            raise SystemExit(str(exc)) from exc
    finally:
        connection.close()

    _print_garmin_summary(
        summary,
        args.database or default_database_path(),
        dry_run=args.dry_run,
    )
    return 0


def _print_garmin_summary(
    summary: GarminFetchSummary,
    database_path,
    *,
    dry_run: bool,
) -> None:
    if dry_run:
        print(
            "Garmin fetch dry run: "
            f"{summary.listed} listed, "
            f"{summary.new} new, "
            f"{summary.skipped_known} known, "
            f"{summary.skipped_limit} over limit, "
            f"{summary.failed} failed"
        )
        if summary.new_ids:
            print(f"New: {', '.join(summary.new_ids)}")
    else:
        print(
            "Garmin fetch complete: "
            f"{summary.listed} listed, "
            f"{summary.new} new, "
            f"{summary.downloaded} downloaded, "
            f"{summary.skipped_known} known, "
            f"{summary.skipped_limit} over limit, "
            f"{summary.failed} failed"
        )

    print(f"Archive: {summary.fit_dir}")

    for error in summary.errors:
        print(f"Error: {error}")

    if not dry_run:
        print(f"Import run: {summary.run_id}")
        print(f"Database: {database_path}")


def run_events(args, parser: argparse.ArgumentParser) -> int:
    if args.events_action != "sync":
        parser.error(f"unknown events command: {args.events_action}")

    try:
        start, end = resolve_event_range(
            args.start,
            args.end,
            args.plan_days,
        )
    except ValueError as exc:
        parser.error(str(exc))

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        try:
            importer = IntervalsImporter(connection)
            summary = importer.sync_events(
                start,
                end,
                dry_run=args.dry_run,
                plan_days=args.plan_days,
            )
        except RuntimeError as exc:
            raise SystemExit(str(exc)) from exc
    finally:
        connection.close()

    _print_events_summary(
        summary,
        args.database or default_database_path(),
        dry_run=args.dry_run,
    )
    return 0


def run_sync_command(args, parser: argparse.ArgumentParser) -> int:
    try:
        start, end = resolve_sync_range(args.days, args.since)
    except ValueError as exc:
        parser.error(str(exc))

    if args.plan_days < 0:
        parser.error("--plan-days must be zero or greater")

    plan_end = end + timedelta(days=args.plan_days)
    config = _sources(parser)

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        summary = run_sync(
            connection,
            start=start,
            end=end,
            plan_end=plan_end,
            config=config,
            include_garmin=not args.no_garmin,
            include_intervals=not args.no_intervals,
            include_fit=not args.no_fit,
            include_runalyze=not args.no_runalyze,
            include_strava=not args.no_strava,
            include_derive=not args.no_derive,
            include_scan=not args.no_scan,
            full=args.full,
            fit_dir=default_fit_dir(),
            strava_dir=args.strava_dir,
        )
    finally:
        connection.close()

    print(format_sync_summary(summary))
    return 1 if summary.failures else 0


def _print_events_summary(
    summary: EventSyncSummary,
    database_path,
    *,
    dry_run: bool,
) -> None:
    label = "Events sync dry run" if dry_run else "Events sync complete"
    print(
        f"{label}: "
        f"{summary.fetched} fetched, "
        f"{summary.new} new, "
        f"{summary.updated} updated, "
        f"{summary.unchanged} unchanged, "
        f"{summary.removed} removed, "
        f"{summary.revived} revived, "
        f"{summary.skipped} skipped"
    )
    print(f"Range: {summary.start} .. {summary.end}")

    if not dry_run:
        print(f"Import run: {summary.run_id}")
        print(f"Database: {database_path}")


def _print_fit_summary(
    summary: FitImportSummary,
    database_path,
    *,
    dry_run: bool,
) -> None:
    if dry_run:
        for action in summary.actions:
            print(_format_fit_action(action))

        print(
            "FIT dry run: "
            f"{summary.files_seen} files seen, "
            f"{summary.files_imported} with activities, "
            f"{summary.activities_imported} activities would import "
            f"({summary.activities_matched} matched, "
            f"{summary.activities_created} created), "
            f"{summary.laps_imported} laps"
        )
    else:
        for action in summary.actions:
            if action.action in ("ambiguous", "distance_mismatch"):
                print(_format_fit_action(action))

        print(
            "FIT import complete: "
            f"{summary.files_imported} files, "
            f"{summary.activities_imported} activities "
            f"({summary.activities_matched} matched, "
            f"{summary.activities_created} created), "
            f"{summary.laps_imported} laps"
        )

    print(f"Files skipped: {summary.files_skipped}")
    print(f"Activities skipped: {summary.activities_skipped}")
    print(f"VO2max: {summary.vo2max_imported} activities with a Garmin value")
    print(f"Review items recorded: {summary.review_recorded}")

    for error in summary.errors:
        print(f"Error: {error}")

    if not dry_run:
        print(f"Import run: {summary.run_id}")
        print(f"Database: {database_path}")


def _format_fit_action(action: FitImportAction) -> str:
    location = f"{action.path} [{action.session_index}]"

    if action.action == "ambiguous":
        candidates = ", ".join(
            f"{match.activity_id} ({match.match_method}, "
            f"{match.confidence:.3f})"
            for match in action.matches
        )
        return f"AMBIGUOUS {location} -> {candidates}"

    if action.action == "distance_mismatch":
        candidates = ", ".join(
            f"{match.activity_id} ({match.match_method}, "
            f"{match.confidence:.3f})"
            for match in action.matches
        )
        return (
            f"DISTANCE MISMATCH {location} -> {candidates} "
            "(link it or import a new session)"
        )

    if action.action == "skip":
        return f"SKIP {location} ({action.match_method})"

    confidence = (
        f", {action.confidence:.3f}"
        if action.confidence is not None
        else ""
    )
    return (
        f"{action.action.upper()} {location} -> {action.activity_id} "
        f"({action.match_method}{confidence})"
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "fit":
        return run_fit(args, parser)

    if args.command == "sheet":
        return run_sheet(args, parser)

    if args.command == "sources":
        return run_sources(args, parser)

    if args.command == "settings":
        return run_settings(args, parser)

    if args.command == "strava":
        return run_strava(args, parser)

    if args.command == "runalyze":
        return run_runalyze(args, parser)

    if args.command == "garmin":
        return run_garmin(args, parser)

    if args.command == "events":
        return run_events(args, parser)

    if args.command == "sync":
        return run_sync_command(args, parser)

    if args.command == "period":
        from .period_cli import run_period

        return run_period(args, parser)

    if args.command == "threshold":
        from .threshold_cli import run_threshold

        return run_threshold(args, parser)

    if args.command == "race-result":
        from .race_result_cli import run_race_result

        return run_race_result(args, parser)

    if args.command == "review":
        return run_review(args, parser)

    if args.command == "activity":
        from .activity_cli import run_activity

        return run_activity(args, parser)

    if args.command == "weather":
        from .open_meteo import run_weather

        return run_weather(args, parser)

    if args.command == "equipment":
        from .equipment_cli import run_equipment

        return run_equipment(args, parser)

    if args.command != "intervals":
        parser.error(f"unknown command: {args.command}")

    if args.plan_days < 0:
        parser.error("--plan-days must be zero or greater")

    try:
        start, end = resolve_range(args.days, args.start, args.end)
    except ValueError as exc:
        parser.error(str(exc))

    plan_end = end
    if args.plan_days > 0:
        plan_end = max(
            end,
            date.today() + timedelta(days=args.plan_days),
        )

    try:
        connection = open_database(args.database)
    except Exception as exc:
        raise SystemExit(f"could not open database: {exc}") from exc

    try:
        try:
            importer = IntervalsImporter(connection)
            summary = importer.import_range(
                start,
                end,
                include_intervals=not args.no_intervals,
                plan_end=plan_end,
            )
        except RuntimeError as exc:
            raise SystemExit(str(exc)) from exc
    finally:
        connection.close()

    database_path = args.database or default_database_path()
    print(
        "Intervals.icu import complete: "
        f"{summary.activities_imported} activities, "
        f"{summary.wellness_imported} wellness days, "
        f"{summary.events_imported} events, "
        f"{summary.intervals_imported} intervals"
    )
    if summary.gear_created or summary.gear_linked or summary.gear_ambiguous:
        print(
            f"Gear: {summary.gear_created} equipment rows created, "
            f"{summary.gear_linked} activity links, "
            f"{summary.gear_ambiguous} ambiguous"
        )
    for error in summary.gear_errors:
        print(f"Gear warning: {error}")
    print(f"Plan range: {start} .. {summary.plan_end}")
    if summary.activities_skipped:
        print(f"Activities skipped: {summary.activities_skipped}")
    if summary.events_removed:
        print(f"Events removed: {summary.events_removed}")
    if summary.events_revived:
        print(f"Events revived: {summary.events_revived}")

    print(f"Review items recorded: {summary.review_recorded}")

    for external_id, matches in summary.ambiguous_matches:
        candidates = ", ".join(
            f"{match.activity_id} ({match.match_method}, "
            f"{match.confidence:.3f})"
            for match in matches
        )
        print(f"Ambiguous match: {external_id} -> {candidates}")

    print(f"Import run: {summary.run_id}")
    print(f"Database: {database_path}")
    return 0
