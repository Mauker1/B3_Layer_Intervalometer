# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The box's own button, watched from the program's loop: whether this reading is a new press.

A class because it holds the button's last reading and the time of its last press from one round
of the loop to the next. Which reading counts is `button_presses.py`; the time is the board's own
tick (`board_clock.py`).

This file runs on MicroPython.
"""

from board_clock import ms_since, now_ms
from button_presses import is_new_press
from machine import Pin  # type: ignore[import-not-found]  # MicroPython's; tests stand one in


class ButtonWatch:
    def __init__(self, button: Pin) -> None:
        self.button = button
        self.was_pressed = False
        self.last_press_ms = now_ms()

    def is_new_press(self) -> bool:
        """Read the button once; True for a press to act on (low while pressed)."""
        is_pressed = self.button.value() == 0
        is_new = is_new_press(is_pressed, self.was_pressed, ms_since(self.last_press_ms))
        if is_new:
            self.last_press_ms = now_ms()
        self.was_pressed = is_pressed
        return is_new
