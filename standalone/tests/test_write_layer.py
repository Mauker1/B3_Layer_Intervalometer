# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The U1's write layer: the Wi-Fi kept first, then the flag."""

from __future__ import annotations

import os
from pathlib import Path

from printer_stand_ins import WIFI_CONFIG, pretend_u1, write_file

from write_layer import KEPT_WIFI_CONFIG, turn_write_layer_on, write_layer_is_on


def test_the_screens_wifi_is_kept_in_userdata_and_linked_before_the_flag(tmp_path: Path) -> None:
    pretend_u1(tmp_path, write_layer_on=False, screen_wifi=True)

    sentence = turn_write_layer_on(tmp_path)

    live_config = tmp_path / "etc/wpa_supplicant.conf"
    assert (tmp_path / "userdata/cfg/wpa_config.conf").read_text() == WIFI_CONFIG
    assert os.readlink(live_config) == str(KEPT_WIFI_CONFIG)
    assert write_layer_is_on(tmp_path)
    assert "kept in /userdata/cfg/wpa_config.conf" in sentence


def test_a_printer_linked_before_keeps_its_saved_network(tmp_path: Path) -> None:
    pretend_u1(tmp_path, write_layer_on=False, screen_wifi=True)
    write_file(tmp_path, str(KEPT_WIFI_CONFIG), "network={\n    ssid=\"kept\"\n}\n")
    live_config = tmp_path / "etc/wpa_supplicant.conf"
    live_config.unlink()
    live_config.symlink_to(str(KEPT_WIFI_CONFIG))

    turn_write_layer_on(tmp_path)

    assert "kept" in (tmp_path / "userdata/cfg/wpa_config.conf").read_text()
    assert os.readlink(live_config) == str(KEPT_WIFI_CONFIG)


def test_a_wired_printer_with_no_saved_network_gets_the_flag_alone(tmp_path: Path) -> None:
    pretend_u1(tmp_path, write_layer_on=False, screen_wifi=False)

    sentence = turn_write_layer_on(tmp_path)

    assert write_layer_is_on(tmp_path)
    assert not (tmp_path / "etc/wpa_supplicant.conf").is_symlink()
    assert not (tmp_path / "userdata/cfg").exists()
    assert "No saved Wi-Fi network" in sentence
