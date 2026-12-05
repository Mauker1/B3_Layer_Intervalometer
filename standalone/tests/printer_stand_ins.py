# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pretend printers under a folder, and a command runner that only records.

The U1 is shaped on what his U1 showed on 2026-11-27 and the host on his Ender 2 Pro (DESIGN.md
section 4.9): the overlay script, `/userdata`, the `fluidd` site behind a relative link and the
`apiserver` upstream in `conf.d` for the one; a Klipper user, `printer_data` with its
`moonraker.asvc`, and a `mainsail` site behind an absolute link for the other.
"""

from __future__ import annotations

import os
import tarfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from build_tarball import build_standalone_tarball
from system_commands import CommandOutcome

REPO_ROOT = Path(__file__).resolve().parents[2]
HOST_USER = "maker"
HOST_HOME = f"/home/{HOST_USER}"

MOONRAKER_SITE = """server {
    listen 80;
    server_name _;

    location / {
        root /home/lava/fluidd;
    }

    location /websocket {
        proxy_pass http://apiserver/websocket;
    }
}
"""
UPSTREAMS = """upstream apiserver {
    ip_hash;
    server 127.0.0.1:7125;
}
"""
NGINX_MAIN = """http {
    include /etc/nginx/conf.d/*.conf;
    include /etc/nginx/sites-enabled/*;
}
"""
WIFI_CONFIG = 'ctrl_interface=/var/run/wpa_supplicant\nnetwork={\n    ssid="example"\n}\n'
ASVC = "klipper_mcu\nwebcamd\nmoonraker\n"
PRINTER_CFG = """[include printer_base.cfg]

[printer]
kinematics: corexy

#*# <---------------------- SAVE_CONFIG ---------------------->
#*# DO NOT EDIT THIS BLOCK OR BELOW. The contents are auto-generated.
#*#
#*# [probe]
#*# z_offset = 1.000
"""
U1_PRINTER_CFG = "/home/lava/printer_data/config/printer.cfg"
U1_FIRMWARE_PRINTER_CFG = "/home/lava/origin_printer_data/config/printer.cfg"
HOST_PRINTER_CFG = "/home/maker/printer_data/config/printer.cfg"


@dataclass
class RecordingRunner:
    """Answers every command with success unless told otherwise, and keeps the list."""

    answers: dict[str, CommandOutcome] = field(default_factory=dict)
    commands: list[str] = field(default_factory=list)

    def run(self, command: Sequence[str]) -> CommandOutcome:
        command_line = " ".join(command)
        self.commands.append(command_line)
        return self.answers.get(command_line, CommandOutcome(0, ""))


def write_file(root: Path, printer_path: str, text: str) -> Path:
    file = root / printer_path.lstrip("/")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")
    return file


def nginx_files(root: Path, site_name: str, absolute_link: bool) -> None:
    write_file(root, "/etc/nginx/nginx.conf", NGINX_MAIN)
    write_file(root, "/etc/nginx/conf.d/upstreams.conf", UPSTREAMS)
    write_file(root, f"/etc/nginx/sites-available/{site_name}", MOONRAKER_SITE)
    enabled = root / "etc/nginx/sites-enabled"
    enabled.mkdir(parents=True)
    absolute_target = f"/etc/nginx/sites-available/{site_name}"
    relative_target = f"../sites-available/{site_name}"
    os.symlink(absolute_target if absolute_link else relative_target, enabled / site_name)


# The stock script as read on his second U1, 2026-11-30, shortened to its shape.
INPUT_EVENT_DAEMON_SCRIPT = """#! /bin/sh

[ -f /usr/bin/input-event-daemon ] || exit 0

start() {
\tinput-event-daemon
}

case "$1" in
  start)
\tstart
\t;;
esac

exit $?
"""


def pretend_u1(root: Path, write_layer_on: bool, screen_wifi: bool) -> Path:
    write_file(root, "/etc/init.d/S01aoverlayfs", "#!/bin/sh\n")
    write_file(root, "/etc/init.d/S99input-event-daemon", INPUT_EVENT_DAEMON_SCRIPT)
    (root / "userdata").mkdir(parents=True)
    (root / "oem").mkdir(parents=True)
    write_file(root, "/etc/wpa_supplicant.conf", "ctrl_interface=/var/run/wpa_supplicant\n")
    nginx_files(root, "fluidd", absolute_link=False)
    if write_layer_on:
        (root / "oem/.debug").touch()
    if screen_wifi:
        write_file(root, "/oem/printer_data/gui/wpa_supplicant.conf", WIFI_CONFIG)
    write_file(root, U1_PRINTER_CFG, PRINTER_CFG)
    write_file(root, U1_FIRMWARE_PRINTER_CFG, PRINTER_CFG)
    return root


def pretend_klipper_host(root: Path) -> RecordingRunner:
    write_file(root, f"{HOST_HOME}/printer_data/moonraker.asvc", ASVC)
    (root / f"{HOST_HOME}/printer_data/logs".lstrip("/")).mkdir(parents=True)
    (root / "etc/systemd/system").mkdir(parents=True)
    write_file(root, HOST_PRINTER_CFG, PRINTER_CFG)
    nginx_files(root, "mainsail", absolute_link=True)
    return RecordingRunner(
        answers={
            "systemctl show --property=User --value klipper": CommandOutcome(0, f"{HOST_USER}\n"),
            f"getent passwd {HOST_USER}": CommandOutcome(
                0, f"{HOST_USER}:x:1000:1000::{HOST_HOME}:/bin/bash\n"
            ),
        }
    )


def unpacked_tarball(work_dir: Path) -> Path:
    """The real tarball of this repo, built and unpacked as a person would on the printer."""
    tarball = build_standalone_tarball(REPO_ROOT, work_dir / "dist")
    with tarfile.open(tarball) as archive:
        archive.extractall(work_dir / "unpacked", filter="data")
    return next((work_dir / "unpacked").iterdir())
