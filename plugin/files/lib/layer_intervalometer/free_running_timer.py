# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The free-running timer: a picture every so often, printing or not, on a thread of its own.

DESIGN.md 4.4, shot modes (2026-11-21), and your calls of 2026-11-25:

- **Started and stopped from the page**, never stored as on: a restart of the service or the
  printer ends it, and nothing starts it again on its own (a camera that begins firing by itself
  after a power cut would be a surprise). Starting it is the deliberate act, so it does not wait
  for "Take pictures", which is about prints.
- **The first picture is taken at the start**, then one every interval.
- **It stops by itself after the hours set** (8 unless changed; 0 means never).
- **A print that starts while it runs**: both fire (the default), or the timer pauses while the
  printer is following a print and goes on afterwards. Its pictures go through the same shot
  spacing as the print's, so two never come closer than the minimum gap.

The timer keeps the last run's record (`timer_run.py`). It is not written to a file: a run ends
with the service anyway.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any, Protocol

from layer_intervalometer.clocks import SYSTEM_CLOCKS, Clocks
from layer_intervalometer.interval_clock import IntervalClock
from layer_intervalometer.setting_checks import PAUSE_TIMER
from layer_intervalometer.settings import IntervalometerSettings
from layer_intervalometer.timer_run import TimerRun

TICK_S = 1.0
SECONDS_AN_HOUR = 3600.0
TIMER_SHOT = "timer shot"
STOPPED_FROM_THE_PAGE = "stopped"
TIME_LIMIT_REACHED = "time-limit"


def deadline(now: float, limit_s: float) -> float | None:
    """When a run started now ends by itself, or None for a limit of 0: no limit."""
    return now + limit_s if limit_s > 0 else None


class ShotTaker(Protocol):
    def fire_shot(self, occasion: str) -> dict[str, Any]: ...


class FreeRunningTimer:
    """The current or last run, and the countdown to its next picture."""

    def __init__(
        self,
        box: ShotTaker,
        settings: Callable[[], IntervalometerSettings],
        print_followed: Callable[[], bool],
        clocks: Clocks = SYSTEM_CLOCKS,
    ) -> None:
        self.box = box
        self.settings = settings
        self.print_followed = print_followed
        self.clocks = clocks
        self.lock = threading.Lock()
        self.countdown = IntervalClock()
        self.run_record: TimerRun | None = None
        self.stops_at_monotonic: float | None = None
        self.stopping = threading.Event()

    def start(self) -> dict[str, Any]:
        """Start a run, unless one is running. The first picture is due at once."""
        with self.lock:
            if self.countdown.running:
                return self.report_held()
            limit_s = self.settings().timer_stop_after_h * SECONDS_AN_HOUR
            self.run_record = TimerRun(self.clocks.wall(), deadline(self.clocks.wall(), limit_s))
            self.stops_at_monotonic = deadline(self.clocks.monotonic(), limit_s)
            self.countdown.start(0.0)
            return self.report_held()

    def stop(self, reason: str = STOPPED_FROM_THE_PAGE) -> dict[str, Any]:
        with self.lock:
            self.end_run(reason)
            return self.report_held()

    def end_run(self, reason: str) -> None:
        if self.countdown.running and self.run_record is not None:
            self.run_record.ended = reason
        self.countdown.stop()

    def tick(self) -> None:
        """One step: end the run at its limit, or fire when the countdown says a picture is due."""
        settings = self.settings()
        counting = not (
            settings.timer_during_a_print == PAUSE_TIMER and self.print_followed()
        )
        with self.lock:
            now = self.clocks.monotonic()
            if self.stops_at_monotonic is not None and now >= self.stops_at_monotonic:
                self.end_run(TIME_LIMIT_REACHED)
            due = self.countdown.tick(now, counting, settings.timer_interval_s)
        if not due:
            return
        shot_report = self.box.fire_shot(TIMER_SHOT)
        with self.lock:
            if self.run_record is not None:
                self.run_record.shot_taken(shot_report)

    def report_held(self) -> dict[str, Any]:
        """What `/status` and the start and stop routes answer. Under the lock."""
        run = None if self.run_record is None else self.run_record.as_report()
        return {"running": self.countdown.running, "run": run}

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            return {"timer": self.report_held()}

    def run(self) -> None:
        """Tick, then wait, until stopped. The thread's target."""
        while not self.stopping.is_set():
            self.tick()
            self.stopping.wait(TICK_S)

    def halt(self) -> None:
        self.stopping.set()
