"""The loopback HTTP server behind the brush.

The stdlib server is deliberate: no framework, no SPA, no client-side data
fetching. GET pages read through one connection; a POST runs one action
through one write connection and redirects (PRG), with a Host check, an
Origin check and a double-submit CSRF token on every write.
"""

from __future__ import annotations

import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from .forms import (
    csrf_allowed,
    host_allowed,
    new_csrf_token,
    origin_allowed,
    parse_form_values,
)
from .pages import (
    batch_page,
    dossier_page,
    error_page,
    health_page,
    item_page,
    queue_page,
)
from .routes import MAX_BATCH, ActionError, Brush, NotFound

COOKIE_NAME = "brush_csrf"
DEFAULT_PORT = 8765


class BrushServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, brush: Brush, csrf: str):
        super().__init__(address, BrushHandler)
        self.brush = brush
        self.csrf = csrf


class BrushHandler(BaseHTTPRequestHandler):
    server_version = "hobbyjogging-brush"

    # -- GET ---------------------------------------------------------------

    def do_GET(self):
        if not host_allowed(self.headers.get("Host", "")):
            return self._page(403, "this server only answers on loopback")
        url = urlsplit(self.path)
        query = _query(url.query)

        try:
            if url.path == "/":
                rows = self.server.brush.queue(query)
                body = queue_page(
                    rows,
                    query,
                    csrf=self.server.csrf,
                    banner=self._banner(),
                    message=query.get("msg", ""),
                )
                return self._html(200, body)

            if url.path.startswith("/item/"):
                item_id = _item_id(url.path)
                item = self.server.brush.item(item_id)
                if item is None:
                    raise NotFound(f"review item {item_id}")
                body = item_page(
                    item,
                    links=self.server.brush.links(item),
                    csrf=self.server.csrf,
                    banner=self._banner(),
                    message=query.get("msg", ""),
                )
                return self._html(200, body)

            if url.path == "/health":
                body = health_page(
                    self.server.brush.health(),
                    csrf=self.server.csrf,
                    banner=self._banner(),
                )
                return self._html(200, body)

            if url.path.startswith("/activity/"):
                activity_id = url.path.split("/", 2)[-1]
                dossier = self.server.brush.dossier(activity_id)
                if dossier is None:
                    raise NotFound(f"activity {activity_id}")
                body = dossier_page(
                    activity_id,
                    dossier,
                    csrf=self.server.csrf,
                    banner=self._banner(),
                )
                return self._html(200, body)

            raise NotFound(url.path)
        except NotFound as exc:
            return self._page(404, str(exc))
        except Exception as exc:  # a broken DB must not kill the server
            return self._page(500, str(exc))

    # -- POST --------------------------------------------------------------

    def do_POST(self):
        host = self.headers.get("Host", "")
        if not host_allowed(host):
            return self._page(403, "this server only answers on loopback")
        if not origin_allowed(self.headers.get("Origin", ""), host):
            return self._page(403, "cross-origin POST refused")

        url = urlsplit(self.path)
        values = parse_form_values(self._body())
        form = {key: items[0] for key, items in values.items()}
        cookie = _cookie(self.headers.get("Cookie", ""), COOKIE_NAME)
        if cookie != self.server.csrf or not csrf_allowed(
            form.get("csrf", ""),
            cookie,
        ):
            return self._page(403, "missing or stale CSRF token")

        if url.path == "/batch/preview":
            return self._batch_preview(values)
        if url.path == "/batch/apply":
            return self._batch_apply(values)

        try:
            parts = url.path.strip("/").split("/")
            if len(parts) != 3 or parts[0] != "item":
                raise NotFound(url.path)
            item_id = int(parts[1])
            message = self.server.brush.act(item_id, parts[2], form)
        except (NotFound, ValueError) as exc:
            return self._page(400, str(exc))
        except Exception as exc:
            return self._page(500, str(exc))

        self._redirect(f"/item/{item_id}?" + urlencode({"msg": message}))

    # -- batch -------------------------------------------------------------

    def _batch_preview(self, values: dict[str, list[str]]):
        try:
            action, ids, note = _batch_form(values)
            rows = self.server.brush.batch_preview(action, ids)
        except ValueError as exc:
            return self._page(400, str(exc))
        except Exception as exc:
            return self._page(500, str(exc))

        body = batch_page(
            rows,
            action,
            note,
            csrf=self.server.csrf,
            banner=self._banner(),
        )
        self._html(200, body)

    def _batch_apply(self, values: dict[str, list[str]]):
        try:
            action, ids, note = _batch_form(values)
            result = self.server.brush.batch_apply(action, ids, note)
        except ValueError as exc:
            return self._page(400, str(exc))
        except Exception as exc:
            return self._page(500, str(exc))

        message = (
            f"batch {action}: {result.applied} applied, "
            f"{result.failed} failed, {result.skipped} skipped; "
            f"manifest {result.manifest}"
        )
        self._redirect("/?" + urlencode({"msg": message}))

    # -- helpers -----------------------------------------------------------

    def _banner(self) -> str:
        if self.server.brush.sync_running():
            return (
                "An import run looks active; the canonical rows may change "
                "while you triage."
            )
        return ""

    def _body(self) -> bytes:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        return self.rfile.read(max(0, min(length, 65536)))

    def _html(self, code: int, body: str) -> None:
        payload = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header(
            "Set-Cookie",
            f"{COOKIE_NAME}={self.server.csrf}; "
            "HttpOnly; SameSite=Lax; Path=/",
        )
        self.end_headers()
        self.wfile.write(payload)

    def _page(self, code: int, message: str) -> None:
        self._html(
            code,
            error_page(code, message, csrf=self.server.csrf),
        )

    def _redirect(self, location: str) -> None:
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def log_message(self, format, *args):  # noqa: A002 - stdlib signature
        pass


def make_server(
    database: str | Path,
    port: int = 0,
) -> BrushServer:
    return BrushServer(
        ("127.0.0.1", port),
        Brush(database),
        new_csrf_token(),
    )


def serve(
    database: str | Path,
    *,
    port: int = DEFAULT_PORT,
    open_browser: bool = True,
) -> None:
    server = make_server(database, port)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Brush on {url}")
    print(f"Database: {Path(database)}")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def _query(value: str) -> dict[str, str]:
    parsed = parse_qs(value, keep_blank_values=True)
    return {key: items[0] for key, items in parsed.items()}


def _batch_form(values: dict[str, list[str]]) -> tuple[str, list[int], str]:
    action = (values.get("action") or [""])[0]
    note = (values.get("note") or [""])[0]
    ids: list[int] = []
    for raw in values.get("item_ids", []):
        text = str(raw).strip()
        if not text:
            continue
        try:
            ids.append(int(text))
        except ValueError as exc:
            raise ValueError(f"invalid item id: {text}") from exc
    if not ids:
        raise ValueError("select at least one item")
    if len(ids) > MAX_BATCH:
        raise ValueError(f"at most {MAX_BATCH} items per batch")
    return action, ids, note


def _item_id(path: str) -> int:
    parts = path.strip("/").split("/")
    if len(parts) != 2 or parts[0] != "item":
        raise NotFound(path)
    try:
        return int(parts[1])
    except ValueError as exc:
        raise NotFound(path) from exc


def _cookie(header: str, name: str) -> str:
    for part in str(header or "").split(";"):
        key, _, value = part.strip().partition("=")
        if key == name:
            return value
    return ""


__all__ = ["BrushServer", "make_server", "serve"]
