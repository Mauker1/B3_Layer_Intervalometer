# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Parked shots: a due picture becomes a park, and the park, once the head is there, a picture.

DESIGN.md 4.10. With "Move the head out of the way" on, a layer's or a time picture that falls
due is not fired at once. The service arms the park macro for the layer the print is on; at that
layer's change the macro parks the head, waits for it to arrive and counts the park in
`shot_requests`; the next poll sees the count go up and the picture is taken while the macro
dwells. The empty bed's start frame and the frame at print end are never parked.

**A macro that arms itself** (park 0.1.0, plugin 0.1.0; DESIGN.md 4.10): for layer pictures the
service arms the macro once, with `park_every` set to the layers between pictures, and from then
on the macro sets its own next park each time it parks. The service only watches the count, takes
each picture, and acknowledges it in `shots_taken`, sent in the background so that no reading
waits on Klipper's queue. Before this, the service armed one park at a time, and on layers shorter
than its turnaround the next layer passed unarmed (21 of the Christmas tree's top layers,
2026-12-05). The macro stops arming itself when it is 3 parks ahead of the acknowledgements, and
the service disarms it when the print ends. Time pictures, and an older macro without the two
variables, are still parked one at a time.

Whenever a park cannot happen the picture is taken where the head is, at once, and the reason is
kept for the page, so parking never costs a frame:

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
from layer_intervalometer.park_arming import (
    SelfArming,
    acknowledgement_script,
    arming_script,
    disarming_script,
)
from layer_intervalometer.park_macro import DISARMED, END_LINE, ParkMacroState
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


def wants_parked_pictures(settings: IntervalometerSettings) -> bool:
    return settings.take_pictures and settings.park_for_shots


class ParkedShots:
    """The park armed now, if any, and the count of parks the macro had made when it was armed."""

    def __init__(self) -> None:
        # Both are the service's (`service_parts.py`); a test follower sends and reads nothing.
        self.run_script: Callable[[str], tuple[str, str]] = no_script
        # The acknowledgements' way out, the service's background sender (`background_scripts.py`);
        # a test follower sends them in line, through `run_script`.
        self.send_in_background: Callable[[str], None] = self.send_in_line
        self.read_reach: Callable[[], PrinterReach | None] = no_reach
        self.reach: PrinterReach | None = None
        self.armed_due: DueShot | None = None
        self.seen_requests: int | None = None
        self.macro_present = False
        self.macro_arms_itself = False
        # Armed so that the macro arms itself, layer after layer, until disarmed.
        self.arming_itself = False
        # Parks the macro made with no picture: two or more between two readings (`park-unseen`).
        self.parks_unseen = 0
        self.parks = 0
        self.problem: str | None = None
        # The print's layer count once its top layer is reached; a park there is the end frame.
        self.final_layer: int | None = None
        self.final_frame_taken = False

    @property
    def armed(self) -> bool:
        return self.armed_due is not None

    @property
    def covers_every_due_layer(self) -> bool:
        """While the macro arms itself, it parks at every due layer, seen by a reading or not."""
        return self.armed and self.arming_itself

    def send_in_line(self, script: str) -> None:
        self.run_script(script)

    def take_parks_unseen(self) -> int:
        """The parks with no picture since last asked, for the shot record; the count restarts."""
        unseen, self.parks_unseen = self.parks_unseen, 0
        return unseen

    def print_started(self, macro: ParkMacroState | None) -> None:
        """A new print: forget the last one's reach and park, and disarm a park left over."""
        self.reach = None
        self.armed_due = None
        self.arming_itself = False
        self.parks_unseen = 0
        self.problem = None
        self.final_layer = None
        self.final_frame_taken = False
        if macro is not None and macro.armed:
            self.run_script(disarming_script())

    def print_ended(self) -> None:
        """A park still armed will not come. The end frame's says which slicer line is missing.

        A macro that arms itself is disarmed now, so that it parks nothing in the next print the
        service is not there to follow.
        """
        armed = self.armed_due
        self.armed_due = None
        if self.arming_itself:
            self.arming_itself = False
            self.run_script(disarming_script())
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
        if self.armed and not self.armed_past(total_layers):
            return
        final = DueShot(LAST_SHOT, layer=total_layers, ending=COMPLETE)
        refusal = self.arm(final, macro, settings)
        if refusal is not None:
            self.unparked(final, refusal)

    def armed_past(self, layer: int) -> bool:
        """A self-arming macro set for a layer past this one: every N layers can step over the
        End G-code's call, so on the top layer the end frame's own park takes its place."""
        armed = self.armed_due
        return self.arming_itself and armed is not None and (armed.layer or 0) > layer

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
        self_arming = self_arming_for(due, macro, settings)
        script = arming_script(
            layer, spot, settings.park_lift_mm, settings.park_dwell_s, self_arming
        )
        outcome, detail = self.run_script(script)
        if outcome == SCRIPT_REFUSED:
            return f"the printer refused to arm the park: {detail}"
        self.armed_due = dataclasses.replace(due, layer=layer)
        self.arming_itself = self_arming is not None and self_arming.park_every > 0
        self.seen_requests = macro.shot_requests
        return None

    def spot_for(self, settings: IntervalometerSettings) -> tuple[float, float] | str:
        """The park spot, reading the printer's reach once per print."""
        if self.reach is None:
            self.reach = self.read_reach()
        if self.reach is None:
            return NO_REACH
        return park_spot(settings.park_x, settings.park_y, self.reach)

    def round(
        self, reading: MoonrakerReading, settings: IntervalometerSettings
    ) -> list[DueShot]:
        """The picture a reading calls for: the head has parked, or the park will not come."""
        macro = reading.park_macro
        if reading.status is not None:
            # Without a status the printer could not be asked, which says nothing of the macro.
            self.macro_present = macro is not None
            self.macro_arms_itself = macro is not None and macro.arms_itself
        armed = self.armed_due
        if reading.status is None or armed is None:
            return []
        if self.arming_itself and not wants_parked_pictures(settings):
            self.stop_arming_itself()
            return []
        outcome = self.park_outcome(armed, macro, reading.status.current_layer)
        return [] if outcome is None else [outcome]

    def stop_arming_itself(self) -> None:
        """Pictures or parking switched off mid-print: the macro stops parking."""
        self.armed_due = None
        self.arming_itself = False
        self.run_script(disarming_script())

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
        new_parks = macro.shot_requests - (self.seen_requests or 0)
        self.seen_requests = macro.shot_requests
        self.parks += new_parks
        self.parks_unseen += new_parks - 1
        self.problem = None
        self.armed_due = self.still_armed(armed, macro)
        if self.arming_itself:
            self.send_in_background(acknowledgement_script(macro.shot_requests))
        if self.is_final(macro.parked_layer):
            self.final_frame_taken = True
            self.armed_due = None
            return DueShot(LAST_SHOT, layer=macro.parked_layer, ending=COMPLETE)
        return dataclasses.replace(armed, layer=macro.parked_layer)

    def still_armed(self, armed: DueShot, macro: ParkMacroState) -> DueShot | None:
        """After a park: armed for the macro's own next layer while it arms itself, else not."""
        if not self.arming_itself or macro.park_at_layer == DISARMED:
            self.arming_itself = False
            return None
        return dataclasses.replace(armed, layer=macro.park_at_layer)

    def dropped_park(self, armed: DueShot, reason: str) -> DueShot:
        self.armed_due = None
        self.arming_itself = False
        return self.unparked(armed, reason)

    def report(self) -> dict[str, Any]:
        return {
            "macro_installed": self.macro_present,
            "macro_arms_itself": self.macro_arms_itself,
            "armed_for_layer": None if self.armed_due is None else self.armed_due.layer,
            "parks": self.parks,
            "problem": self.problem,
        }


def self_arming_for(
    due: DueShot, macro: ParkMacroState, settings: IntervalometerSettings
) -> SelfArming | None:
    """How to arm a macro that can arm itself: on, every N layers, for layer pictures; off (0) for
    a time picture or the end frame. None for an older macro, which has neither variable."""
    if not macro.arms_itself:
        return None
    park_every = settings.every_n_layers if due.occasion == LAYER_SHOT else 0
    return SelfArming(park_every, macro.shot_requests)
