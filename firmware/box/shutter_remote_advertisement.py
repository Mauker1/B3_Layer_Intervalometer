# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the box sends while it waits for a phone to find it as a Bluetooth shutter remote.

An advertisement is a run of fields, each its length, its type and its value, in at most 31
bytes. This one says: discoverable, Bluetooth Low Energy only, a HID device (the service a phone
looks for in a remote), and the start of the box's name.

The whole name ends with the last two bytes of the chip's own address, `Layer shutter AB:CD`, so
two boxes near one phone, one per printer, are told apart. With the other fields that name is one
byte too long for the advertisement, so the advertisement carries the name shortened to
`Layer shutter` and the scan response, the second packet a phone asks for while it looks, carries
the whole name. A shortened name has to be the start of the whole one.

Moved here from the bench check of DESIGN.md check 14, where an Android phone and an iPhone found
the board by it (measured, ESP32-S3, 2026-11-17, with the whole name `Layer shutter` in the
advertisement and no scan response).

This file runs on MicroPython, so it imports nothing (see `line_protocol.py`).
"""

SHUTTER_REMOTE_NAME_STEM = "Layer shutter"
MAXIMUM_ADVERTISEMENT_BYTES = 31

FLAGS_FIELD = 0x01
COMPLETE_SERVICE_UUIDS_FIELD = 0x03
SHORTENED_NAME_FIELD = 0x08
COMPLETE_NAME_FIELD = 0x09
APPEARANCE_FIELD = 0x19

GENERAL_DISCOVERABLE_LE_ONLY = b"\x06"
# Both are 16-bit numbers, sent low byte first: the HID service is 0x1812, and the appearance
# "generic HID device" is 0x03C0.
HID_SERVICE_UUID = b"\x12\x18"
APPEARANCE_GENERIC_HID = b"\xc0\x03"


def shutter_remote_name(chip_address: bytes) -> str:
    """The name a phone lists: the stem, then the chip address's last two bytes, `AB:CD`.

    The chip address is the chip's base address, which is also the serial number in the USB name
    of a board on its built-in USB unit, so the plugin's page and the phone show the same ending.
    `this_board.py` reads it.
    """
    return f"{SHUTTER_REMOTE_NAME_STEM} {chip_address[-2]:02X}:{chip_address[-1]:02X}"


def advertising_field(field_type: int, field_value: bytes) -> bytes:
    """One field of an advertisement: its length (type and value), its type, its value."""
    return bytes((len(field_value) + 1, field_type)) + field_value


def shutter_remote_advertisement() -> bytes:
    """The whole advertisement, as the radio takes it."""
    return (
        advertising_field(FLAGS_FIELD, GENERAL_DISCOVERABLE_LE_ONLY)
        + advertising_field(COMPLETE_SERVICE_UUIDS_FIELD, HID_SERVICE_UUID)
        + advertising_field(APPEARANCE_FIELD, APPEARANCE_GENERIC_HID)
        + advertising_field(SHORTENED_NAME_FIELD, SHUTTER_REMOTE_NAME_STEM.encode())
    )


def shutter_remote_scan_response(remote_name: str) -> bytes:
    """The scan response: the whole name, which does not fit in the advertisement."""
    return advertising_field(COMPLETE_NAME_FIELD, remote_name.encode())
