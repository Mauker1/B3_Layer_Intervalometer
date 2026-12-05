# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The companion's log: stdout, which the daemon already captures per plugin.

Both processes call it: the companion, and the camera process it starts, which begins as a fresh
interpreter and so has no logging of its own until it sets it up.
"""

from __future__ import annotations

import logging
import sys
from typing import TextIO

# The layout the plugin's own log uses, so the two read alike side by side.
LOG_FORMAT = "%(asctime)s %(name)s: %(message)s"


def start_logging(stream: TextIO | None = None) -> None:
    """Our log to stdout. Ours alone: not the root logger, and nothing propagated to it."""
    handler = logging.StreamHandler(stream or sys.stdout)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    ours = logging.getLogger("bespok3d")
    ours.handlers.clear()
    ours.addHandler(handler)
    ours.setLevel(logging.INFO)
    ours.propagate = False
