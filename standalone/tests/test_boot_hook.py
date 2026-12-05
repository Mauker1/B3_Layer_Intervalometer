# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The line in the U1's stock boot script that starts the service at boot (`boot_hook.py`).

On his second U1 (2026-11-30) the service did not start after a reboot: `rcS` lists its scripts
before the write layer is mounted, so our own `S95layer-intervalometer` was never on the list.
"""

from __future__ import annotations

import subprocess
from pathlib import Path, PurePosixPath

import pytest
from install_runs import PrinterRun
from printer_stand_ins import (
    INPUT_EVENT_DAEMON_SCRIPT,
    RecordingRunner,
    pretend_u1,
    unpacked_tarball,
)

from boot_hook import HOOK_MARK, hook_line, with_hook, without_hook
from refusal import InstallRefusedError

HOOKED_SCRIPT = "etc/init.d/S99input-event-daemon"
BOOT_FILE = PurePosixPath("/etc/init.d/S95layer-intervalometer")


@pytest.fixture
def u1_run(tmp_path: Path) -> PrinterRun:
    root = pretend_u1(tmp_path / "printer", write_layer_on=False, screen_wifi=True)
    return PrinterRun(root, unpacked_tarball(tmp_path), RecordingRunner())


def test_the_line_goes_right_after_the_first_line_above_the_scripts_own_exit() -> None:
    hooked = with_hook(INPUT_EVENT_DAEMON_SCRIPT, BOOT_FILE).splitlines()
    assert hooked[0] == "#! /bin/sh"
    assert hooked[1] == hook_line(BOOT_FILE).rstrip("\n")
    assert hooked.index("[ -f /usr/bin/input-event-daemon ] || exit 0") > 1


def test_the_line_is_added_once_and_taken_out_to_the_byte() -> None:
    hooked = with_hook(INPUT_EVENT_DAEMON_SCRIPT, BOOT_FILE)
    assert with_hook(hooked, BOOT_FILE) == hooked
    assert hooked.count(HOOK_MARK) == 1
    assert without_hook(hooked) == INPUT_EVENT_DAEMON_SCRIPT


@pytest.mark.parametrize(
    "odd_script",
    ["", "no shebang\ncase \"$1\" in\nesac\n", "#!/bin/sh\nexec /usr/bin/something\n"],
)
def test_a_script_that_is_not_the_stock_one_is_refused(odd_script: str) -> None:
    with pytest.raises(InstallRefusedError, match="not the script"):
        with_hook(odd_script, BOOT_FILE)


def test_at_boot_the_line_starts_our_script_and_only_with_start(tmp_path: Path) -> None:
    # The real shell runs the hooked script; the input event daemon is absent here, so the
    # script's own guard exits right after our line, as it would on a U1 without that program.
    calls = tmp_path / "calls"
    our_script = tmp_path / "S95layer-intervalometer"
    our_script.write_text(f'#!/bin/sh\necho "$1" >> {calls}\n')
    our_script.chmod(0o755)
    hooked = tmp_path / "S99input-event-daemon"
    hooked.write_text(with_hook(INPUT_EVENT_DAEMON_SCRIPT, PurePosixPath(str(our_script))))
    for action in ("start", "stop"):
        subprocess.run(["sh", str(hooked), action], check=True)
    assert calls.read_text() == "start\n"


def test_the_install_hooks_the_stock_script_and_the_uninstall_unhooks_it(
    u1_run: PrinterRun,
) -> None:
    u1_run.install()
    u1_run.install()
    script = u1_run.root / HOOKED_SCRIPT
    assert script.read_text().count(HOOK_MARK) == 1

    u1_run.uninstall()
    assert script.read_text() == INPUT_EVENT_DAEMON_SCRIPT


def test_a_u1_without_the_stock_script_is_refused_before_anything_changes(
    u1_run: PrinterRun,
) -> None:
    (u1_run.root / HOOKED_SCRIPT).unlink()

    with pytest.raises(InstallRefusedError, match="Nothing was changed"):
        u1_run.install()

    assert not (u1_run.root / "oem/.debug").exists()
    assert not (u1_run.root / "userdata/layer-intervalometer").exists()
    assert u1_run.runner.commands == []
