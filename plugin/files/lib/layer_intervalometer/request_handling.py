# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""How a request reaches a route, and how every answer is sent. No route lives here.

nginx strips the plugin's prefix before proxying and sends no header saying what it was, so routes
are matched against the path alone. Exactly, and with the query string discarded first, never as a
prefix: Fluidd and Mainsail append a cache-busting parameter to their requests, so a match against
the raw request target 404s in a way that looks like something else entirely.

Every POST takes `application/json` and nothing else, checked once here before any route runs
(`request_body.py` says why). The object it carries is handed to the route as `posted`.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from typing import Any
from urllib.parse import urlsplit

from layer_intervalometer.request_body import (
    JSON_CONTENT_TYPE,
    MAXIMUM_BODY_BYTES,
    BadRequestError,
    json_object_in,
)

_log = logging.getLogger("bespok3d.layer_intervalometer")

Route = Callable[[Any], None]


class JsonRequestHandler(BaseHTTPRequestHandler):
    """Dispatches a request to the route registered for its exact path, and answers."""

    protocol_version = "HTTP/1.1"
    sys_version = ""
    # The JSON object a POST carried, set by do_POST before its route runs.
    posted: dict[str, Any]

    def get_routes(self) -> dict[str, Route]:
        raise NotImplementedError

    def post_routes(self) -> dict[str, Route]:
        raise NotImplementedError

    def do_GET(self) -> None:  # noqa: N802  the name belongs to BaseHTTPRequestHandler
        route = self.route_in(self.get_routes())
        if route is not None:
            route(self)

    def do_POST(self) -> None:  # noqa: N802  the name belongs to BaseHTTPRequestHandler
        # The body is read off the socket before anything else, refused or not: this connection
        # is kept alive, and a body left unread is parsed as the start of the next request.
        body = self.read_body()
        route = self.route_in(self.post_routes())
        if route is None:
            return
        try:
            self.posted = json_object_in(
                self.headers.get("Content-Type", ""), self.declared_length(), body
            )
        except BadRequestError as refused:
            self.respond_json(HTTPStatus.BAD_REQUEST, {"error": str(refused)})
            return
        route(self)

    def route_in(self, routes: dict[str, Route]) -> Route | None:
        """The route for this exact path, or None once a 404 naming the path has been sent."""
        requested_path = urlsplit(self.path).path
        route = routes.get(requested_path)
        if route is None:
            self.respond_json(
                HTTPStatus.NOT_FOUND, {"error": "no such path", "path": requested_path}
            )
        return route

    def declared_length(self) -> int:
        """The body's length as the request declares it; 0 when it declares none it can mean."""
        try:
            return int(self.headers.get("Content-Length", "0") or 0)
        except ValueError:
            return 0

    def read_body(self) -> bytes:
        if self.declared_length() <= 0:
            return b""
        return self.rfile.read(min(self.declared_length(), MAXIMUM_BODY_BYTES))

    def respond(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
        """Send one complete response. Nothing this service serves is cacheable."""
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def respond_json(self, status: HTTPStatus, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.respond(status, body, JSON_CONTENT_TYPE)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Every request, so INFO rather than anything louder, and through the same logger as the
        # rest of us. The daemon writes this service's output to
        # $BESPOK3D/var/log/layer-intervalometer.log, which is the first place to look when it
        # does not start. BaseHTTPRequestHandler would otherwise write straight to stderr,
        # unformatted and outside every level we set.
        _log.info(format, *args)
