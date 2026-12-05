# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Characters in, whole lines out, the way they arrive on the box's USB serial."""

from __future__ import annotations

import line_assembler
import pytest


def lines_from(characters: str) -> list[str]:
    assembler = line_assembler.LineAssembler()
    completed = (assembler.feed(character) for character in characters)
    return [line for line in completed if line is not None]


@pytest.mark.parametrize("ending", ["\n", "\r", "\r\n"])
def test_each_ending_ends_a_line_once(ending: str) -> None:
    # "\r\n" is one ending: two would make the box answer an empty line it was never sent.
    assert lines_from(f"hello{ending}fire 1{ending}") == ["hello", "fire 1"]


def test_nothing_is_handed_over_before_the_line_ends() -> None:
    assert lines_from("hel") == []


def test_an_empty_line_is_still_a_line() -> None:
    # The protocol answers every line, an empty one included, with exactly one line.
    assert lines_from("\n") == [""]


def test_a_line_that_never_ends_is_cut_instead_of_growing() -> None:
    limit = line_assembler.MAXIMUM_LINE_CHARACTERS
    lines = lines_from("x" * (limit + 5) + "\n")
    assert lines == ["x" * limit, "x" * 5]


def test_a_dropped_line_gives_nothing_up_to_and_with_its_ending() -> None:
    assembler = line_assembler.LineAssembler()
    completed = [assembler.feed(character) for character in "fir"]
    assembler.drop_line()
    completed += [assembler.feed(character) for character in "e 3\r\nhello\n"]
    assert [line for line in completed if line is not None] == ["hello"]
