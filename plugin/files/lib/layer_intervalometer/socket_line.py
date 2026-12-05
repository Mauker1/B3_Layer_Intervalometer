# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The USB camera companion's Unix socket as lines of text (DESIGN.md section 4.8).

The companion package `layer-intervalometer-usb` answers the box's line protocol on a socket
instead of a serial port, so to the rest of the service it is one more box. Connecting never
waits long: a socket file left behind by a companion that has stopped refuses at once.
"""

from __future__ import annotations

import socket

from layer_intervalometer.descriptor_line import DescriptorLine

# The same constant is in the companion. Not an argument on either side, so the B3 install and the
# standalone install agree without a setting; /tmp is the one place both the U1's root and the
# Ender's user can write, and the socket is gone after a reboot anyway.
COMPANION_SOCKET_PATH = "/tmp/layer-intervalometer-usb.sock"
CONNECT_TIMEOUT_S = 1.0


class SocketLine(DescriptorLine):
    """One connection to the companion. Holds the socket so its descriptor stays open."""

    def __init__(self, socket_path: str) -> None:
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            connection.settimeout(CONNECT_TIMEOUT_S)
            connection.connect(socket_path)
            connection.setblocking(False)
        except Exception:
            connection.close()
            raise
        self.connection = connection
        super().__init__(socket_path, connection.fileno())

    def close(self) -> None:
        self.connection.close()
