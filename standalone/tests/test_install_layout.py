# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Telling a U1 from a Klipper host, and refusing what is neither."""

from __future__ import annotations

from pathlib import Path, PurePosixPath

import pytest
from printer_stand_ins import (
    HOST_HOME,
    HOST_USER,
    RecordingRunner,
    pretend_klipper_host,
    pretend_u1,
)

from install_layout import KLIPPER_HOST, SNAPMAKER_U1, detect_layout, refuse_beside_bespok3d
from refusal import InstallRefusedError


def test_a_u1_is_known_by_its_overlay_script(tmp_path: Path) -> None:
    pretend_u1(tmp_path, write_layer_on=True, screen_wifi=False)

    layout = detect_layout(tmp_path, RecordingRunner())

    assert layout.printer_kind == SNAPMAKER_U1
    assert layout.code_dir == PurePosixPath("/userdata/layer-intervalometer")
    assert layout.boot_file == PurePosixPath("/etc/init.d/S95layer-intervalometer")
    assert layout.service_owner == "root"


def test_a_klipper_host_gets_its_folders_from_klippers_own_user(tmp_path: Path) -> None:
    runner = pretend_klipper_host(tmp_path)

    layout = detect_layout(tmp_path, runner)

    assert layout.printer_kind == KLIPPER_HOST
    assert layout.service_owner == HOST_USER
    assert layout.code_dir == PurePosixPath(f"{HOST_HOME}/layer-intervalometer")
    assert layout.data_dir == PurePosixPath(f"{HOST_HOME}/printer_data/layer-intervalometer")
    expected_log = f"{HOST_HOME}/printer_data/logs/layer-intervalometer.log"
    assert layout.log_file == PurePosixPath(expected_log)


def test_a_machine_that_is_neither_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InstallRefusedError, match="neither a Snapmaker U1"):
        detect_layout(tmp_path, RecordingRunner())


def test_a_host_without_printer_data_is_refused(tmp_path: Path) -> None:
    runner = pretend_klipper_host(tmp_path)
    (tmp_path / "home" / HOST_USER / "printer_data").rename(tmp_path / "elsewhere")

    with pytest.raises(InstallRefusedError, match="printer_data does not exist"):
        detect_layout(tmp_path, runner)


def test_bespok3ds_copy_of_the_plugin_stops_the_install(tmp_path: Path) -> None:
    pretend_u1(tmp_path, write_layer_on=True, screen_wifi=False)
    (tmp_path / "userdata/bespok3d/usr/local/plugins/layer-intervalometer").mkdir(parents=True)

    with pytest.raises(InstallRefusedError, match="Bespok3d has this plugin installed"):
        refuse_beside_bespok3d(tmp_path)
