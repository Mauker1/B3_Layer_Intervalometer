# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Sending the park macro's script to a pretend Moonraker on loopback, and how it can fail."""

from __future__ import annotations

import json
import socket
import threading
from collections.abc import Iterator
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest
from layer_intervalometer.moonraker_script import (
    SCRIPT_PATH,
    SCRIPT_RAN,
    SCRIPT_REFUSED,
    SCRIPT_UNANSWERED,
    run_gcode_script,
)

SCRIPT = "SET_GCODE_VARIABLE MACRO=LI_PARK_SHOT VARIABLE=park_at_layer VALUE=3"


class PretendMoonraker:
    def __init__(self) -> None:
        self.answer_status = HTTPStatus.OK
        self.answer_body: bytes = json.dumps({"result": "ok"}).encode("utf-8")
        self.posts: list[tuple[str, str, Any]] = []


def handler_for(moonraker: PretendMoonraker) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802  the name belongs to BaseHTTPRequestHandler
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            moonraker.posts.append((self.path, self.headers.get("Content-Type", ""), body))
            self.send_response(moonraker.answer_status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(moonraker.answer_body)))
            self.end_headers()
            self.wfile.write(moonraker.answer_body)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    return Handler


@pytest.fixture
def moonraker() -> PretendMoonraker:
    return PretendMoonraker()


@pytest.fixture
def moonraker_url(moonraker: PretendMoonraker) -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(moonraker))
    serving = threading.Thread(target=server.serve_forever, daemon=True)
    serving.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/"
    finally:
        server.shutdown()
        server.server_close()


def test_the_script_is_posted_as_json_to_the_script_endpoint(
    moonraker: PretendMoonraker, moonraker_url: str
) -> None:
    assert run_gcode_script(moonraker_url, SCRIPT) == (SCRIPT_RAN, "")
    assert moonraker.posts == [(SCRIPT_PATH, "application/json", {"script": SCRIPT})]


def test_a_refusal_carries_klippers_own_words(
    moonraker: PretendMoonraker, moonraker_url: str
) -> None:
    moonraker.answer_status = HTTPStatus.BAD_REQUEST
    error = {"error": {"code": 400, "message": "Unknown command: SET_GCODE_VARIABLE"}}
    moonraker.answer_body = json.dumps(error).encode("utf-8")
    outcome, detail = run_gcode_script(moonraker_url, SCRIPT)
    assert outcome == SCRIPT_REFUSED
    assert detail == error["error"]["message"]


def test_a_refusal_without_words_says_its_status(
    moonraker: PretendMoonraker, moonraker_url: str
) -> None:
    moonraker.answer_status = HTTPStatus.INTERNAL_SERVER_ERROR
    moonraker.answer_body = b"not json"
    assert run_gcode_script(moonraker_url, SCRIPT) == (SCRIPT_REFUSED, "HTTP 500")


def test_no_moonraker_is_unanswered_not_refused() -> None:
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))
        port = unused.getsockname()[1]
    outcome, _ = run_gcode_script(f"http://127.0.0.1:{port}", SCRIPT, timeout_s=1.0)
    assert outcome == SCRIPT_UNANSWERED
