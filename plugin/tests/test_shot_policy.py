# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Which events become shots: layer 0 always, every N layers, and the last frame of any ending."""

from __future__ import annotations

import dataclasses

import pytest
from layer_intervalometer.print_status import PrintStatus
from layer_intervalometer.print_tracker import (
    LayerReached,
    PrintEnded,
    PrintEvent,
    PrintStarted,
    PrintTracker,
)
from layer_intervalometer.settings import IntervalometerSettings
from layer_intervalometer.shot_policy import (
    LAST_SHOT,
    LAYER_SHOT,
    NO_SHOT,
    START_SHOT,
    DueShot,
    ShotDecision,
    shot_decision,
)

CUBE = "example-cube.gcode"
EVERY_LAYER = IntervalometerSettings(take_pictures=True)


def every(layers: int) -> IntervalometerSettings:
    return dataclasses.replace(EVERY_LAYER, every_n_layers=layers)


def layer_shot(layer: int, frames_unseen: int = 0) -> ShotDecision:
    return ShotDecision(DueShot(LAYER_SHOT, layer=layer), frames_unseen)


def test_layer_0_is_a_shot() -> None:
    # The empty bed, before the print starts: without it the timelapse looks wrong.
    assert shot_decision(LayerReached(0), EVERY_LAYER) == layer_shot(0)


def test_layer_0_is_a_shot_whatever_n_is() -> None:
    assert shot_decision(LayerReached(0), every(10)) == layer_shot(0)


def test_every_later_layer_is_a_shot_and_unseen_layers_are_lost_frames() -> None:
    assert shot_decision(LayerReached(42, layers_unseen=2), EVERY_LAYER) == layer_shot(42, 2)


def test_every_n_layers_shoots_when_a_new_block_begins() -> None:
    assert shot_decision(LayerReached(9), every(5)) == NO_SHOT
    assert shot_decision(LayerReached(10), every(5)) == layer_shot(10)
    assert shot_decision(LayerReached(11), every(5)) == NO_SHOT


def test_a_block_whose_first_layer_no_poll_saw_still_gets_its_frame() -> None:
    # Layers 9 and 10 came and went between two looks; 11 is the first seen of the new block.
    assert shot_decision(LayerReached(11, layers_unseen=2), every(5)) == layer_shot(11)


def test_a_whole_block_no_poll_saw_is_one_lost_frame() -> None:
    # From 4 straight to 11 with N = 5: blocks 5 and 10 both began, one shot is taken.
    assert shot_decision(LayerReached(11, layers_unseen=6), every(5)) == layer_shot(11, 1)


def test_a_print_followed_from_its_middle_waits_for_the_next_block() -> None:
    # The service restarted at layer 57: the tracker's first event has nothing unseen before it.
    assert shot_decision(LayerReached(57), every(10)) == NO_SHOT


def test_a_print_starting_is_no_shot_of_its_own() -> None:
    # Its first frame is layer 0, which comes as its own event.
    assert shot_decision(PrintStarted(CUBE), EVERY_LAYER) == NO_SHOT


@pytest.mark.parametrize("ending", ["complete", "cancelled", "error", "interrupted"])
def test_every_way_a_print_can_end_gets_a_last_shot(ending: str) -> None:
    # A timelapse of a print that went wrong is how you find out why.
    expected = ShotDecision(DueShot(LAST_SHOT, ending=ending))
    assert shot_decision(PrintEnded(ending), EVERY_LAYER) == expected


def test_no_last_shot_when_the_frame_at_print_end_is_switched_off() -> None:
    without_it = dataclasses.replace(EVERY_LAYER, frame_at_print_end=False)
    assert shot_decision(PrintEnded("complete"), without_it) == NO_SHOT


def test_a_print_replaced_between_two_polls_gets_no_last_shot() -> None:
    # The next print is already running: the camera would show that one, not the end of this.
    assert shot_decision(PrintEnded("ended-unseen"), EVERY_LAYER) == NO_SHOT


def shots_over(readings: list[PrintStatus], settings: IntervalometerSettings) -> list[DueShot]:
    tracker = PrintTracker()
    events: list[PrintEvent] = [event for reading in readings for event in tracker.update(reading)]
    decisions = [shot_decision(event, settings) for event in events]
    return [decision.due for decision in decisions if decision.due is not None]


def test_a_whole_cancelled_print_is_a_shot_per_layer_and_one_at_the_end() -> None:
    readings = [
        PrintStatus("standby", "", None, None),
        PrintStatus("printing", CUBE, None, None),
        PrintStatus("printing", CUBE, 0, 3),
        PrintStatus("printing", CUBE, 1, 3),
        PrintStatus("printing", CUBE, 2, 3),
        PrintStatus("cancelled", CUBE, 2, 3),
        PrintStatus("cancelled", CUBE, 2, 3),
    ]
    assert shots_over(readings, EVERY_LAYER) == [
        DueShot(LAYER_SHOT, layer=0),
        DueShot(LAYER_SHOT, layer=1),
        DueShot(LAYER_SHOT, layer=2),
        DueShot(LAST_SHOT, ending="cancelled"),
    ]


def test_a_whole_print_every_3_layers() -> None:
    readings = [PrintStatus("printing", CUBE, layer, 7) for layer in range(8)]
    readings.append(PrintStatus("complete", CUBE, 7, 7))
    assert shots_over(readings, every(3)) == [
        DueShot(LAYER_SHOT, layer=0),
        DueShot(LAYER_SHOT, layer=3),
        DueShot(LAYER_SHOT, layer=6),
        DueShot(LAST_SHOT, ending="complete"),
    ]


BY_TIME = dataclasses.replace(EVERY_LAYER, shot_mode="time")


def test_by_time_a_print_seen_from_its_start_opens_with_a_frame() -> None:
    # No layer yet (the U1's first reading, and every reading of a slicer that sets none), or 0.
    opening_frame = ShotDecision(DueShot(START_SHOT))
    assert shot_decision(PrintStarted(CUBE), BY_TIME) == opening_frame
    assert shot_decision(PrintStarted(CUBE, 0), BY_TIME) == opening_frame


def test_by_time_a_print_picked_up_in_its_middle_gets_no_opening_frame() -> None:
    assert shot_decision(PrintStarted(CUBE, 57), BY_TIME) == NO_SHOT


def test_by_time_no_layer_is_a_shot_not_even_layer_0() -> None:
    # The opening frame was taken at the start; layer 0 would be a second picture of the bed.
    assert shot_decision(LayerReached(0), BY_TIME) == NO_SHOT
    assert shot_decision(LayerReached(1), BY_TIME) == NO_SHOT
    # A layer no poll saw costs nothing when pictures come by time.
    assert shot_decision(LayerReached(9, layers_unseen=4), BY_TIME) == NO_SHOT


def test_by_time_the_last_frame_follows_its_setting_as_before() -> None:
    expected = ShotDecision(DueShot(LAST_SHOT, ending="complete"))
    assert shot_decision(PrintEnded("complete"), BY_TIME) == expected
