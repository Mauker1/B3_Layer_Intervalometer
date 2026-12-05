# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the box reads off itself at start: its board file and its name."""

from __future__ import annotations

from pathlib import Path

import pytest
import this_board


def test_the_remote_is_named_after_the_end_of_the_chip_base_address() -> None:
    # The stand-in's Wi-Fi station address ends in AB CD. Its unique_id is laid out as the C5's
    # was and ends in FF 02: 0.1.1 named the C5 after such an ending, `FF:` and one more byte.
    assert this_board.remote_name_of_this_board() == "Layer shutter AB:CD"


def test_no_board_file_is_the_s3(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert this_board.board_of_this_box() == "esp32-s3"


def test_the_board_file_names_the_board(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "board.txt").write_text("xiao-c3-shield\n", encoding="utf-8")
    assert this_board.board_of_this_box() == "xiao-c3-shield"


def test_only_a_board_with_the_cable_gets_cable_lines() -> None:
    assert this_board.cable_lines_of("xiao-c3") is None
    lines = this_board.cable_lines_of("xiao-c3-shield")
    assert lines is not None
    assert sorted(lines) == ["focus", "shutter"]
