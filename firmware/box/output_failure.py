# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the box says when firing an output, or answering a line, raised instead of answering.

Since box firmware 0.4.1 a fault in one output or one answer is answered in words and the
program goes on, rather than ending at the board's prompt where the printer can no longer find
it (the bench XIAO on his U1, 2026-11-30, about six hours after it was found, cause not yet seen;
DESIGN.md section 6). A result is one word with no space, as every output's result is, so the
error's name rides in it: `error-OSError`.

This file runs on MicroPython, so it imports nothing (see `line_protocol.py`).
"""

FAILED_RESULT_PREFIX = "error-"
FAILED_ANSWER = "error"


def error_name(error: BaseException) -> str:
    """The error's class name, as the board's MicroPython and the tests' Python both give it."""
    return type(error).__name__


def failed_result(error: BaseException) -> str:
    """An output's one-word result when firing it raised."""
    return FAILED_RESULT_PREFIX + error_name(error)


def failed_answer(error: BaseException) -> str:
    """The one line that answers a request whose answer raised: `error <name>`."""
    return f"{FAILED_ANSWER} {error_name(error)}"

