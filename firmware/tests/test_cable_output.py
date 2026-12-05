# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The cable output on stand-in pins: what is written to which pin, in which order."""

from __future__ import annotations

import time

import cable_output
import pytest
from board_stand_ins import StandInPin

SHUTTER_GPIO = 3
FOCUS_GPIO = 4


@pytest.fixture
def waits(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    StandInPin.level_changes.clear()
    waited_ms: list[int] = []
    monkeypatch.setattr(time, "sleep_ms", waited_ms.append, raising=False)
    return waited_ms


def last_level_of(gpio_number: int) -> int:
    return [level for gpio, level in StandInPin.level_changes if gpio == gpio_number][-1]


def test_held_low_pins_are_outputs_written_low(waits: list[int]) -> None:
    cable_output.hold_low([3, 4, 10])
    assert StandInPin.level_changes == [(3, 0), (4, 0), (10, 0)]


def test_the_lines_start_open(waits: list[int]) -> None:
    cable_output.cable_lines(SHUTTER_GPIO, FOCUS_GPIO)
    assert StandInPin.level_changes == [(SHUTTER_GPIO, 0), (FOCUS_GPIO, 0)]


def test_a_shot_closes_focus_then_shutter_and_opens_both(waits: list[int]) -> None:
    lines = cable_output.cable_lines(SHUTTER_GPIO, FOCUS_GPIO)
    StandInPin.level_changes.clear()
    assert cable_output.fire_cable(lines) == "ok"
    assert StandInPin.level_changes[:4] == [
        (FOCUS_GPIO, 1),
        (SHUTTER_GPIO, 1),
        (SHUTTER_GPIO, 0),
        (FOCUS_GPIO, 0),
    ]
    assert last_level_of(SHUTTER_GPIO) == 0
    assert last_level_of(FOCUS_GPIO) == 0


def test_a_shot_waits_the_focus_lead_then_the_hold(waits: list[int]) -> None:
    cable_output.fire_cable(cable_output.cable_lines(SHUTTER_GPIO, FOCUS_GPIO))
    assert [wait_ms for wait_ms in waits if wait_ms] == [200, 150]


def test_a_step_that_fails_still_leaves_every_line_open(
    waits: list[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    # A line left closed holds the camera's button down: an exposure on bulb that never ends.
    def failing_wait(duration_ms: int) -> None:
        raise OSError("stand-in failure")

    lines = cable_output.cable_lines(SHUTTER_GPIO, FOCUS_GPIO)
    monkeypatch.setattr(time, "sleep_ms", failing_wait, raising=False)
    with pytest.raises(OSError):
        cable_output.fire_cable(lines)
    assert last_level_of(FOCUS_GPIO) == 0
    assert last_level_of(SHUTTER_GPIO) == 0
