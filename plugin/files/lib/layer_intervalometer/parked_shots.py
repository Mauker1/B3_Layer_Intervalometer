# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Parked shots: a due picture becomes a park, and the park, once the head is there, a picture.

DESIGN.md 4.10. With "Move the head out of the way" on, a layer's or a time picture that falls
due is not fired at once. The service arms the park macro for the layer the print is on; at that
layer's change the macro parks the head, waits for it to arrive and counts the park in
`shot_requests`; the next poll sees the count go up and the picture is taken while the macro
dwells. The empty bed's start frame and the frame at print end are never parked.

One park at a time. Whenever a park cannot happen the picture is taken where the head is, at
once, and the reason is kept for the page, so parking never costs a frame:

- the macro is not on the printer, the printer's reach could not be read, the spot is out of
  reach, or Klipper refused the arming;
- the print moved past the armed layer and the count never went up: the slicer is not calling
  the macro (its Timelapse G-code line is missing);
- the macro vanished or its count went down: Klipper restarted.

A picture falling due while a park is armed is dropped: the park already coming takes it.
"""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Callable
from typing import Any

from layer_intervalometer.moonraker import MoonrakerReading
from layer_intervalometer.moonraker_script import SCRIPT_REFUSED
from layer_intervalometer.park_arming import arming_script, disarming_script
from layer_intervalometer.park_macro import END_LINE, ParkMacroState
from layer_intervalometer.printer_reach import PrinterReach, park_spot
from layer_intervalometer.settings import IntervalometerSettings
from layer_intervalometer.shot_policy import LAST_SHOT, LAYER_SHOT, TIME_SHOT, DueShot

_log = logging.getLogger("bespok3d.layer_intervalometer")

PARKED_OCCASIONS = frozenset({LAYER_SHOT, TIME_SHOT})

NO_MACRO = "the park macro is not on the printer: install layer-intervalometer-park"
NO_REACH = "the printer's axis limits could not be read"
NOT_CALLED = (
    "the print passed the layer without parking: is LI_PARK_SHOT LAYER={layer_num} in the "
    "slicer's Timelapse G-code?"
)
MACRO_RESET = "the park macro was reset, as by a Klipper restart"
NOT_CALLED_AT_THE_END = (
    f"the print ended without parking for its last picture: is {END_LINE} at the top of the "
    "slicer's End G-code?"
)
COMPLETE = "complete"


def no_script(script: str) -> tuple[str, str]:
    return SCRIPT_REFUSED, "no Moonraker to send it to"


def no_reach() -> PrinterReach | None:
    return None


class ParkedShots:
    """The park armed now, if any, and the count of parks the macro had made when it was armed."""

    def __init__(self) -> None:
        # Both are the service's (`service_parts.py`); a test follower sends and reads nothing.
        self.run_script: Callable[[str], tuple[str, str]] = no_script
        self.read_reach: Callable[[], PrinterReach | None] = no_reach
        self.reach: PrinterReach | None = None
        self.armed_due: DueShot | None = None
        self.seen_requests: int | None = None
        self.macro_present = False
        self.parks = 0
        self.problem: str | None = None
        # The print's layer count once its top layer is reached; a park there is the end frame.
        self.final_layer: int | None = None
        self.final_frame_taken = False

    @property
    def armed(self) -> bool:
        return self.armed_due is not None

    def print_started(self, macro: ParkMacroState | None) -> None:
        """A new print: forget the last one's reach and park, and disarm a park left over."""
        self.reach = None
        self.armed_due = None
        self.problem = None
        self.final_layer = None
        self.final_frame_taken = False
        if macro is not None and macro.armed:
            self.run_script(disarming_script())

    def print_ended(self) -> None:
        """A park still armed will not come. The end frame's says which slicer line is missing."""
        armed = self.armed_due
        self.armed_due = None
        if armed is not None and self.is_final(armed.layer):
            self.unparked(armed, NOT_CALLED_AT_THE_END)

    def is_final(self, layer: int | None) -> bool:
        return self.final_layer is not None and layer is not None and layer >= self.final_layer

    def arm_final(
        self, total_layers: int, macro: ParkMacroState | None, settings: IntervalometerSettings
    ) -> None:
        """On the top layer: park for the End G-code's call, unless a park is armed already.

        A park armed now (the top layer's own, by every layer) becomes the end frame when the
        End G-code calls it, since its layer is the count. Refused, the end frame is taken at the
        print's end where the head is, as without parking.
        """
        self.final_layer = total_layers
        if self.armed:
            return
        final = DueShot(LAST_SHOT, layer=total_layers, ending=COMPLETE)
        refusal = self.arm(final, macro, settings)
        if refusal is not None:
            self.unparked(final, refusal)

    def unparked(self, due: DueShot, reason: str) -> DueShot:
        _log.warning("%s taken without parking: %s", due.occasion, reason)
        self.problem = reason
        return due

    def route(
        self, due: DueShot, macro: ParkMacroState | None, settings: IntervalometerSettings
    ) -> DueShot | None:
        """The shot to take now, or None when a park was armed for it (or is already coming)."""
        if not settings.park_for_shots or due.occasion not in PARKED_OCCASIONS:
            return due
        if self.armed:
            return None
        refusal = self.arm(due, macro, settings)
        return None if refusal is None else self.unparked(due, refusal)

    def arm(
        self, due: DueShot, macro: ParkMacroState | None, settings: IntervalometerSettings
    ) -> str | None:
        """Arm the macro for the layer the print is on. The reason, when it cannot be armed."""
        if macro is None:
            return NO_MACRO
        spot = self.spot_for(settings)
        if isinstance(spot, str):
            return spot
        layer = 0 if due.layer is None else due.layer
        script = arming_script(layer, spot, settings.park_lift_mm, settings.park_dwell_s)
        outcome, detail = self.run_script(script)
        if outcome == SCRIPT_REFUSED:
            return f"the printer refused to arm the park: {detail}"
        self.armed_due = dataclasses.replace(due, layer=layer)
        self.seen_requests = macro.shot_requests
        return None

    def spot_for(self, settings: IntervalometerSettings) -> tuple[float, float] | str:
        """The park spot, reading the printer's reach once per print."""
        if self.reach is None:
            self.reach = self.read_reach()
        if self.reach is None:
            return NO_REACH
        return park_spot(settings.park_x, settings.park_y, self.reach)

    def round(self, reading: MoonrakerReading) -> list[DueShot]:
        """The picture a reading calls for: the head has parked, or the park will not come."""
        macro = reading.park_macro
        if reading.status is not None:
            # Without a status the printer could not be asked, which says nothing of the macro.
            self.macro_present = macro is not None
        armed = self.armed_due
        if reading.status is None or armed is None:
            return []
        outcome = self.park_outcome(armed, macro, reading.status.current_layer)
        return [] if outcome is None else [outcome]

    def park_outcome(
        self, armed: DueShot, macro: ParkMacroState | None, current_layer: int | None
    ) -> DueShot | None:
        seen = self.seen_requests or 0
        if macro is None or macro.shot_requests < seen:
            return self.dropped_park(armed, MACRO_RESET)
        if macro.shot_requests > seen:
            return self.parked(armed, macro)
        if current_layer is not None and current_layer > (armed.layer or 0):
            return self.dropped_park(armed, NOT_CALLED)
        return None

    def parked(self, armed: DueShot, macro: ParkMacroState) -> DueShot:
        self.armed_due = None
        self.seen_requests = macro.shot_requests
        self.parks += 1
        self.problem = None
        if self.is_final(macro.parked_layer):
            self.final_frame_taken = True
            return DueShot(LAST_SHOT, layer=macro.parked_layer, ending=COMPLETE)
        return dataclasses.replace(armed, layer=macro.parked_layer)

    def dropped_park(self, armed: DueShot, reason: str) -> DueShot:
        self.armed_due = None
        return self.unparked(armed, reason)

    def report(self) -> dict[str, Any]:
        return {
            "macro_installed": self.macro_present,
            "armed_for_layer": None if self.armed_due is None else self.armed_due.layer,
            "parks": self.parks,
            "problem": self.problem,
        }
