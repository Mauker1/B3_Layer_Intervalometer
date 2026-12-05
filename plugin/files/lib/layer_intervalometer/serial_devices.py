# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Which serial devices exist, and which of them the service may ever open.

The printer's own serial links sit beside the box: on a Snapmaker U1 the first four `ttyACM`
devices are the toolheads, and opening one takes Klipper down. So devices are known only by their
names under `/dev/serial/by-id`, never by `ttyACM` number, and a name is sorted into one of three
kinds before anything else happens:

- `klipper`: its name says Klipper. Never opened, whatever else it matches.
- `box-candidate`: its name starts like a box's. Opened, and spoken to only with `hello`.
- `other`: everything else. Listed on the page so its name can be read, never opened.

A port pinned by hand (`--box-port`, for a development machine with no `/dev/serial/by-id`, such
as a Mac) is tried before the candidates, unless its name breaks the same rules.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SERIAL_BY_ID_DIRECTORY = Path("/dev/serial/by-id")

KLIPPER_MARK = "Klipper"
BOX_NAME_PREFIXES = (
    # Measured on the U1: the Bambu trigger kit's Core, an ESP32-C3 on its built-in USB unit.
    "usb-Espressif_USB_JTAG_serial_debug_unit_",
    # Measured on the U1 on 2026-11-19: the ESP32-S3 first box on MicroPython 1.29.0, which serves
    # its own USB serial under Espressif's generic names rather than MicroPython's.
    "usb-Espressif_Systems_Espressif_Device_",
    # Inferred and not seen on any board yet: a MicroPython build that names its USB serial
    # after itself. Kept from 0.0.2, where it was the guess for the S3.
    "usb-MicroPython",
)

KIND_KLIPPER = "klipper"
KIND_BOX_CANDIDATE = "box-candidate"
KIND_OTHER = "other"

# A device named by its number rather than by what it is. On the U1 these are toolheads.
NUMBERED_DEVICE = re.compile(r"^tty(ACM|USB)\d+$")


@dataclass(frozen=True)
class SerialDevice:
    """One entry of `/dev/serial/by-id`: its name, the path to open, and its kind."""

    name: str
    path: str
    kind: str


def kind_of(device_name: str) -> str:
    if KLIPPER_MARK in device_name:
        return KIND_KLIPPER
    if device_name.startswith(BOX_NAME_PREFIXES):
        return KIND_BOX_CANDIDATE
    return KIND_OTHER


def serial_devices(by_id_directory: Path) -> list[SerialDevice]:
    """Every serial device by name, sorted. None when the directory does not exist."""
    if not by_id_directory.is_dir():
        return []
    return [
        SerialDevice(entry.name, str(entry), kind_of(entry.name))
        for entry in sorted(by_id_directory.iterdir())
    ]


def pinned_port_refusal(pinned_port: str) -> str | None:
    """Why a port pinned by hand may not be opened, or None when it may."""
    port_name = Path(pinned_port).name
    if KLIPPER_MARK in port_name:
        return "its name says Klipper"
    if NUMBERED_DEVICE.match(port_name):
        return "it is named by number, which on a printer can be a toolhead"
    return None


def ports_to_try(devices: list[SerialDevice], pinned_port: str | None) -> list[str]:
    """The ports that may be spoken to, in order: the pinned one, then the box candidates."""
    candidates = [device.path for device in devices if device.kind == KIND_BOX_CANDIDATE]
    if pinned_port is None or pinned_port_refusal(pinned_port) is not None:
        return candidates
    return [pinned_port, *[path for path in candidates if path != pinned_port]]
