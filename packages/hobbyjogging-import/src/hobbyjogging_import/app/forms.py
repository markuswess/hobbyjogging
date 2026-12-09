"""Form parsing and the request guards: Host, Origin and CSRF."""

from __future__ import annotations

import secrets
from urllib.parse import parse_qs

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost"})


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def host_allowed(host: str) -> bool:
    """Only the loopback names reach the brush, whatever DNS says."""
    name = str(host or "").strip().lower()
    if name.startswith("["):
        name = name.split("]", 1)[0] + "]"
    else:
        name = name.rsplit(":", 1)[0] if name.count(":") == 1 else name
    return name in LOOPBACK_HOSTS


def origin_allowed(origin: str, host: str) -> bool:
    """A cross-origin POST is refused even when the cookie would ride along."""
    if not origin:
        return True
    return origin.split("://", 1)[-1].lower() == str(host or "").lower()


def parse_form(body: bytes) -> dict[str, str]:
    values = parse_form_values(body)
    return {key: items[0] for key, items in values.items()}


def parse_form_values(body: bytes) -> dict[str, list[str]]:
    return parse_qs(
        body.decode("utf-8", "replace"),
        keep_blank_values=True,
    )


def csrf_allowed(form_token: str, cookie_token: str) -> bool:
    if not form_token or not cookie_token:
        return False
    return secrets.compare_digest(form_token, cookie_token)
