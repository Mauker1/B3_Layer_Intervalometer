# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Which bytes can be part of a request line, and a burst of the others, gathered until quiet."""

from __future__ import annotations

import time

import pytest
from unexpected_bytes import (
    BURST_QUIET_MS,
    BYTES_KEPT_PER_BURST,
    UnexpectedBurst,
    as_hex,
    is_line_text,
)

BURST_STARTED_MS = 50_000


@pytest.fixture
def board_clock_at(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """The board's tick, set by the test through the list's one value."""
    tick = [BURST_STARTED_MS]
    monkeypatch.setattr(time, "ticks_ms", lambda: tick[0], raising=False)
    monkeypatch.setattr(time, "ticks_diff", lambda later, earlier: later - earlier, raising=False)
    return tick


@pytest.mark.parametrize("byte_value", [0x0A, 0x0D, 0x20, 0x41, 0x7E])
def test_printable_ascii_and_line_endings_are_line_text(byte_value: int) -> None:
    assert is_line_text(byte_value)


@pytest.mark.parametrize("byte_value", [0x00, 0x03, 0x09, 0x1B, 0x7F, 0x80, 0xC3, 0xFF])
def test_control_bytes_and_bytes_past_ascii_are_not(byte_value: int) -> None:
    # 0x03 is Ctrl-C: once the box ignores it as an interrupt, it is recorded like any other.
    assert not is_line_text(byte_value)


def test_hex_is_two_digits_a_byte_with_spaces() -> None:
    assert as_hex(b"\xff\x03A") == "ff 03 41"


def test_a_burst_is_over_only_once_the_console_was_quiet(board_clock_at: list[int]) -> None:
    burst = UnexpectedBurst()
    assert not burst.is_over()
    burst.add(0xFF, BURST_STARTED_MS)
    board_clock_at[0] = BURST_STARTED_MS + BURST_QUIET_MS - 1
    assert not burst.is_over()
    board_clock_at[0] = BURST_STARTED_MS + BURST_QUIET_MS
    assert burst.is_over()


def test_a_burst_keeps_its_first_bytes_and_counts_all(board_clock_at: list[int]) -> None:
    burst = UnexpectedBurst()
    for _ in range(BYTES_KEPT_PER_BURST + 10):
        burst.add(0xAA, BURST_STARTED_MS)
    received_count, kept = burst.take()
    assert received_count == BYTES_KEPT_PER_BURST + 10
    assert kept == b"\xaa" * BYTES_KEPT_PER_BURST
    assert not burst.is_open()
