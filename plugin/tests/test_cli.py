# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Arguments and logging."""

from __future__ import annotations

import io
import logging
import os
import signal
import subprocess
import sys
from pathlib import Path

import layer_intervalometer

ENTRY_POINT = (
    Path(__file__).resolve().parent.parent / "files" / "bin" / "layer-intervalometer.py"
)


def test_with_no_arguments_the_service_stays_on_loopback() -> None:
    arguments = layer_intervalometer.build_argument_parser().parse_args([])

    assert arguments.bind == "127.0.0.1"
    assert arguments.port == layer_intervalometer.DEFAULT_PORT


def test_our_log_lines_carry_the_name_bespok3d_plugins_log_under() -> None:
    captured = io.StringIO()
    layer_intervalometer.start_logging(captured)

    logging.getLogger("bespok3d.layer_intervalometer").info("a line worth finding")

    assert "bespok3d.layer_intervalometer: a line worth finding" in captured.getvalue()


def test_starting_logging_twice_does_not_write_every_line_twice() -> None:
    layer_intervalometer.start_logging(io.StringIO())
    captured = io.StringIO()
    layer_intervalometer.start_logging(captured)

    logging.getLogger("bespok3d.layer_intervalometer").info("once")

    assert captured.getvalue().count("once") == 1


def test_a_termination_signal_stops_the_service_cleanly() -> None:
    # The daemon stops a managed service with SIGTERM. A service that dies of it rather than
    # stopping on it never closes its socket in order, and one that ignores it keeps the port
    # the next start needs. Run as the printer runs it: the entry point, in its own process.
    service = subprocess.Popen(
        [sys.executable, "-u", str(ENTRY_POINT), "--port", "0"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert service.stdout is not None
    try:
        announced = service.stdout.readline()
        service.send_signal(signal.SIGTERM)
        said_while_stopping, _ = service.communicate(timeout=10)
    finally:
        service.kill()

    assert "listening on" in announced
    assert "stopping on signal" in said_while_stopping
    assert service.returncode == 0
