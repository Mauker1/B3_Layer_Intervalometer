# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bytes on the USB console that cannot be part of a request line, gathered for the fault log.

The printer only ever sends printable ASCII and line endings (DESIGN.md section 5). Until 0.4.1
the box read the console as text, and a byte that was not valid UTF-8 raised `UnicodeError` at
the read: in 0.4.0 that ended the program and left the board at its prompt, the stop of the night
of 2026-11-29 on his U1; 0.4.1 survived them (13 in `faults.txt` on the bench XIAO, 2026-12-01).
Who sends them is not known yet. So since 0.4.2 the console is read as bytes, and a byte that is
not line text is gathered here with whatever comes with it, until the console goes quiet, and
noted once in the fault log in hex: what the sender says is how to name it.

A burst keeps its first BYTES_KEPT_PER_BURST bytes and counts the rest, so a sender that never
stops cannot fill the board's memory. It is over once nothing has arrived for BURST_QUIET_MS.

A class because a burst is gathered across rounds of the program's loop.

This file runs on MicroPython. It imports only the box's own clock.
"""

from board_clock import ms_since

FIRST_PRINTABLE_BYTE = 0x20
LAST_PRINTABLE_BYTE = 0x7E
CARRIAGE_RETURN_BYTE = 0x0D
LINE_FEED_BYTE = 0x0A
BYTES_KEPT_PER_BURST = 48
BURST_QUIET_MS = 200


def is_line_text(byte_value: int) -> bool:
    """Whether a byte can be part of a request line: printable ASCII or a line ending."""
    if byte_value in (CARRIAGE_RETURN_BYTE, LINE_FEED_BYTE):
        return True
    return FIRST_PRINTABLE_BYTE <= byte_value <= LAST_PRINTABLE_BYTE


def as_hex(received: bytes) -> str:
    """The bytes as two hex digits each, a space between: `ff 03 41`."""
    return " ".join(f"{byte_value:02x}" for byte_value in received)


class UnexpectedBurst:
    """The bytes since the first one that was not line text, until the console goes quiet."""

    def __init__(self) -> None:
        self.kept = bytearray()
        self.received_count = 0
        self.last_arrival_ms = 0

    def is_open(self) -> bool:
        return self.received_count > 0

    def add(self, byte_value: int, arrived_ms: int) -> None:
        self.received_count += 1
        self.last_arrival_ms = arrived_ms
        if len(self.kept) < BYTES_KEPT_PER_BURST:
            self.kept.append(byte_value)

    def is_over(self) -> bool:
        """Whether a burst was gathered and nothing has arrived for BURST_QUIET_MS since."""
        return self.is_open() and ms_since(self.last_arrival_ms) >= BURST_QUIET_MS

    def take(self) -> tuple[int, bytes]:
        """How many bytes the burst had and the ones kept; the next burst starts empty."""
        taken = (self.received_count, bytes(self.kept))
        self.kept = bytearray()
        self.received_count = 0
        return taken
