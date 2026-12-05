# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The advertisement and the scan response, read back field by field the way a phone reads them."""

from __future__ import annotations

import shutter_remote_advertisement as advertisement

# An obviously made-up chip address. The second-to-last byte has a leading zero to show it is kept.
MADE_UP_CHIP_ADDRESS = b"\x02\x00\x00\x00\x0b\xcd"
NAME_FOR_THE_MADE_UP_ADDRESS = "Layer shutter 0B:CD"


def fields_of(payload: bytes) -> dict[int, bytes]:
    """Each field's value by its type. Fails if a length byte does not land on the next field."""
    fields = {}
    position = 0
    while position < len(payload):
        field_length = payload[position]
        fields[payload[position + 1]] = payload[position + 2 : position + 1 + field_length]
        position += 1 + field_length
    assert position == len(payload), "a length byte points past the end"
    return fields


def test_the_name_ends_with_the_last_two_bytes_of_the_chip_address() -> None:
    name = advertisement.shutter_remote_name(MADE_UP_CHIP_ADDRESS)
    assert name == NAME_FOR_THE_MADE_UP_ADDRESS


def test_the_advertisement_fits_in_one_advertising_packet() -> None:
    payload = advertisement.shutter_remote_advertisement()
    assert len(payload) <= advertisement.MAXIMUM_ADVERTISEMENT_BYTES


def test_the_advertisement_says_discoverable_hid_and_the_shortened_name() -> None:
    fields = fields_of(advertisement.shutter_remote_advertisement())
    assert fields == {
        0x01: b"\x06",
        0x03: b"\x12\x18",
        0x19: b"\xc0\x03",
        0x08: b"Layer shutter",
    }


def test_the_whole_name_would_not_fit_in_the_advertisement() -> None:
    # Why the whole name goes in the scan response: in place of the shortened one it is too long.
    whole_name_field = advertisement.shutter_remote_scan_response(NAME_FOR_THE_MADE_UP_ADDRESS)
    shortened_name_field = advertisement.advertising_field(0x08, b"Layer shutter")
    with_whole_name = len(advertisement.shutter_remote_advertisement()) - len(
        shortened_name_field
    ) + len(whole_name_field)
    assert with_whole_name > advertisement.MAXIMUM_ADVERTISEMENT_BYTES


def test_the_scan_response_carries_the_whole_name_and_fits() -> None:
    payload = advertisement.shutter_remote_scan_response(NAME_FOR_THE_MADE_UP_ADDRESS)
    assert fields_of(payload) == {0x09: NAME_FOR_THE_MADE_UP_ADDRESS.encode()}
    assert len(payload) <= advertisement.MAXIMUM_ADVERTISEMENT_BYTES


def test_the_shortened_name_is_the_start_of_the_whole_name() -> None:
    shortened = fields_of(advertisement.shutter_remote_advertisement())[0x08]
    assert NAME_FOR_THE_MADE_UP_ADDRESS.encode().startswith(shortened)


def test_a_field_counts_its_type_in_its_length() -> None:
    assert advertisement.advertising_field(0x09, b"abc") == b"\x04\x09abc"
