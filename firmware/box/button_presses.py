# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""When a press of the box's own button counts as a new press.

A press counts when the button goes from up to down, and not again until it has been let go. A
press closer than MIN_MS_BETWEEN_PRESSES to the last one is the contacts bouncing, not a person.
The caller measures the time, because on the box that takes the board's own tick arithmetic.

This file runs on MicroPython, so it imports nothing (see `line_protocol.py`).
"""

MIN_MS_BETWEEN_PRESSES = 300


def is_new_press(is_pressed: bool, was_pressed: bool, ms_since_last_press: int) -> bool:
    """Whether this reading of the button is a press to act on."""
    return is_pressed and not was_pressed and ms_since_last_press >= MIN_MS_BETWEEN_PRESSES
