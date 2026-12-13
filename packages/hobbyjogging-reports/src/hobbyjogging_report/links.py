"""Browser links for canonical activities.

The source adapter resolves the external ids; this module only owns the URL
shape and the model handed to the session report.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import quote

from hobbyjogging_core.datasource import DataSource

INTERVALS_URL = "https://intervals.icu/activities/{}"
GARMIN_URL = "https://connect.garmin.com/app/activity/{}"

_UNSAFE = re.compile(r"[^A-Za-z0-9._-]")


def activity_filename(activity_id: str) -> str:
    """The dashboard filename for one activity id."""
    return f"{_UNSAFE.sub('-', str(activity_id))}.html"


def activity_href(activity_id: str) -> str:
    """The dashboard link for one activity, relative to the site root."""
    return f"activity/{activity_filename(activity_id)}"


def race_href(activity_id: str) -> str:
    """The dashboard link for one race report, relative to the site root."""
    return f"race/{quote(str(activity_id), safe='')}.html"

# Garmin's activity list and the canonical start can differ by a second or
# two after matching. Keep the fallback tight enough that two nearby starts
# cannot both match.
GARMIN_MATCH_TOLERANCE_S = 15.0


@dataclass(frozen=True)
class ActivityLinks:
    """External activity pages for one canonical activity."""

    intervals: str | None = None
    garmin: str | None = None

    @property
    def any(self) -> bool:
        return bool(self.intervals or self.garmin)


def resolve_activity_links(
    source: DataSource,
    activity_id: str,
) -> ActivityLinks:
    """Return the source links an adapter can provide, if any."""
    resolver = getattr(source, "activity_links", None)

    if resolver is None:
        return ActivityLinks()

    return resolver(activity_id) or ActivityLinks()
