# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The button as the loop watches it: one press is acted on once, however long it is held."""

from __future__ import annotations

import time

import pytest
from button_presses import MIN_MS_BETWEEN_PRESSES
from button_watch import ButtonWatch


class ButtonForTheTest:
    """Reads low (pressed) or high, as the test sets it."""

    def __init__(self) -> None:
        self.is_down = False

    def value(self) -> int:
        return 0 if self.is_down else 1


@pytest.fixture
def board_clock(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    tick_ms = [0]
    monkeypatch.setattr(time, "ticks_ms", lambda: tick_ms[0], raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda later, earlier: later - earlier, raising=False)
    return tick_ms


def test_a_held_press_counts_once(board_clock: list[int]) -> None:
    button = ButtonForTheTest()
    watch = ButtonWatch(button)
    board_clock[0] = MIN_MS_BETWEEN_PRESSES
    button.is_down = True
    assert watch.is_new_press()
    board_clock[0] += MIN_MS_BETWEEN_PRESSES
    assert not watch.is_new_press()


def test_a_bounce_right_after_a_press_is_not_a_press(board_clock: list[int]) -> None:
    button = ButtonForTheTest()
    watch = ButtonWatch(button)
    board_clock[0] = MIN_MS_BETWEEN_PRESSES
    button.is_down = True
    assert watch.is_new_press()
    button.is_down = False
    watch.is_new_press()
    button.is_down = True
    board_clock[0] += 1
    assert not watch.is_new_press()
