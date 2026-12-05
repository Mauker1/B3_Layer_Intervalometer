# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""One shot by the servo, as an ordered list of pulse widths (DESIGN.md section 6).

A servo pressing a camera's own shutter button goes from its rest angle to its press angle, holds
the button down, and comes back. A step is the width of the 50 Hz pulses that hold the arm at an
angle, and how long to keep sending it before the next step. Whatever drives the pin walks the
list; this file only says what the list is, as `cable_shot.py` does for the cable.

This file runs on MicroPython, so it imports nothing (see `line_protocol.py`).
"""

SERVO_PULSES_PER_SECOND = 50
PULSE_PERIOD_US = 1000000 // SERVO_PULSES_PER_SECOND
FULL_DUTY_U16 = 65535


def servo_shot_steps(rest_us: int, press_us: int, move_ms: int, press_hold_ms: int) -> list[
    tuple[int, int]
]:
    """The steps of one shot: (pulse width in microseconds, milliseconds to keep sending it).

    The arm first goes to rest, in case it was moved by hand while unheld. It then goes to the
    press angle and stays for the move and the hold, and back to rest for one more move. After the
    last step the pulses stop, so the servo does not hum between shots.
    """
    return [
        (rest_us, move_ms),
        (press_us, move_ms + press_hold_ms),
        (rest_us, move_ms),
    ]


def duty_u16_of(pulse_width_us: int) -> int:
    """A pulse width as the share of the 20 ms period that `duty_u16` takes, out of 65535.

    Not `duty_ns`: on MicroPython 1.29 on the C3 a 50 Hz PWM given `duty_ns` raises "PWM is
    inactive", while `duty_u16` moves the servo (measured, 2026-12-03).
    """
    return pulse_width_us * FULL_DUTY_U16 // PULSE_PERIOD_US
