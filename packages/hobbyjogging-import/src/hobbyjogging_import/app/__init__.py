"""The localhost brush: a queue-first form UI over the triage actions.

The browser is a comfort layer for ``review triage``, not a replacement: every
decision goes through ``actions.py``, the CLI stays the reference, and the
server is bound to the loopback address only. The server imports stay lazy so
the CLI does not pay for them unless ``brush`` runs.
"""

from __future__ import annotations

from pathlib import Path

DEFAULT_PORT = 8765


def add_parser(subparsers) -> None:
    """Register the ``brush`` command with the main CLI parser."""
    brush = subparsers.add_parser(
        "brush",
        help="serve the queue-first triage UI on the loopback address",
    )
    brush.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"loopback port (default: {DEFAULT_PORT})",
    )
    brush.add_argument("--database", type=Path)
    brush.add_argument(
        "--no-open",
        action="store_true",
        help="print the URL instead of opening a browser",
    )


def serve_from_args(args) -> int:
    from hobbyjogging_core import default_database_path

    from .server import serve

    serve(
        args.database or default_database_path(),
        port=args.port,
        open_browser=not args.no_open,
    )
    return 0


__all__ = ["DEFAULT_PORT", "add_parser", "serve_from_args"]
