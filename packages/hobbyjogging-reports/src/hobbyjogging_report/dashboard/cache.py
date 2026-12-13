"""Persistent fragment cache for the dashboard's activity pages."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path

from ..sessions import SessionActivityInputs

FRAGMENT_VERSION = 1
# Bump for any change to the session report, its classifier, report formatting
# or collapse_tables output; the fingerprint covers data, not renderer code.
CACHE_ENV = "HOBBYJOGGING_DASHBOARD_CACHE"
CACHE_FILENAME = "fragments.sqlite"


def _plain(value):
    """Turn a model object into JSON-friendly plain data."""
    if is_dataclass(value):
        return asdict(value)

    return value


def fragment_fingerprint(inputs: SessionActivityInputs) -> str:
    """Hash exactly the source rows a session fragment renders.

    The cache key deliberately leaves out ``edit_log``, thresholds and zone
    configs: the session report does not read them, and including them would
    invalidate every page after a brush edit.
    """
    payload = {
        "version": FRAGMENT_VERSION,
        "activity": _plain(inputs.activity),
        "intervals": [_plain(item) for item in inputs.intervals],
        "laps": [_plain(item) for item in inputs.laps],
        "test_splits": [_plain(item) for item in inputs.test_splits],
        "links": _plain(inputs.links),
        "resting_hr": inputs.resting_hr,
        "resting_hr_estimated": inputs.resting_hr_estimated,
        "planned_events": [_plain(item) for item in inputs.planned_events],
        "planned_hrefs": inputs.planned_hrefs,
        "weather": _plain(inputs.weather),
        "metrics": _plain(inputs.metrics),
        "device": _plain(inputs.device),
        "wellness": _plain(inputs.wellness),
        "review_items": [_plain(item) for item in inputs.review_items],
        "review_hrefs": inputs.review_hrefs,
        "social": [_plain(item) for item in inputs.social],
        "provenance": [_plain(item) for item in inputs.provenance],
    }
    encoded = json.dumps(
        payload,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    ).encode()

    return hashlib.sha256(encoded).hexdigest()


def default_cache_root() -> Path:
    """The per-user cache root, independent of the repository."""
    configured = os.environ.get(CACHE_ENV)

    if configured:
        return Path(configured).expanduser()

    xdg = os.environ.get("XDG_CACHE_HOME")

    if xdg:
        return Path(xdg).expanduser() / "hobbyjogging" / "dashboard"

    return Path.home() / ".cache" / "hobbyjogging" / "dashboard"


def database_key(source) -> str | None:
    """A stable key for the canonical database behind ``source``."""
    connection = getattr(source, "connection", None)

    if connection is not None:
        try:
            rows = connection.execute("PRAGMA database_list").fetchall()
        except sqlite3.Error:
            rows = []

        for row in rows:
            if len(row) >= 3 and row[1] == "main" and row[2]:
                return str(Path(row[2]).expanduser().resolve())

    path = getattr(source, "path", None)

    if path:
        return str(Path(path).expanduser().resolve())

    return None


def fragment_cache_path(
    source,
    *,
    cache_dir: str | Path | None = None,
    cache_key: str | None = None,
) -> Path | None:
    """Resolve the cache file, or ``None`` when the source has no identity."""
    if cache_dir is False:
        return None

    key = cache_key or database_key(source)

    if not key:
        return None

    root = (
        Path(cache_dir).expanduser()
        if cache_dir
        else default_cache_root()
    )
    digest = hashlib.sha256(key.encode()).hexdigest()[:16]

    return root / digest / CACHE_FILENAME


class FragmentCache:
    """One SQLite file of rendered activity-page fragments."""

    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)

        try:
            self._open()
        except sqlite3.DatabaseError:
            self._discard()
            self._open()

    def _open(self) -> None:
        self.connection = sqlite3.connect(self.path)
        self.connection.execute("PRAGMA busy_timeout=5000")
        self.connection.execute("PRAGMA journal_mode=WAL")
        self._ensure_schema()

    def _discard(self) -> None:
        """Remove a corrupt cache and its WAL/SHM siblings."""
        try:
            self.connection.close()
        except (AttributeError, sqlite3.Error):
            pass

        for suffix in ("", "-wal", "-shm"):
            try:
                self.path.with_name(self.path.name + suffix).unlink()
            except FileNotFoundError:
                pass

    def _ensure_schema(self) -> None:
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS meta ("
            "key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS fragments ("
            "activity_id TEXT PRIMARY KEY, "
            "fingerprint TEXT NOT NULL, "
            "html TEXT NOT NULL, "
            "updated_at TEXT NOT NULL)"
        )
        row = self.connection.execute(
            "SELECT value FROM meta WHERE key = 'fragment_version'"
        ).fetchone()
        version = str(FRAGMENT_VERSION)

        if row is None or row[0] != version:
            self.connection.execute("DELETE FROM fragments")
            self.connection.execute(
                "INSERT INTO meta (key, value) VALUES ('fragment_version', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (version,),
            )

        self.connection.commit()

    def get(self, activity_id: str, fingerprint: str) -> str | None:
        row = self.connection.execute(
            "SELECT html FROM fragments "
            "WHERE activity_id = ? AND fingerprint = ?",
            (activity_id, fingerprint),
        ).fetchone()

        return row[0] if row else None

    def put(self, activity_id: str, fingerprint: str, html: str) -> None:
        updated_at = datetime.now(timezone.utc).isoformat()
        self.connection.execute(
            "INSERT INTO fragments "
            "(activity_id, fingerprint, html, updated_at) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(activity_id) DO UPDATE SET "
            "fingerprint = excluded.fingerprint, "
            "html = excluded.html, "
            "updated_at = excluded.updated_at",
            (activity_id, fingerprint, html, updated_at),
        )

    def prune(self, activity_ids) -> None:
        """Drop fragments for activity ids that are no longer in the build."""
        self.connection.execute(
            "CREATE TEMP TABLE IF NOT EXISTS keep "
            "(activity_id TEXT PRIMARY KEY)"
        )
        self.connection.execute("DELETE FROM keep")
        self.connection.executemany(
            "INSERT OR IGNORE INTO keep (activity_id) VALUES (?)",
            ((activity_id,) for activity_id in activity_ids),
        )
        self.connection.execute(
            "DELETE FROM fragments "
            "WHERE activity_id NOT IN (SELECT activity_id FROM keep)"
        )
        self.connection.commit()

    def count(self) -> int:
        row = self.connection.execute(
            "SELECT COUNT(*) FROM fragments"
        ).fetchone()

        return int(row[0]) if row else 0

    def size_bytes(self) -> int:
        try:
            return self.path.stat().st_size
        except FileNotFoundError:
            return 0

    def close(self) -> None:
        self.connection.commit()
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
