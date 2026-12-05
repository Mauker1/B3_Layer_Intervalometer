# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The USB camera companion of Layer Intervalometer (DESIGN.md section 4.8).

A camera on the printer's USB, released through gphoto2, answering Layer Intervalometer's line
protocol on a Unix socket as a box does.
"""

from layer_intervalometer_usb.service_identity import SERVICE_NAME, SERVICE_VERSION, version_in

__all__ = ["SERVICE_NAME", "SERVICE_VERSION", "version_in"]
