"""Constants and payload helpers shared by the Intervals.icu modules."""

from __future__ import annotations

import hashlib
import json
import uuid

SOURCE = "intervals"


def payload_json(raw: object) -> str:
    return json.dumps(
        raw,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def checksum(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def date_prefix(value: object) -> str | None:
    text = str(value or "")
    return text[:10] if len(text) >= 10 else None


def stable_id(kind: str, external_id: str) -> str:
    return str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"hobbyjogging:intervals:{kind}:{external_id}",
        )
    )


def number(value: object) -> float | None:
    if value is None or value == "":
        return None
    return float(value)
