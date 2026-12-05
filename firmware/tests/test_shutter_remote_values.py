# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The remote's values, with the report map read back item by item.

The report map is the one value a mistake in hides best: a phone that misreads it pairs, connects
and then ignores every key. So the tests read it the way a HID host does and hold it to the
report the box actually sends.
"""

from __future__ import annotations

import shutter_remote_values as values

# A short item's last two prefix bits code its data size: 0, 1, 2 or 4 bytes.
ITEM_DATA_SIZES = (0, 1, 2, 4)
MAIN_ITEM, GLOBAL_ITEM, LOCAL_ITEM = 0, 1, 2
INPUT_TAG, COLLECTION_TAG, END_COLLECTION_TAG = 0x8, 0xA, 0xC
REPORT_SIZE_TAG, REPORT_ID_TAG, REPORT_COUNT_TAG = 0x7, 0x8, 0x9
USAGE_TAG = 0x0
CONSTANT_BIT = 0x01
VOLUME_INCREMENT, VOLUME_DECREMENT = 0xE9, 0xEA


def report_map_items(report_map: bytes) -> list[tuple[int, int, int]]:
    """Each short item as (item type, tag, value)."""
    items = []
    position = 0
    while position < len(report_map):
        prefix = report_map[position]
        data_size = ITEM_DATA_SIZES[prefix & 0x03]
        data = report_map[position + 1 : position + 1 + data_size]
        items.append(((prefix >> 2) & 0x03, prefix >> 4, int.from_bytes(data, "little")))
        position += 1 + data_size
    assert position == len(report_map), "the last item runs past the end"
    return items


def input_fields(report_map: bytes) -> list[tuple[int, int, list[int], bool]]:
    """Each input field as (bits per value, value count, its usages, whether it is constant)."""
    globals_now: dict[int, int] = {}
    usages: list[int] = []
    fields = []
    for item_type, tag, value in report_map_items(report_map):
        if item_type == GLOBAL_ITEM:
            globals_now[tag] = value
        if item_type == LOCAL_ITEM and tag == USAGE_TAG:
            usages.append(value)
        if item_type == MAIN_ITEM and tag == INPUT_TAG:
            size, count = globals_now[REPORT_SIZE_TAG], globals_now[REPORT_COUNT_TAG]
            fields.append((size, count, usages, bool(value & CONSTANT_BIT)))
        if item_type == MAIN_ITEM:
            usages = []
    return fields


def test_every_collection_that_opens_also_closes() -> None:
    main_tags = [tag for kind, tag, _ in report_map_items(values.REPORT_MAP) if kind == MAIN_ITEM]
    assert main_tags.count(COLLECTION_TAG) == main_tags.count(END_COLLECTION_TAG) == 1
    assert main_tags[-1] == END_COLLECTION_TAG


def test_the_report_map_describes_exactly_the_report_the_box_sends() -> None:
    total_bits = sum(size * count for size, count, _, _ in input_fields(values.REPORT_MAP))
    assert total_bits == 8 * len(values.VOLUME_UP_PRESSED) == 8 * len(values.NOTHING_PRESSED)


def test_bit_zero_is_volume_up_and_bit_one_volume_down() -> None:
    first_field = input_fields(values.REPORT_MAP)[0]
    assert first_field == (1, 2, [VOLUME_INCREMENT, VOLUME_DECREMENT], False)
    assert values.VOLUME_UP_PRESSED == b"\x01"


def test_the_rest_of_the_byte_is_padding() -> None:
    assert input_fields(values.REPORT_MAP)[1] == (1, 6, [], True)


def test_releasing_the_key_sends_no_key_at_all() -> None:
    assert set(values.NOTHING_PRESSED) == {0}


def test_the_report_reference_names_the_report_the_map_declares() -> None:
    declared_ids = [
        value
        for kind, tag, value in report_map_items(values.REPORT_MAP)
        if kind == GLOBAL_ITEM and tag == REPORT_ID_TAG
    ]
    assert declared_ids == [values.REPORT_REFERENCE[0]]
    assert values.REPORT_REFERENCE[1] == values.INPUT_REPORT


def test_the_device_identifier_is_the_one_reserved_for_testing() -> None:
    # A real maker's vendor ID must never ship here.
    vendor_source = values.PNP_ID_FOR_TESTING[0]
    vendor_id = int.from_bytes(values.PNP_ID_FOR_TESTING[1:3], "little")
    assert (vendor_source, vendor_id) == (1, 0xFFFF)
