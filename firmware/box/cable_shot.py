# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""One shot through the shutter cable, as an ordered list of steps (DESIGN.md section 6).

A shutter cable has two lines, focus and shutter, and the camera acts when one is closed to the
common contact. A step closes or opens one line and says how long to wait before the next step.
Whatever drives the pins walks the list; this file only says what the list is.

It is a list, and not code that sleeps between pin writes, so that the order can be read, tested
and corrected in one place. The order below is focus first, then the shutter while focus is
still held. Check 11 of DESIGN.md section 8 confirmed it on a Nikon D7000: from sleep the shutter
line alone does nothing, and the focus line wakes the camera. If another camera wants a
different order, this is the file that changes.

This file runs on MicroPython, so it imports nothing (see `line_protocol.py`).
"""

FOCUS_LINE = "focus"
SHUTTER_LINE = "shutter"

LINE_CLOSED = True
LINE_OPEN = False

NO_WAIT_MS = 0


def cable_shot_steps(focus_lead_ms: int, shutter_hold_ms: int) -> list[tuple[str, bool, int]]:
    """The steps of one shot: (line, closed or open, milliseconds to wait afterwards).

    Focus closes and is held for the focus lead, which is also what wakes a sleeping camera. The
    shutter then closes for the hold. Both open again, shutter first.
    """
    return [
        (FOCUS_LINE, LINE_CLOSED, focus_lead_ms),
        (SHUTTER_LINE, LINE_CLOSED, shutter_hold_ms),
        (SHUTTER_LINE, LINE_OPEN, NO_WAIT_MS),
        (FOCUS_LINE, LINE_OPEN, NO_WAIT_MS),
    ]
