# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The status light: the box's state as one dim colour on the whole ring, and a white flash on
every shot (his call, 2026-12-03). On the carrier it is his 12-LED ring on J3 (`board_table.py`).

The colours are proposals: amber while the radio starts, blue when the box is ready and no phone
is connected, green with a phone connected, red when the radio would not start (the cable, the
servo and the infrared light still fire). White for a shot, held at least FLASH_MS so a shot that
takes a few milliseconds (the phone alone) is still seen.

Everything is dim: at full white the ring could draw about 0.7 A from the USB (his call,
2026-12-02). A fault in the light is noted in the fault log and goes no further: the light is
the one part of the box that never costs a shot.

A class because it holds the ring and what it shows for the program's whole run.
"""

from bluetooth_remote import RADIO_ADVERTISING, RADIO_CONNECTED, RADIO_ENCRYPTED, RADIO_SILENT
from board_clock import ms_since, now_ms
from fault_log import FaultLog
from machine import Pin  # type: ignore[import-not-found]  # MicroPython's; tests stand one in
from neopixel import NeoPixel  # type: ignore[import-not-found]  # the same
from radio_start import RADIO_NOT_STARTED, RADIO_STARTING

DIM = 12
DARK = (0, 0, 0)
FLASH_WHITE = (DIM, DIM, DIM)
COLOUR_OF_RADIO_STATE = {
    RADIO_STARTING: (DIM, DIM // 2, 0),
    RADIO_NOT_STARTED: (DIM, 0, 0),
    RADIO_SILENT: (0, 0, DIM),
    RADIO_ADVERTISING: (0, 0, DIM),
    RADIO_CONNECTED: (0, DIM, 0),
    RADIO_ENCRYPTED: (0, DIM, 0),
}
FLASH_MS = 150
PIN_LOW = 0


class StatusLight:
    def __init__(self, data_gpio: int | None, led_count: int, faults: FaultLog) -> None:
        self.faults = faults
        self.data_gpio = data_gpio
        self.ring = None if data_gpio is None else NeoPixel(Pin(data_gpio, Pin.OUT), led_count)
        self.shown: tuple[int, int, int] | None = None
        self.flash_started_ms: int | None = None

    def show_radio_state(self, radio_state: str) -> None:
        """The colour of this state, once any flash has been seen; nothing new is written while
        the colour is already showing."""
        if self.flash_started_ms is not None and ms_since(self.flash_started_ms) < FLASH_MS:
            return
        self.flash_started_ms = None
        self.show(COLOUR_OF_RADIO_STATE.get(radio_state, DARK))

    def flash(self) -> None:
        """White for a shot; the state's colour comes back with the next round after FLASH_MS."""
        self.flash_started_ms = now_ms()
        self.show(FLASH_WHITE)

    def switch_off(self) -> None:
        self.show(DARK)
        if self.data_gpio is not None:
            Pin(self.data_gpio, Pin.OUT, value=PIN_LOW)

    def show(self, colour: tuple[int, int, int]) -> None:
        if self.ring is None or colour == self.shown:
            return
        try:
            self.ring.fill(colour)
            self.ring.write()
            self.shown = colour
        except Exception as light_fault:  # noqa: BLE001 - the light never costs a shot
            self.faults.note("showing the status light", light_fault)
