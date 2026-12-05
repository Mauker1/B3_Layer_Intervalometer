# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The whole install on a pretend U1, from the real tarball of this repo."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from install_runs import PrinterRun
from printer_stand_ins import MOONRAKER_SITE, RecordingRunner, pretend_u1, unpacked_tarball

from nginx_site import INCLUDE_MARK
from refusal import InstallRefusedError
from system_commands import CommandOutcome

CODE_DIR = "userdata/layer-intervalometer"
BOOT_FILE = "etc/init.d/S95layer-intervalometer"
SITE = "etc/nginx/sites-available/fluidd"


@pytest.fixture
def u1_run(tmp_path: Path) -> PrinterRun:
    root = pretend_u1(tmp_path / "printer", write_layer_on=False, screen_wifi=True)
    return PrinterRun(root, unpacked_tarball(tmp_path), RecordingRunner())


def test_a_fresh_u1_gets_everything_and_the_service_starts(u1_run: PrinterRun) -> None:
    u1_run.install()

    root = u1_run.root
    assert (root / "oem/.debug").exists()
    assert json.loads((root / CODE_DIR / "manifest.json").read_text())["name"]
    assert (root / CODE_DIR / "files/bin/layer-intervalometer.py").is_file()
    assert (root / CODE_DIR / "standalone/uninstall.py").is_file()
    assert not (root / CODE_DIR / "standalone/tests").exists()
    assert (root / CODE_DIR / "var").is_dir()
    assert INCLUDE_MARK in (root / SITE).read_text()
    assert (root / "etc/nginx/sites-enabled/fluidd").is_symlink()
    assert u1_run.runner.commands == [
        "nginx -t",
        "nginx -s reload",
        "/etc/init.d/S95layer-intervalometer start",
    ]


def test_the_boot_script_is_shell_that_starts_the_manifests_command(u1_run: PrinterRun) -> None:
    u1_run.install()

    boot_file = u1_run.root / BOOT_FILE
    script = boot_file.read_text()
    assert "/userdata/layer-intervalometer/files/bin/layer-intervalometer.py" in script
    assert 'LOG_FILE="/userdata/layer-intervalometer/var/layer-intervalometer.log"' in script
    assert boot_file.stat().st_mode & 0o111
    subprocess.run(["sh", "-n", str(boot_file)], check=True)


def test_without_a_yes_a_u1_is_left_exactly_as_it_was(u1_run: PrinterRun) -> None:
    u1_run.approve_write_layer = False

    with pytest.raises(InstallRefusedError, match="nothing was changed"):
        u1_run.install()

    assert not (u1_run.root / "oem/.debug").exists()
    assert not (u1_run.root / CODE_DIR).exists()
    assert (u1_run.root / SITE).read_text() == MOONRAKER_SITE
    assert u1_run.runner.commands == []


def test_running_it_again_keeps_the_settings_and_stops_the_old_service(u1_run: PrinterRun) -> None:
    u1_run.install()
    settings = u1_run.root / CODE_DIR / "var/settings.json"
    settings.write_text('{"take_pictures": true}')
    u1_run.runner.commands.clear()

    u1_run.install()

    assert settings.read_text() == '{"take_pictures": true}'
    assert (u1_run.root / SITE).read_text().count(INCLUDE_MARK) == 1
    assert u1_run.runner.commands == [
        "/etc/init.d/S95layer-intervalometer stop",
        "/etc/init.d/S95layer-intervalometer start",
    ]


def test_a_refused_web_line_leaves_no_boot_file(u1_run: PrinterRun) -> None:
    u1_run.runner.answers["nginx -t"] = CommandOutcome(1, "emerg: unknown directive")

    with pytest.raises(InstallRefusedError, match="change was undone"):
        u1_run.install()

    assert not (u1_run.root / BOOT_FILE).exists()
    assert (u1_run.root / SITE).read_text() == MOONRAKER_SITE
