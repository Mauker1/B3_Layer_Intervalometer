# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The faults the box survived since it started, kept in memory for the printer to ask about.

Box firmware 0.4.1 answers or waits out every fault instead of stopping (`output_failure.py`),
which keeps the box working and would hide the cause. So each fault is also counted here, and
the last one kept: its name (`UnicodeError`), where it happened (an output, the answer to a line,
a round of the loop, or the program's start), when (milliseconds after the board started), and
its traceback with the line numbers. The printer asks `faults` for the count and the last one,
and `fault-trace` for the traceback, and keeps them in its own history (DESIGN.md sections 5
and 6).

From 0.4.1 to 0.6.0 they went to `faults.txt` on the box's flash instead, for the hunt that
started on 2026-11-30 and ended on 2026-12-01 (the console read as bytes, box 0.4.2). **His call
(2026-11-30): before the release that file gives way to the request**, so a released box does
not write its flash for this. Since 0.6.1 nothing is written; a `faults.txt` left by an older
firmware stays on the board until someone removes it, and is no longer added to. The traceback
of the last fault alone is kept, cut at TRACE_MAX_CHARACTERS, so a fault that repeats cannot
fill the board's memory (his call, 2026-12-05: keep the traces).

A record with no exception is its place alone, with no traceback (since 0.4.2: bytes on the
console that were no request, `console_reader.py`).

A class because it counts the faults since the board started.

This file runs on MicroPython. It imports `io` for a text buffer and `sys` for
`print_exception`, MicroPython's way to write a traceback to a stream.
"""

import io
import sys

from board_clock import now_ms

# What a fault's place may quote of the line being answered: enough to tell `status` from `fire 3`.
QUOTED_REQUEST_CHARACTERS = 40
# The longest traceback kept, in characters: a few frames deep, a few hundred bytes of memory.
TRACE_MAX_CHARACTERS = 1200


def place_of_answer(request_line: str) -> str:
    return f"answering {request_line[:QUOTED_REQUEST_CHARACTERS]!r}"


def name_of(fault: BaseException | None) -> str | None:
    return None if fault is None else type(fault).__name__


def traceback_of(fault: BaseException | None) -> str | None:
    """The fault's traceback as text, cut to its last TRACE_MAX_CHARACTERS, or None.

    The last part is kept because a traceback ends with the frame that raised and the error.
    Writing it can itself fail on a board short of memory: then there is no traceback.
    """
    if fault is None:
        return None
    buffer = io.StringIO()
    try:
        sys.print_exception(fault, buffer)  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001 - the count and the name still stand without it
        return None
    return buffer.getvalue()[-TRACE_MAX_CHARACTERS:]


class FaultLog:
    def __init__(self) -> None:
        self.count = 0
        self.last_name: str | None = None
        self.last_place: str | None = None
        self.last_at_ms: int | None = None
        self.last_trace: str | None = None

    def note(self, place: str, fault: BaseException | None = None) -> None:
        """Count one fault and keep it as the last one. Never raises, never writes a file."""
        self.count += 1
        self.last_name = name_of(fault)
        self.last_place = place
        self.last_at_ms = now_ms()
        self.last_trace = traceback_of(fault)
