# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The infrared output: the light on its pin, and a remote release sent through it.

The order of each release is `infrared_release.py`'s; this file only sends it. The carrier comes
from the chip's RMT unit, made the way the bench check made it on the C3 with MicroPython 1.29
(measured, 2026-11-28). On the bench circuit the pin drives the light's transistor, so the pin
idles low and the light is off between releases.

Since 0.5.0 the light sends more than one maker's release, and each has its own carrier. The
channel is made with its carrier, so a release on another carrier gives the channel back and makes
it again with the new one first (`InfraredLight.tuned_to`). A box that sends one code only, as
Nikon's alone, makes the channel once at start and never again, exactly as 0.4.x did. Remaking
the channel on the C3 is read from MicroPython's documentation, not yet measured: the bench check
of the carrier board tries Nikon after Canon for this reason.

Nothing comes back from the camera, so `ok` means the light sent the whole release, never that a
picture was taken. The camera has to be in its remote release mode, and on the D7000 that mode
ends when no shot comes within the c5 time; each shot starts the wait again (check 13).
"""

import time

from esp32 import RMT  # type: ignore[import-not-found]  # MicroPython's; tests stand one in
from infrared_release import (
    CARRIER_DUTY_PERCENT,
    CARRIERS_HZ,
    FRAMES_BY_CODE,
    LIGHT_OFF,
    LIGHT_ON,
    RELEASES,
    TICKS_PER_SECOND,
)
from machine import Pin  # type: ignore[import-not-found]  # the same

LIGHT_RMT_CHANNEL = 0
INFRARED_FIRED = "ok"
INFRARED_STILL_SENDING = "still-sending"
# Nikon's release lasts about 136 ms (two bursts of about 36 ms and the 63 ms gap), Canon's about
# 8 ms, Pentax's 29 ms, Sony's about 124 ms (three frames 45 ms apart). One still being sent after
# this has gone wrong, and the box answers rather than wait on it.
RELEASE_DONE_WITHIN_MS = 500
# The first code a box tunes its light to at start: the measured one.
FIRST_CARRIER_HZ = CARRIERS_HZ["nikon"]


def light_channel(light_gpio: int, carrier_hz: int) -> RMT:
    """The light's RMT channel on its pin, idle with the light off, on one carrier."""
    return RMT(
        LIGHT_RMT_CHANNEL,
        pin=Pin(light_gpio),
        resolution_hz=TICKS_PER_SECOND,
        idle_level=LIGHT_OFF,
        tx_carrier=(carrier_hz, CARRIER_DUTY_PERCENT, LIGHT_ON),
    )


class InfraredLight:
    """The light's channel and the carrier it is on. A class because the channel is held for the
    program's run and remade when a release needs another carrier."""

    def __init__(self, light_gpio: int) -> None:
        self.light_gpio = light_gpio
        self.carrier_hz = FIRST_CARRIER_HZ
        self.channel = light_channel(light_gpio, FIRST_CARRIER_HZ)

    def tuned_to(self, carrier_hz: int) -> RMT:
        if carrier_hz != self.carrier_hz:
            self.channel.deinit()
            self.channel = light_channel(self.light_gpio, carrier_hz)
            self.carrier_hz = carrier_hz
        return self.channel

    def fire(self, code: str) -> str:
        """One release of this code, waited for so the next output does not overlap it. A code
        sent as frames (Sony's) is one write per frame, the rest of its period waited out."""
        channel = self.tuned_to(CARRIERS_HZ[code])
        durations, levels = RELEASES[code]()
        frames, start_to_start_us = FRAMES_BY_CODE.get(code, (1, 0))
        for frame in range(frames):
            if frame > 0:
                time.sleep_us(start_to_start_us - sum(durations))  # type: ignore[attr-defined]
            channel.write_pulses(durations, levels)
            if not channel.wait_done(timeout=RELEASE_DONE_WITHIN_MS):
                return INFRARED_STILL_SENDING
        return INFRARED_FIRED

    def switch_off(self) -> None:
        self.channel.deinit()
