# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Asking a found box one question that fires nothing, and reading the one line that answers it.

`status`, `forget` (`box_radio.py`) and, since 0.0.27, `faults` (`box_faults.py`) are asked the
same way: anything waiting on the line is dropped, the request is written, and lines are read
until one reads as the answer, the box says `unknown` (a firmware that does not know the
request), or the time is up. Asking never raises: a port that fails here is left to the box
watch's own recheck, which drops a box that stopped answering.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

from layer_intervalometer.descriptor_line import DescriptorLine

UNKNOWN_ANSWER = "unknown"

Answer = TypeVar("Answer")


def ask_box(
    line: DescriptorLine,
    request: str,
    read_answer: Callable[[str], Answer | None],
    reply_timeout_s: float,
) -> Answer | None:
    """Send the request and read the answer; None for an older box or no answer."""
    try:
        line.discard_input()
        line.write_line(request)
        deadline = time.monotonic() + reply_timeout_s
        while (remaining_s := deadline - time.monotonic()) > 0:
            answer_line = line.read_line(remaining_s)
            if answer_line is None or answer_line.strip() == UNKNOWN_ANSWER:
                return None
            answer = read_answer(answer_line)
            if answer is not None:
                return answer
    except OSError:
        return None
    return None
