# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""How a print ended, from Moonraker's job history, when the readings could not tell.

A print that goes from printing to standby between two readings reaches the tracker as
`interrupted`. On the U1 that means a Klipper restart, since `complete` and `cancelled` are held
there until the print is dismissed. On another Klipper printer a cancel can pass in under the
second between two readings: seen on an Ender 2 Pro on 2026-11-27 (DESIGN.md 4.9), where the
history still said `cancelled`. So for an `interrupted` ending the print follower asks the
history once, through `known_ending`.

The answer is taken only for the same file, and only from a job that ended after the print was
seen to start. Anything else, an older job, a job still running, a history that does not answer,
or an ending the history words some other way (a Klipper shutdown), keeps `interrupted`, which is
what the record said before this existed. One GET, read only, like every other request here.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from layer_intervalometer.moonraker import READ_TIMEOUT_S, fetched_answer
from layer_intervalometer.print_tracker import INTERRUPTED, PrintEnded, PrintEvent
from layer_intervalometer.shot_record import ShotRecord

LAST_JOB_QUERY = "/server/history/list?limit=1&order=desc"

# The history's word for an ending, and the tracker's word for the same ending.
HISTORY_ENDINGS = {"completed": "complete", "cancelled": "cancelled", "error": "error"}

# The file name and the wall time the print was seen to start, to the ending if the history knows.
EndingLookup = Callable[[str, float], str | None]


def no_lookup(filename: str, seen_started_at: float) -> str | None:
    """For a follower given no history to ask: every ending stays as the readings had it."""
    return None


def ending_from_history(base_url: str, filename: str, seen_started_at: float) -> str | None:
    """Ask Moonraker for its newest job and read its ending. Never raises."""
    try:
        answer = fetched_answer(base_url, READ_TIMEOUT_S, LAST_JOB_QUERY)
    except (OSError, ValueError):
        return None
    return ending_in_history(answer, filename, seen_started_at)


def ending_in_history(answer: object, filename: str, seen_started_at: float) -> str | None:
    """The ending of the newest job, if it is this print's: the same file, ended after its start."""
    job = newest_job_in(answer)
    if job is None or job.get("filename") != filename:
        return None
    end_time = job.get("end_time")
    if not isinstance(end_time, int | float) or end_time < seen_started_at:
        return None
    return HISTORY_ENDINGS.get(str(job.get("status")))


def newest_job_in(answer: object) -> dict[str, Any] | None:
    result = answer.get("result") if isinstance(answer, dict) else None
    jobs = result.get("jobs") if isinstance(result, dict) else None
    if not isinstance(jobs, list) or not jobs or not isinstance(jobs[0], dict):
        return None
    return jobs[0]


def known_ending(event: PrintEvent, record: ShotRecord, look_up: EndingLookup) -> PrintEvent:
    """An `interrupted` ending as the history tells it, when it does; any other event as it is."""
    if event != PrintEnded(INTERRUPTED) or not record.prints:
        return event
    followed = record.prints[-1]
    ending = look_up(followed.filename, followed.started_at)
    return event if ending is None else PrintEnded(ending)
