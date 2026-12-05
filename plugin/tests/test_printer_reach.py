# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where the head can go, read from answers shaped as his U1's and the Ender's (2026-11-29)."""

from __future__ import annotations

from layer_intervalometer.printer_reach import PrinterReach, park_spot, reach_in

U1_ANSWER = {
    "result": {
        "status": {
            "toolhead": {
                "axis_minimum": [0.0, 0.0, -6.0, 0.0],
                "axis_maximum": [271.0, 335.0, 275.0, 0.0],
            },
            "configfile": {
                "settings": {"bed_mesh": {"mesh_min": [3.0, 3.0], "mesh_max": [267.0, 267.0]}}
            },
        }
    }
}
U1_REACH = PrinterReach(0.0, 271.0, 0.0, 335.0, 267.0)
ENDER_REACH = PrinterReach(0.0, 165.0, -5.0, 165.0, None)


def test_the_u1s_reach_is_read_with_its_bed_mesh() -> None:
    assert reach_in(U1_ANSWER) == U1_REACH


def test_a_printer_with_no_bed_mesh_is_read_without_one() -> None:
    answer = {
        "result": {
            "status": {
                "toolhead": {
                    "axis_minimum": [0.0, -5.0, -5.0, 0.0],
                    "axis_maximum": [165.0, 165.0, 182.0, 0.0],
                },
                "configfile": {"settings": {}},
            }
        }
    }
    assert reach_in(answer) == ENDER_REACH


def test_an_answer_without_axis_limits_is_no_reach() -> None:
    assert reach_in({"result": {"status": {}}}) is None
    assert reach_in({"result": {"status": {"toolhead": {"axis_minimum": [0.0]}}}}) is None
    assert reach_in(None) is None


def test_on_the_u1_the_automatic_spot_is_the_middle_at_the_back_of_the_mesh() -> None:
    # Well short of the tool docks at Y 332.2 (measured on his U1).
    assert park_spot(-1.0, -1.0, U1_REACH) == (135.5, 267.0)


def test_without_a_mesh_the_automatic_spot_is_the_back_of_the_axis_less_a_margin() -> None:
    assert park_spot(-1.0, -1.0, ENDER_REACH) == (82.5, 155.0)


def test_a_typed_spot_is_kept_and_one_coordinate_may_be_left_automatic() -> None:
    assert park_spot(10.0, 250.0, U1_REACH) == (10.0, 250.0)
    assert park_spot(10.0, -1.0, U1_REACH) == (10.0, 267.0)


def test_a_spot_out_of_reach_is_refused_with_the_reason() -> None:
    assert park_spot(300.0, 100.0, U1_REACH) == "the park spot's X 300 is outside 0 to 271"
    assert park_spot(10.0, 250.0, ENDER_REACH) == "the park spot's Y 250 is outside -5 to 165"
