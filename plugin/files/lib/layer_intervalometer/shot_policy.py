# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Which print events become a shot. Plain logic: an event and the settings in, a decision out.

Your calls on 2026-11-18 (DESIGN.md 4.4 and 10):

- **Layer 0 is always a shot.** On the U1 layer 0 arrives before the bed heats, so the
  timelapse opens on the empty bed; without it a timelapse looks wrong.
- **One more shot when the print is over, however it ended:** complete, cancelled, failed, or
  interrupted by a Klipper restart. Since 0.0.7 this is the setting "Frame at print end", on by
  default. A timelapse of a print that went wrong is how you find out why.
- **No last shot for `ended-unseen`.** By the time that is known the next print has already
  started, so the camera would show the new print, not the end of the old one.

**Every N layers** (0.0.7, DESIGN.md 4.4, shot modes): a shot is due when the layer crosses into
a new block of N (`layer // N` goes up), not only when it lands on a multiple of N, so a layer the
poll never saw does not take its block's frame with it. With N = 1 that is every layer, as before.

The decision also says how many frames were lost to layers no poll saw: blocks crossed in one
step, less the one shot that step takes. With N = 1 that is the tracker's `layers_unseen`; with a
larger N most unseen layers lose nothing.

**Time during a print** (0.0.8): no layer is shot; the shots by time come from the print clock
(`print_clock.py`), which the print follower asks once a poll. A layer no poll saw costs nothing
in this mode. **Its opening frame is taken when the print starts** (0.0.9, your call of
2026-11-27): on a printer that never says which layer it is on there is no layer 0 to wait
for, and the Ender 2 Pro's timelapse began ten seconds in. On the U1 layer 0 comes moments
after the start, with the first line of the start G-code, so taking the frame at the start
instead (and none at layer 0) keeps one picture of the empty bed there too. A print picked up
in its middle, after a restart of the service, gets no opening frame.

Whether pictures are taken at all, and how far apart, is not decided here: the print follower
reads the switch, and `shot_spacing.py` keeps the minimum gap.
"""

from __future__ import annotations

from dataclasses import dataclass

from layer_intervalometer.print_tracker import (
    ENDED_PRINT_STATES,
    INTERRUPTED,
    LayerReached,
    PrintEnded,
    PrintEvent,
    PrintStarted,
)
from layer_intervalometer.setting_checks import BY_TIME
from layer_intervalometer.settings import IntervalometerSettings

LAYER_SHOT = "layer"
LAST_SHOT = "last"
TIME_SHOT = "time"
START_SHOT = "start"

# The layers a print seen from its start can be on when it is first seen.
LAYERS_AT_THE_START = (None, 0)

ENDINGS_WITH_A_LAST_SHOT = ENDED_PRINT_STATES | {INTERRUPTED}


@dataclass(frozen=True)
class DueShot:
    """A shot to take now, and the occasion: a layer, or the print's last frame."""

    occasion: str
    layer: int | None = None
    ending: str | None = None


@dataclass(frozen=True)
class ShotDecision:
    """The shot one event calls for, if any, and the frames lost to layers no poll saw."""

    due: DueShot | None = None
    frames_unseen: int = 0


NO_SHOT = ShotDecision()


def blocks_crossed(reached: LayerReached, every_n_layers: int) -> int:
    """How many blocks of N layers the step to this layer crossed. Layer 0 always crosses one."""
    layer_before = reached.layer - 1 - reached.layers_unseen
    return reached.layer // every_n_layers - layer_before // every_n_layers


def layer_decision(reached: LayerReached, settings: IntervalometerSettings) -> ShotDecision:
    if settings.shot_mode == BY_TIME:
        return NO_SHOT
    crossed = blocks_crossed(reached, settings.every_n_layers)
    if crossed <= 0:
        return NO_SHOT
    return ShotDecision(DueShot(LAYER_SHOT, layer=reached.layer), frames_unseen=crossed - 1)


def start_decision(started: PrintStarted, settings: IntervalometerSettings) -> ShotDecision:
    """Time mode's opening frame, for a print seen from its start."""
    if settings.shot_mode != BY_TIME or started.layer not in LAYERS_AT_THE_START:
        return NO_SHOT
    return ShotDecision(DueShot(START_SHOT))


def last_frame_decision(ended: PrintEnded, settings: IntervalometerSettings) -> ShotDecision:
    if ended.state not in ENDINGS_WITH_A_LAST_SHOT or not settings.frame_at_print_end:
        return NO_SHOT
    return ShotDecision(DueShot(LAST_SHOT, ending=ended.state))


def shot_decision(event: PrintEvent, settings: IntervalometerSettings) -> ShotDecision:
    """What one event calls for under these settings."""
    if isinstance(event, LayerReached):
        return layer_decision(event, settings)
    if isinstance(event, PrintEnded):
        return last_frame_decision(event, settings)
    return start_decision(event, settings)
