# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""One run of the free-running timer: when it started, when it stops or stopped, and its shots.

Counted the way a print's shots are (`shot_record.py`): asked, confirmed when the box answered
with an output `ok`, missed otherwise with the reason. Plain logic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from layer_intervalometer.shot_record import missed_reason


@dataclass
class TimerRun:
    """One run of the timer, as the page shows it."""

    started_at: float
    stops_at: float | None
    ended: str | None = None
    asked: int = 0
    confirmed: int = 0
    missed: dict[str, int] = field(default_factory=dict)

    def as_report(self) -> dict[str, Any]:
        return {
            "started_at": self.started_at,
            "stops_at": self.stops_at,
            "ended": self.ended,
            "asked": self.asked,
            "confirmed": self.confirmed,
            "missed": dict(self.missed),
        }

    def shot_taken(self, shot_report: dict[str, Any]) -> None:
        reason = missed_reason(shot_report)
        self.asked += 1
        if reason is None:
            self.confirmed += 1
            return
        self.missed[reason] = self.missed.get(reason, 0) + 1
