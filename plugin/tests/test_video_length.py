# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A video of a chosen length turned into every N layers, for prints the size of his files.

The 600-layer eagle and the 6-layer cube are the two he sliced on 2026-11-29.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from layer_intervalometer.clocks import Clocks
from layer_intervalometer.moonraker import MoonrakerReading
from layer_intervalometer.print_follower import PrintFollower
from layer_intervalometer.print_status import PrintStatus
from layer_intervalometer.setting_checks import PER_LAYER, VIDEO_LENGTH
from layer_intervalometer.settings import IntervalometerSettings
from layer_intervalometer.video_length import (
    frames_for,
    plan_for_print,
    settings_in_force,
    video_plan,
)

VIDEO = IntervalometerSettings(take_pictures=True, shot_mode=VIDEO_LENGTH)


def test_the_eagle_at_ten_seconds_is_a_picture_every_second_layer() -> None:
    plan = video_plan(600, VIDEO)
    assert plan.layers_between_shots == 2
    # Layer 0, layers 2 to 600, and the finished print.
    assert plan.frames == 302
    assert plan.video_s == pytest.approx(302 / 30)
    assert not plan.short


def test_the_cube_is_every_layer_and_says_it_is_short() -> None:
    plan = video_plan(6, VIDEO)
    assert plan.layers_between_shots == 1
    assert plan.frames == 8
    assert plan.short
    assert plan.as_report()["short"] is True


@pytest.mark.parametrize("total_layers", [1, 7, 150, 299, 300, 301, 600, 2400, 9999])
@pytest.mark.parametrize(("length_s", "fps"), [(5.0, 24), (10.0, 30), (30.0, 60)])
def test_the_spacing_chosen_is_the_closest_whole_number(
    total_layers: int, length_s: float, fps: int
) -> None:
    settings = IntervalometerSettings(
        shot_mode=VIDEO_LENGTH, video_length_s=length_s, video_fps=fps
    )
    plan = video_plan(total_layers, settings)
    asked = round(length_s * fps)
    best = min(abs(frames_for(total_layers, every_n, True) - asked) for every_n in range(1, 10000))
    assert abs(plan.frames - asked) == best
    assert plan.layers_between_shots >= 1


def test_without_the_frame_at_print_end_it_is_not_counted() -> None:
    settings = IntervalometerSettings(shot_mode=VIDEO_LENGTH, frame_at_print_end=False)
    assert video_plan(600, settings).frames == 301


def test_no_plan_in_the_other_modes_or_before_the_layer_count_is_known() -> None:
    assert plan_for_print(IntervalometerSettings(), 600) is None
    assert plan_for_print(VIDEO, None) is None
    assert plan_for_print(VIDEO, 0) is None


def test_the_policy_sees_every_n_layers() -> None:
    in_force = settings_in_force(VIDEO, 600)
    assert (in_force.shot_mode, in_force.every_n_layers) == (PER_LAYER, 2)
    # Before the count is known, every layer: the empty bed is never missed.
    assert settings_in_force(VIDEO, None).every_n_layers == 1
    assert settings_in_force(IntervalometerSettings(every_n_layers=5), 600).every_n_layers == 5


class StandInBox:
    def __init__(self) -> None:
        self.occasions: list[str] = []

    def fire_shot(self, occasion: str) -> dict[str, object]:
        self.occasions.append(occasion)
        return {"outcome": "fired", "outputs": {"cable": "ok"}, "shot": len(self.occasions)}


def test_a_followed_print_is_shot_at_the_planned_spacing_and_reports_its_plan() -> None:
    settings = IntervalometerSettings(
        take_pictures=True, shot_mode=VIDEO_LENGTH, video_length_s=0.2
    )
    readings = [MoonrakerReading(PrintStatus("standby", "", None, None))]
    readings += [
        MoonrakerReading(PrintStatus("printing", "example.gcode", layer, 12))
        for layer in [None, 0, 1, 2, 3, 4, 5, 6]
    ]
    supply: Iterator[MoonrakerReading] = iter(readings)
    box = StandInBox()
    follower = PrintFollower(
        lambda: next(supply), box, lambda: settings, None, Clocks(wall=lambda: 1000.0)
    )
    for _ in readings:
        follower.follow_once()
    # 6 frames asked at 30 a second for 12 layers: every 3 layers, layers 0, 3 and 6 so far.
    assert box.occasions == ["layer 0 shot", "layer 3 shot", "layer 6 shot"]
    assert follower.snapshot()["video_plan"] == {
        "total_layers": 12,
        "layers_between_shots": 3,
        "frames": 6,
        "video_s": 0.2,
        "frames_asked": 6,
        "short": False,
    }
