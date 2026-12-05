# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What this box is: the board its board file names, the cable lines and the infrared light that
board has, and the name the box shows a phone. Read off the board itself, once, when the program
starts.
"""

from board_table import BOARD_FILE, board_named, cable_gpios, infrared_gpio
from cable_output import cable_lines
from infrared_output import InfraredLight
from machine import Pin  # type: ignore[import-not-found]  # MicroPython's; tests stand one in
from network import STA_IF, WLAN  # type: ignore[import-not-found]  # the same
from shutter_remote_advertisement import shutter_remote_name


def board_of_this_box() -> str:
    """The board the board file on this box names; no file is a board too (`board_table.py`)."""
    try:
        with open(BOARD_FILE) as board_file:
            return board_named(board_file.read())
    except OSError:
        return board_named(None)


def cable_lines_of(board_name: str) -> dict[str, Pin] | None:
    """The cable's two lines, driven open, when the board has the cable; else None."""
    gpios = cable_gpios(board_name)
    if gpios is None:
        return None
    shutter_gpio, focus_gpio = gpios
    return cable_lines(shutter_gpio, focus_gpio)


def infrared_light_of(board_name: str) -> InfraredLight | None:
    """The infrared light, idle and dark, when the board has the light; else None."""
    light_gpio = infrared_gpio(board_name)
    if light_gpio is None:
        return None
    return InfraredLight(light_gpio)


def chip_base_address() -> bytes:
    """The chip's base address, as the Wi-Fi station carries it. Wi-Fi is never switched on.

    Not `machine.unique_id()`: on the ESP32-C5 that gave the base address's first three bytes,
    then `fe:ff` and its fourth byte, while the base address, in the board's USB name and from
    this call, ended `ab:cd` (measured, 2026-11-27; the C5 keeps a longer identity, cut to 6
    bytes). The Bluetooth address is the base address plus 2 (`...:ab:cf`, the same day), so it
    would not match the USB name.
    """
    return bytes(WLAN(STA_IF).config("mac"))


def remote_name_of_this_board() -> str:
    """`Layer shutter` and the end of this chip's address, so each box has a name of its own."""
    return shutter_remote_name(chip_base_address())
