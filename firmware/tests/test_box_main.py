# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The box program's answers, with the radio and the pins stand-ins. The loop needs the board."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import bluetooth_remote
import box_main
import box_outputs
import pytest
import this_board
from board_stand_ins import StandInNeoPixel, StandInPin, StandInPWM, StandInRadio, StandInRMT
from box_outputs import BoxOutputs
from fault_log import FaultLog
from fault_log_stand_ins import print_exception_as_micropython
from status_light import FLASH_WHITE

PHONE_CONNECTION = 7
S3 = "esp32-s3"
SHIELD = "xiao-c3-shield"
CARRIER = "xiao-c3-carrier"
@pytest.fixture
def faults(monkeypatch: pytest.MonkeyPatch) -> FaultLog:
    monkeypatch.setattr(time, "ticks_ms", lambda: 1234, raising=False)
    monkeypatch.setattr(sys, "print_exception", print_exception_as_micropython, raising=False)
    return FaultLog()


# Every pause the box's code asked for, in milliseconds. Cleared by the `remote` fixture.
pauses: list[int] = []


@pytest.fixture
def remote(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> bluetooth_remote.ShutterRemote:
    pauses.clear()
    monkeypatch.setattr(time, "sleep_ms", pauses.append, raising=False)
    monkeypatch.setattr(time, "sleep_us", lambda duration_us: None, raising=False)
    monkeypatch.setattr(time, "ticks_ms", lambda: 5000, raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda later, earlier: later - earlier, raising=False)
    StandInPin.level_changes.clear()
    StandInRMT.sent_on_any_channel.clear()
    StandInPWM.duties_written.clear()
    StandInNeoPixel.rings_written.clear()
    return bluetooth_remote.ShutterRemote(
        str(tmp_path / "bluetooth_secrets.json"), this_board.remote_name_of_this_board()
    )


def outputs_of_board(
    remote: bluetooth_remote.ShutterRemote, board_name: str, faults: FaultLog | None = None
) -> BoxOutputs:
    """What `run` would hold for this board: its cable lines, infrared light, servo and status
    light, if it has them."""
    return BoxOutputs(remote, board_name, faults or FaultLog())


def pair_a_phone(remote: bluetooth_remote.ShutterRemote) -> None:
    remote.on_bluetooth_event(1, (PHONE_CONNECTION, 0, b"\x00" * 6))
    remote.on_bluetooth_event(28, (PHONE_CONNECTION, 1, 0, 1, 16))


def notifies(remote: bluetooth_remote.ShutterRemote) -> int:
    radio = remote.radio
    assert isinstance(radio, StandInRadio)
    return len([call for call in radio.calls if call[0] == "notify"])


def light_of(outputs: BoxOutputs) -> StandInRMT:
    """The light's channel in use now: since 0.5.0 a Canon release remakes it."""
    assert outputs.infrared_light is not None
    assert isinstance(outputs.infrared_light.channel, StandInRMT)
    return outputs.infrared_light.channel


def releases_sent() -> list[int]:
    """The carrier of every release sent so far, on any channel, in order."""
    return [carrier_hz for carrier_hz, _durations in StandInRMT.sent_on_any_channel]


def test_hello_names_the_board_and_its_one_output(remote: bluetooth_remote.ShutterRemote) -> None:
    version = box_main.FIRMWARE_VERSION
    expected = f"box layer-intervalometer {version} board=esp32-s3 outputs=bluetooth"
    assert box_main.answer_to("hello", S3, outputs_of_board(remote, S3)) == expected


def test_hello_on_the_shield_lists_the_cable(remote: bluetooth_remote.ShutterRemote) -> None:
    answer = box_main.answer_to("hello", SHIELD, outputs_of_board(remote, SHIELD))
    assert answer.endswith("board=xiao-c3-shield outputs=bluetooth,cable")


def test_hello_on_the_carrier_lists_each_infrared_code(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    # Five words still: plugin 0.0.19 and older find a 0.5.0 box, and fire it with a plain `fire`.
    answer = box_main.answer_to("hello", CARRIER, outputs_of_board(remote, CARRIER))
    assert answer.endswith(
        "board=xiao-c3-carrier outputs="
        "bluetooth,cable,servo,infrared:nikon,infrared:canon,infrared:pentax,infrared:sony"
    )
    assert len(answer.split()) == 5


def test_a_fire_with_a_paired_phone_presses_the_key(remote: bluetooth_remote.ShutterRemote) -> None:
    pair_a_phone(remote)
    assert box_main.answer_to("fire 3", S3, outputs_of_board(remote, S3)) == "fired 3 bluetooth=ok"
    assert notifies(remote) == 2


def test_a_fire_with_no_phone_says_so_in_the_answer(remote: bluetooth_remote.ShutterRemote) -> None:
    answer = box_main.answer_to("fire 4", S3, outputs_of_board(remote, S3))
    assert answer == "fired 4 bluetooth=no-phone"


def test_a_fire_on_the_shield_fires_the_cable_too(remote: bluetooth_remote.ShutterRemote) -> None:
    outputs = outputs_of_board(remote, SHIELD)
    StandInPin.level_changes.clear()
    answer = box_main.answer_to("fire 5", SHIELD, outputs)
    assert answer == "fired 5 bluetooth=no-phone cable=ok"
    assert (4, 1) in StandInPin.level_changes
    assert (3, 1) in StandInPin.level_changes


def test_a_fire_on_the_carrier_sends_every_release_after_the_cable(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    outputs = outputs_of_board(remote, CARRIER)
    StandInPin.level_changes.clear()
    answer = box_main.answer_to("fire 6", CARRIER, outputs)
    assert answer == (
        "fired 6 bluetooth=no-phone cable=ok servo=ok infrared:nikon=ok infrared:canon=ok"
        " infrared:pentax=ok infrared:sony=ok"
    )
    # Sony's release is three frames, one write each.
    assert releases_sent() == [38400, 32768, 38000, 40000, 40000, 40000]
    assert pauses.count(box_outputs.PAUSE_BETWEEN_RELEASES_MS) == 3
    # The cable's lines are open again, and the servo's pin low, by the time the light sends.
    assert StandInPin.level_changes[-3:] == [(3, 0), (4, 0), (10, 0)]


def test_a_fire_with_a_list_fires_only_those_in_its_order(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    pair_a_phone(remote)
    outputs = outputs_of_board(remote, CARRIER)
    StandInPin.level_changes.clear()
    answer = box_main.answer_to("fire 9 infrared:canon,infrared:nikon", CARRIER, outputs)
    assert answer == "fired 9 infrared:canon=ok infrared:nikon=ok"
    assert releases_sent() == [32768, 38400]
    assert notifies(remote) == 0
    assert StandInPin.level_changes == []


def test_a_fire_with_one_output_fires_that_one_alone(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    outputs = outputs_of_board(remote, CARRIER)
    StandInPin.level_changes.clear()
    assert box_main.answer_to("fire 10 cable", CARRIER, outputs) == "fired 10 cable=ok"
    assert releases_sent() == []
    assert pauses.count(box_outputs.PAUSE_BETWEEN_RELEASES_MS) == 0


def test_the_servo_fires_alone_when_it_is_the_one_named(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    outputs = outputs_of_board(remote, CARRIER)
    StandInPin.level_changes.clear()
    assert box_main.answer_to("fire 13 servo", CARRIER, outputs) == "fired 13 servo=ok"
    assert StandInPWM.duties_written[-1] == ("deinit", 10)
    assert StandInPin.level_changes == [(10, 0)]
    assert releases_sent() == []


def test_a_fire_flashes_the_status_light_on_the_carrier(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    outputs = outputs_of_board(remote, CARRIER)
    box_main.answer_to("fire 14 cable", CARRIER, outputs)
    assert StandInNeoPixel.rings_written == [FLASH_WHITE]


def test_the_status_light_shows_the_radio_state_each_round(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    outputs = outputs_of_board(remote, CARRIER)
    box_main.show_the_box_state(outputs)
    assert StandInNeoPixel.rings_written == [(0, 0, 12)]  # no phone connected: blue, ready


def test_an_output_the_board_lacks_is_answered_and_the_rest_fire(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    outputs = outputs_of_board(remote, SHIELD)
    answer = box_main.answer_to("fire 11 servo,infrared:nikon,cable,cable", SHIELD, outputs)
    assert answer == (
        "fired 11 servo=not-on-this-board infrared:nikon=not-on-this-board cable=ok"
    )


def test_the_button_fires_every_output_whatever_was_chosen_before(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    # His call, 2026-12-02: the box keeps no choice, so its button tests everything it has.
    outputs = outputs_of_board(remote, CARRIER)
    box_main.answer_to("fire 12 cable", CARRIER, outputs)
    StandInRMT.sent_on_any_channel.clear()

    class ButtonPressed:
        def is_new_press(self) -> bool:
            return True

    box_main.serve_one_round(
        LinesWaiting([None]),  # type: ignore[arg-type]
        CARRIER,
        outputs,
        ButtonPressed(),  # type: ignore[arg-type]
    )
    assert releases_sent() == [38400, 32768, 38000, 40000, 40000, 40000]


def test_a_release_still_sending_is_reported_not_hidden(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    outputs = outputs_of_board(remote, CARRIER)
    light_of(outputs).finishes_in_time = False
    answer = box_main.answer_to("fire 7 infrared:nikon", CARRIER, outputs)
    assert answer == "fired 7 infrared:nikon=still-sending"


def test_a_line_it_does_not_know_fires_nothing(remote: bluetooth_remote.ShutterRemote) -> None:
    pair_a_phone(remote)
    outputs = outputs_of_board(remote, CARRIER)
    StandInPin.level_changes.clear()
    assert box_main.answer_to("fire", CARRIER, outputs) == "unknown"
    assert notifies(remote) == 0
    assert StandInPin.level_changes == []
    assert light_of(outputs).sent == []


def test_status_says_what_the_radio_does_and_fires_nothing(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    outputs = outputs_of_board(remote, CARRIER)
    remote.advertise()
    StandInPin.level_changes.clear()
    answer = box_main.answer_to("status", CARRIER, outputs)
    assert answer == f"status bluetooth=advertising paired=no name={remote.remote_name}"
    assert StandInPin.level_changes == []
    assert light_of(outputs).sent == []


def test_forget_drops_the_paired_phone_and_answers_as_status(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    pair_a_phone(remote)
    remote.on_bluetooth_event(30, (1, memoryview(b"\xaa"), memoryview(b"\x01")))
    radio = remote.radio
    assert isinstance(radio, StandInRadio)
    radio.switched_on = True
    radio.connected_handle = PHONE_CONNECTION
    answer = box_main.answer_to("forget", S3, outputs_of_board(remote, S3))
    assert answer.startswith("status bluetooth=advertising paired=no name=Layer shutter ")
    assert not remote.has_paired_phone()


def test_faults_says_none_on_a_box_that_had_none_and_fires_nothing(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    outputs = outputs_of_board(remote, CARRIER)
    StandInPin.level_changes.clear()
    assert box_main.answer_to("faults", CARRIER, outputs) == "faults count=0"
    assert StandInPin.level_changes == []
    assert light_of(outputs).sent == []


def test_faults_tells_the_printer_how_many_and_the_last_one(
    remote: bluetooth_remote.ShutterRemote, monkeypatch: pytest.MonkeyPatch, faults: FaultLog
) -> None:
    # Since 0.6.1 the printer asks instead of someone reading faults.txt with mpremote.
    def radio_fault() -> str:
        raise OSError(-30)

    monkeypatch.setattr(remote, "send_volume_up", radio_fault)
    outputs = outputs_of_board(remote, CARRIER, faults)
    box_main.answer_or_error("fire 8", CARRIER, outputs)
    box_main.answer_or_error("fire 9", CARRIER, outputs)
    answer = box_main.answer_to("faults", CARRIER, outputs)
    assert answer == "faults count=2 name=OSError at=1234 where=firing bluetooth"
    trace = box_main.answer_to("fault-trace", CARRIER, outputs)
    assert trace.startswith("trace count=2 Traceback (most recent call last):\\n")
    assert "in radio_fault" in trace
    assert "\n" not in trace


def test_fault_trace_on_a_box_with_no_fault_is_the_count_alone(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    outputs = outputs_of_board(remote, CARRIER)
    assert box_main.answer_to("fault-trace", CARRIER, outputs) == "trace count=0"


def test_switching_off_releases_the_light(remote: bluetooth_remote.ShutterRemote) -> None:
    outputs = outputs_of_board(remote, CARRIER)
    outputs.switch_off()
    assert light_of(outputs).released


def test_an_output_that_raises_is_answered_and_the_others_still_fire(
    remote: bluetooth_remote.ShutterRemote, monkeypatch: pytest.MonkeyPatch, faults: FaultLog
) -> None:
    def radio_fault() -> str:
        raise OSError(-30)

    monkeypatch.setattr(remote, "send_volume_up", radio_fault)
    outputs = outputs_of_board(remote, CARRIER, faults)
    answer = box_main.answer_or_error("fire 8", CARRIER, outputs)
    assert answer == (
        "fired 8 bluetooth=error-OSError cable=ok servo=ok infrared:nikon=ok infrared:canon=ok"
        " infrared:pentax=ok infrared:sony=ok"
    )
    assert len(releases_sent()) == 6
    assert (faults.count, faults.last_name, faults.last_place, faults.last_at_ms) == (
        1,
        "OSError",
        "firing bluetooth",
        1234,
    )


def test_a_request_whose_answer_raises_is_still_answered_with_one_line(
    remote: bluetooth_remote.ShutterRemote, monkeypatch: pytest.MonkeyPatch, faults: FaultLog
) -> None:
    def radio_fault() -> str:
        raise MemoryError("memory allocation failed")

    monkeypatch.setattr(remote, "radio_state", radio_fault)
    answer = box_main.answer_or_error("status", S3, outputs_of_board(remote, S3, faults))
    assert answer == "error MemoryError"
    assert (faults.last_name, faults.last_place) == ("MemoryError", "answering 'status'")


def test_ctrl_c_still_stops_the_program_while_it_answers(
    remote: bluetooth_remote.ShutterRemote, monkeypatch: pytest.MonkeyPatch
) -> None:
    # In the program's first seconds Ctrl-C is the way back in (ctrl_c.py), so it is not caught.
    def ctrl_c() -> str:
        raise KeyboardInterrupt

    monkeypatch.setattr(remote, "radio_state", ctrl_c)
    with pytest.raises(KeyboardInterrupt):
        box_main.answer_or_error("status", S3, outputs_of_board(remote, S3))


class LinesWaiting:
    """Stands in for the console reader: hands over the given lines, one per round."""

    def __init__(self, lines: list[str | None]) -> None:
        self.lines = lines

    def waiting_line(self) -> str | None:
        return self.lines.pop(0)


class ButtonNotPressed:
    def is_new_press(self) -> bool:
        return False


def test_exit_to_prompt_is_answered_and_ends_the_program(
    remote: bluetooth_remote.ShutterRemote, capsys: pytest.CaptureFixture[str]
) -> None:
    reader = LinesWaiting(["status", "exit-to-prompt"])
    outputs = outputs_of_board(remote, S3)
    button = ButtonNotPressed()
    assert not box_main.serve_one_round(reader, S3, outputs, button)  # type: ignore[arg-type]
    assert box_main.serve_one_round(reader, S3, outputs, button)  # type: ignore[arg-type]
    assert capsys.readouterr().out.splitlines()[-1] == "exiting"


def test_a_round_with_no_line_goes_on_and_writes_nothing(
    remote: bluetooth_remote.ShutterRemote, capsys: pytest.CaptureFixture[str]
) -> None:
    reader = LinesWaiting([None])
    outputs = outputs_of_board(remote, S3)
    button = ButtonNotPressed()
    assert not box_main.serve_one_round(reader, S3, outputs, button)  # type: ignore[arg-type]
    assert capsys.readouterr().out == ""


def test_a_round_that_raises_is_counted_and_the_program_goes_on(
    remote: bluetooth_remote.ShutterRemote, faults: FaultLog
) -> None:
    class ConsoleThatFails:
        def waiting_line(self) -> str | None:
            raise OSError(5)

    outputs = outputs_of_board(remote, S3, faults)
    ends = box_main.serve_one_round_waiting_out_a_fault(
        ConsoleThatFails(),  # type: ignore[arg-type]
        S3,
        outputs,
        ButtonNotPressed(),  # type: ignore[arg-type]
    )
    assert not ends
    assert (faults.count, faults.last_place) == (1, "in a round of the loop")
