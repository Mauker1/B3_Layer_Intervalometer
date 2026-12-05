# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The status light: a colour per radio state, a white flash held long enough to see, nothing
written twice, and a fault in the ring that never goes further than the fault log."""

from __future__ import annotations

import time

import pytest
import status_light
from board_stand_ins import StandInNeoPixel, StandInPin
from fault_log import FaultLog
from status_light import COLOUR_OF_RADIO_STATE, DARK, FLASH_MS, FLASH_WHITE, StatusLight

RING_GPIO = 6
RING_LEDS = 12


class Clock:
    """The board's tick, moved by hand."""

    def __init__(self) -> None:
        self.now_ms = 1000

    def ticks_ms(self) -> int:
        return self.now_ms


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    board_tick = Clock()
    monkeypatch.setattr(time, "ticks_ms", board_tick.ticks_ms, raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda later, earlier: later - earlier, raising=False)
    StandInNeoPixel.rings_written.clear()
    StandInPin.level_changes.clear()
    return board_tick


def ring_light(faults: FaultLog | None = None) -> StatusLight:
    return StatusLight(RING_GPIO, RING_LEDS, faults or FaultLog())


def test_each_radio_state_has_its_colour_and_none_is_white(clock: Clock) -> None:
    light = ring_light()
    for radio_state, colour in COLOUR_OF_RADIO_STATE.items():
        light.show_radio_state(radio_state)
        assert StandInNeoPixel.rings_written[-1] == colour
        assert colour != FLASH_WHITE


def test_a_colour_already_showing_is_not_written_again(clock: Clock) -> None:
    light = ring_light()
    light.show_radio_state("advertising")
    light.show_radio_state("advertising")
    light.show_radio_state("silent")  # the same blue: ready, no phone
    assert len(StandInNeoPixel.rings_written) == 1


def test_a_flash_is_held_before_the_state_comes_back(clock: Clock) -> None:
    light = ring_light()
    light.show_radio_state("connected")
    light.flash()
    clock.now_ms += FLASH_MS - 1
    light.show_radio_state("connected")
    assert StandInNeoPixel.rings_written[-1] == FLASH_WHITE
    clock.now_ms += 1
    light.show_radio_state("connected")
    assert StandInNeoPixel.rings_written[-1] == COLOUR_OF_RADIO_STATE["connected"]


def test_a_state_it_does_not_know_shows_dark(clock: Clock) -> None:
    light = ring_light()
    light.show_radio_state("connected")
    light.show_radio_state("something-new")
    assert StandInNeoPixel.rings_written[-1] == DARK


def test_switching_off_darkens_the_ring_and_lowers_its_data_line(clock: Clock) -> None:
    light = ring_light()
    light.show_radio_state("connected")
    light.switch_off()
    assert StandInNeoPixel.rings_written[-1] == DARK
    assert StandInPin.level_changes[-1] == (RING_GPIO, 0)


def test_a_board_without_a_light_writes_nothing(clock: Clock) -> None:
    light = StatusLight(None, RING_LEDS, FaultLog())
    light.show_radio_state("connected")
    light.flash()
    light.switch_off()
    assert StandInNeoPixel.rings_written == []


def test_a_ring_that_fails_is_noted_and_nothing_raises(
    clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    noted: list[str] = []
    faults = FaultLog()
    monkeypatch.setattr(faults, "note", lambda place, error: noted.append(place))
    light = ring_light(faults)
    assert isinstance(light.ring, StandInNeoPixel)
    light.ring.fails = True
    light.flash()
    light.show_radio_state("connected")
    assert noted == ["showing the status light"]
    assert status_light.DIM <= 12  # kept dim, his call 2026-12-02
