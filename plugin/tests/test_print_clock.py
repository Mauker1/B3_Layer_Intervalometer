# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""When the clock of "time during a print" runs, event by event."""

from __future__ import annotations

from layer_intervalometer.interval_clock import IntervalClock
from layer_intervalometer.print_clock import print_clock_heard
from layer_intervalometer.print_tracker import LayerReached, PrintEnded, PrintStarted

CUBE = "example-cube.gcode"


def clock_after(*events: PrintStarted | LayerReached | PrintEnded) -> IntervalClock:
    clock = IntervalClock()
    for event in events:
        print_clock_heard(clock, event, 10.0)
    return clock


def test_a_print_that_says_its_layers_starts_the_clock_at_layer_1() -> None:
    assert not clock_after(PrintStarted(CUBE), LayerReached(0)).running
    assert clock_after(PrintStarted(CUBE), LayerReached(0), LayerReached(1)).running


def test_a_print_that_never_says_its_layer_starts_the_clock_with_the_print() -> None:
    assert clock_after(PrintStarted(CUBE)).running


def test_a_print_picked_up_in_its_middle_starts_the_clock_at_once() -> None:
    assert clock_after(PrintStarted(CUBE), LayerReached(57)).running


def test_a_later_layer_does_not_restart_a_running_clock() -> None:
    clock = clock_after(PrintStarted(CUBE), LayerReached(0), LayerReached(1))
    clock.tick(0.0, True, 10.0)
    clock.tick(7.0, True, 10.0)
    print_clock_heard(clock, LayerReached(2), 10.0)
    assert clock.tick(10.0, True, 10.0)


def test_the_end_of_the_print_stops_the_clock() -> None:
    assert not clock_after(PrintStarted(CUBE), LayerReached(3), PrintEnded("complete")).running
