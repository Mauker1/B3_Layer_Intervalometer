# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The servo output: one shot walked on the servo's pin as 50 Hz pulses (`servo_shot.py`).

The angles below are proposals. On the carrier his MG90S followed pulses of 1000 to 2000 us with
the arm free (measured, 2026-12-03); the rest and press angles over a real camera's button are
measured once the servo has a mount, and become settings then (DESIGN.md section 4.6).

Nothing comes back from the camera, so `ok` means the pulses were sent in order, never that the
button was pressed or a picture taken.
"""

import time

from machine import PWM, Pin  # type: ignore[import-not-found]  # tests stand them in
from servo_shot import SERVO_PULSES_PER_SECOND, duty_u16_of, servo_shot_steps

# Proposals, until a mount is measured (2026-12-03): rest in the middle, press at 1000 us, the
# side the bench check went to first. 300 ms covers the MG90S's move with room (about 0.1 s per
# 60 degrees, read), and the button is held 200 ms, about the cable's shutter hold.
SERVO_REST_US = 1500
SERVO_PRESS_US = 1000
SERVO_MOVE_MS = 300
SERVO_PRESS_HOLD_MS = 200

SERVO_FIRED = "ok"
PIN_LOW = 0


def fire_servo(servo_gpio: int) -> str:
    """One shot by the servo. The pulses stop and the pin is low again afterwards, even if a step
    fails, as the box holds it from its start."""
    steps = servo_shot_steps(SERVO_REST_US, SERVO_PRESS_US, SERVO_MOVE_MS, SERVO_PRESS_HOLD_MS)
    first_width_us = steps[0][0]
    servo_signal = PWM(
        Pin(servo_gpio, Pin.OUT),
        freq=SERVO_PULSES_PER_SECOND,
        duty_u16=duty_u16_of(first_width_us),
    )
    try:
        for pulse_width_us, keep_ms in steps:
            servo_signal.duty_u16(duty_u16_of(pulse_width_us))
            time.sleep_ms(keep_ms)  # type: ignore[attr-defined]
    finally:
        servo_signal.deinit()
        Pin(servo_gpio, Pin.OUT, value=PIN_LOW)
    return SERVO_FIRED
