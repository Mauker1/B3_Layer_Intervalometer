# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The radio is tried a few seconds after the start, and one that will not start costs Bluetooth
alone (box 0.5.1 and 0.5.2).

On his bench XIAO, 2026-12-02, switching the radio on raised EIO at every start within the first
seconds after the chip started, and the program ended, taking the cable and the infrared light
with it; started minutes later, the radio came on. The stand-in radio here raises the same way.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import box_main
import pytest
import this_board
from bluetooth_remote import ShutterRemote
from board_stand_ins import StandInPin, StandInRadio, StandInRMT
from box_outputs import BoxOutputs
from fault_log import FaultLog
from radio_start import RadioNotStarted, RadioStart

CARRIER = "xiao-c3-carrier"
EIO = 5


class RadioFailingAtStart(StandInRadio):
    """Raises EIO when switched on, as long as `starts_left_to_fail` is above zero."""

    starts_left_to_fail = 0

    def active(self, switched_on: bool) -> None:
        if switched_on and RadioFailingAtStart.starts_left_to_fail > 0:
            RadioFailingAtStart.starts_left_to_fail -= 1
            raise OSError(EIO)
        super().active(switched_on)


class BoardTick:
    """The board's millisecond tick, moved on by the test."""

    def __init__(self) -> None:
        self.now = 1100

    def ticks_ms(self) -> int:
        return self.now


@pytest.fixture
def tick(monkeypatch: pytest.MonkeyPatch) -> BoardTick:
    board_tick = BoardTick()
    monkeypatch.setattr(time, "ticks_ms", board_tick.ticks_ms, raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda later, earlier: later - earlier, raising=False)
    monkeypatch.setattr(time, "sleep_ms", lambda duration_ms: None, raising=False)
    monkeypatch.setattr(time, "sleep_us", lambda duration_us: None, raising=False)
    monkeypatch.setattr(sys.modules["bluetooth"], "BLE", RadioFailingAtStart)
    StandInPin.level_changes.clear()
    StandInRMT.sent_on_any_channel.clear()
    return board_tick


def radio_failing_at(starts: int) -> None:
    RadioFailingAtStart.starts_left_to_fail = starts


def box_at_start(tmp_path: Path) -> tuple[BoxOutputs, RadioStart]:
    """What `run` holds before its loop: the stand-in in the remote's place."""
    faults = FaultLog()
    radio_start = RadioStart(
        str(tmp_path / "bluetooth_secrets.json"), this_board.remote_name_of_this_board(), faults
    )
    return BoxOutputs(radio_start.waiting(), CARRIER, faults), radio_start


def loop_at(tick: BoardTick, ms_after_start: int, outputs: BoxOutputs, start: RadioStart) -> None:
    tick.now = 1100 + ms_after_start
    box_main.start_radio_when_due(outputs, start)


def last_fault(outputs: BoxOutputs) -> str:
    """The last fault noted, as `<name>: <place>`, or nothing when there was none."""
    faults = outputs.faults
    return "" if faults.count == 0 else f"{faults.last_name}: {faults.last_place}"


def status_word(outputs: BoxOutputs) -> str:
    return box_main.answer_to("status", CARRIER, outputs).split()[1]


def test_the_box_answers_at_once_and_says_its_radio_is_starting(
    tmp_path: Path, tick: BoardTick
) -> None:
    outputs, start = box_at_start(tmp_path)
    loop_at(tick, 4999, outputs, start)
    assert isinstance(outputs.remote, RadioNotStarted)
    assert status_word(outputs) == "bluetooth=starting"
    answer = box_main.answer_to("fire 1 bluetooth,cable,infrared:nikon", CARRIER, outputs)
    assert answer == "fired 1 bluetooth=radio-starting cable=ok infrared:nikon=ok"
    assert box_main.answer_to("hello", CARRIER, outputs).startswith(
        f"box layer-intervalometer {box_main.FIRMWARE_VERSION} board={CARRIER}"
    )


def test_the_radio_comes_on_at_its_first_try_and_advertises(
    tmp_path: Path, tick: BoardTick
) -> None:
    radio_failing_at(0)
    outputs, start = box_at_start(tmp_path)
    loop_at(tick, 5000, outputs, start)
    assert isinstance(outputs.remote, ShutterRemote)
    assert status_word(outputs) == "bluetooth=advertising"
    assert last_fault(outputs) == ""


def test_a_failed_try_is_noted_and_the_next_one_can_work(tmp_path: Path, tick: BoardTick) -> None:
    radio_failing_at(1)
    outputs, start = box_at_start(tmp_path)
    loop_at(tick, 5000, outputs, start)
    assert status_word(outputs) == "bluetooth=starting"
    assert last_fault(outputs) == (
        "OSError: starting the radio, try 1 of 3, 108356 bytes free, largest block 65536"
    )
    loop_at(tick, 9999, outputs, start)
    assert isinstance(outputs.remote, RadioNotStarted)
    loop_at(tick, 10000, outputs, start)
    assert isinstance(outputs.remote, ShutterRemote)
    assert outputs.faults.count == 1


def test_a_radio_that_never_starts_costs_bluetooth_alone(tmp_path: Path, tick: BoardTick) -> None:
    radio_failing_at(3)
    outputs, start = box_at_start(tmp_path)
    loop_at(tick, 5000, outputs, start)
    loop_at(tick, 10000, outputs, start)
    loop_at(tick, 30000, outputs, start)
    assert "try 3 of 3" in last_fault(outputs)
    assert status_word(outputs) == "bluetooth=not-started"
    answer = box_main.answer_to("fire 2 bluetooth,cable", CARRIER, outputs)
    assert answer == "fired 2 bluetooth=radio-not-started cable=ok"
    loop_at(tick, 600000, outputs, start)
    assert outputs.faults.count == 3


def test_a_radio_that_will_not_advertise_is_noted_and_the_box_goes_on(
    tmp_path: Path, tick: BoardTick, monkeypatch: pytest.MonkeyPatch
) -> None:
    radio_failing_at(0)
    outputs, start = box_at_start(tmp_path)

    def advertising_fails(remote: ShutterRemote) -> None:
        raise OSError(EIO)

    monkeypatch.setattr(ShutterRemote, "advertise", advertising_fails)
    loop_at(tick, 5000, outputs, start)
    assert isinstance(outputs.remote, ShutterRemote)
    assert status_word(outputs) == "bluetooth=silent"
    assert "starting the radio" in last_fault(outputs)
