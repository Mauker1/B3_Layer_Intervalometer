# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""One shot by the servo as a list of pulse widths, and a width as `duty_u16` takes it."""

from __future__ import annotations

from servo_shot import duty_u16_of, servo_shot_steps


def test_a_shot_goes_to_rest_then_presses_and_holds_then_comes_back() -> None:
    steps = servo_shot_steps(rest_us=1500, press_us=1000, move_ms=300, press_hold_ms=200)
    assert steps == [(1500, 300), (1000, 500), (1500, 300)]


def test_a_shot_ends_at_rest_so_the_arm_is_off_the_button() -> None:
    steps = servo_shot_steps(rest_us=1400, press_us=1800, move_ms=250, press_hold_ms=100)
    assert steps[-1][0] == 1400


def test_widths_become_the_duty_the_bench_check_moved_the_servo_with() -> None:
    # 2026-12-03, on the carrier: duty_u16 4915 was the middle (1.5 ms of 20 ms), 3277 one side.
    assert duty_u16_of(1500) == 4915
    assert duty_u16_of(1000) == 3276
    assert duty_u16_of(20000) == 65535
