# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The values a phone reads from the box when the box acts as a Bluetooth shutter remote.

A remote, to a phone, is a HID device over Bluetooth Low Energy: it describes its reports once
(the report map), and then sends a report each time a key goes down or up. This one has a single
report of one byte: bit 0 is volume up, bit 1 volume down, the other six bits padding. Most
camera apps take a picture on volume up.

Which service and characteristic each value belongs to is the radio code's business; this file
holds only the bytes. Written from the HID over GATT profile and the HID usage tables, and moved
here from the bench check of DESIGN.md check 14, where this exact report fired the cameras of an
Android phone and an iPhone (measured, ESP32-S3, 2026-11-17).

This file runs on MicroPython, so it imports nothing (see `line_protocol.py`).
"""

REPORT_ID = 0x01
INPUT_REPORT = 0x01

REPORT_MAP = bytes(
    (
        0x05, 0x0C,  # usage page: consumer
        0x09, 0x01,  # usage: consumer control
        0xA1, 0x01,  # collection: application
        0x85, REPORT_ID,  # report ID
        0x15, 0x00,  # logical minimum 0
        0x25, 0x01,  # logical maximum 1
        0x75, 0x01,  # report size: 1 bit
        0x95, 0x02,  # report count: 2
        0x09, 0xE9,  # usage: volume increment
        0x09, 0xEA,  # usage: volume decrement
        0x81, 0x02,  # input: data, variable, absolute
        0x95, 0x06,  # report count: 6
        0x81, 0x03,  # input: constant (the padding)
        0xC0,  # end collection
    )
)

VOLUME_UP_PRESSED = b"\x01"
NOTHING_PRESSED = b"\x00"

# The report reference says which report the report value is: its ID, and that it is an input.
REPORT_REFERENCE = bytes((REPORT_ID, INPUT_REPORT))

# HID 1.11 (sent low byte first), no country code, flags: normally connectable.
HID_INFORMATION = b"\x11\x01\x00\x02"
PROTOCOL_MODE_REPORT = b"\x01"
BATTERY_LEVEL_FULL = b"\x64"

# Vendor ID source 1 (the Bluetooth SIG list) and vendor 0xFFFF, the identifier that list reserves
# for testing. Product 1, version 1. No real maker's identifier goes here.
PNP_ID_FOR_TESTING = b"\x01\xff\xff\x01\x00\x01\x00"
