# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Status in, what happened to the print out: started, a layer reached, ended.

Plain logic, fed one `PrintStatus` at a time, so every way a print can start, move and end is a
list of values in a test. The same shape as the tracker Thermal Master follows prints with on
the U1, written again here because the two repos share no runtime library (DESIGN.md 4.2).

What it reports and what it leaves to the caller:

- A tracker that first sees a print already running reports it as started, at whatever layer it
  is on. Whether that is a new print or this service restarting mid-print is the caller's
  question. `PrintStarted` carries the layer of that first reading: none or 0 for a print seen
  from its start, more for one picked up in its middle (time mode's opening frame, 0.0.9, takes
  the first kind only).
- Layer 0 is reported like any other. On the U1 it arrives with the first line of the start
  G-code, before the bed has heated; whether it is worth a shot is the shot policy's decision.
- Polling can miss a layer that lasts less than a poll. `layers_unseen` counts them, so the shot
  record can say a shot was missed and why, instead of nothing.
- A print that goes from active to anything not ended (`standby`, after a Klipper restart) is
  reported as `interrupted`. On a printer where `cancelled` passes in under a poll, that is a
  cancel too; the print follower asks Moonraker's history about it (`job_history.py`).
- A file that changes, or a layer that goes down, while a print is active is a new print whose
  start was not seen between two polls (inferred, not observed: Moonraker's job queue can start
  the next file at once). The print before it is reported as `ended-unseen`.
"""

from __future__ import annotations

from dataclasses import dataclass

from layer_intervalometer.print_status import PrintStatus

# How a print can end, as Klipper says it.
ENDED_PRINT_STATES = frozenset({"complete", "cancelled", "error"})
# Active, then neither active nor ended: cut off by a Klipper restart.
INTERRUPTED = "interrupted"
# Replaced by another print between two polls.
ENDED_UNSEEN = "ended-unseen"


@dataclass(frozen=True)
class PrintStarted:
    filename: str
    # The layer of the first reading of the print: None before the slicer has set one.
    layer: int | None = None


@dataclass(frozen=True)
class LayerReached:
    layer: int
    # Layers that came and went between two polls, with no reading of their own.
    layers_unseen: int = 0


@dataclass(frozen=True)
class PrintEnded:
    state: str


PrintEvent = PrintStarted | LayerReached | PrintEnded


def ended_state(klipper_state: str) -> str:
    """What to call the end of a print, from the state Klipper left it in."""
    return klipper_state if klipper_state in ENDED_PRINT_STATES else INTERRUPTED


class PrintTracker:
    """The print being followed, if any: its file and the last layer seen."""

    def __init__(self) -> None:
        self.filename: str | None = None
        self.layer: int | None = None

    @property
    def active(self) -> bool:
        return self.filename is not None

    def update(self, status: PrintStatus) -> list[PrintEvent]:
        """The events one new reading means, in the order they happened."""
        if not self.active:
            return self.while_idle(status)
        if not status.active:
            self.filename = None
            return [PrintEnded(ended_state(status.state))]
        if self.is_another_print(status):
            self.filename = None
            return [PrintEnded(ENDED_UNSEEN), *self.while_idle(status)]
        return self.layer_events(status)

    def while_idle(self, status: PrintStatus) -> list[PrintEvent]:
        if not status.active:
            return []
        self.filename = status.filename
        self.layer = None
        started = PrintStarted(status.filename, status.current_layer)
        return [started, *self.layer_events(status)]

    def is_another_print(self, status: PrintStatus) -> bool:
        if status.filename != self.filename:
            return True
        layer_went_down = (
            status.current_layer is not None
            and self.layer is not None
            and status.current_layer < self.layer
        )
        return layer_went_down

    def layer_events(self, status: PrintStatus) -> list[PrintEvent]:
        new_layer = status.current_layer
        if new_layer is None or new_layer == self.layer:
            return []
        layers_unseen = 0 if self.layer is None else new_layer - self.layer - 1
        self.layer = new_layer
        return [LayerReached(new_layer, layers_unseen)]
