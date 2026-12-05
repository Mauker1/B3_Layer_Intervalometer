# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""How a fault is put in words: one word for an output, one line for a request."""

from __future__ import annotations

from output_failure import failed_answer, failed_result


def test_an_output_fault_is_one_word_with_the_error_name() -> None:
    assert failed_result(OSError(-30)) == "error-OSError"


def test_a_request_fault_is_one_line_with_the_error_name() -> None:
    assert failed_answer(MemoryError("memory allocation failed")) == "error MemoryError"
