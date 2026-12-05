# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Which devices the service may ever open. The names are shaped like real ones and fake."""

from __future__ import annotations

from pathlib import Path

from layer_intervalometer.serial_devices import (
    KIND_BOX_CANDIDATE,
    KIND_KLIPPER,
    KIND_OTHER,
    kind_of,
    pinned_port_refusal,
    ports_to_try,
    serial_devices,
)

TOOLHEAD = "usb-Klipper_stm32f105xc_0000000000000000000000AA-if00"
BAMBU_CORE = "usb-Espressif_USB_JTAG_serial_debug_unit_00:00:00:00:00:AA-if00"
MICROPYTHON_BOARD = "usb-MicroPython_Board_in_FS_mode_00000000000000AA-if00"
# Shaped like the ESP32-S3 first box read off a U1 on 2026-11-19; the serial number is fake.
ESP32_S3_BOX = "usb-Espressif_Systems_Espressif_Device_0000000000AA0000-if00"
SOMETHING_ELSE = "usb-FTDI_FT232R_USB_UART_A0000000-if00-port0"


def test_a_toolhead_is_never_a_candidate() -> None:
    assert kind_of(TOOLHEAD) == KIND_KLIPPER


def test_klipper_in_the_name_wins_over_a_box_prefix() -> None:
    assert kind_of("usb-MicroPython_Klipper_board-if00") == KIND_KLIPPER


def test_the_box_names_are_candidates() -> None:
    assert kind_of(BAMBU_CORE) == KIND_BOX_CANDIDATE
    assert kind_of(MICROPYTHON_BOARD) == KIND_BOX_CANDIDATE


def test_the_esp32_s3_box_as_named_on_a_u1_is_a_candidate() -> None:
    """Regression: 0.0.4 listed the S3 on a U1 as "not a box name" and never spoke to it."""
    assert kind_of(ESP32_S3_BOX) == KIND_BOX_CANDIDATE


def test_the_esp32_s3_box_is_tried_beside_the_toolheads(tmp_path: Path) -> None:
    devices = serial_devices(by_id_directory_with(tmp_path, [TOOLHEAD, ESP32_S3_BOX]))
    assert [Path(port).name for port in ports_to_try(devices, None)] == [ESP32_S3_BOX]


def test_anything_else_is_only_listed() -> None:
    assert kind_of(SOMETHING_ELSE) == KIND_OTHER


def by_id_directory_with(tmp_path: Path, names: list[str]) -> Path:
    directory = tmp_path / "by-id"
    directory.mkdir()
    for name in names:
        (directory / name).touch()
    return directory


def test_only_candidates_are_tried(tmp_path: Path) -> None:
    devices = serial_devices(
        by_id_directory_with(tmp_path, [TOOLHEAD, SOMETHING_ELSE, MICROPYTHON_BOARD])
    )
    assert [Path(port).name for port in ports_to_try(devices, None)] == [MICROPYTHON_BOARD]


def test_with_no_by_id_directory_there_are_no_devices(tmp_path: Path) -> None:
    assert serial_devices(tmp_path / "not-here") == []


def test_a_pinned_port_is_tried_first(tmp_path: Path) -> None:
    devices = serial_devices(by_id_directory_with(tmp_path, [MICROPYTHON_BOARD]))
    tried = ports_to_try(devices, "/dev/cu.usbmodem101")
    assert tried[0] == "/dev/cu.usbmodem101"
    assert len(tried) == 2  # the pinned port, then the one candidate


def test_a_pinned_port_named_like_a_toolhead_is_refused(tmp_path: Path) -> None:
    devices = serial_devices(by_id_directory_with(tmp_path, [TOOLHEAD]))
    for pinned in (f"/dev/serial/by-id/{TOOLHEAD}", "/dev/ttyACM0", "/dev/ttyUSB3"):
        assert pinned_port_refusal(pinned) is not None, pinned
        assert ports_to_try(devices, pinned) == []


def test_a_pinned_port_with_an_ordinary_name_is_allowed() -> None:
    assert pinned_port_refusal("/dev/cu.usbmodem101") is None
