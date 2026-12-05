# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reading the print's status out of Moonraker's answer, in the shapes the U1 sends."""

from __future__ import annotations

from typing import Any

import pytest
from layer_intervalometer.print_status import PrintStatus, print_status_in


def answer_with(print_stats: Any) -> dict[str, Any]:
    """An answer to the print_stats query, shaped as Moonraker shapes it."""
    return {"result": {"eventtime": 1234.5, "status": {"print_stats": print_stats}}}


def test_a_print_under_way_is_read_with_its_layers() -> None:
    answer = answer_with(
        {
            "state": "printing",
            "filename": "example-cube.gcode",
            "info": {"total_layer": 150, "current_layer": 25},
        }
    )
    assert print_status_in(answer) == PrintStatus("printing", "example-cube.gcode", 25, 150)


def test_standby_reads_with_no_layers() -> None:
    # Measured on a U1 by Thermal Master: null and null with the printer on standby.
    answer = answer_with(
        {"state": "standby", "filename": "", "info": {"total_layer": None, "current_layer": None}}
    )
    status = print_status_in(answer)
    assert status == PrintStatus("standby", "", None, None)
    assert status is not None and not status.active


@pytest.mark.parametrize("state", ["printing", "paused"])
def test_printing_and_paused_are_both_a_print(state: str) -> None:
    status = print_status_in(answer_with({"state": state, "filename": "example.gcode"}))
    assert status is not None and status.active


@pytest.mark.parametrize("state", ["standby", "complete", "cancelled", "error", ""])
def test_nothing_else_is_a_print(state: str) -> None:
    status = print_status_in(answer_with({"state": state, "filename": "example.gcode"}))
    assert status is not None and not status.active


@pytest.mark.parametrize("not_a_layer", [True, "25", 25.0, [25], {"layer": 25}])
def test_a_layer_that_is_not_a_whole_number_reads_as_none(not_a_layer: object) -> None:
    answer = answer_with(
        {"state": "printing", "filename": "example.gcode", "info": {"current_layer": not_a_layer}}
    )
    status = print_status_in(answer)
    assert status is not None and status.current_layer is None


def test_an_answer_with_no_info_reads_with_no_layers() -> None:
    status = print_status_in(answer_with({"state": "printing", "filename": "example.gcode"}))
    assert status == PrintStatus("printing", "example.gcode", None, None)


@pytest.mark.parametrize(
    "answer",
    [
        None,
        [],
        "printing",
        {},
        {"result": None},
        {"result": {"status": {}}},
        {"result": {"status": {"print_stats": None}}},
        {"error": {"code": 503, "message": "Klippy Host not connected"}},
    ],
)
def test_an_answer_without_print_stats_is_no_reading(answer: object) -> None:
    # While Klipper is not ready Moonraker still answers, with nothing about the print in it.
    # That must never read as a print that ended.
    assert print_status_in(answer) is None
