# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Arguments, startup and shutdown."""

from __future__ import annotations

import argparse
import logging
import signal
import threading
from collections.abc import Sequence
from types import FrameType

from layer_intervalometer_usb.camera_process import CameraProcess
from layer_intervalometer_usb.line_server import (
    SOCKET_PATH,
    CompanionAlreadyRunningError,
    LineServer,
)
from layer_intervalometer_usb.service_identity import SERVICE_NAME, SERVICE_VERSION
from layer_intervalometer_usb.service_log import start_logging

_log = logging.getLogger("bespok3d.layer_intervalometer_usb")


def build_argument_parser() -> argparse.ArgumentParser:
    """`--socket` is for a development machine only; the manifest passes nothing."""
    parser = argparse.ArgumentParser(
        prog=SERVICE_NAME,
        description="A camera on the printer's USB, for Layer Intervalometer.",
    )
    parser.add_argument("--socket", default=SOCKET_PATH, help="The socket to listen on.")
    return parser


def main(argv: Sequence[str]) -> int:
    """Serve until a signal asks us to stop."""
    arguments = build_argument_parser().parse_args(argv)
    start_logging()
    camera = CameraProcess()
    try:
        server = LineServer(arguments.socket, camera.fire)
    except CompanionAlreadyRunningError as refusal:
        _log.info("not starting: %s", refusal)
        return 1
    threading.Thread(target=camera.watch, name=f"{SERVICE_NAME}-watch", daemon=True).start()

    def request_shutdown(signal_number: int, _frame: FrameType | None) -> None:
        # shutdown() blocks until serve_forever returns, on this very thread: hand it off.
        _log.info("stopping on signal %s", signal_number)
        threading.Thread(target=server.shutdown, name=f"{SERVICE_NAME}-shutdown").start()

    signal.signal(signal.SIGTERM, request_shutdown)
    signal.signal(signal.SIGINT, request_shutdown)
    _log.info("%s %s listening on %s", SERVICE_NAME, SERVICE_VERSION, arguments.socket)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        camera.stop()
    return 0
