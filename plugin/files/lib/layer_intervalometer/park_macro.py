# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The park macro as the service sees it: its name, its variables, and its state in an answer.

The macro is `LI_PARK_SHOT`, shipped apart in the `layer-intervalometer-park` package (DESIGN.md
4.10) so this plugin's updates never restart Klipper. A test holds the names here to the ones the
macro's own file declares.

Klipper gives a macro's variables in lower case, under the object `gcode_macro LI_PARK_SHOT`, and
leaves an object it does not know out of a query's answer without complaint. So the same query
that reads `print_stats` reads the macro, and an answer without it means the macro is not
installed (or Klipper is not ready, which `print_stats` missing says first).
"""

from __future__ import annotations

from dataclasses import dataclass

from layer_intervalometer.print_status import whole_number

PARK_MACRO = "LI_PARK_SHOT"
PARK_MACRO_OBJECT = f"gcode_macro {PARK_MACRO}"

PARK_AT_LAYER = "park_at_layer"
PARK_X = "park_x"
PARK_Y = "park_y"
LIFT_MM = "lift_mm"
DWELL_MS = "dwell_ms"
TRAVEL_MM_S = "travel_mm_s"
SHOT_REQUESTS = "shot_requests"
PARKED_LAYER = "parked_layer"
# Since park 0.1.0: the macro arms itself for the next due layer when it parks (`park_every`
# layers on), as long as the service has acknowledged all but a few of its parks (`shots_taken`).
PARK_EVERY = "park_every"
SHOTS_TAKEN = "shots_taken"
# How many parks the macro makes without the service having acknowledged them before it stops
# arming itself: a service that stopped costs at most this many parks. Written into the macro's
# own file too; a test holds the two together.
PARKS_AHEAD_AT_MOST = 3

# The variables the service sets; the macro declares these and the two it keeps itself.
SET_BY_THE_SERVICE = (PARK_AT_LAYER, PARK_X, PARK_Y, LIFT_MM, DWELL_MS, PARK_EVERY, SHOTS_TAKEN)
KEPT_BY_THE_MACRO = (SHOT_REQUESTS, PARKED_LAYER)
# Declared by the macro and no longer set by this service: since plugin 0.0.16 and park 0.0.2 the
# park goes at the printer's own top speed, the macro's default. Kept declared so that 0.0.14
# and 0.0.15, which set it to 150, still arm on a park 0.0.2 macro.
LEFT_AT_THE_MACROS_DEFAULT = (TRAVEL_MM_S,)

PARK_MACRO_QUERY = (
    f"gcode_macro%20{PARK_MACRO}="
    f"{PARK_AT_LAYER},{SHOT_REQUESTS},{PARKED_LAYER},{PARK_EVERY},{SHOTS_TAKEN}"
)

DISARMED = -1

# The slicer's End G-code line that lets the end frame be parked (0.0.17, `parked_shots.py`).
END_LINE = f"{PARK_MACRO} LAYER={{total_layer_count}}"


@dataclass(frozen=True)
class ParkMacroState:
    """What the macro holds now: the layer it is armed for, and the parks it has made.

    `park_every` and `shots_taken` are None for a macro older than park 0.1.0, which has neither
    and parks once per arming.
    """

    park_at_layer: int
    shot_requests: int
    parked_layer: int
    park_every: int | None = None
    shots_taken: int | None = None

    @property
    def armed(self) -> bool:
        return self.park_at_layer > DISARMED

    @property
    def arms_itself(self) -> bool:
        """Whether this macro can arm itself for the next due layer (park 0.1.0 and later)."""
        return self.park_every is not None and self.shots_taken is not None


def park_macro_in(answer: object) -> ParkMacroState | None:
    """The macro's state in Moonraker's answer, or None when the answer has no such macro."""
    if not isinstance(answer, dict):
        return None
    result = answer.get("result")
    status = result.get("status") if isinstance(result, dict) else None
    variables = status.get(PARK_MACRO_OBJECT) if isinstance(status, dict) else None
    if not isinstance(variables, dict):
        return None
    numbers = [whole_number(variables.get(name)) for name in (PARK_AT_LAYER, SHOT_REQUESTS)]
    park_at_layer, shot_requests = numbers
    if park_at_layer is None or shot_requests is None:
        return None
    parked_layer = whole_number(variables.get(PARKED_LAYER))
    return ParkMacroState(
        park_at_layer,
        shot_requests,
        DISARMED if parked_layer is None else parked_layer,
        whole_number(variables.get(PARK_EVERY)),
        whole_number(variables.get(SHOTS_TAKEN)),
    )
