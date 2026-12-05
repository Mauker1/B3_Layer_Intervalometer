# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Asking a pretend Moonraker on loopback, and every way the question can fail."""

from __future__ import annotations

import json
import socket
import threading
from collections.abc import Iterator
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest
from layer_intervalometer.moonraker import (
    ERROR,
    FOLLOW_QUERY,
    KLIPPER_NOT_READY,
    REFUSED,
    UNREACHABLE,
    read_print_status,
)
from layer_intervalometer.park_macro import PARK_MACRO_OBJECT, ParkMacroState
from layer_intervalometer.print_status import PRINT_STATS_QUERY, PrintStatus

PRINTING_ANSWER = {
    "result": {
        "eventtime": 1.0,
        "status": {
            "print_stats": {
                "state": "printing",
                "filename": "example-cube.gcode",
                "info": {"current_layer": 12, "total_layer": 150},
            }
        },
    }
}


class PretendMoonraker:
    """Answers every GET with the status and body it is told to, and notes the paths asked."""

    def __init__(self) -> None:
        self.answer_status = HTTPStatus.OK
        self.answer_body: bytes = json.dumps(PRINTING_ANSWER).encode("utf-8")
        self.paths_asked: list[str] = []
        self.methods_used: list[str] = []


def handler_for(moonraker: PretendMoonraker) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802  the name belongs to BaseHTTPRequestHandler
            moonraker.paths_asked.append(self.path)
            moonraker.methods_used.append(self.command)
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


def test_a_printing_answer_is_read(moonraker: PretendMoonraker, moonraker_url: str) -> None:
    reading = read_print_status(moonraker_url)
    assert reading.status == PrintStatus("printing", "example-cube.gcode", 12, 150)
    assert reading.problem is None
    # The one query, with the base URL's trailing slash not doubled, and only ever read.
    assert moonraker.paths_asked == [FOLLOW_QUERY]
    assert FOLLOW_QUERY.startswith(PRINT_STATS_QUERY)
    assert moonraker.methods_used == ["GET"]
    # No park macro in the answer: the printer has none, which is no problem with the reading.
    assert reading.park_macro is None


def test_the_park_macro_is_read_in_the_same_answer(
    moonraker: PretendMoonraker, moonraker_url: str
) -> None:
    status = {
        "print_stats": {"state": "printing", "filename": "example-cube.gcode", "info": {}},
        PARK_MACRO_OBJECT: {"park_at_layer": 12, "shot_requests": 3, "parked_layer": 11},
    }
    moonraker.answer_body = json.dumps({"result": {"status": status}}).encode("utf-8")
    reading = read_print_status(moonraker_url)
    assert reading.park_macro == ParkMacroState(12, 3, 11)
    assert len(moonraker.paths_asked) == 1


def test_an_answer_without_print_stats_is_klipper_not_ready(
    moonraker: PretendMoonraker, moonraker_url: str
) -> None:
    moonraker.answer_body = json.dumps({"result": {"status": {}}}).encode("utf-8")
    reading = read_print_status(moonraker_url)
    assert reading.status is None
    assert reading.problem == KLIPPER_NOT_READY


@pytest.mark.parametrize("refusing", [HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN])
def test_a_refusal_is_its_own_outcome(
    moonraker: PretendMoonraker, moonraker_url: str, refusing: HTTPStatus
) -> None:
    moonraker.answer_status = refusing
    reading = read_print_status(moonraker_url)
    assert reading.status is None
    assert reading.problem == REFUSED
    assert reading.detail == f"HTTP {int(refusing)}"


def test_any_other_error_status_is_an_error(
    moonraker: PretendMoonraker, moonraker_url: str
) -> None:
    moonraker.answer_status = HTTPStatus.SERVICE_UNAVAILABLE
    assert read_print_status(moonraker_url).problem == ERROR


def test_an_answer_that_is_not_json_is_an_error(
    moonraker: PretendMoonraker, moonraker_url: str
) -> None:
    moonraker.answer_body = b"<html>not json</html>"
    reading = read_print_status(moonraker_url)
    assert reading.status is None
    assert reading.problem == ERROR


def test_nothing_listening_is_unreachable_and_does_not_raise() -> None:
    with socket.socket() as placeholder:
        placeholder.bind(("127.0.0.1", 0))
        free_port = placeholder.getsockname()[1]
    reading = read_print_status(f"http://127.0.0.1:{free_port}", timeout_s=1.0)
    assert reading.status is None
    assert reading.problem == UNREACHABLE
