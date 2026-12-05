# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where the head can go, read once per print, and where it parks for a picture.

The park spot is a setting, X and Y; each may be left to the service (a negative value), which
then picks the back of the bed, his call of 2026-11-29 (DESIGN.md 4.10): X at the middle of the X
axis, Y at the back edge the bed mesh reaches. On his U1 that is X 135.5, Y 267: the mesh's own
reach, while the tool docks sit at Y 332.2 (measured). A printer with no bed mesh gets the back of
its Y axis less a margin. A spot outside the axis limits is refused with the reason, never moved
into range: a number the user typed that the printer cannot reach is a mistake to show.
"""

from __future__ import annotations

from dataclasses import dataclass

from layer_intervalometer.moonraker import fetched_answer

REACH_QUERY = "/printer/objects/query?toolhead=axis_minimum,axis_maximum&configfile=settings"
REACH_TIMEOUT_S = 5.0
# The back of the Y axis less this, on a printer with no bed mesh to say where the bed ends.
BACK_MARGIN_MM = 10.0
# Klipper lists X first and Y second; a list shorter than that has no XY to read.
XY_AXES = 2


@dataclass(frozen=True)
class PrinterReach:
    """The XY limits of the axes, and the back edge of the bed mesh when there is one."""

    x_min: float
    x_max: float
    y_min: float
    y_max: float
    bed_back_y: float | None


def limits_in(toolhead: dict[str, object]) -> tuple[float, float, float, float] | None:
    lowest = toolhead.get("axis_minimum")
    highest = toolhead.get("axis_maximum")
    if not isinstance(lowest, list) or not isinstance(highest, list):
        return None
    if len(lowest) < XY_AXES or len(highest) < XY_AXES:
        return None
    try:
        return float(lowest[0]), float(highest[0]), float(lowest[1]), float(highest[1])
    except (TypeError, ValueError):
        return None


def bed_back_in(config: object) -> float | None:
    """The Y of the bed mesh's `mesh_max`, from Klipper's parsed config, when it has one."""
    bed_mesh = config.get("bed_mesh") if isinstance(config, dict) else None
    mesh_max = bed_mesh.get("mesh_max") if isinstance(bed_mesh, dict) else None
    if not isinstance(mesh_max, list) or len(mesh_max) < XY_AXES:
        return None
    try:
        return float(mesh_max[1])
    except (TypeError, ValueError):
        return None


def reach_in(answer: object) -> PrinterReach | None:
    result = answer.get("result") if isinstance(answer, dict) else None
    status = result.get("status") if isinstance(result, dict) else None
    if not isinstance(status, dict) or not isinstance(status.get("toolhead"), dict):
        return None
    limits = limits_in(status["toolhead"])
    if limits is None:
        return None
    configfile = status.get("configfile")
    config = configfile.get("settings") if isinstance(configfile, dict) else None
    return PrinterReach(*limits, bed_back_y=bed_back_in(config))


def read_reach(base_url: str) -> PrinterReach | None:
    """Ask once. None when Moonraker or Klipper could not say; the caller does not park then."""
    try:
        return reach_in(fetched_answer(base_url, REACH_TIMEOUT_S, REACH_QUERY))
    except (OSError, ValueError):
        return None


def park_spot(
    wanted_x: float, wanted_y: float, reach: PrinterReach
) -> tuple[float, float] | str:
    """The spot to park at, or why there is none. A negative coordinate is left to the service."""
    back_y = reach.y_max - BACK_MARGIN_MM if reach.bed_back_y is None else reach.bed_back_y
    spot_x = (reach.x_min + reach.x_max) / 2 if wanted_x < 0 else wanted_x
    spot_y = back_y if wanted_y < 0 else wanted_y
    if not reach.x_min <= spot_x <= reach.x_max:
        return f"the park spot's X {spot_x:g} is outside {reach.x_min:g} to {reach.x_max:g}"
    if not reach.y_min <= spot_y <= reach.y_max:
        return f"the park spot's Y {spot_y:g} is outside {reach.y_min:g} to {reach.y_max:g}"
    return spot_x, spot_y
