# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The G-code scripts that arm and disarm the park macro. Plain text out, nothing sent here.

Every line is a `SET_GCODE_VARIABLE` for `LI_PARK_SHOT`, the one kind of G-code this plugin may
send (DESIGN.md 4.3). Arming sets the spot, the lift and the dwell first and the layer last:
Klipper runs a script's lines in order, between two lines of the print file, so the macro never
sees a layer armed with the previous park's spot. The speed is not set since 0.0.16: the macro's
default is the printer's own.
"""

from __future__ import annotations

from layer_intervalometer.park_macro import (
    DISARMED,
    DWELL_MS,
    LIFT_MM,
    PARK_AT_LAYER,
    PARK_MACRO,
    PARK_X,
    PARK_Y,
)


def variable_line(variable: str, value: float) -> str:
    return f"SET_GCODE_VARIABLE MACRO={PARK_MACRO} VARIABLE={variable} VALUE={value!r}"


def arming_script(layer: int, spot: tuple[float, float], lift_mm: float, dwell_s: float) -> str:
    """Park at the change after this layer: the spot, the lift, the wait, then the layer."""
    spot_x, spot_y = spot
    lines = [
        variable_line(PARK_X, round(spot_x, 2)),
        variable_line(PARK_Y, round(spot_y, 2)),
        variable_line(LIFT_MM, round(lift_mm, 2)),
        variable_line(DWELL_MS, round(dwell_s * 1000)),
        variable_line(PARK_AT_LAYER, layer),
    ]
    return "\n".join(lines)


def disarming_script() -> str:
    return variable_line(PARK_AT_LAYER, DISARMED)
