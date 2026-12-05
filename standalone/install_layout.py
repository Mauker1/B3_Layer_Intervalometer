# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where an install goes on each kind of printer, and how to tell which kind this one is.

Every path here is a path on the printer. `on_disk` turns one into the file behind it, which is
the same path on a printer and a path under a folder in the tests (DESIGN.md section 4.9).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from refusal import InstallRefusedError
from system_commands import CommandRunner

SERVICE_NAME = "layer-intervalometer"
SNAPMAKER_U1 = "snapmaker-u1"
KLIPPER_HOST = "klipper-host"

# The stock U1's overlay script (read on his U1, 2026-11-27); nothing else ships it.
U1_OVERLAY_SCRIPT = PurePosixPath("/etc/init.d/S01aoverlayfs")
U1_USERDATA = PurePosixPath("/userdata")
# Klipper's config on a U1 (`/printer/info`, measured 2026-11-29), and the firmware's own copy it
# is restored from at boot while Advanced mode is off (handoff file 04).
U1_KLIPPER_CONFIG = PurePosixPath("/home/lava/printer_data/config")
U1_FIRMWARE_CONFIG_COPY = PurePosixPath("/home/lava/origin_printer_data/config")
# Bespok3d's copy of this plugin on a U1. The two installs are one or the other, never both.
BESPOK3D_COPY = PurePosixPath("/userdata/bespok3d/usr/local/plugins/layer-intervalometer")
PASSWD_HOME_FIELD = 5
PRINTER_CFG_NAME = "printer.cfg"


@dataclass(frozen=True)
class InstallLayout:
    """Every place an install touches, as paths on the printer."""

    printer_kind: str
    code_dir: PurePosixPath
    data_dir: PurePosixPath
    log_file: PurePosixPath
    boot_file: PurePosixPath
    service_owner: str
    moonraker_services_file: PurePosixPath | None
    # Where `printer.cfg` is, and the firmware's own copy of that folder where there is one.
    klipper_config_dir: PurePosixPath
    firmware_config_copy_dir: PurePosixPath | None


def on_disk(root: Path, printer_path: PurePosixPath) -> Path:
    """The file behind a printer path: itself on a printer, under `root` in the tests."""
    return root / printer_path.relative_to("/")


def followed(root: Path, link_or_file: Path) -> Path:
    """One symbolic link followed, with an absolute target kept under `root`."""
    if not link_or_file.is_symlink():
        return link_or_file
    target = os.readlink(link_or_file)
    if target.startswith("/"):
        return on_disk(root, PurePosixPath(target))
    return link_or_file.parent / target


def u1_layout() -> InstallLayout:
    code_dir = U1_USERDATA / SERVICE_NAME
    return InstallLayout(
        printer_kind=SNAPMAKER_U1,
        code_dir=code_dir,
        data_dir=code_dir / "var",
        log_file=code_dir / "var" / f"{SERVICE_NAME}.log",
        boot_file=PurePosixPath(f"/etc/init.d/S95{SERVICE_NAME}"),
        service_owner="root",
        moonraker_services_file=None,
        klipper_config_dir=U1_KLIPPER_CONFIG,
        firmware_config_copy_dir=U1_FIRMWARE_CONFIG_COPY,
    )


def klipper_host_layout(klipper_user: str, home: PurePosixPath) -> InstallLayout:
    printer_data = home / "printer_data"
    return InstallLayout(
        printer_kind=KLIPPER_HOST,
        code_dir=home / SERVICE_NAME,
        data_dir=printer_data / SERVICE_NAME,
        log_file=printer_data / "logs" / f"{SERVICE_NAME}.log",
        boot_file=PurePosixPath(f"/etc/systemd/system/{SERVICE_NAME}.service"),
        service_owner=klipper_user,
        moonraker_services_file=printer_data / "moonraker.asvc",
        klipper_config_dir=printer_data / "config",
        firmware_config_copy_dir=None,
    )


def detect_layout(root: Path, runner: CommandRunner) -> InstallLayout:
    """A U1 by its overlay script; otherwise a host whose Klipper runs under its own user."""
    if on_disk(root, U1_OVERLAY_SCRIPT).is_file() and on_disk(root, U1_USERDATA).is_dir():
        return u1_layout()
    klipper_user = klipper_service_user(runner)
    home = home_of(klipper_user, runner)
    if not on_disk(root, home / "printer_data").is_dir():
        raise InstallRefusedError(
            f"Klipper runs as {klipper_user}, but {home}/printer_data does not exist, so the "
            "installer does not know where Moonraker keeps its files."
        )
    return klipper_host_layout(klipper_user, home)


def klipper_service_user(runner: CommandRunner) -> str:
    outcome = runner.run(["systemctl", "show", "--property=User", "--value", "klipper"])
    klipper_user = outcome.output.strip()
    if outcome.succeeded and klipper_user:
        return klipper_user
    raise InstallRefusedError(
        "This is neither a Snapmaker U1 nor a printer whose Klipper runs as a systemd service "
        "under its own user, so the installer does not know where anything goes."
    )


def home_of(user: str, runner: CommandRunner) -> PurePosixPath:
    outcome = runner.run(["getent", "passwd", user])
    fields = outcome.output.strip().split(":")
    if outcome.succeeded and len(fields) > PASSWD_HOME_FIELD and fields[PASSWD_HOME_FIELD]:
        return PurePosixPath(fields[PASSWD_HOME_FIELD])
    raise InstallRefusedError(f"The home folder of {user}, who runs Klipper, could not be read.")


def refuse_beside_bespok3d(root: Path) -> None:
    if not on_disk(root, BESPOK3D_COPY).exists():
        return
    raise InstallRefusedError(
        "Bespok3d has this plugin installed already. Uninstall it in the Bespok3d app first: the "
        "two would share the port, the box and the web addresses."
    )
