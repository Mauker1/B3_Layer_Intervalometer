# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The whole install on a pretend Klipper host, shaped on his Ender 2 Pro."""

from __future__ import annotations

from pathlib import Path

import pytest
from install_runs import PrinterRun
from printer_stand_ins import ASVC, HOST_HOME, HOST_USER, pretend_klipper_host, unpacked_tarball

from nginx_site import INCLUDE_MARK

HOME = HOST_HOME.lstrip("/")
UNIT = "etc/systemd/system/layer-intervalometer.service"


@pytest.fixture
def host_run(tmp_path: Path) -> PrinterRun:
    root = tmp_path / "printer"
    runner = pretend_klipper_host(root)
    return PrinterRun(root, unpacked_tarball(tmp_path), runner)


def test_the_unit_runs_the_manifests_command_as_klippers_user(host_run: PrinterRun) -> None:
    host_run.install()

    unit = (host_run.root / UNIT).read_text()
    assert f"User={HOST_USER}\n" in unit
    assert f"ExecStart=/usr/bin/python3 -u {HOST_HOME}/layer-intervalometer/files/bin/" in unit
    assert f"--settings-file {HOST_HOME}/printer_data/layer-intervalometer/settings.json" in unit
    assert f"StandardOutput=append:{HOST_HOME}/printer_data/logs/layer-intervalometer.log" in unit
    assert "Restart=on-failure" in unit


def test_the_files_go_to_klippers_user_and_systemd_starts_it(host_run: PrinterRun) -> None:
    host_run.install()

    assert host_run.runner.commands[2:] == [
        f"chown -R {HOST_USER}: {HOST_HOME}/layer-intervalometer "
        f"{HOST_HOME}/printer_data/layer-intervalometer "
        f"{HOST_HOME}/printer_data/logs/layer-intervalometer.log",
        "nginx -t",
        "nginx -s reload",
        "systemctl daemon-reload",
        "systemctl enable layer-intervalometer",
        "systemctl restart layer-intervalometer",
    ]
    assert INCLUDE_MARK in (host_run.root / "etc/nginx/sites-available/mainsail").read_text()


def test_moonraker_may_manage_the_service_and_its_name_is_listed_once(host_run: PrinterRun) -> None:
    host_run.install()
    host_run.install()

    asvc = (host_run.root / HOME / "printer_data/moonraker.asvc").read_text()
    assert asvc == ASVC + "layer-intervalometer\n"
