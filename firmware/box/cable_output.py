# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The shutter cable output: the pins that drive its two lines, and one shot walked on them.

The order of a shot is `cable_shot.py`'s; this file only puts it on the pins. On the trigger
shield a pin high closes its line through an optocoupler (measured, `hardware/trigger-shield-pin-
map.md`), so closed is 1 and open is 0.

Nothing comes back from the camera through the cable, so `ok` means the lines were closed and
opened in order, never that a picture was taken (DESIGN.md section 6).
"""

import time

from cable_shot import FOCUS_LINE, SHUTTER_LINE, cable_shot_steps
from machine import Pin  # type: ignore[import-not-found]  # MicroPython's; tests stand one in

# DESIGN.md section 4.6. The focus lead stays 200 ms (his call, 2026-11-28, open question 10):
# on the D7000 the shutter line is dead while the camera sleeps and the focus line wakes it.
FOCUS_LEAD_MS = 200
SHUTTER_HOLD_MS = 150

CABLE_FIRED = "ok"
PIN_HIGH = 1
PIN_LOW = 0


def hold_low(gpio_numbers: list[int]) -> None:
    """Make each pin an output at low. Run first thing, before the radio or the serial."""
    for gpio_number in gpio_numbers:
        Pin(gpio_number, Pin.OUT, value=PIN_LOW)


def cable_lines(shutter_gpio: int, focus_gpio: int) -> dict[str, Pin]:
    """The two lines by name, each an output starting low (open)."""
    return {
        SHUTTER_LINE: Pin(shutter_gpio, Pin.OUT, value=PIN_LOW),
        FOCUS_LINE: Pin(focus_gpio, Pin.OUT, value=PIN_LOW),
    }


def open_every_line(lines: dict[str, Pin]) -> None:
    for line_pin in lines.values():
        line_pin.value(PIN_LOW)


def fire_cable(lines: dict[str, Pin]) -> str:
    """One shot through the cable. Every line is open again afterwards, even if a step fails."""
    try:
        for line, closed, wait_ms in cable_shot_steps(FOCUS_LEAD_MS, SHUTTER_HOLD_MS):
            lines[line].value(PIN_HIGH if closed else PIN_LOW)
            time.sleep_ms(wait_ms)  # type: ignore[attr-defined]
    finally:
        open_every_line(lines)
    return CABLE_FIRED
