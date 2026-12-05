# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The faults the box got past, as the service reads them (0.0.27, box firmware 0.6.1): the
`faults` answer, and asking over a real port."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from box_on_a_pty import BoxOnAPty, answer_as_a_box
from layer_intervalometer import box_faults, box_finder, box_protocol, box_radio, box_watch
from layer_intervalometer.box_faults import BoxFaults, faults_in, trace_in
from layer_intervalometer.box_watch import BoxWatch
from layer_intervalometer.fault_history import FaultHistory

FAULTS_LINE = "faults count=3 name=UnicodeError at=35120 where=answering 'fire 3'"
# The traceback as box firmware 0.6.1 writes it on one line, a Windows-style path included.
TRACE = 'Traceback (most recent call last):\n  File "box_main.py", line 98\nC:\\x\nUnicodeError: \n'
TRACE_LINE = (
    'trace count=3 Traceback (most recent call last):\\n  File "box_main.py", line 98'
    "\\nC:\\\\x\\nUnicodeError: \\n"
)
MICROPYTHON_BOARD = "usb-MicroPython_Board_in_FS_mode_00000000000000AA-if00"


def test_a_faults_line_is_read_with_the_place_spaces_and_all() -> None:
    expected = BoxFaults(3, "UnicodeError", 35120, "answering 'fire 3'")
    assert faults_in(FAULTS_LINE) == expected
    assert faults_in(FAULTS_LINE + "\r") == expected


def test_a_box_with_no_fault_says_the_count_alone() -> None:
    assert faults_in("faults count=0") == BoxFaults(0)


def test_a_fault_with_no_exception_has_no_name() -> None:
    line = "faults count=1 at=900 where=3 unexpected bytes on the console, in hex: ff 03 41"
    assert faults_in(line) == BoxFaults(
        1, None, 900, "3 unexpected bytes on the console, in hex: ff 03 41"
    )


@pytest.mark.parametrize(
    "answer_line",
    [
        "unknown",
        "faults",
        "faults count=",
        "faults count=two",
        "faults count=-1",
        "faults count=1 colour=red",
        "faults count=1 name",
        "status bluetooth=encrypted paired=yes name=x",
        "fired 3 bluetooth=ok",
        "",
    ],
)
def test_anything_else_is_not_a_faults_answer(answer_line: str) -> None:
    assert faults_in(answer_line) is None


def test_a_trace_line_reads_back_as_the_box_wrote_it() -> None:
    assert trace_in(TRACE_LINE) == (3, TRACE)
    assert trace_in(TRACE_LINE + "\r\n") == (3, TRACE)


def test_a_trace_line_with_no_traceback_is_the_count_alone() -> None:
    assert trace_in("trace count=0") == (0, None)


@pytest.mark.parametrize("answer_line", ["unknown", "trace", "trace count=x", "faults count=1"])
def test_anything_else_is_not_a_trace(answer_line: str) -> None:
    assert trace_in(answer_line) is None


def answer_as_a_0_6_1_box(request_line: str) -> str | None:
    if request_line == "faults":
        return FAULTS_LINE
    if request_line == "fault-trace":
        return TRACE_LINE
    return answer_as_a_box(request_line)


@pytest.fixture(autouse=True)
def quick_answers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        box_finder,
        "greet",
        lambda line: box_protocol.greet(line, reply_timeout_s=0.3, attempts=2, settle_s=0.0),
    )
    monkeypatch.setattr(box_radio, "RADIO_INTERVAL_S", 0.0)
    monkeypatch.setattr(box_faults, "FAULTS_INTERVAL_S", 0.0)
    monkeypatch.setattr(box_faults, "FAULTS_REPLY_TIMEOUT_S", 0.3)
    monkeypatch.setattr(box_radio, "RADIO_REPLY_TIMEOUT_S", 0.3)
    monkeypatch.setattr(box_watch, "RECHECK_INTERVAL_S", 3600.0)


@pytest.fixture
def by_id_directory(tmp_path: Path) -> Path:
    directory = tmp_path / "by-id"
    directory.mkdir()
    return directory


@pytest.fixture
def new_box() -> Iterator[BoxOnAPty]:
    pretend_box = BoxOnAPty(answer_as_a_0_6_1_box)
    yield pretend_box
    pretend_box.close()


@pytest.fixture
def old_box() -> Iterator[BoxOnAPty]:
    pretend_box = BoxOnAPty()
    yield pretend_box
    pretend_box.close()


def watch_over(
    by_id_directory: Path, box: BoxOnAPty, history: FaultHistory | None = None
) -> BoxWatch:
    (by_id_directory / MICROPYTHON_BOARD).symlink_to(box.port_path)
    watch = BoxWatch(by_id_directory, None, fault_history=history)
    watch.look_once()
    return watch


def test_a_found_box_is_asked_its_faults_and_the_status_carries_them(
    by_id_directory: Path, new_box: BoxOnAPty
) -> None:
    watch = watch_over(by_id_directory, new_box)
    watch.look_once()
    assert "faults" in new_box.heard
    assert watch.snapshot()["box"]["faults"] == {
        "count": 3,
        "name": "UnicodeError",
        "at_ms": 35120,
        "place": "answering 'fire 3'",
    }


def test_an_older_box_shows_no_faults(by_id_directory: Path, old_box: BoxOnAPty) -> None:
    watch = watch_over(by_id_directory, old_box)
    watch.look_once()
    assert "faults" in old_box.heard
    assert "faults" not in watch.snapshot()["box"]


def test_a_dropped_box_takes_its_faults_with_it(by_id_directory: Path, new_box: BoxOnAPty) -> None:
    watch = watch_over(by_id_directory, new_box)
    watch.look_once()
    watch.drop_box({"state": "no-box"})
    assert "faults" not in watch.snapshot()["box"]


def test_a_new_fault_goes_into_the_history_with_its_traceback(
    by_id_directory: Path, new_box: BoxOnAPty, tmp_path: Path
) -> None:
    history = FaultHistory(tmp_path / "box-faults.json")
    watch = watch_over(by_id_directory, new_box, history)
    watch.look_once()
    kept = history.report()["faults"]
    assert len(kept) == 1
    assert kept[0]["trace"] == TRACE
    assert (kept[0]["count"], kept[0]["name"], kept[0]["board"]) == (3, "UnicodeError", "esp32-s3")
    assert FaultHistory(tmp_path / "box-faults.json").report()["faults"] == kept


def test_the_same_fault_asked_again_is_kept_once(
    by_id_directory: Path, new_box: BoxOnAPty, tmp_path: Path
) -> None:
    # A service restart asks the same box again and is told the same last fault.
    history = FaultHistory(tmp_path / "box-faults.json")
    watch = watch_over(by_id_directory, new_box, history)
    watch.look_once()
    watch.drop_box({"state": "no-box"})
    watch.look_once()
    watch.look_once()
    assert new_box.heard.count("fault-trace") == 2
    assert len(history.report()["faults"]) == 1


def test_asking_now_asks_at_once_and_answers_with_the_history(
    by_id_directory: Path, new_box: BoxOnAPty, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(box_faults, "FAULTS_INTERVAL_S", 3600.0)
    watch = watch_over(by_id_directory, new_box)
    answer = watch.ask_faults_now()
    assert answer["outcome"] == "asked"
    assert answer["box_faults"]["count"] == 3
    assert answer["faults"][0]["trace"] == TRACE


def test_asking_now_with_no_box_says_so(by_id_directory: Path) -> None:
    watch = BoxWatch(by_id_directory, None)
    watch.look_once()
    assert watch.ask_faults_now()["outcome"] == "no-box"


def test_an_older_box_puts_nothing_in_the_history(
    by_id_directory: Path, old_box: BoxOnAPty
) -> None:
    watch = watch_over(by_id_directory, old_box)
    watch.look_once()
    assert "fault-trace" not in old_box.heard
    assert watch.fault_history()["faults"] == []
