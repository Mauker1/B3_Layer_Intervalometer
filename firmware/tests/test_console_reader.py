# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bytes from the USB console into request lines; the bytes that are no text into the fault log.

The regression of 2026-12-01: the bench XIAO's `faults.txt` held 13 `UnicodeError`s raised by
reading the console as text. Bytes are now taken as bytes, so none of these can raise.
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from console_reader import ConsoleReader
from fault_log import FaultLog
from unexpected_bytes import BURST_QUIET_MS

ARRIVED_MS = 900_000


@pytest.fixture
def board_clock_at(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    tick = [ARRIVED_MS]
    monkeypatch.setattr(time, "ticks_ms", lambda: tick[0], raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda later, earlier: later - earlier, raising=False)
    return tick


@pytest.fixture
def reader(tmp_path: Path, board_clock_at: list[int]) -> ConsoleReader:
    # Never polled here: take_byte is the whole of what a byte does once read.
    return ConsoleReader(None, FaultLog())  # type: ignore[arg-type]


def lines_from(reader: ConsoleReader, received: bytes) -> list[str]:
    completed = (reader.take_byte(byte_value) for byte_value in received)
    return [line for line in completed if line is not None]


def written(reader: ConsoleReader) -> str:
    """The last fault's place, as the `faults` request tells it, or nothing."""
    return reader.faults.last_place or ""


def test_the_printers_lines_come_through_as_before(reader: ConsoleReader) -> None:
    assert lines_from(reader, b"hello\nstatus\r\nfire 3\n") == ["hello", "status", "fire 3"]
    assert written(reader) == ""


def test_a_byte_that_is_not_utf8_neither_raises_nor_makes_a_line(reader: ConsoleReader) -> None:
    assert lines_from(reader, b"\xff\xc3\x28\n") == []


def test_a_stray_byte_drops_the_line_it_landed_in(reader: ConsoleReader) -> None:
    # A line with a byte in it the printer never sends did not come from the printer: no part of
    # it is answered, not even what follows the byte.
    assert lines_from(reader, b"fire\x80 3\n") == []


def test_the_printers_next_line_behind_the_noise_is_still_answered(reader: ConsoleReader) -> None:
    assert lines_from(reader, b"\x03\xff\nstatus\n") == ["status"]


def test_a_burst_is_noted_in_hex_once_the_console_is_quiet(
    reader: ConsoleReader, board_clock_at: list[int]
) -> None:
    lines_from(reader, b"\xff\x03A")
    reader.write_burst_when_over()
    assert written(reader) == ""
    board_clock_at[0] = ARRIVED_MS + BURST_QUIET_MS
    reader.write_burst_when_over()
    assert written(reader) == "3 unexpected bytes on the console, in hex: ff 03 41"
    assert reader.faults.last_at_ms == ARRIVED_MS + BURST_QUIET_MS
    assert reader.faults.last_name is None


def test_a_long_burst_says_how_many_of_its_bytes_were_kept(
    reader: ConsoleReader, board_clock_at: list[int]
) -> None:
    lines_from(reader, b"\x80" * 100)
    board_clock_at[0] = ARRIVED_MS + BURST_QUIET_MS
    reader.write_burst_when_over()
    assert "100 unexpected bytes on the console, the first 48 in hex: 80 80" in written(reader)


def test_a_line_after_noise_with_no_line_ending_is_taken_once_quiet(
    reader: ConsoleReader, board_clock_at: list[int]
) -> None:
    # The regression of 2026-12-01 on the bench XIAO: mpremote's way into the raw REPL ends on
    # Ctrl-A with no line ending, and the exit line sent seconds later was eaten by the drop.
    assert lines_from(reader, b"\r\x03\r\x01") == [""]
    board_clock_at[0] = ARRIVED_MS + BURST_QUIET_MS
    reader.write_burst_when_over()
    assert lines_from(reader, b"exit-to-prompt\n") == ["exit-to-prompt"]
    assert written(reader) == "3 unexpected bytes on the console, in hex: 03 0d 01"
