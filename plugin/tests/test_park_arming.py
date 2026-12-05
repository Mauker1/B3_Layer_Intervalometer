# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The scripts that arm and disarm the park macro: only its own variables, the layer last."""

from __future__ import annotations

from layer_intervalometer.park_arming import arming_script, disarming_script


def test_arming_sets_the_spot_the_lift_and_the_wait_then_the_layer() -> None:
    assert arming_script(7, (135.5, 267.0), 2.0, 1.5).splitlines() == [
        "SET_GCODE_VARIABLE MACRO=LI_PARK_SHOT VARIABLE=park_x VALUE=135.5",
        "SET_GCODE_VARIABLE MACRO=LI_PARK_SHOT VARIABLE=park_y VALUE=267.0",
        "SET_GCODE_VARIABLE MACRO=LI_PARK_SHOT VARIABLE=lift_mm VALUE=2.0",
        "SET_GCODE_VARIABLE MACRO=LI_PARK_SHOT VARIABLE=dwell_ms VALUE=1500",
        "SET_GCODE_VARIABLE MACRO=LI_PARK_SHOT VARIABLE=park_at_layer VALUE=7",
    ]


def test_every_line_of_every_script_is_a_variable_of_the_park_macro() -> None:
    scripts = [arming_script(0, (1.0, 2.0), 0.0, 0.5), disarming_script()]
    lines = [line for script in scripts for line in script.splitlines()]
    assert all(line.startswith("SET_GCODE_VARIABLE MACRO=LI_PARK_SHOT ") for line in lines)


def test_disarming_sets_the_layer_below_zero() -> None:
    assert disarming_script() == (
        "SET_GCODE_VARIABLE MACRO=LI_PARK_SHOT VARIABLE=park_at_layer VALUE=-1"
    )


def test_spots_are_rounded_to_a_hundredth_of_a_millimetre() -> None:
    script = arming_script(1, (135.123456, 99.999), 2.0, 1.5)
    assert "VARIABLE=park_x VALUE=135.12" in script
    assert "VARIABLE=park_y VALUE=100.0" in script
