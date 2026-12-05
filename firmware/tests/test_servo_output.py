# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The servo output on its pin: the shot's widths as `duty_u16`, the pulses stopped and the pin low
afterwards, even when a step fails."""

from __future__ import annotations

import time

import pytest
import servo_output
from board_stand_ins import StandInPin, StandInPWM
from servo_shot import duty_u16_of

SERVO_GPIO = 10


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    waits: list[int] = []
    monkeypatch.setattr(time, "sleep_ms", waits.append, raising=False)
    StandInPWM.duties_written.clear()
    StandInPin.level_changes.clear()
    return waits


def test_a_shot_sends_rest_press_rest_and_then_stops(no_waiting: list[int]) -> None:
    assert servo_output.fire_servo(SERVO_GPIO) == "ok"
    rest = duty_u16_of(servo_output.SERVO_REST_US)
    press = duty_u16_of(servo_output.SERVO_PRESS_US)
    # The PWM starts on its first width (one made with no pulse stays inactive on the C3).
    assert StandInPWM.duties_written == [
        (SERVO_GPIO, rest),
        (SERVO_GPIO, rest),
        (SERVO_GPIO, press),
        (SERVO_GPIO, rest),
        ("deinit", SERVO_GPIO),
    ]
    assert StandInPin.level_changes[-1] == (SERVO_GPIO, 0)
    assert sum(no_waiting) == 3 * servo_output.SERVO_MOVE_MS + servo_output.SERVO_PRESS_HOLD_MS


def test_a_step_that_fails_still_stops_the_pulses_and_lowers_the_pin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failing_duty(self: StandInPWM, duty: int) -> None:
        raise OSError("pwm write failed")

    monkeypatch.setattr(StandInPWM, "duty_u16", failing_duty)
    with pytest.raises(OSError):
        servo_output.fire_servo(SERVO_GPIO)
    assert StandInPWM.duties_written[-1] == ("deinit", SERVO_GPIO)
    assert StandInPin.level_changes[-1] == (SERVO_GPIO, 0)
