# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The board's own millisecond tick, counted from the board's start.

It wraps round (on the ESP32 port after about 12 days), so a time between two ticks is always
taken with `ticks_diff`. MicroPython's `time` has both; the tests stand them in.

This file runs on MicroPython. It imports `time` for the tick.
"""

import time


def now_ms() -> int:
    """The board's millisecond tick."""
    return int(time.ticks_ms())  # type: ignore[attr-defined]


def ms_since(start_ms: int) -> int:
    """Milliseconds since a tick, right across the tick counter wrapping round."""
    return int(time.ticks_diff(now_ms(), start_ms))  # type: ignore[attr-defined]
