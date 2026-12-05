# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A bench check for the infrared work (DESIGN.md check 13): print every burst an infrared
receiver hears, as the lengths of its marks and spaces in microseconds.

This is a bench check, not box firmware. It is run from the Mac with `mpremote run`, with a
TSOP38238 (38 kHz) on GPIO 20 of a XIAO ESP32-C3: OUT to GPIO 20, GND, VS to 3V3. The receiver's
output is high while it hears nothing and low while it hears the carrier, so a burst is read as
mark (carrier on), space (carrier off), mark, and so on, mark first.

Two uses: recording a camera maker's own remote, and reading back what our own infrared light
sends before it is pointed at a camera. A burst ends after 100 ms of quiet, so a remote that sends
its burst twice with a gap shorter than that (Nikon's, about 63 ms, as captured by others) prints
both halves in one line, the gap among them.

Each mark and space is timed by `machine.time_pulse_us`, which runs in C. The Python between two
calls is not timed, so every length after the first may read a few tens of microseconds short.
That is fine for remotes whose shortest parts are a few hundred microseconds. A pin interrupt was
the first plan; MicroPython's ESP32 port refused `hard=True` (2026-11-28), and a soft interrupt
per edge could overrun its queue during a burst.

It runs until it is stopped with Ctrl-C. Nothing in it touches the infrared light.
"""

from machine import Pin, time_pulse_us

RECEIVER_GPIO = 20
MOST_DURATIONS_PER_BURST = 300
QUIET_THAT_ENDS_A_BURST_US = 100000
RECEIVER_HEARS_CARRIER = 0
RECEIVER_HEARS_NOTHING = 1
# A mark is followed by a space and a space by a mark.
LEVEL_AFTER = {
    RECEIVER_HEARS_CARRIER: RECEIVER_HEARS_NOTHING,
    RECEIVER_HEARS_NOTHING: RECEIVER_HEARS_CARRIER,
}


def wait_for_a_mark(receiver: Pin) -> None:
    """Return as soon as the receiver hears the carrier. Ctrl-C ends the wait."""
    while receiver.value() == RECEIVER_HEARS_NOTHING:
        pass


def read_one_burst(receiver: Pin) -> list[int]:
    """Mark, space, mark, and so on, in microseconds, until 100 ms of quiet."""
    durations: list[int] = []
    level = RECEIVER_HEARS_CARRIER
    while len(durations) < MOST_DURATIONS_PER_BURST:
        duration = time_pulse_us(receiver, level, QUIET_THAT_ENDS_A_BURST_US)
        if duration < 0:
            break
        durations.append(duration)
        level = LEVEL_AFTER[level]
    return durations


def main() -> None:
    receiver = Pin(RECEIVER_GPIO, Pin.IN, Pin.PULL_UP)
    print("listening on GPIO", RECEIVER_GPIO, "- point a remote at the receiver and press")
    bursts_heard = 0
    while True:
        wait_for_a_mark(receiver)
        durations = read_one_burst(receiver)
        bursts_heard += 1
        print("burst", bursts_heard, "durations_us", durations)


if __name__ == "__main__":
    main()
