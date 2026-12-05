# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""MicroPython's `sys.print_exception`, which this Python lacks, for the fault log's tests."""

from __future__ import annotations

import traceback
from typing import TextIO


def print_exception_as_micropython(fault: BaseException, fault_file: TextIO) -> None:
    """Write the traceback to the file, as the board's own `sys.print_exception` does."""
    traceback.print_exception(fault, file=fault_file)
