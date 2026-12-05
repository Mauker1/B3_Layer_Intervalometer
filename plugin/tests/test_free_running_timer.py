# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The free-running timer on a pretend clock, ticked by hand."""

from __future__ import annotations

import dataclasses
import threading
from typing import Any

from layer_intervalometer.clocks import Clocks
from layer_intervalometer.free_running_timer import (
    STOPPED_FROM_THE_PAGE,
    TIME_LIMIT_REACHED,
    TIMER_SHOT,
    FreeRunningTimer,
)
from layer_intervalometer.settings import IntervalometerSettings

DEFAULTS = IntervalometerSettings()


class StandInBox:
    def __init__(self, answer: dict[str, Any] | None = None) -> None:
        self.answer = answer or {"outcome": "fired", "outputs": {"bluetooth": "ok"}}
        self.occasions: list[str] = []

    def fire_shot(self, occasion: str) -> dict[str, Any]:
        self.occasions.append(occasion)
        return {**self.answer, "shot": len(self.occasions)}


class Bench:
    """A timer, its box, a pretend clock, and whether a print is being followed."""

    def __init__(self, settings: IntervalometerSettings = DEFAULTS, **box_answer: Any) -> None:
        self.now = 1000.0
        self.printing = False
        self.box = StandInBox(box_answer or None)
        self.timer = FreeRunningTimer(
            self.box,
            lambda: settings,
            lambda: self.printing,
            Clocks(wall=lambda: self.now, monotonic=lambda: self.now),
        )

    def run_for(self, seconds: int) -> None:
        for _ in range(seconds):
            self.timer.tick()
            self.now += 1.0

    def run(self) -> dict[str, Any]:
        last_run: dict[str, Any] = self.timer.snapshot()["timer"]["run"]
        return last_run


def test_a_timer_never_started_takes_no_picture() -> None:
    bench = Bench()
    bench.run_for(60)
    assert bench.box.occasions == []
    assert bench.timer.snapshot() == {"timer": {"running": False, "run": None}}


def test_started_it_fires_at_once_then_every_interval() -> None:
    bench = Bench()
    bench.timer.start()
    bench.run_for(31)
    assert bench.box.occasions == [TIMER_SHOT] * 4
    assert bench.run()["asked"] == 4
    assert bench.run()["confirmed"] == 4


def test_starting_twice_does_not_restart_the_run() -> None:
    bench = Bench()
    first = bench.timer.start()["run"]["started_at"]
    bench.now += 5
    assert bench.timer.start()["run"]["started_at"] == first


def test_stopping_ends_the_run_and_keeps_its_record() -> None:
    bench = Bench()
    bench.timer.start()
    bench.run_for(11)
    answer = bench.timer.stop()
    bench.run_for(60)
    assert answer["running"] is False
    assert answer["run"]["ended"] == STOPPED_FROM_THE_PAGE
    assert len(bench.box.occasions) == 2


def test_it_stops_by_itself_at_its_time_limit() -> None:
    bench = Bench(dataclasses.replace(DEFAULTS, timer_interval_s=600, timer_stop_after_h=1))
    bench.timer.start()
    assert bench.run()["stops_at"] == 1000.0 + 3600
    bench.run_for(2 * 3600)
    assert bench.run()["ended"] == TIME_LIMIT_REACHED
    # At 0, 600, ... 3000 s: six pictures, none after the limit.
    assert len(bench.box.occasions) == 6


def test_a_limit_of_zero_hours_means_it_runs_until_stopped() -> None:
    bench = Bench(dataclasses.replace(DEFAULTS, timer_interval_s=3600, timer_stop_after_h=0))
    bench.timer.start()
    assert bench.run()["stops_at"] is None
    bench.run_for(10 * 3600 + 1)
    assert bench.timer.snapshot()["timer"]["running"] is True


def test_by_default_it_keeps_firing_while_a_print_runs() -> None:
    bench = Bench()
    bench.timer.start()
    bench.printing = True
    bench.run_for(21)
    assert len(bench.box.occasions) == 3


def test_set_to_pause_it_waits_out_a_print_and_goes_on_afterwards() -> None:
    bench = Bench(dataclasses.replace(DEFAULTS, timer_during_a_print="pause-timer"))
    bench.timer.start()
    bench.run_for(1)
    bench.printing = True
    bench.run_for(100)
    assert len(bench.box.occasions) == 1
    bench.printing = False
    bench.run_for(11)
    assert len(bench.box.occasions) == 2


def test_a_picture_the_box_could_not_take_is_counted_as_missed() -> None:
    bench = Bench(outcome="no-box")
    bench.timer.start()
    bench.run_for(1)
    assert bench.run()["missed"] == {"no-box": 1}


def test_the_thread_stops_when_asked() -> None:
    timer = FreeRunningTimer(StandInBox(), lambda: DEFAULTS, lambda: False)
    timing = threading.Thread(target=timer.run, daemon=True)
    timing.start()
    timer.halt()
    timing.join(timeout=3.0)
    assert not timing.is_alive()
