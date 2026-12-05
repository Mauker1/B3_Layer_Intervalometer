# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The fault log: what it keeps for the `faults` request, and that it writes nothing (0.6.1)."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest
from fault_log import TRACE_MAX_CHARACTERS, FaultLog, place_of_answer
from fault_log_stand_ins import print_exception_as_micropython


@pytest.fixture(autouse=True)
def board_like(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "ticks_ms", lambda: 21_600, raising=False)
    monkeypatch.setattr(sys, "print_exception", print_exception_as_micropython, raising=False)


def raised(fault: BaseException) -> BaseException:
    """The fault with a traceback, as the box catches it."""
    try:
        raise fault
    except BaseException as caught:
        return caught


def test_a_new_log_has_no_fault() -> None:
    faults = FaultLog()
    assert (faults.count, faults.last_name, faults.last_place, faults.last_at_ms) == (
        0,
        None,
        None,
        None,
    )
    assert faults.last_trace is None


def test_a_fault_is_counted_and_kept_with_its_name_place_and_time() -> None:
    faults = FaultLog()
    faults.note("in a round of the loop", OSError(116))
    assert (faults.count, faults.last_name, faults.last_place, faults.last_at_ms) == (
        1,
        "OSError",
        "in a round of the loop",
        21_600,
    )


def test_the_last_fault_replaces_the_one_before_and_every_one_counts() -> None:
    faults = FaultLog()
    for _ in range(25):
        faults.note("firing cable", OSError(5))
    faults.note(place_of_answer("fire 3"), UnicodeError())
    assert (faults.count, faults.last_name, faults.last_place) == (
        26,
        "UnicodeError",
        "answering 'fire 3'",
    )


def test_a_record_with_no_exception_is_its_place_alone() -> None:
    faults = FaultLog()
    faults.note("3 unexpected bytes on the console, in hex: ff 03 41")
    assert faults.last_name is None
    assert faults.last_place == "3 unexpected bytes on the console, in hex: ff 03 41"


def test_nothing_is_written_to_the_flash(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # The regression this guards: 0.4.1 to 0.6.0 wrote faults.txt on every fault (his call of
    # 2026-11-30: a released box does not write its flash for this).
    monkeypatch.chdir(tmp_path)
    FaultLog().note("firing cable", OSError(5))
    assert os.listdir(tmp_path) == []


def test_the_last_fault_keeps_its_traceback_with_the_line_that_raised() -> None:
    # His call (2026-12-05): keep the traces. In the hunt of 2026-12-01 the line number in the
    # traceback (box_main.py line 98) is what named the cause.
    faults = FaultLog()
    faults.note("in a round of the loop", raised(OSError(116)))
    trace = faults.last_trace
    assert trace is not None
    assert trace.startswith("Traceback (most recent call last):")
    assert "in raised" in trace
    assert trace.rstrip().endswith("OSError: 116")


def test_a_long_traceback_keeps_its_end() -> None:
    faults = FaultLog()
    faults.note("firing cable", raised(ValueError("x" * (TRACE_MAX_CHARACTERS * 2))))
    trace = faults.last_trace
    assert trace is not None
    assert len(trace) == TRACE_MAX_CHARACTERS
    assert trace.rstrip().endswith("x")


def test_a_record_with_no_exception_has_no_traceback() -> None:
    faults = FaultLog()
    faults.note("firing cable", raised(OSError(5)))
    faults.note("3 unexpected bytes on the console, in hex: ff 03 41")
    assert faults.last_trace is None


def test_a_traceback_that_cannot_be_written_leaves_the_rest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def out_of_memory(fault: BaseException, stream: object) -> None:
        raise MemoryError

    monkeypatch.setattr(sys, "print_exception", out_of_memory, raising=False)
    faults = FaultLog()
    faults.note("firing cable", OSError(5))
    assert (faults.count, faults.last_name, faults.last_trace) == (1, "OSError", None)
