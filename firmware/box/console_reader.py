# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The USB console, one byte at a time without blocking, as request lines.

Read as bytes, never as text (since 0.4.2): a byte that is not valid UTF-8 cannot raise at the
read. A byte that is not line text (`unexpected_bytes.py`) drops the line in progress, since a
line with one in it did not come from the printer, and opens a burst; every byte that arrives
while the burst is open is kept with it, text or not. Once the console is quiet the burst goes to
the fault log and the drop ends, so the next line is taken even when the noise ended without a
line ending (measured 2026-12-01: mpremote's `\r\x03\r\x01` left a drop open that ate the
`exit-to-prompt` line sent seconds later). A line ending inside the burst ends the drop sooner.

A class because the line in progress and the burst are carried across rounds of the loop.

This file runs on MicroPython. It imports `select` for the console's poll and `sys` for its
byte stream.
"""

import select
import sys

from board_clock import now_ms
from fault_log import FaultLog
from line_assembler import LineAssembler
from unexpected_bytes import UnexpectedBurst, as_hex, is_line_text


class ConsoleReader:
    def __init__(self, console: select.poll, faults: FaultLog) -> None:
        self.console = console
        self.faults = faults
        self.assembler = LineAssembler()
        self.burst = UnexpectedBurst()

    def waiting_line(self) -> str | None:
        """The line one more byte completes, if the printer sent one, else None."""
        self.write_burst_when_over()
        if not self.console.poll(0):
            return None
        return self.take_byte(sys.stdin.buffer.read(1)[0])

    def take_byte(self, byte_value: int) -> str | None:
        """The line this byte completes, or None; a byte that is not line text opens a burst."""
        text = is_line_text(byte_value)
        if self.burst.is_open() or not text:
            self.burst.add(byte_value, now_ms())
        if not text:
            self.assembler.drop_line()
            return None
        return self.assembler.feed(chr(byte_value))

    def write_burst_when_over(self) -> None:
        if not self.burst.is_over():
            return
        received_count, kept = self.burst.take()
        self.assembler.end_drop()
        self.faults.note(unexpected_bytes_place(received_count, kept))


def unexpected_bytes_place(received_count: int, kept: bytes) -> str:
    """The fault log's record of a burst: `3 unexpected bytes on the console, in hex: ff 03 41`."""
    if received_count == len(kept):
        return f"{received_count} unexpected bytes on the console, in hex: {as_hex(kept)}"
    return (
        f"{received_count} unexpected bytes on the console, the first {len(kept)} in hex: "
        f"{as_hex(kept)}"
    )
