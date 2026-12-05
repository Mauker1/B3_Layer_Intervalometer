# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The carrier's status light, on the bench: does his 12-LED ring on J3 take the XIAO's data
line, which colour order it wants, which LED comes first and which way the count goes.

This is a bench check, not box firmware. It is run from the Mac with `mpremote run`, on the XIAO
ESP32-C3 on the carrier board (`hardware/carrier-board-xiao-c3.md`): the ring's data in on GPIO 6
(D4) through 330 ohm, its 5 V and ground from the carrier's buses. The data line is 3.3 V into a
ring fed from 5 V; most such rings take that, and one that does not stays dark or flickers here.

Each step is held long enough to look at, and named on the Mac as it starts. Everything is dim:
at full white the ring could draw about 0.7 A from the USB (his call, 2026-12-02: kept dim).
At the end the ring is switched off and the data line held low.
"""

import time

from machine import Pin
from neopixel import NeoPixel

STATUS_LIGHT_GPIO = 6
RING_LEDS = 12
DIM = 12
DARK = (0, 0, 0)
RED = (DIM, 0, 0)
GREEN = (0, DIM, 0)
BLUE = (0, 0, DIM)
WHITE = (DIM, DIM, DIM)
STEP_MS = 3000
WALK_STEP_MS = 400


def show_every_led(ring: NeoPixel, colour: tuple[int, int, int]) -> None:
    ring.fill(colour)
    ring.write()


def show_one_led(ring: NeoPixel, led_number: int, colour: tuple[int, int, int]) -> None:
    ring.fill(DARK)
    ring[led_number] = colour
    ring.write()


def hold(step_name: str, duration_ms: int) -> None:
    print(step_name)
    time.sleep_ms(duration_ms)


def check_the_ring() -> None:
    ring = NeoPixel(Pin(STATUS_LIGHT_GPIO, Pin.OUT), RING_LEDS)
    try:
        show_every_led(ring, DARK)
        hold("1. all dark", STEP_MS)
        show_one_led(ring, 0, RED)
        hold("2. LED 0 only, asked RED: note where it is and the colour you see", STEP_MS)
        print("3. one GREEN LED walking from LED 0 to LED 11: note the direction")
        for led_number in range(RING_LEDS):
            show_one_led(ring, led_number, GREEN)
            time.sleep_ms(WALK_STEP_MS)
        show_every_led(ring, BLUE)
        hold("4. all 12, asked BLUE", STEP_MS)
        show_every_led(ring, WHITE)
        hold("5. all 12, dim WHITE: is this bright enough to read across a room?", STEP_MS)
    finally:
        show_every_led(ring, DARK)
        Pin(STATUS_LIGHT_GPIO, Pin.OUT, value=0)
        print("6. done: all dark, data line low")


check_the_ring()
