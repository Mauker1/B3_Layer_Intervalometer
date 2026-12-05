# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The plugin's own web interface: its routes, and the server that holds what they use.

How a request reaches a route, and how answers are sent, is `request_handling.py`.

Five paths only read: the page, the health check, `/status` (what the box watch found, the print
being followed with its shots, and the free-running timer), `/settings`, and since 0.0.27
`/box/faults` (the faults the boxes got past, with their tracebacks). The rest act, all POSTs:
`/test-shot` asks the box to fire once, `/box/forget-phones` asks it to drop every paired phone,
`/box/faults/ask` asks it for its faults at once (since 0.0.27),
`/settings` changes the settings, and `/timer/start` and `/timer/stop` start and stop the
free-running timer. Everything but the page and the health check
is guarded by nginx, not here: the service only ever listens on loopback.
"""

from __future__ import annotations

from http import HTTPStatus
from http.server import ThreadingHTTPServer

from layer_intervalometer.box_finder import NO_BOX
from layer_intervalometer.box_radio import FORGOTTEN, NOT_SUPPORTED
from layer_intervalometer.box_shot import SHOT_FIRED, SHOT_NOT_ANSWERED
from layer_intervalometer.box_watch import ASKED
from layer_intervalometer.output_choice import NOTHING_CHOSEN
from layer_intervalometer.page import render_status_page
from layer_intervalometer.request_body import BadRequestError
from layer_intervalometer.request_handling import JsonRequestHandler, Route
from layer_intervalometer.route_sources import RouteSources
from layer_intervalometer.service_identity import SERVICE_NAME, SERVICE_VERSION

HTML_CONTENT_TYPE = "text/html; charset=utf-8"

# What a test shot's outcome is answered with. Every one carries a JSON body the page reads.
SHOT_HTTP_STATUS = {
    SHOT_FIRED: HTTPStatus.OK,
    NO_BOX: HTTPStatus.CONFLICT,
    SHOT_NOT_ANSWERED: HTTPStatus.GATEWAY_TIMEOUT,
    NOTHING_CHOSEN: HTTPStatus.CONFLICT,
}

# What "Forget paired phones" is answered with. A box on firmware older than 0.4.0 cannot.
FORGET_HTTP_STATUS = {
    FORGOTTEN: HTTPStatus.OK,
    NO_BOX: HTTPStatus.CONFLICT,
    NOT_SUPPORTED: HTTPStatus.CONFLICT,
}


class IntervalometerServer(ThreadingHTTPServer):
    """The HTTP server, holding what its routes use besides the manifest."""

    def __init__(self, bind_address: str, port: int, sources: RouteSources) -> None:
        super().__init__((bind_address, port), IntervalometerRequestHandler)
        self.sources = sources


class IntervalometerRequestHandler(JsonRequestHandler):
    """The routes, each a method, registered by exact path in the tables below."""

    server_version = f"{SERVICE_NAME}/{SERVICE_VERSION}"
    server: IntervalometerServer

    def get_routes(self) -> dict[str, Route]:
        return GET_ROUTES

    def post_routes(self) -> dict[str, Route]:
        return POST_ROUTES

    def serve_status_page(self) -> None:
        body = render_status_page(SERVICE_VERSION).encode("utf-8")
        self.respond(HTTPStatus.OK, body, HTML_CONTENT_TYPE)

    def serve_health(self) -> None:
        """The service's own liveness, and nothing about the printer.

        It is what gets asked when something is wrong, so it must not depend on anything that can
        be the thing that is wrong.
        """
        self.respond_json(
            HTTPStatus.OK,
            {"service": SERVICE_NAME, "version": SERVICE_VERSION, "status": "ok"},
        )

    def serve_status(self) -> None:
        """The box and every serial device by name and kind; the print and its shots; the timer."""
        status = {
            **self.server.sources.box.snapshot(),
            **self.server.sources.prints.snapshot(),
            **self.server.sources.timer.snapshot(),
        }
        self.respond_json(HTTPStatus.OK, status)

    def serve_settings(self) -> None:
        """The settings in force, whether they are kept in a file, and any problem keeping them."""
        self.respond_json(HTTPStatus.OK, self.server.sources.settings.report())

    def change_settings(self) -> None:
        """Apply a posted change, all of it or none of it, and answer with the settings in force."""
        try:
            self.server.sources.settings.change(self.posted)
        except BadRequestError as refused:
            self.respond_json(HTTPStatus.BAD_REQUEST, {"error": str(refused)})
            return
        self.respond_json(HTTPStatus.OK, self.server.sources.settings.report())

    def fire_test_shot(self) -> None:
        """Ask the box to fire once, as soon as the minimum gap allows, and answer with it."""
        shot = self.server.sources.box.fire_test_shot()
        status = SHOT_HTTP_STATUS.get(shot["outcome"], HTTPStatus.INTERNAL_SERVER_ERROR)
        self.respond_json(status, shot)

    def forget_phones(self) -> None:
        """Ask the box to drop every paired phone, and answer with its radio as it then is."""
        forgetting = self.server.sources.box.forget_phones()
        status = FORGET_HTTP_STATUS.get(forgetting["outcome"], HTTPStatus.INTERNAL_SERVER_ERROR)
        self.respond_json(status, forgetting)

    def serve_fault_history(self) -> None:
        """The faults the boxes got past, newest first, with their tracebacks (since 0.0.27)."""
        self.respond_json(HTTPStatus.OK, self.server.sources.box.fault_history())

    def ask_faults_now(self) -> None:
        """Ask the box for its faults at once, and answer with them and the history."""
        asking = self.server.sources.box.ask_faults_now()
        status = HTTPStatus.OK if asking["outcome"] == ASKED else HTTPStatus.CONFLICT
        self.respond_json(status, asking)

    def start_timer(self) -> None:
        """Start the free-running timer, unless it runs; answer with the timer as it now is."""
        self.respond_json(HTTPStatus.OK, self.server.sources.timer.start())

    def stop_timer(self) -> None:
        self.respond_json(HTTPStatus.OK, self.server.sources.timer.stop())


GET_ROUTES: dict[str, Route] = {
    "/": IntervalometerRequestHandler.serve_status_page,
    "/health": IntervalometerRequestHandler.serve_health,
    "/status": IntervalometerRequestHandler.serve_status,
    "/settings": IntervalometerRequestHandler.serve_settings,
    "/box/faults": IntervalometerRequestHandler.serve_fault_history,
}

POST_ROUTES: dict[str, Route] = {
    "/test-shot": IntervalometerRequestHandler.fire_test_shot,
    "/box/forget-phones": IntervalometerRequestHandler.forget_phones,
    "/box/faults/ask": IntervalometerRequestHandler.ask_faults_now,
    "/settings": IntervalometerRequestHandler.change_settings,
    "/timer/start": IntervalometerRequestHandler.start_timer,
    "/timer/stop": IntervalometerRequestHandler.stop_timer,
}


def build_server(bind_address: str, port: int, sources: RouteSources) -> IntervalometerServer:
    """Build the HTTP server without starting it, so a test can bind port 0 and ask what it got."""
    return IntervalometerServer(bind_address, port, sources)
