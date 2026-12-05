# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The services the box offers a phone as a Bluetooth shutter remote, in the form the radio takes.

Three services, the way HID over GATT lays a remote out: the HID service (information, report map,
control point, the one input report with its report reference, protocol mode), a battery service
and the device information service. The report map and the report can only be read over an
encrypted link, which is what makes the phone pair before it uses the remote.

The order of the characteristics is the order of the handles the radio hands back, and
`bluetooth_remote.py` unpacks them in that order: change one, change both.

Moved here from the bench check of DESIGN.md check 14, where this layout worked with an Android
phone and an iPhone (measured, ESP32-S3, 2026-11-17). The flag values are from MicroPython's
`bluetooth` documentation.
"""

import bluetooth  # type: ignore[import-not-found]  # MicroPython's own; the tests stand one in
from micropython import const  # type: ignore[import-not-found]  # the same

_FLAG_READ = const(0x0002)
_FLAG_WRITE_NO_RESPONSE = const(0x0004)
_FLAG_NOTIFY = const(0x0010)
_FLAG_READ_ENCRYPTED = const(0x0200)

HID_SERVICE = (
    bluetooth.UUID(0x1812),
    (
        (bluetooth.UUID(0x2A4A), _FLAG_READ),  # HID information
        (bluetooth.UUID(0x2A4B), _FLAG_READ | _FLAG_READ_ENCRYPTED),  # report map
        (bluetooth.UUID(0x2A4C), _FLAG_WRITE_NO_RESPONSE),  # HID control point
        (
            bluetooth.UUID(0x2A4D),  # the one input report
            _FLAG_READ | _FLAG_READ_ENCRYPTED | _FLAG_NOTIFY,
            ((bluetooth.UUID(0x2908), _FLAG_READ),),  # its report reference
        ),
        (bluetooth.UUID(0x2A4E), _FLAG_READ | _FLAG_WRITE_NO_RESPONSE),  # protocol mode
    ),
)
BATTERY_SERVICE = (bluetooth.UUID(0x180F), ((bluetooth.UUID(0x2A19), _FLAG_READ | _FLAG_NOTIFY),))
DEVICE_INFORMATION_SERVICE = (bluetooth.UUID(0x180A), ((bluetooth.UUID(0x2A50), _FLAG_READ),))

SHUTTER_REMOTE_SERVICES = (HID_SERVICE, BATTERY_SERVICE, DEVICE_INFORMATION_SERVICE)
