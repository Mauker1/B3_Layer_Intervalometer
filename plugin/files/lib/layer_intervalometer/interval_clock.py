# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A countdown to the next picture by time, that only counts while told to. Plain logic.

Both time modes run on one: "time during a print" counts only while the print is printing
(`print_clock.py` says when it starts and stops), and the free-running timer counts unless a
print has paused it (`free_running_timer.py`). Either way a pause does not end in a burst of
pictures: the time not counted is simply not counted.

The interval is read at every tick, so a change applies at once: a shorter interval brings the
next picture closer, never further away.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class IntervalClock:
    """Seconds of counted time left until the next picture, or None while stopped."""

    left_s: float | None = None
    last_tick: float | None = None

    @property
    def running(self) -> bool:
        return self.left_s is not None

    def start(self, first_picture_in_s: float) -> None:
        """Start counting from the next tick: time before the start is never counted."""
        self.left_s = first_picture_in_s
        self.last_tick = None

    def stop(self) -> None:
        self.left_s = None

    def tick(self, now: float, counting: bool, interval_s: float) -> bool:
        """Count the time since the last tick if counting. True when a picture is due."""
        since_last = 0.0 if self.last_tick is None else max(0.0, now - self.last_tick)
        self.last_tick = now
        if self.left_s is None or not counting:
            return False
        self.left_s = min(self.left_s, interval_s) - since_last
        if self.left_s > 0:
            return False
        self.left_s = interval_s
        return True
