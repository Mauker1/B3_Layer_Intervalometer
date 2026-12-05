# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check 13's first half, on the bench: our infrared light sends Nikon's remote release, and the
receiver beside it reads the burst back, before the light is ever pointed at a camera.

This is a bench check, not box firmware. It is run from the Mac with `mpremote run`, on a XIAO
ESP32-C3 with the bench circuit of 2026-11-28: the infrared light's transistor on GPIO 5 (through
1 kohm, with a 1 kohm pull-down on the base), a TSOP38238 on GPIO 20, and the XIAO's own BOOT
button on GPIO 9. Each press of BOOT sends one release and prints what the receiver heard.

The release is the burst two hobbyists captured from Nikon's ML-L3 and a clone of it
(`hardware/nikon-d7000.md`), sent twice with its gap, on a 38.4 kHz carrier. The carrier comes
from the chip's RMT unit, which MicroPython 1.29 on the C3 accepted with `tx_carrier`
(2026-11-28). Each part of the release is given with its own level (the third form of
`write_pulses`), so the 63 ms gap can be two pulses of the light off in a row: one pulse cannot be
longer than `RMT.PULSE_MAX` ticks.

The receiver's read is timed as in `infrared_receiver_check.py`: the first mark should read near
2000 us, then about 28000 off, then the three short marks and their spaces, the gap, and the same
again. Our TSOP read a television remote's parts 1 to 2 % long, so expect that here too.

It runs until it is stopped with Ctrl-C, and switches the light's channel off when stopped.
"""

import time

from esp32 import RMT
from machine import Pin, time_pulse_us

LIGHT_GPIO = 5
RECEIVER_GPIO = 20
BOOT_BUTTON_GPIO = 9

TICKS_PER_SECOND = 1000000
CARRIER_HZ = 38400
CARRIER_DUTY_PERCENT = 33
LIGHT_ON = 1
LIGHT_OFF = 0

# Nikon's release as captured from a clone of the ML-L3 (community: cuvoodoo): light on, off, on,
# off, on, off, on, in microseconds; then a gap, and the same burst again.
NIKON_BURST_US = (2000, 28000, 400, 1580, 400, 3580, 400)
NIKON_REPEAT_GAP_US = 63200

RECEIVER_HEARS_CARRIER = 0
RECEIVER_HEARS_NOTHING = 1
LEVEL_AFTER = {
    RECEIVER_HEARS_CARRIER: RECEIVER_HEARS_NOTHING,
    RECEIVER_HEARS_NOTHING: RECEIVER_HEARS_CARRIER,
}
MOST_DURATIONS_PER_BURST = 300
QUIET_THAT_ENDS_A_BURST_US = 100000
BUTTON_POLL_MS = 10
BUTTON_SETTLE_MS = 50
BUTTON_PRESSED = 0


def nikon_release() -> tuple[list[int], list[int]]:
    """The durations and the light's level for each: the burst, the gap in two halves, the burst."""
    burst_levels = [
        LIGHT_ON if index % 2 == 0 else LIGHT_OFF for index in range(len(NIKON_BURST_US))
    ]
    first_half_of_gap = NIKON_REPEAT_GAP_US // 2
    gap = [first_half_of_gap, NIKON_REPEAT_GAP_US - first_half_of_gap]
    durations = list(NIKON_BURST_US) + gap + list(NIKON_BURST_US)
    levels = burst_levels + [LIGHT_OFF, LIGHT_OFF] + burst_levels
    return durations, levels


def read_one_burst(receiver: Pin) -> list[int]:
    """Mark, space, mark, and so on, in microseconds, until 100 ms of quiet. Empty if none came."""
    durations: list[int] = []
    level = RECEIVER_HEARS_CARRIER
    while len(durations) < MOST_DURATIONS_PER_BURST:
        duration = time_pulse_us(receiver, level, QUIET_THAT_ENDS_A_BURST_US)
        if duration < 0:
            break
        durations.append(duration)
        level = LEVEL_AFTER[level]
    return durations


def wait_for_press(button: Pin) -> None:
    while button.value() != BUTTON_PRESSED:
        time.sleep_ms(BUTTON_POLL_MS)


def wait_for_release(button: Pin) -> None:
    while button.value() == BUTTON_PRESSED:
        time.sleep_ms(BUTTON_POLL_MS)
    time.sleep_ms(BUTTON_SETTLE_MS)


def main() -> None:
    light = RMT(
        0,
        pin=Pin(LIGHT_GPIO),
        resolution_hz=TICKS_PER_SECOND,
        idle_level=LIGHT_OFF,
        tx_carrier=(CARRIER_HZ, CARRIER_DUTY_PERCENT, LIGHT_ON),
    )
    receiver = Pin(RECEIVER_GPIO, Pin.IN, Pin.PULL_UP)
    button = Pin(BOOT_BUTTON_GPIO, Pin.IN, Pin.PULL_UP)
    durations, levels = nikon_release()
    print("pulse max", RMT.PULSE_MAX, "longest part", max(durations))
    print("press BOOT to send Nikon's release")
    releases_sent = 0
    try:
        while True:
            wait_for_press(button)
            light.write_pulses(durations, levels)
            heard = read_one_burst(receiver)
            releases_sent += 1
            print("release", releases_sent, "heard_us", heard)
            wait_for_release(button)
    finally:
        light.deinit()


if __name__ == "__main__":
    main()
