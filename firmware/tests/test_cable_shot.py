# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The steps of a cable shot. The first test pins today's order; the rest hold for any order."""

from __future__ import annotations

import cable_shot

FOCUS_LEAD_MS = 200
SHUTTER_HOLD_MS = 150


def lines_closed_after_each_step(steps: list[tuple[str, bool, int]]) -> list[set[str]]:
    """Replay the steps and report which lines are closed after each one."""
    closed_lines: set[str] = set()
    closed_after_each_step = []
    for line, closed, _wait_ms in steps:
        closed_lines = closed_lines | {line} if closed else closed_lines - {line}
        closed_after_each_step.append(closed_lines)
    return closed_after_each_step


def test_focus_closes_first_then_the_shutter_and_both_open_again() -> None:
    # The proposal of DESIGN.md section 6. Check 11 of section 8 may reorder it; this is the test
    # that changes with it.
    assert cable_shot.cable_shot_steps(FOCUS_LEAD_MS, SHUTTER_HOLD_MS) == [
        ("focus", True, FOCUS_LEAD_MS),
        ("shutter", True, SHUTTER_HOLD_MS),
        ("shutter", False, 0),
        ("focus", False, 0),
    ]


def test_a_shot_ends_with_every_line_open() -> None:
    # A line left closed holds the camera's button down: on bulb that is an exposure that never
    # ends, and on any setting it is a camera that never sleeps.
    steps = cable_shot.cable_shot_steps(FOCUS_LEAD_MS, SHUTTER_HOLD_MS)
    assert lines_closed_after_each_step(steps)[-1] == set()


def test_the_shutter_is_never_closed_without_focus() -> None:
    steps = cable_shot.cable_shot_steps(FOCUS_LEAD_MS, SHUTTER_HOLD_MS)
    for closed_lines in lines_closed_after_each_step(steps):
        assert closed_lines != {cable_shot.SHUTTER_LINE}


def test_a_shot_takes_the_lead_plus_the_hold() -> None:
    # The printer waits this long, plus a margin, before it calls a shot missed.
    steps = cable_shot.cable_shot_steps(FOCUS_LEAD_MS, SHUTTER_HOLD_MS)
    assert sum(wait_ms for _line, _closed, wait_ms in steps) == FOCUS_LEAD_MS + SHUTTER_HOLD_MS
