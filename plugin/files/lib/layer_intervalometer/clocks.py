# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The two clocks the service reads, together, so a test can hand in pretend ones.

The wall clock dates what the page shows (when a print started, when the timer stops). The
monotonic clock measures intervals, because the wall clock jumps: on the U1 it was seen five days
behind at boot until the network set it (file 17 of the handoffs, 2026-11-21).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Clocks:
    wall: Callable[[], float] = time.time
    monotonic: Callable[[], float] = time.monotonic


SYSTEM_CLOCKS = Clocks()
