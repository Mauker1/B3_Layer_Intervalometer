# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Stand-ins for the board's own modules (`bluetooth`, `esp32`, `machine`, `micropython`,
`neopixel`, `network`), so the box's radio and pin code can be tested on a development machine.

They do what the box's code relies on and record what it asked for, nothing more. They are not
the board: what the real radio does is read off the real radio, and these were shaped by what the
ESP32-S3 did in check 14 (DESIGN.md section 8). Where the board surprised us, the stand-in copies
the surprise: switching the radio off reports a disconnect, and advertising on a radio that is off
fails with OSError -30, and a 50 Hz PWM given `duty_ns` raises "PWM is inactive" (the C3 on
MicroPython 1.29, 2026-12-03).
"""

from __future__ import annotations

import types
from typing import Any

RADIO_OFF_ERROR = -30
# The base address the Wi-Fi station reports here: obviously made up, never a real board's.
MADE_UP_CHIP_ADDRESS = b"\x02\x00\x00\x00\xab\xcd"
# What `machine.unique_id()` hands back here: laid out as the ESP32-C5's was (the first three
# bytes of the base address, then FE FF and one more byte), so a name read from it would be wrong.
MADE_UP_UNIQUE_ID_LIKE_THE_C5 = b"\x02\x00\x00\xfe\xff\x02"
CENTRAL_DISCONNECT_EVENT = 2


class StandInUUID:
    def __init__(self, uuid_value: int) -> None:
        self.uuid_value = uuid_value


class StandInRadio:
    """Records every call; hands back one handle per characteristic and per descriptor."""

    def __init__(self) -> None:
        self.calls: list[tuple[Any, ...]] = []
        self.switched_on = False
        self.connected_handle: int | None = None
        self.event_handler: Any = None
        self.notify_error: OSError | None = None

    def irq(self, event_handler: Any) -> None:
        self.event_handler = event_handler

    def active(self, switched_on: bool) -> None:
        self.calls.append(("active", switched_on))
        was_on = self.switched_on
        self.switched_on = switched_on
        if was_on and not switched_on and self.connected_handle is not None:
            self.event_handler(CENTRAL_DISCONNECT_EVENT, (self.connected_handle, 0, b"\x00" * 6))

    def config(self, **settings: Any) -> None:
        self.calls.append(("config", settings))

    def gatts_register_services(self, services: Any) -> tuple[tuple[int, ...], ...]:
        next_handle = 10
        handles_per_service = []
        for _uuid, characteristics in services:
            count = sum(1 + len(entry[2]) if len(entry) > 2 else 1 for entry in characteristics)
            handles_per_service.append(tuple(range(next_handle, next_handle + count)))
            next_handle += count + 5
        return tuple(handles_per_service)

    def gatts_set_buffer(self, handle: int, length: int) -> None:
        self.calls.append(("set_buffer", handle, length))

    def gatts_write(self, handle: int, value: bytes) -> None:
        self.calls.append(("write", handle, bytes(value)))

    def gatts_notify(self, connection: int, handle: int, value: bytes) -> None:
        if self.notify_error is not None:
            raise self.notify_error
        self.calls.append(("notify", connection, handle, bytes(value)))

    def gap_disconnect(self, connection: int) -> None:
        """Drops the phone and reports it, as the stack does a moment later on the board."""
        self.calls.append(("disconnect", connection))
        self.connected_handle = None
        self.event_handler(CENTRAL_DISCONNECT_EVENT, (connection, 0, b"\x00" * 6))

    def gap_advertise(self, interval_us: int, adv_data: bytes, resp_data: bytes = b"") -> None:
        if not self.switched_on:
            raise OSError(RADIO_OFF_ERROR)
        self.calls.append(("advertise", interval_us, bytes(adv_data), bytes(resp_data)))


class StandInStation:
    """The Wi-Fi station, only for its address. It is never switched on."""

    def __init__(self, interface: int) -> None:
        self.interface = interface

    def config(self, setting: str) -> bytes:
        assert setting == "mac"
        return MADE_UP_CHIP_ADDRESS


class StandInPin:
    """A pin that reads high (a button not pressed) and records every level written to it."""

    IN = 1
    PULL_UP = 2
    OUT = 3
    # Every level written by any pin, as (GPIO, level), in order. Tests clear it before use.
    level_changes: list[tuple[int, int]] = []

    def __init__(
        self,
        number: int,
        mode: int | None = None,
        pull: int | None = None,
        value: int | None = None,
    ) -> None:
        self.number = number
        if value is not None:
            StandInPin.level_changes.append((number, value))

    def value(self, level: int | None = None) -> int | None:
        if level is None:
            return 1
        StandInPin.level_changes.append((self.number, level))
        return None


class StandInRMT:
    """The RMT unit as the infrared light uses it: records what it was made with and what it sent.

    `finishes_in_time` stands for a send that `wait_done` sees finished; a test sets it False to
    stand for one that is not.
    """

    PULSE_MAX = 32767
    # Every release sent on any channel, with the carrier it went on, in order: since box 0.5.0 a
    # channel is remade for another carrier, so one shot can span channels. Tests clear it.
    sent_on_any_channel: list[tuple[int, list[int]]] = []

    def __init__(self, channel: int, **settings: Any) -> None:
        self.channel = channel
        self.settings = settings
        self.sent: list[tuple[list[int], list[int]]] = []
        self.finishes_in_time = True
        self.released = False

    def write_pulses(self, durations: list[int], levels: list[int]) -> None:
        self.sent.append((list(durations), list(levels)))
        StandInRMT.sent_on_any_channel.append((self.settings["tx_carrier"][0], list(durations)))

    def wait_done(self, timeout: int = 0) -> bool:
        return self.finishes_in_time

    def deinit(self) -> None:
        self.released = True


class StandInPWM:
    """A PWM as the servo uses it: records every duty written, in order, across every PWM made.

    Copies the board's surprise: at 50 Hz `duty_ns` raises "PWM is inactive" (measured on the C3,
    MicroPython 1.29, 2026-12-03), so code that uses it fails here as it did there.
    """

    # Every (GPIO, duty_u16) written, and ("deinit", GPIO) when a PWM is stopped. Tests clear it.
    duties_written: list[tuple[Any, int]] = []

    def __init__(self, pin: StandInPin, freq: int = 0, duty_u16: int | None = None) -> None:
        self.gpio = pin.number
        self.freq_hz = freq
        if duty_u16 is not None:
            StandInPWM.duties_written.append((self.gpio, duty_u16))

    def duty_u16(self, duty: int) -> None:
        StandInPWM.duties_written.append((self.gpio, duty))

    def duty_ns(self, duty: int) -> None:
        raise RuntimeError("PWM is inactive")

    def deinit(self) -> None:
        StandInPWM.duties_written.append(("deinit", self.gpio))


class StandInNeoPixel:
    """A ring of LEDs: keeps the colours set and records each colour the whole ring was written
    with, in order. `fails` stands for a ring whose write raises."""

    # Every colour written to any ring by `write`, as its first LED's, in order. Tests clear it.
    rings_written: list[tuple[int, int, int]] = []

    def __init__(self, pin: StandInPin, led_count: int) -> None:
        self.gpio = pin.number
        self.colours = [(0, 0, 0)] * led_count
        self.fails = False

    def fill(self, colour: tuple[int, int, int]) -> None:
        self.colours = [colour] * len(self.colours)

    def write(self) -> None:
        if self.fails:
            raise OSError("ring write failed")
        StandInNeoPixel.rings_written.append(self.colours[0])


def board_modules() -> dict[str, types.ModuleType]:
    """The six modules, by the names the box's code imports them under."""
    bluetooth_module = types.ModuleType("bluetooth")
    bluetooth_module.UUID = StandInUUID  # type: ignore[attr-defined]
    bluetooth_module.BLE = StandInRadio  # type: ignore[attr-defined]
    machine_module = types.ModuleType("machine")
    machine_module.Pin = StandInPin  # type: ignore[attr-defined]
    machine_module.PWM = StandInPWM  # type: ignore[attr-defined]
    machine_module.unique_id = lambda: MADE_UP_UNIQUE_ID_LIKE_THE_C5  # type: ignore[attr-defined]
    network_module = types.ModuleType("network")
    network_module.STA_IF = 0  # type: ignore[attr-defined]
    network_module.WLAN = StandInStation  # type: ignore[attr-defined]
    esp32_module = types.ModuleType("esp32")
    esp32_module.RMT = StandInRMT  # type: ignore[attr-defined]
    esp32_module.HEAP_DATA = 4  # type: ignore[attr-defined]
    # Two regions as the C3 reports them: total, free, largest free block, least free, made up.
    esp32_module.idf_heap_info = lambda capabilities: [  # type: ignore[attr-defined]
        (240000, 43600, 32768, 30000),
        (120000, 64756, 65536, 60000),
    ]
    neopixel_module = types.ModuleType("neopixel")
    neopixel_module.NeoPixel = StandInNeoPixel  # type: ignore[attr-defined]
    micropython_module = types.ModuleType("micropython")
    micropython_module.const = lambda value: value  # type: ignore[attr-defined]
    # What `kbd_intr` was set to, in order, for the Ctrl-C tests (`ctrl_c.py`).
    interrupt_characters: list[int] = []
    micropython_module.interrupt_characters = interrupt_characters  # type: ignore[attr-defined]
    micropython_module.kbd_intr = interrupt_characters.append  # type: ignore[attr-defined]
    return {
        "bluetooth": bluetooth_module,
        "esp32": esp32_module,
        "machine": machine_module,
        "micropython": micropython_module,
        "neopixel": neopixel_module,
        "network": network_module,
    }
