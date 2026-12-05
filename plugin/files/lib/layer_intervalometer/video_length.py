# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A video of a chosen length: the seconds and frames per second in, every N layers out.

His call of 2026-11-28 (DESIGN.md 10, ideas 2): choose the video's length, not the interval. The
print's own layer count decides the spacing, so the same setting fits a 6-layer cube and a
600-layer eagle. The count is the one the slicer gives Klipper at the start
(`SET_PRINT_STATS_INFO TOTAL_LAYER`), so nothing more is read from the printer.

Shots are only ever at layer changes (his call, 2026-11-29), so a print gives at most one frame a
layer: the empty bed at layer 0, one per block of N layers up to the last, and the frame at print
end when it is on. N is whichever of the two whole numbers around layers / frames comes closer to
the frames asked for, and never below 1; a print with too few layers is said to be short of the
length rather than stretched.

Plain logic: settings and a layer count in, settings and a plan out.
"""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass

from layer_intervalometer.setting_checks import PER_LAYER, VIDEO_LENGTH
from layer_intervalometer.settings import IntervalometerSettings


@dataclass(frozen=True)
class VideoPlan:
    """What a video length comes to for one print."""

    total_layers: int
    layers_between_shots: int
    frames: int
    video_s: float
    frames_asked: int

    @property
    def short(self) -> bool:
        return self.frames < self.frames_asked

    def as_report(self) -> dict[str, object]:
        return {**dataclasses.asdict(self), "short": self.short}


def frames_for(total_layers: int, every_n_layers: int, frame_at_print_end: bool) -> int:
    """Pictures a print gives: layer 0, each block of N up to the last layer, the end frame."""
    return 1 + total_layers // every_n_layers + (1 if frame_at_print_end else 0)


def video_plan(total_layers: int, settings: IntervalometerSettings) -> VideoPlan:
    frames_asked = max(1, round(settings.video_length_s * settings.video_fps))
    end_frames = 2 if settings.frame_at_print_end else 1
    exact = total_layers / max(1, frames_asked - end_frames)
    candidates = {max(1, math.floor(exact)), max(1, math.ceil(exact))}

    def distance(every_n: int) -> tuple[int, int]:
        # The closer count wins; on a tie, fewer pictures (the larger N).
        made = frames_for(total_layers, every_n, settings.frame_at_print_end)
        return abs(made - frames_asked), -every_n

    every_n = min(candidates, key=distance)
    frames = frames_for(total_layers, every_n, settings.frame_at_print_end)
    return VideoPlan(total_layers, every_n, frames, frames / settings.video_fps, frames_asked)


def plan_for_print(
    settings: IntervalometerSettings, total_layers: int | None
) -> VideoPlan | None:
    """The plan when a video length is chosen and the print has said its layer count."""
    if settings.shot_mode != VIDEO_LENGTH or total_layers is None or total_layers < 1:
        return None
    return video_plan(total_layers, settings)


def settings_in_force(
    settings: IntervalometerSettings, total_layers: int | None
) -> IntervalometerSettings:
    """The settings the shot policy works with: a video length becomes every N layers.

    Before the print has said its layer count, every layer is shot: a picture too many is
    better than the empty bed missed, and the count arrives with the first line of the start
    G-code on the printers seen so far.
    """
    if settings.shot_mode != VIDEO_LENGTH:
        return settings
    plan = plan_for_print(settings, total_layers)
    every_n = 1 if plan is None else plan.layers_between_shots
    return dataclasses.replace(settings, shot_mode=PER_LAYER, every_n_layers=every_n)
