# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The box's side of the line protocol, tested as text in and text out."""

from __future__ import annotations

import line_protocol
import pytest

HELLO_LINE = "box layer-intervalometer 0.0.0 board=bench outputs=cable"

# Lines that must never fire a camera and must never be mistaken for `hello`.
LINES_THE_BOX_DOES_NOT_KNOW = [
    "",
    "   ",
    "HELLO",
    "hello there",
    "fire",
    "fire twelve",
    "fire -1",
    "fire +1",
    "fire 1.5",
    "fire 1_000",
    "fire 1 2",
    "fire 1 cable,",
    "fire 1 ,cable",
    "fire 1 cable,,bluetooth",
    "fire 1 Cable",
    "fire 1 cable bluetooth",
    "fire 1 infrared:nikon;rm",
    "fire 1 -cable",
    "fire cable",
    "fire ²",
    "FIRE 1",
    "shoot 1",
]


def test_hello_is_answered_with_the_hello_line() -> None:
    assert line_protocol.answer_that_fires_nothing("hello", HELLO_LINE) == HELLO_LINE


def test_hello_is_understood_with_the_line_ending_a_serial_port_adds() -> None:
    assert line_protocol.answer_that_fires_nothing("hello\r\n", HELLO_LINE) == HELLO_LINE


@pytest.mark.parametrize("request_line", LINES_THE_BOX_DOES_NOT_KNOW)
def test_a_line_the_box_does_not_know_is_answered_unknown(request_line: str) -> None:
    assert line_protocol.answer_that_fires_nothing(request_line, HELLO_LINE) == "unknown"


@pytest.mark.parametrize("request_line", [*LINES_THE_BOX_DOES_NOT_KNOW, "hello"])
def test_nothing_but_a_well_formed_fire_asks_for_a_shot(request_line: str) -> None:
    # This is the test that stands between a stray byte on the serial port and a picture.
    assert line_protocol.requested_shot(request_line) is None


@pytest.mark.parametrize(
    ("request_line", "shot_number"),
    [("fire 12", 12), ("fire 0", 0), ("fire 12\r\n", 12), ("  fire   7 ", 7), ("fire 007", 7)],
)
def test_a_fire_line_gives_its_shot_number_and_every_output(
    request_line: str, shot_number: int
) -> None:
    assert line_protocol.requested_shot(request_line) == (shot_number, None)


@pytest.mark.parametrize(
    ("request_line", "chosen"),
    [
        ("fire 12 cable", ["cable"]),
        (
            "fire 12 cable,infrared:canon,infrared:nikon",
            ["cable", "infrared:canon", "infrared:nikon"],
        ),
        ("fire 12 infrared:nikon,bluetooth\r\n", ["infrared:nikon", "bluetooth"]),
        ("fire 12 servo-2", ["servo-2"]),
    ],
)
def test_a_fire_line_with_a_list_gives_the_outputs_in_its_order(
    request_line: str, chosen: list[str]
) -> None:
    # Since 0.5.0 (his call, 2026-12-02). A name the board lacks is the box's to answer, not this.
    assert line_protocol.requested_shot(request_line) == (12, chosen)


def test_configure_is_not_answered_yet() -> None:
    # DESIGN.md section 5 has it. This version does not answer it, and says so the honest way.
    request_line = "configure focus_lead_ms=200"
    assert line_protocol.answer_that_fires_nothing(request_line, HELLO_LINE) == "unknown"
    assert line_protocol.requested_shot(request_line) is None


@pytest.mark.parametrize("request_line", ["status", "forget", " status\r", "forget\n"])
def test_status_and_forget_never_ask_for_a_shot(request_line: str) -> None:
    assert line_protocol.requested_shot(request_line) is None
    word = request_line.strip()
    assert line_protocol.is_request(request_line, word)


@pytest.mark.parametrize("request_line", ["status now", "forget all", "statu", ""])
def test_only_the_one_word_is_a_status_or_forget_request(request_line: str) -> None:
    assert not line_protocol.is_request(request_line, "status")
    assert not line_protocol.is_request(request_line, "forget")


def test_the_status_answer_ends_with_the_name_spaces_and_all() -> None:
    answer = line_protocol.status_answer("encrypted", True, "Layer shutter AB:CD")
    assert answer == "status bluetooth=encrypted paired=yes name=Layer shutter AB:CD"
    assert line_protocol.status_answer("advertising", False, "x").startswith(
        "status bluetooth=advertising paired=no "
    )


def test_the_hello_answer_names_protocol_version_board_and_outputs() -> None:
    answer = line_protocol.hello_answer("1.2.3", "bench", ["cable", "servo"])
    assert answer == "box layer-intervalometer 1.2.3 board=bench outputs=cable,servo"


def test_the_fired_answer_carries_the_number_back_with_every_output() -> None:
    answer = line_protocol.fired_answer(12, [("cable", "ok"), ("servo", "no-power")])
    assert answer == "fired 12 cable=ok servo=no-power"


def test_the_fired_answer_for_one_output_ends_at_that_output() -> None:
    answer = line_protocol.fired_answer(3, [("cable", line_protocol.OUTPUT_FIRED)])
    assert answer == "fired 3 cable=ok"


def test_exit_to_prompt_is_answered_exiting_and_asks_for_no_shot() -> None:
    assert line_protocol.answer_that_fires_nothing("exit-to-prompt", HELLO_LINE) == "exiting"
    assert line_protocol.requested_shot("exit-to-prompt") is None


def test_the_faults_answer_with_none_is_the_count_alone() -> None:
    assert line_protocol.faults_answer(0, None, None, None) == "faults count=0"


def test_the_faults_answer_ends_with_the_place_spaces_and_all() -> None:
    answer = line_protocol.faults_answer(3, "UnicodeError", 35120, "answering 'fire 3'")
    assert answer == "faults count=3 name=UnicodeError at=35120 where=answering 'fire 3'"


def test_a_fault_with_no_exception_has_no_name_in_the_answer() -> None:
    answer = line_protocol.faults_answer(1, None, 900, "3 unexpected bytes on the console")
    assert answer == "faults count=1 at=900 where=3 unexpected bytes on the console"


def test_faults_asks_for_no_shot() -> None:
    assert line_protocol.requested_shot("faults") is None


def test_the_trace_answer_puts_a_traceback_on_one_line_that_reads_back() -> None:
    trace = 'Traceback (most recent call last):\r\n  File "box_main.py", line 98\nC:\\x\n'
    answer = line_protocol.trace_answer(3, trace)
    assert "\n" not in answer
    assert "\r" not in answer
    assert answer == (
        'trace count=3 Traceback (most recent call last):\\n  File "box_main.py", line 98'
        "\\nC:\\\\x\\n"
    )


def test_the_trace_answer_with_no_traceback_is_the_count_alone() -> None:
    assert line_protocol.trace_answer(2, None) == "trace count=2"
