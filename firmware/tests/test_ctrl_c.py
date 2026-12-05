# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ctrl-C works in the program's first seconds and then no more, once."""

from __future__ import annotations

import time

import ctrl_c
import pytest
from ctrl_c import (
    CTRL_C,
    GRACE_AFTER_START_MS,
    NO_INTERRUPT_CHARACTER,
    CtrlCGrace,
    allow_ctrl_c,
)

# The stand-in from board_stand_ins.py, reached through ctrl_c, which imports it as the board's.
SET_INTERRUPT_CHARACTERS = ctrl_c.micropython.interrupt_characters

SERVING_STARTED_MS = 3_000


@pytest.fixture
def board_clock_at(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    tick = [SERVING_STARTED_MS]
    monkeypatch.setattr(time, "ticks_ms", lambda: tick[0], raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda later, earlier: later - earlier, raising=False)
    SET_INTERRUPT_CHARACTERS.clear()
    return tick


def test_ctrl_c_still_works_during_the_grace(board_clock_at: list[int]) -> None:
    grace = CtrlCGrace()
    board_clock_at[0] = SERVING_STARTED_MS + GRACE_AFTER_START_MS - 1
    grace.end_when_due()
    assert SET_INTERRUPT_CHARACTERS == []


def test_ctrl_c_is_switched_off_once_when_the_grace_ends(board_clock_at: list[int]) -> None:
    grace = CtrlCGrace()
    board_clock_at[0] = SERVING_STARTED_MS + GRACE_AFTER_START_MS
    grace.end_when_due()
    grace.end_when_due()
    assert SET_INTERRUPT_CHARACTERS == [NO_INTERRUPT_CHARACTER]


def test_allowing_ctrl_c_sets_it_back_to_0x03(board_clock_at: list[int]) -> None:
    allow_ctrl_c()
    assert SET_INTERRUPT_CHARACTERS == [CTRL_C]
    assert CTRL_C == 0x03
