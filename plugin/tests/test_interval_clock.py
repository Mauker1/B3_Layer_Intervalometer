# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The countdown both time modes run on, ticked by hand."""

from __future__ import annotations

from layer_intervalometer.interval_clock import IntervalClock


def ticks(clock: IntervalClock, times: list[float], interval_s: float = 10.0) -> list[float]:
    """The times at which a picture came due, ticking at each time given, counting throughout."""
    return [now for now in times if clock.tick(now, True, interval_s)]


def test_a_stopped_clock_never_comes_due() -> None:
    assert ticks(IntervalClock(), [0.0, 30.0, 60.0]) == []


def test_a_started_clock_comes_due_once_an_interval() -> None:
    clock = IntervalClock()
    clock.start(10.0)
    assert ticks(clock, [float(second) for second in range(31)]) == [10.0, 20.0, 30.0]


def test_started_at_zero_the_first_picture_is_due_at_the_next_tick() -> None:
    clock = IntervalClock()
    clock.start(0.0)
    assert clock.tick(5.0, True, 10.0)


def test_time_not_counted_is_not_made_up_afterwards() -> None:
    # A pause of a minute must not end in a burst of six pictures.
    clock = IntervalClock()
    clock.start(10.0)
    assert not clock.tick(0.0, True, 10.0)
    assert not clock.tick(5.0, True, 10.0)
    assert not clock.tick(65.0, False, 10.0)
    assert not clock.tick(66.0, True, 10.0)
    assert clock.tick(70.0, True, 10.0)


def test_a_shorter_interval_brings_the_next_picture_closer() -> None:
    clock = IntervalClock()
    clock.start(60.0)
    assert not clock.tick(0.0, True, 60.0)
    assert not clock.tick(1.0, True, 60.0)
    assert clock.tick(6.0, True, 5.0)


def test_stopping_ends_the_count() -> None:
    clock = IntervalClock()
    clock.start(0.0)
    clock.stop()
    assert not clock.running
    assert not clock.tick(100.0, True, 10.0)


def test_time_before_the_start_is_never_counted() -> None:
    clock = IntervalClock()
    clock.tick(0.0, True, 10.0)
    clock.start(10.0)
    assert not clock.tick(9.0, True, 10.0)
