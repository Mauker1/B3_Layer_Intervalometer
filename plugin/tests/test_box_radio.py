# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The box's radio as the service reads it: the `status` answer, and asking over a real port."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from box_on_a_pty import BoxOnAPty, answer_as_a_box
from layer_intervalometer import box_finder, box_protocol, box_radio, box_watch
from layer_intervalometer.box_radio import RadioState, radio_in
from layer_intervalometer.box_watch import BoxWatch

STATUS_LINE = "status bluetooth=encrypted paired=yes name=Layer shutter AB:CD"
MICROPYTHON_BOARD = "usb-MicroPython_Board_in_FS_mode_00000000000000AA-if00"


def test_a_status_line_is_read_with_the_name_spaces_and_all() -> None:
    assert radio_in(STATUS_LINE) == RadioState("encrypted", True, "Layer shutter AB:CD")
    assert radio_in(STATUS_LINE + "\r") == RadioState("encrypted", True, "Layer shutter AB:CD")


@pytest.mark.parametrize(
    "answer_line",
    [
        "unknown",
        "status bluetooth=encrypted paired=yes",
        "status bluetooth=encrypted paired=maybe name=x",
        "status radio=encrypted paired=yes name=x",
        "fired 3 bluetooth=ok",
        "",
    ],
)
def test_anything_else_is_not_a_radio(answer_line: str) -> None:
    assert radio_in(answer_line) is None


def answer_as_a_0_4_box(request_line: str) -> str | None:
    if request_line in ("status", "forget"):
        paired = "no" if request_line == "forget" else "yes"
        return f"status bluetooth=advertising paired={paired} name=Layer shutter AB:CD"
    return answer_as_a_box(request_line)


@pytest.fixture(autouse=True)
def quick_answers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        box_finder,
        "greet",
        lambda line: box_protocol.greet(line, reply_timeout_s=0.3, attempts=2, settle_s=0.0),
    )
    monkeypatch.setattr(box_radio, "RADIO_INTERVAL_S", 0.0)
    monkeypatch.setattr(box_watch, "RECHECK_INTERVAL_S", 3600.0)


@pytest.fixture
def by_id_directory(tmp_path: Path) -> Path:
    directory = tmp_path / "by-id"
    directory.mkdir()
    return directory


@pytest.fixture
def new_box() -> Iterator[BoxOnAPty]:
    pretend_box = BoxOnAPty(answer_as_a_0_4_box)
    yield pretend_box
    pretend_box.close()


@pytest.fixture
def old_box() -> Iterator[BoxOnAPty]:
    pretend_box = BoxOnAPty()
    yield pretend_box
    pretend_box.close()


def watch_over(by_id_directory: Path, box: BoxOnAPty) -> BoxWatch:
    (by_id_directory / MICROPYTHON_BOARD).symlink_to(box.port_path)
    watch = BoxWatch(by_id_directory, None)
    watch.look_once()
    return watch


def test_a_found_box_is_asked_its_radio_and_the_status_carries_it(
    by_id_directory: Path, new_box: BoxOnAPty
) -> None:
    watch = watch_over(by_id_directory, new_box)
    watch.look_once()
    assert "status" in new_box.heard
    assert watch.snapshot()["box"]["radio"] == {
        "bluetooth": "advertising",
        "paired": True,
        "name": "Layer shutter AB:CD",
    }


def test_forgetting_asks_the_box_once_and_keeps_what_it_answered(
    by_id_directory: Path, new_box: BoxOnAPty
) -> None:
    watch = watch_over(by_id_directory, new_box)
    answer = watch.forget_phones()
    assert answer["outcome"] == "forgotten"
    assert answer["radio"]["paired"] is False
    assert new_box.heard.count("forget") == 1
    assert watch.snapshot()["box"]["radio"]["paired"] is False


def test_an_older_box_shows_no_radio_and_cannot_forget(
    by_id_directory: Path, old_box: BoxOnAPty
) -> None:
    watch = watch_over(by_id_directory, old_box)
    watch.look_once()
    assert "radio" not in watch.snapshot()["box"]
    assert watch.forget_phones() == {"outcome": "not-supported"}


def test_with_no_box_nothing_is_forgotten(by_id_directory: Path) -> None:
    watch = BoxWatch(by_id_directory, None)
    watch.look_once()
    assert watch.forget_phones() == {"outcome": "no-box"}
