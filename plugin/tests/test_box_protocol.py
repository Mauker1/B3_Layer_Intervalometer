# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Saying hello, over a real port to a pretend box."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from box_on_a_pty import BoxOnAPty
from layer_intervalometer.box_protocol import (
    BOX_AT_PROMPT,
    FOUND,
    NOT_A_BOX,
    NOT_ANSWERING,
    UNKNOWN_FIRMWARE,
    BoxIdentity,
    greet,
    identity_in,
    outcome_of_other_lines,
)
from layer_intervalometer.serial_line import SerialLine


def test_a_hello_answer_names_the_box() -> None:
    answer = "box layer-intervalometer 0.1.0 board=esp32-s3 outputs=bluetooth,cable"
    assert identity_in(answer) == BoxIdentity("0.1.0", "esp32-s3", ("bluetooth", "cable"))


@pytest.mark.parametrize(
    "answer",
    [
        "",
        "unknown",
        "box other-protocol 0.1.0 board=x outputs=y",
        "box layer-intervalometer 0.1.0 board=x",
        "box layer-intervalometer 0.1.0 outputs=y board=x",
        ">>> hello",
    ],
)
def test_anything_else_is_not_a_hello_answer(answer: str) -> None:
    assert identity_in(answer) is None


def greeting_from(box: BoxOnAPty) -> str:
    line = SerialLine(box.port_path)
    try:
        return greet(line, reply_timeout_s=0.3, attempts=2, settle_s=0.0).outcome
    finally:
        line.close()


@pytest.fixture
def silent_device() -> Iterator[BoxOnAPty]:
    device = BoxOnAPty(lambda request_line: None)
    yield device
    device.close()


def test_a_box_is_found() -> None:
    box = BoxOnAPty()
    try:
        assert greeting_from(box) == FOUND
        assert box.heard[0] == "hello"
    finally:
        box.close()


def test_a_device_that_answers_otherwise_is_not_a_box() -> None:
    # The S3 with the box program not running: its prompt echoes and complains.
    prompt = BoxOnAPty(lambda request_line: "NameError: name 'hello' isn't defined")
    try:
        assert greeting_from(prompt) == NOT_A_BOX
    finally:
        prompt.close()


def test_a_box_whose_program_stopped_is_told_apart_from_other_devices() -> None:
    # What the bench XIAO said on his U1 on 2026-11-30: its prompt echoed hello and failed on it.
    stopped_box = BoxOnAPty(
        lambda request_line: "hello\r\nTraceback (most recent call last):\r\n"
        '  File "<stdin>", line 1, in <module>\r\n'
        "NameError: name 'hello' isn't defined\r\n>>> "
    )
    try:
        assert greeting_from(stopped_box) == BOX_AT_PROMPT
    finally:
        stopped_box.close()


@pytest.mark.parametrize(
    ("other_lines", "outcome"),
    [
        ([], NOT_ANSWERING),
        (["NameError: name 'hello' isn't defined"], NOT_A_BOX),
        (["unknown"], NOT_A_BOX),
        (["hello", "Traceback (most recent call last):"], BOX_AT_PROMPT),
        ([">>> "], BOX_AT_PROMPT),
    ],
)
def test_other_lines_say_what_the_device_is(other_lines: list[str], outcome: str) -> None:
    assert outcome_of_other_lines(other_lines) == outcome


def test_a_silent_device_is_not_answering_after_every_attempt(silent_device: BoxOnAPty) -> None:
    assert greeting_from(silent_device) == NOT_ANSWERING
    assert silent_device.heard == ["hello", "hello"]


def test_nothing_but_hello_is_ever_sent(silent_device: BoxOnAPty) -> None:
    greeting_from(silent_device)
    assert set(silent_device.heard) == {"hello"}


def test_a_box_on_an_unknown_major_version_is_left_alone() -> None:
    future = BoxOnAPty(lambda request_line: "box layer-intervalometer 1.0.0 board=x outputs=y")
    try:
        assert greeting_from(future) == UNKNOWN_FIRMWARE
    finally:
        future.close()


def test_a_hello_answer_in_pieces_is_found_at_the_first_asking() -> None:
    # Before 2026-11-18 a hello answered in pieces was found only because hello is asked again.
    box = BoxOnAPty(in_pieces=True)
    line = SerialLine(box.port_path)
    try:
        assert greet(line, reply_timeout_s=2.0, attempts=1, settle_s=0.0).outcome == FOUND
        assert box.heard == ["hello"]
    finally:
        line.close()
        box.close()
