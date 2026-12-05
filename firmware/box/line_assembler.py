# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Turns the characters arriving on the box's USB serial into whole lines.

A line ends at a carriage return, a line feed, or the two together, so the printer's service and
a person typing into a terminal are read the same way, and "\\r\\n" is one ending, not two. A line
that grows past MAXIMUM_LINE_CHARACTERS without ending is handed over at that length: whatever it
was, it is not a request the box knows, and it must not grow until the box runs out of memory.

Since 0.4.2 a line can be dropped (`drop_line`): what came of it is forgotten, and so is the rest
of it, up to and with its ending or until `end_drop`, so no part of it is answered.
`console_reader.py` drops a line that a byte the printer never sends landed in, and ends the drop
once the console has gone quiet.

This file runs on MicroPython, so it imports nothing (see `line_protocol.py`).
"""

MAXIMUM_LINE_CHARACTERS = 120
CARRIAGE_RETURN = "\r"
LINE_FEED = "\n"


class LineAssembler:
    """The characters of the line so far, whether the last one ended a line with a return, and
    whether the line is being dropped."""

    def __init__(self) -> None:
        self.pending = ""
        self.after_carriage_return = False
        self.dropping = False

    def feed(self, character: str) -> str | None:
        """The line this character completes, or None while the line goes on."""
        if character == LINE_FEED and self.after_carriage_return:
            self.after_carriage_return = False
            return None
        self.after_carriage_return = character == CARRIAGE_RETURN
        if character in (CARRIAGE_RETURN, LINE_FEED):
            return self.end_line()
        return self.add_character(character)

    def add_character(self, character: str) -> str | None:
        """The character onto the line, unless it is dropped; the line once it is at its longest."""
        if self.dropping:
            return None
        self.pending += character
        if len(self.pending) >= MAXIMUM_LINE_CHARACTERS:
            return self.take_line()
        return None

    def drop_line(self) -> None:
        """Forget the line so far and what is left of it, up to its ending."""
        self.pending = ""
        self.dropping = True

    def end_drop(self) -> None:
        """Take characters again: the line that comes next is a line of its own."""
        self.dropping = False

    def end_line(self) -> str | None:
        """The line a line ending completes, or None when that line was dropped."""
        if self.dropping:
            self.dropping = False
            return None
        return self.take_line()

    def take_line(self) -> str:
        line = self.pending
        self.pending = ""
        return line
