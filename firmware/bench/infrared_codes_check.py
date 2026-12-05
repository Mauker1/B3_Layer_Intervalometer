# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The bench check for box firmware 0.5.0's infrared codes: the light sends Nikon's, Canon's,
Pentax's and Sony's releases, then Nikon's again, through the box's own `InfraredLight`, and the
receiver beside it reads each one back.

This is a bench check, not box firmware. It runs from the Mac with `mpremote run`, after the box's
files (0.5.0) are copied onto the board, on the bench circuit of 2026-11-28: the light's
transistor on GPIO 5, a TSOP38238 on GPIO 20, the XIAO's BOOT button on GPIO 9. Each press of
BOOT sends the five releases and prints, per release (per frame for Sony), how many parts were
sent and heard and the largest difference between a part sent and the part heard.

What it shows beyond the release tables: the light's RMT channel remade for each carrier (Canon
32768 Hz, Pentax 38 kHz, Sony 40 kHz, back to Nikon's 38.4 kHz), which 0.5.0 takes from
MicroPython's documentation and nobody has measured on the C3 yet. The TSOP38238 is tuned to
38 kHz, so Canon's 32.8 kHz is heard less well: hold the light close. Our TSOP read a television
remote's parts 1 to 2 % long (2026-11-28): a mark heard some 100 us long, a space as much short,
is the receiver, not the light.

It runs until it is stopped with Ctrl-C, and switches the light off when stopped.
"""

import time

from infrared_output import InfraredLight
from infrared_release import CARRIERS_HZ, FRAMES_BY_CODE, RELEASES
from machine import Pin, time_pulse_us

LIGHT_GPIO = 5
RECEIVER_GPIO = 20
BOOT_BUTTON_GPIO = 9
CODES_IN_ORDER = ("nikon", "canon", "pentax", "sony", "nikon")

RECEIVER_HEARS_CARRIER = 0
RECEIVER_HEARS_NOTHING = 1
LEVEL_AFTER = {
    RECEIVER_HEARS_CARRIER: RECEIVER_HEARS_NOTHING,
    RECEIVER_HEARS_NOTHING: RECEIVER_HEARS_CARRIER,
}
MOST_PARTS_HEARD = 300
# A release is over after this much quiet. Sony's frames are 11 ms apart, so each frame is read
# alone with a shorter quiet; Nikon's own gap is 63 ms, inside the longer one.
QUIET_AFTER_A_RELEASE_US = 100000
QUIET_AFTER_A_FRAME_US = 8000
PAUSE_BETWEEN_RELEASES_MS = 100
BUTTON_POLL_MS = 10
BUTTON_SETTLE_MS = 50
BUTTON_PRESSED = 0


def read_parts(receiver: Pin, quiet_us: int) -> list[int]:
    """Mark, space, mark, and so on, in microseconds, until the quiet. Empty if nothing came."""
    parts: list[int] = []
    level = RECEIVER_HEARS_CARRIER
    while len(parts) < MOST_PARTS_HEARD:
        duration = time_pulse_us(receiver, level, quiet_us)
        if duration < 0:
            break
        parts.append(duration)
        level = LEVEL_AFTER[level]
    return parts


def as_heard(durations: list[int], levels: list[int]) -> list[int]:
    """The parts as a receiver hears them: two parts of one level in a row are one part. Nikon's
    63 ms gap is sent as two halves (the RMT unit counts at most 32767 ticks) and heard as one."""
    parts: list[int] = []
    for index, duration in enumerate(durations):
        if index > 0 and levels[index] == levels[index - 1]:
            parts[-1] += duration
        else:
            parts.append(duration)
    return parts


def largest_difference(sent: list[int], heard: list[int]) -> int:
    return max((abs(heard_us - sent_us) for sent_us, heard_us in zip(sent, heard)), default=-1)


def send_and_hear(light: InfraredLight, receiver: Pin, code: str) -> None:
    channel = light.tuned_to(CARRIERS_HZ[code])
    durations, levels = RELEASES[code]()
    frames, start_to_start_us = FRAMES_BY_CODE.get(code, (1, 0))
    quiet_us = QUIET_AFTER_A_FRAME_US if frames > 1 else QUIET_AFTER_A_RELEASE_US
    for frame in range(frames):
        started = time.ticks_us()
        channel.write_pulses(durations, levels)
        heard = read_parts(receiver, quiet_us)
        sent = as_heard(durations, levels)
        print(
            code, "frame", frame + 1, "carrier", CARRIERS_HZ[code],
            "sent", len(sent), "heard", len(heard),
            "largest difference us", largest_difference(sent, heard),
        )
        if len(heard) != len(sent):
            print("  sent", sent)
            print("  heard", heard)
        rest_us = start_to_start_us - time.ticks_diff(time.ticks_us(), started)
        if frame + 1 < frames and rest_us > 0:
            time.sleep_us(rest_us)


def wait_for_press(button: Pin) -> None:
    while button.value() != BUTTON_PRESSED:
        time.sleep_ms(BUTTON_POLL_MS)


def wait_for_release(button: Pin) -> None:
    while button.value() == BUTTON_PRESSED:
        time.sleep_ms(BUTTON_POLL_MS)
    time.sleep_ms(BUTTON_SETTLE_MS)


def main() -> None:
    light = InfraredLight(LIGHT_GPIO)
    receiver = Pin(RECEIVER_GPIO, Pin.IN, Pin.PULL_UP)
    button = Pin(BOOT_BUTTON_GPIO, Pin.IN, Pin.PULL_UP)
    print("press BOOT to send", ", ".join(CODES_IN_ORDER))
    try:
        while True:
            wait_for_press(button)
            for code in CODES_IN_ORDER:
                send_and_hear(light, receiver, code)
                time.sleep_ms(PAUSE_BETWEEN_RELEASES_MS)
            print("done")
            wait_for_release(button)
    finally:
        light.switch_off()


if __name__ == "__main__":
    main()
