# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pretend camera processes, for the companion's supervision of a real child process.

Module level, so a `spawn` child can import them by name, as it imports the real one.
"""

from __future__ import annotations

import os
import signal
import time
from collections.abc import Callable
from multiprocessing.connection import Connection


def answer_ok(connection: Connection) -> None:
    serve(connection, lambda shot_number: "ok")


def crash_on_shot_one(connection: Connection) -> None:
    """Dies outright, without a word, on shot 1 only, as when libgphoto2 crashed on the Mac.

    SIGKILL rather than the SIGSEGV of the real crash: on a Mac every SIGSEGV writes a crash
    report and shows a dialog, and the supervisor treats any death the same way.
    """

    def fire(shot_number: int) -> str:
        if shot_number == 1:
            os.kill(os.getpid(), signal.SIGKILL)
        return "ok"

    serve(connection, fire)


def answer_late(connection: Connection) -> None:
    def fire(shot_number: int) -> str:
        time.sleep(0.6)
        return f"late-{shot_number}"

    serve(connection, fire)


def serve(connection: Connection, fire: Callable[[int], str]) -> None:
    while True:
        try:
            request_number, shot_number = connection.recv()
        except EOFError:
            return
        connection.send((request_number, fire(shot_number)))
