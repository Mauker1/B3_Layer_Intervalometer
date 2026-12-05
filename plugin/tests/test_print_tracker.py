# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Following a print, as lists of readings in and events out.

The sequences are the ones the U1 was seen to produce by Thermal Master and print-scheduler
(DESIGN.md 4.4): layer 0 with the first line of the start G-code, `complete` and `cancelled`
held until the print is dismissed, `standby` after a Klipper restart.
"""

from __future__ import annotations

from layer_intervalometer.print_status import PrintStatus
from layer_intervalometer.print_tracker import (
    LayerReached,
    PrintEnded,
    PrintEvent,
    PrintStarted,
    PrintTracker,
)

CUBE = "example-cube.gcode"
BRACKET = "example-bracket.gcode"
STANDBY = PrintStatus("standby", "", None, None)


def printing(layer: int | None, filename: str = CUBE, state: str = "printing") -> PrintStatus:
    return PrintStatus(state, filename, layer, None if layer is None else 150)


def held(state: str, layer: int, filename: str = CUBE) -> PrintStatus:
    """A finished print's reading, which the U1 holds until the print is dismissed."""
    return PrintStatus(state, filename, layer, 150)


def events_for(
    readings: list[PrintStatus], tracker: PrintTracker | None = None
) -> list[PrintEvent]:
    following = tracker or PrintTracker()
    return [event for reading in readings for event in following.update(reading)]


def test_a_printer_on_standby_reports_nothing() -> None:
    assert events_for([STANDBY, STANDBY]) == []


def test_a_whole_print_from_standby_to_complete() -> None:
    readings = [
        STANDBY,
        printing(None),  # the file has started; no layer set yet
        printing(0),  # SET_PRINT_STATS_INFO TOTAL_LAYER: the bed, before it has heated
        printing(0),  # homing, cleaning and meshing, minutes of it
        printing(1),
        printing(1),
        printing(2),
        printing(3),
        held("complete", 3),
        held("complete", 3),  # held until dismissed on the screen
        STANDBY,
    ]
    assert events_for(readings) == [
        PrintStarted(CUBE),
        LayerReached(0),
        LayerReached(1),
        LayerReached(2),
        LayerReached(3),
        PrintEnded("complete"),
    ]


def test_a_pause_moves_nothing_and_ends_nothing() -> None:
    readings = [printing(5), printing(5, state="paused"), printing(5, state="paused"), printing(6)]
    assert events_for(readings) == [PrintStarted(CUBE, 5), LayerReached(5), LayerReached(6)]


def test_a_cancelled_print_ends_once_however_long_it_is_held() -> None:
    readings = [printing(7), held("cancelled", 7), held("cancelled", 7), STANDBY]
    assert events_for(readings)[-1:] == [PrintEnded("cancelled")]
    assert events_for(readings).count(PrintEnded("cancelled")) == 1


def test_an_error_ends_the_print_as_an_error() -> None:
    assert events_for([printing(7), held("error", 7)])[-1] == PrintEnded("error")


def test_a_print_cut_off_by_a_klipper_restart_is_interrupted() -> None:
    assert events_for([printing(7), STANDBY])[-1] == PrintEnded("interrupted")


def test_a_finished_print_found_at_startup_is_not_a_print() -> None:
    # The service starts while the last print's `complete` is still held on the screen.
    assert events_for([held("complete", 150), held("complete", 150), STANDBY]) == []


def test_a_print_found_already_running_is_reported_at_the_layer_it_is_on() -> None:
    assert events_for([printing(37), printing(38)]) == [
        PrintStarted(CUBE, 37),
        LayerReached(37),
        LayerReached(38),
    ]


def test_layers_that_came_and_went_between_two_polls_are_counted() -> None:
    assert events_for([printing(25), printing(28)])[-1] == LayerReached(28, layers_unseen=2)


def test_a_slicer_that_sets_no_layer_gives_a_print_with_no_layer_events() -> None:
    readings = [printing(None), printing(None), held("complete", 0)]
    assert events_for(readings) == [PrintStarted(CUBE), PrintEnded("complete")]


def test_another_file_while_printing_is_a_new_print() -> None:
    readings = [printing(149), printing(0, filename=BRACKET)]
    assert events_for(readings) == [
        PrintStarted(CUBE, 149),
        LayerReached(149),
        PrintEnded("ended-unseen"),
        PrintStarted(BRACKET, 0),
        LayerReached(0),
    ]


def test_the_same_file_again_is_a_new_print_when_its_layer_goes_down() -> None:
    readings = [printing(149), printing(0)]
    assert events_for(readings)[-3:] == [
        PrintEnded("ended-unseen"),
        PrintStarted(CUBE, 0),
        LayerReached(0),
    ]


def test_a_second_print_after_the_first_is_dismissed_starts_from_nothing() -> None:
    tracker = PrintTracker()
    events_for([printing(150), held("complete", 150), STANDBY], tracker)
    assert events_for([printing(0, filename=BRACKET), printing(1, filename=BRACKET)], tracker) == [
        PrintStarted(BRACKET, 0),
        LayerReached(0),
        LayerReached(1),
    ]
    assert tracker.active
