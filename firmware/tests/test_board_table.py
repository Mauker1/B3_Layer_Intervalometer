# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The pin table per board, and how the board file picks a row."""

from __future__ import annotations

import board_table

C3_STRAPPING_GPIOS = {2, 8, 9}
C3_BOARDS = [
    board_table.XIAO_C3,
    board_table.XIAO_C3_ON_THE_SHIELD,
    board_table.XIAO_C3_ON_THE_CARRIER,
]
STATUS_LIGHT_GPIO = 6


def test_a_box_without_a_board_file_runs_as_the_s3_did() -> None:
    # 0.1.x knew only the S3's button and Bluetooth; a box copied without the file keeps that.
    assert board_table.board_named(None) == "esp32-s3"
    assert board_table.outputs_of(board_table.board_named(None)) == ["bluetooth"]


def test_the_board_file_names_its_board_with_or_without_a_line_end() -> None:
    assert board_table.board_named("xiao-c3-shield\n") == "xiao-c3-shield"
    assert board_table.board_named("  xiao-c3 ") == "xiao-c3"


def test_a_name_the_table_does_not_know_drives_no_pin() -> None:
    board_name = board_table.board_named("xiao-c3-shiled")
    assert board_table.cable_gpios(board_name) is None
    assert board_table.gpios_held_low(board_name) == []


def test_only_the_shield_and_the_carrier_have_the_cable() -> None:
    with_cable = {
        board_name
        for board_name in board_table.BUTTON_GPIO_BY_BOARD
        if board_table.cable_gpios(board_name) is not None
    }
    assert with_cable == {"xiao-c3-shield", "xiao-c3-carrier"}
    assert board_table.outputs_of("xiao-c3-shield") == ["bluetooth", "cable"]


def test_only_the_carrier_has_the_infrared_light_on_the_bench_pin() -> None:
    # The bench circuit's transistor on GPIO 5 (D3), 2026-11-28. The shield's D3 goes nowhere known.
    with_light = {
        board_name
        for board_name in board_table.BUTTON_GPIO_BY_BOARD
        if board_table.infrared_gpio(board_name) is not None
    }
    assert with_light == {"xiao-c3-carrier"}
    assert board_table.infrared_gpio("xiao-c3-carrier") == 5
    # Since 0.5.0 each infrared code is an output of its own, Nikon's (measured) first.
    assert board_table.outputs_of("xiao-c3-carrier") == [
        "bluetooth",
        "cable",
        "servo",
        "infrared:nikon",
        "infrared:canon",
        "infrared:pentax",
        "infrared:sony",
    ]


def test_the_carrier_keeps_the_shields_gpio_numbers() -> None:
    # DESIGN.md section 7: one pin table for the shield and the carrier where the board allows.
    assert board_table.cable_gpios("xiao-c3-carrier") == board_table.cable_gpios("xiao-c3-shield")
    assert board_table.button_gpio("xiao-c3-carrier") == board_table.button_gpio("xiao-c3-shield")


def test_the_shield_drives_the_holes_measured_for_shutter_and_focus() -> None:
    # hardware/trigger-shield-pin-map.md: L1 shutter on GPIO 3, L2 focus on GPIO 4, button L5 on 7.
    assert board_table.cable_gpios("xiao-c3-shield") == (3, 4)
    assert board_table.button_gpio("xiao-c3-shield") == 7


def test_every_line_that_can_fire_is_held_low_at_start_servo_included() -> None:
    for board_name, (shutter_gpio, focus_gpio) in board_table.CABLE_GPIOS_BY_BOARD.items():
        held_low = board_table.gpios_held_low(board_name)
        assert {shutter_gpio, focus_gpio} <= set(held_low)
    assert 10 in board_table.gpios_held_low("xiao-c3-shield")
    for board_name, light_gpio in board_table.INFRARED_GPIO_BY_BOARD.items():
        assert light_gpio in board_table.gpios_held_low(board_name)
    assert set(board_table.gpios_held_low("xiao-c3-carrier")) == {3, 4, 5, 6, 10}


def test_only_the_carrier_has_the_servo_and_the_status_light() -> None:
    # Both read off the soldered carrier with the bench checks of 2026-12-03.
    assert board_table.servo_gpio("xiao-c3-carrier") == 10
    assert board_table.status_light_gpio("xiao-c3-carrier") == STATUS_LIGHT_GPIO
    for board_name in [board_table.XIAO_C3, board_table.XIAO_C3_ON_THE_SHIELD, "esp32-s3"]:
        assert board_table.servo_gpio(board_name) is None, board_name
        assert board_table.status_light_gpio(board_name) is None, board_name


def test_the_status_light_pin_is_held_low_only_where_the_ring_is() -> None:
    # Box 0.6.0: on the carrier the ring's data line floated before and could light it at random.
    for board_name in C3_BOARDS:
        has_the_ring = board_table.status_light_gpio(board_name) is not None
        held_low = STATUS_LIGHT_GPIO in board_table.gpios_held_low(board_name)
        assert held_low == has_the_ring, board_name


def test_no_c3_board_drives_a_strapping_pin() -> None:
    # A strapping pin driven at power-up can put the chip into the wrong boot mode.
    for board_name in C3_BOARDS:
        driven = set(board_table.gpios_held_low(board_name))
        assert not driven & C3_STRAPPING_GPIOS, board_name


def test_the_xiao_alone_takes_its_test_shot_on_its_boot_button() -> None:
    # Check 14 on the XIAO C3 (2026-11-28): BOOT is GPIO 9; GPIO 0 is not on a pad.
    assert board_table.button_gpio("xiao-c3") == 9
