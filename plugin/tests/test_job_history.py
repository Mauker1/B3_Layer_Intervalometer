# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reading a print's ending out of Moonraker's job history, and when not to believe it.

The answers are shaped like the Ender 2 Pro's of 2026-11-27 (DESIGN.md 4.9), cut down to the
fields read, with made-up times.
"""

from __future__ import annotations

from typing import Any

import pytest
from layer_intervalometer import job_history
from layer_intervalometer.job_history import (
    LAST_JOB_QUERY,
    ending_from_history,
    ending_in_history,
    known_ending,
)
from layer_intervalometer.print_tracker import PrintEnded, PrintStarted
from layer_intervalometer.shot_record import ShotRecord

CUBE = "example-cube.gcode"
SEEN_STARTED_AT = 1000.0


def history_answer(status: str, filename: str = CUBE, end_time: float | None = 1200.0) -> object:
    job = {"filename": filename, "status": status, "start_time": 995.0, "end_time": end_time}
    return {"result": {"count": 1, "jobs": [job]}}


@pytest.mark.parametrize(
    ("history_status", "ending"),
    [("cancelled", "cancelled"), ("completed", "complete"), ("error", "error")],
)
def test_the_history_names_the_ending_in_the_trackers_words(
    history_status: str, ending: str
) -> None:
    assert ending_in_history(history_answer(history_status), CUBE, SEEN_STARTED_AT) == ending


def test_a_klipper_shutdown_stays_interrupted() -> None:
    assert ending_in_history(history_answer("klippy_shutdown"), CUBE, SEEN_STARTED_AT) is None


def test_another_files_job_is_not_this_prints_ending() -> None:
    answer = history_answer("cancelled", filename="example-bracket.gcode")
    assert ending_in_history(answer, CUBE, SEEN_STARTED_AT) is None


def test_a_job_that_ended_before_this_print_started_is_an_older_one() -> None:
    answer = history_answer("completed", end_time=SEEN_STARTED_AT - 60.0)
    assert ending_in_history(answer, CUBE, SEEN_STARTED_AT) is None


def test_a_job_with_no_end_yet_says_nothing() -> None:
    answer = history_answer("in_progress", end_time=None)
    assert ending_in_history(answer, CUBE, SEEN_STARTED_AT) is None


@pytest.mark.parametrize(
    "answer", [None, [], {"result": None}, {"result": {"jobs": []}}, {"result": {"jobs": ["x"]}}]
)
def test_an_answer_of_any_other_shape_says_nothing(answer: object) -> None:
    assert ending_in_history(answer, CUBE, SEEN_STARTED_AT) is None


def test_the_history_is_asked_for_its_newest_job_only(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[tuple[str, str]] = []

    def pretend_answer(base_url: str, timeout_s: float, query: str) -> object:
        asked.append((base_url, query))
        return history_answer("cancelled")

    monkeypatch.setattr(job_history, "fetched_answer", pretend_answer)
    assert ending_from_history("http://127.0.0.1:7125", CUBE, SEEN_STARTED_AT) == "cancelled"
    assert asked == [("http://127.0.0.1:7125", LAST_JOB_QUERY)]


def test_a_history_that_does_not_answer_says_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_answer(base_url: str, timeout_s: float, query: str) -> object:
        raise OSError("connection refused")

    monkeypatch.setattr(job_history, "fetched_answer", no_answer)
    assert ending_from_history("http://127.0.0.1:7125", CUBE, SEEN_STARTED_AT) is None


def record_following_the_cube() -> ShotRecord:
    record = ShotRecord()
    record.event_seen(PrintStarted(CUBE), SEEN_STARTED_AT)
    return record


def test_only_an_interrupted_ending_is_looked_up() -> None:
    looked_up: list[Any] = []

    def look_up(filename: str, seen_started_at: float) -> str | None:
        looked_up.append((filename, seen_started_at))
        return "cancelled"

    record = record_following_the_cube()
    assert known_ending(PrintEnded("complete"), record, look_up) == PrintEnded("complete")
    assert known_ending(PrintEnded("interrupted"), record, look_up) == PrintEnded("cancelled")
    assert looked_up == [(CUBE, SEEN_STARTED_AT)]


def test_with_nothing_found_the_ending_stays_interrupted() -> None:
    def look_up(filename: str, seen_started_at: float) -> str | None:
        return None

    ended = known_ending(PrintEnded("interrupted"), record_following_the_cube(), look_up)
    assert ended == PrintEnded("interrupted")
