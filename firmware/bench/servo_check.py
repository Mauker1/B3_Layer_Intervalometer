# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The carrier's servo output, on the bench: does his MG90S on J2 follow 50 Hz pulses from the
XIAO's GPIO 10, and does the board stay up on USB power while it moves.

This is a bench check, not box firmware. It is run from the Mac with `mpremote run`, on the XIAO
ESP32-C3 on the carrier board (`hardware/carrier-board-xiao-c3.md`): the servo's signal straight
from GPIO 10 (D10, 10 kohm pull-down R8), its 5 V and ground from the carrier's buses, 100 uF
across them. The servo is bare (no mount yet, 2026-12-03), so the pulses stay well inside the
usual 1000 to 2000 us and away from the gear's end stops; the rest and press angles are
measured later, on a mount over a camera's button.

Each pulse width is held long enough to see the arm settle, and printed on the Mac as it starts.
At the end the pulses stop and the pin is held low, as the box holds it from its start.
"""

import time

from machine import PWM, Pin

SERVO_GPIO = 10
PULSES_PER_SECOND = 50
MICROSECONDS_PER_PULSE_PERIOD = 1000000 // PULSES_PER_SECOND
FULL_DUTY_U16 = 65535
STEP_MS = 2000
# Middle, one side, the other side, middle again.
PULSE_WIDTHS_US = (1500, 1000, 2000, 1500)


def duty_u16_of(pulse_width_us: int) -> int:
    """A pulse width as the share of the 20 ms period that duty_u16 takes, out of 65535."""
    return pulse_width_us * FULL_DUTY_U16 // MICROSECONDS_PER_PULSE_PERIOD


def check_the_servo() -> None:
    # The width goes in as duty_u16: on MicroPython 1.29 on the C3, a 50 Hz PWM given duty_ns
    # raises "PWM is inactive", while duty_u16 moves the servo (measured, 2026-12-03).
    servo_signal = PWM(
        Pin(SERVO_GPIO, Pin.OUT),
        freq=PULSES_PER_SECOND,
        duty_u16=duty_u16_of(PULSE_WIDTHS_US[0]),
    )
    try:
        for pulse_width_us in PULSE_WIDTHS_US:
            print(f"pulse {pulse_width_us} us: the arm should move and then hold still")
            servo_signal.duty_u16(duty_u16_of(pulse_width_us))
            time.sleep_ms(STEP_MS)
    finally:
        servo_signal.deinit()
        Pin(SERVO_GPIO, Pin.OUT, value=0)
        print("done: no more pulses, the pin held low (the arm stays where it is, unheld)")


check_the_servo()
