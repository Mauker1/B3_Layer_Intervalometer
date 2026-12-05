# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The uninstall takes out what the install put in, and keeps the data unless asked."""

from __future__ import annotations

import os
from pathlib import Path

from install_runs import PrinterRun
from printer_stand_ins import (
    ASVC,
    HOST_HOME,
    MOONRAKER_SITE,
    RecordingRunner,
    pretend_klipper_host,
    pretend_u1,
    unpacked_tarball,
)

CODE_DIR = "userdata/layer-intervalometer"


def installed_u1(tmp_path: Path) -> PrinterRun:
    root = pretend_u1(tmp_path / "printer", write_layer_on=False, screen_wifi=True)
    u1_run = PrinterRun(root, unpacked_tarball(tmp_path), RecordingRunner())
    u1_run.install()
    (root / CODE_DIR / "var/settings.json").write_text("{}")
    u1_run.runner.commands.clear()
    return u1_run


def test_a_u1_gets_its_site_back_and_keeps_its_settings(tmp_path: Path) -> None:
    u1_run = installed_u1(tmp_path)

    u1_run.uninstall()

    root = u1_run.root
    assert not (root / "etc/init.d/S95layer-intervalometer").exists()
    assert (root / "etc/nginx/sites-available/fluidd").read_text() == MOONRAKER_SITE
    assert sorted(os.listdir(root / CODE_DIR)) == ["var"]
    assert (root / CODE_DIR / "var/settings.json").exists()
    assert (root / "oem/.debug").exists()
    assert u1_run.runner.commands == [
        "/etc/init.d/S95layer-intervalometer stop",
        "nginx -t",
        "nginx -s reload",
    ]


def test_asked_to_remove_the_data_too_nothing_is_left(tmp_path: Path) -> None:
    u1_run = installed_u1(tmp_path)

    u1_run.uninstall(remove_data=True)

    assert not (u1_run.root / CODE_DIR).exists()


def test_uninstalling_twice_changes_nothing_the_second_time(tmp_path: Path) -> None:
    u1_run = installed_u1(tmp_path)
    u1_run.uninstall(remove_data=True)
    u1_run.runner.commands.clear()

    u1_run.uninstall()

    assert u1_run.runner.commands == []
    assert "not installed here" in u1_run.reports[-1]


def test_a_klipper_host_loses_the_unit_and_the_moonraker_entry(tmp_path: Path) -> None:
    root = tmp_path / "printer"
    host_run = PrinterRun(root, unpacked_tarball(tmp_path), pretend_klipper_host(root))
    host_run.install()
    host_run.runner.commands.clear()

    host_run.uninstall()

    assert not (root / "etc/systemd/system/layer-intervalometer.service").exists()
    assert (root / HOST_HOME.lstrip("/") / "printer_data/moonraker.asvc").read_text() == ASVC
    assert host_run.runner.commands[2:] == [
        "systemctl stop layer-intervalometer",
        "systemctl disable layer-intervalometer",
        "systemctl daemon-reload",
        "nginx -t",
        "nginx -s reload",
    ]
