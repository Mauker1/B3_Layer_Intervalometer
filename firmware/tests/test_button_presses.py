# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""When a reading of the box's button is a press to act on."""

from __future__ import annotations

from button_presses import MIN_MS_BETWEEN_PRESSES, is_new_press

LONG_AGO_MS = 10 * MIN_MS_BETWEEN_PRESSES


def test_going_down_is_a_press() -> None:
    assert is_new_press(True, False, LONG_AGO_MS)


def test_holding_it_down_is_not_another_press() -> None:
    assert not is_new_press(True, True, LONG_AGO_MS)


def test_letting_go_is_not_a_press() -> None:
    assert not is_new_press(False, True, LONG_AGO_MS)


def test_a_bounce_right_after_a_press_is_not_a_press() -> None:
    assert not is_new_press(True, False, MIN_MS_BETWEEN_PRESSES - 1)
    assert is_new_press(True, False, MIN_MS_BETWEEN_PRESSES)
