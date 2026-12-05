# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lines of text over an open file descriptor: what a box's serial port and the USB camera
companion's socket have in common.

Reads never block for longer than they are told to: the other end can stop answering, and the
service must notice that rather than wait on it. How the descriptor is opened, and what else
forgetting old input takes, belongs to the kind of line (`serial_line.py`, `socket_line.py`).
"""

from __future__ import annotations

import logging
import os
import select
import time

_log = logging.getLogger("bespok3d.layer_intervalometer")

LINE_END = b"\n"
# How much of what a device said unasked goes to the log: a MicroPython traceback fits easily.
UNASKED_BYTES_KEPT = 2048
WRITE_TIMEOUT_S = 1.0
READ_CHUNK_BYTES = 256


class DescriptorLine:
    """One open line. Holds what has been read but not yet handed over as a line.

    `port_path` names it for the page and the log, and the box watch drops the line once that
    path is gone: a serial port's device, or the companion's socket file.
    """

    def __init__(self, port_path: str, descriptor: int) -> None:
        self.port_path = port_path
        self.descriptor = descriptor
        self.received = b""

    def write_line(self, text: str) -> None:
        """Send one line. Raises OSError when the other end will not take it in time."""
        pending = text.encode("ascii") + LINE_END
        while pending:
            _, writable, _ = select.select([], [self.descriptor], [], WRITE_TIMEOUT_S)
            if not writable:
                raise OSError(f"{self.port_path} took nothing for {WRITE_TIMEOUT_S} s")
            written = os.write(self.descriptor, pending)
            pending = pending[written:]

    def read_line(self, timeout_s: float) -> str | None:
        """The next whole line, without its ending, or None if none came within the time.

        A line can arrive in pieces: the S3 over USB was seen to (2026-11-18, the test shot's
        answer). So it reads until a line is whole or the time is up, and a piece that is still
        waiting for its end stays for the next call. Reading once and giving up lost every
        `fired` answer, while `hello` got through only because it is asked more than once.
        """
        deadline = time.monotonic() + timeout_s
        while LINE_END not in self.received:
            remaining_s = deadline - time.monotonic()
            if remaining_s <= 0:
                return None
            self.receive_for(remaining_s)
        line, self.received = self.received.split(LINE_END, 1)
        return line.decode("ascii", errors="replace").strip("\r")

    def receive_for(self, timeout_s: float) -> None:
        readable, _, _ = select.select([self.descriptor], [], [], timeout_s)
        if not readable:
            return
        chunk = os.read(self.descriptor, READ_CHUNK_BYTES)
        if not chunk:
            raise OSError(f"{self.port_path} was closed from the other end")
        self.received += chunk

    def discard_input(self) -> None:
        """Forget anything that arrived before now: boot messages, an old answer. Logged first.

        What is forgotten here is what nobody asked for, and once it was the only trace of why a
        box stopped: its traceback, cleared before the next question (2026-11-30). So anything
        waiting is read and written to the service's log before it goes.
        """
        unasked = self.received + self.waiting_bytes()
        self.received = b""
        self.forget_pending_input()
        if unasked.strip():
            _log.info("%s said, unasked: %r", self.port_path, quoted_unasked(unasked))

    def forget_pending_input(self) -> None:
        """What else forgetting takes for this kind of line. Nothing, unless it says otherwise."""

    def waiting_bytes(self) -> bytes:
        """Whatever has arrived and not been read, without waiting for more."""
        waiting = b""
        while len(waiting) < UNASKED_BYTES_KEPT and select.select([self.descriptor], [], [], 0)[0]:
            chunk = os.read(self.descriptor, READ_CHUNK_BYTES)
            if not chunk:
                break
            waiting += chunk
        return waiting

    def close(self) -> None:
        os.close(self.descriptor)


def quoted_unasked(unasked: bytes) -> str:
    """What a device said unasked, as text for one log line, cut to what is kept."""
    return unasked[:UNASKED_BYTES_KEPT].decode("ascii", errors="replace")
