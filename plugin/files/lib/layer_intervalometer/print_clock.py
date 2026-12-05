# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""When the clock of "time during a print" runs. Plain logic: an event in, the clock set.

DESIGN.md 4.4, shot modes, and your calls of 2026-11-25:

- **The clock starts at layer 1**, after the layer 0 frame, because on the U1 `printing` also
  covers homing, heating and meshing, which nobody wants a picture of every ten seconds.
- **A print that never says which layer it is on starts the clock with the print**, so time
  mode works without `SET_PRINT_STATS_INFO`. Layer 0 arriving later stops it again until layer 1:
  on the U1 layer 0 comes with the first line of the start G-code, so this is the usual order.
- **It stops when the print ends.** While the print is paused it is not counted: the print
  follower ticks it with `counting` true only while the printer says `printing`.

A print picked up in its middle (the service restarted) starts the clock at once.
"""

from __future__ import annotations

from layer_intervalometer.interval_clock import IntervalClock
from layer_intervalometer.print_tracker import LayerReached, PrintEnded, PrintEvent, PrintStarted


def print_clock_heard(clock: IntervalClock, event: PrintEvent, interval_s: float) -> None:
    """Start, hold or stop the print clock on what the print did."""
    if isinstance(event, PrintStarted):
        clock.start(interval_s)
    if isinstance(event, LayerReached) and event.layer == 0:
        clock.stop()
    if isinstance(event, LayerReached) and event.layer > 0 and not clock.running:
        clock.start(interval_s)
    if isinstance(event, PrintEnded):
        clock.stop()
