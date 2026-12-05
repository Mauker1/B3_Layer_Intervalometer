# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The park macro: its state read out of an answer, and its own package held to the service.

The macro ships apart, in `park-macro/` at the repo root (DESIGN.md 4.10), so nothing at run time
checks that its variables are the ones the service sets. These tests do: a renamed variable on
either side would arm nothing and fail silently on a printer.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from layer_intervalometer.page_park_view import SLICER_LINE
from layer_intervalometer.park_arming import arming_script
from layer_intervalometer.park_macro import (
    KEPT_BY_THE_MACRO,
    LEFT_AT_THE_MACROS_DEFAULT,
    PARK_MACRO,
    PARK_MACRO_OBJECT,
    SET_BY_THE_SERVICE,
    ParkMacroState,
    park_macro_in,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PARK_PACKAGE = REPO_ROOT / "park-macro"
PARK_MANIFEST = json.loads((PARK_PACKAGE / "manifest.json").read_text(encoding="utf-8"))
MACRO_FILE = PARK_PACKAGE / "files" / "klipper" / "layer-intervalometer-park.cfg"
MACRO_TEXT = MACRO_FILE.read_text(encoding="utf-8")


def answer_with(variables: object) -> dict[str, object]:
    return {"result": {"status": {"print_stats": {}, PARK_MACRO_OBJECT: variables}}}


def test_the_state_is_read_from_the_macros_variables() -> None:
    answer = answer_with({"park_at_layer": 4, "shot_requests": 2, "parked_layer": 3})
    state = park_macro_in(answer)
    assert state == ParkMacroState(4, 2, 3)
    assert state is not None and state.armed


def test_a_disarmed_macro_is_present_but_not_armed() -> None:
    state = park_macro_in(answer_with({"park_at_layer": -1, "shot_requests": 0}))
    assert state == ParkMacroState(-1, 0, -1)
    assert not state.armed


def test_no_macro_or_a_mangled_one_reads_as_none() -> None:
    assert park_macro_in({"result": {"status": {"print_stats": {}}}}) is None
    assert park_macro_in(answer_with({"park_at_layer": "4", "shot_requests": 0})) is None
    assert park_macro_in(answer_with({"park_at_layer": True, "shot_requests": 0})) is None
    assert park_macro_in("not an answer") is None


def test_the_macro_file_declares_the_macro_the_service_arms() -> None:
    assert f"[gcode_macro {PARK_MACRO}]" in MACRO_TEXT


def test_the_macro_declares_every_variable_the_service_sets_or_reads_and_no_other() -> None:
    declared = set(re.findall(r"^variable_(\w+):", MACRO_TEXT, flags=re.MULTILINE))
    expected = set(SET_BY_THE_SERVICE) | set(KEPT_BY_THE_MACRO) | set(LEFT_AT_THE_MACROS_DEFAULT)
    assert declared == expected


def test_every_variable_the_arming_sets_is_one_the_macro_declares() -> None:
    script = arming_script(3, (135.5, 267.0), 2.0, 1.5)
    set_variables = set(re.findall(r"VARIABLE=(\w+)", script))
    assert set_variables == set(SET_BY_THE_SERVICE)
    assert set(re.findall(r"MACRO=(\w+)", script)) == {PARK_MACRO}


def test_the_macro_never_retracts_or_extrudes() -> None:
    # The slicer has retracted before it calls the macro, and unretracts after (DESIGN.md 4.10).
    gcode_lines = [line.strip() for line in MACRO_TEXT.splitlines() if line.startswith("    ")]
    moves = [line for line in gcode_lines if re.match(r"G[01]\b", line)]
    assert moves
    assert not [line for line in moves if " E" in line]
    assert not [line for line in gcode_lines if re.match(r"G1[01]\b", line)]


GCODE = MACRO_TEXT[MACRO_TEXT.index("gcode:") :]


def test_the_macro_counts_the_park_only_after_the_head_has_arrived() -> None:
    wait = GCODE.index("M400")
    assert GCODE.index("G1 X{park_x} Y{park_y}") < wait
    assert wait < GCODE.index("VARIABLE=shot_requests")
    assert GCODE.index("VARIABLE=shot_requests") < GCODE.index("G4 P{dwell_ms}")


def test_the_park_goes_at_the_printers_own_limits_and_puts_the_layers_back() -> None:
    # On his U1 (2026-11-30) the park crawled on the first layers: it went at the 500 mm/s/s the
    # slicer had set for them, and at 150 mm/s against the profile's 500 for travel.
    assert "{% set park_accel = own.max_accel %}" in GCODE
    assert "travel_mm_s if travel_mm_s > 0 else own.max_velocity" in GCODE
    assert "variable_travel_mm_s: 0.0" in MACRO_TEXT
    first_move = GCODE.index("G1 Z{lift}")
    raised = GCODE.index("SET_VELOCITY_LIMIT VELOCITY={park_speed}")
    restored = GCODE.index("SET_VELOCITY_LIMIT VELOCITY={held.max_velocity}")
    assert raised < first_move
    assert GCODE.index("RESTORE_GCODE_STATE") < restored


def test_the_service_no_longer_sets_the_speed() -> None:
    assert "travel_mm_s" not in arming_script(3, (135.5, 267.0), 2.0, 1.5)


def test_the_macro_disarms_itself_before_it_moves() -> None:
    disarm = GCODE.index("VARIABLE=park_at_layer VALUE=-1")
    assert disarm < GCODE.index("SAVE_GCODE_STATE")


def test_the_readme_gives_the_same_slicer_line_as_the_page() -> None:
    readme = (PARK_PACKAGE / "doc" / "README.md").read_text(encoding="utf-8")
    assert SLICER_LINE in readme
    assert SLICER_LINE in MACRO_TEXT


def test_the_park_package_places_the_macro_and_restarts_klipper() -> None:
    placements = PARK_MANIFEST["install"]["place"]
    assert placements == [
        {"class": "klipper-config", "src": "files/klipper/layer-intervalometer-park.cfg"}
    ]
    assert (PARK_PACKAGE / placements[0]["src"]).is_file()
    assert PARK_MANIFEST["install"]["restart"] == ["klipper"]
    assert set(PARK_MANIFEST["permissions"]) == {"klipper-config", "restart"}


def test_the_park_package_has_a_changelog_entry_for_its_version() -> None:
    changelog = (PARK_PACKAGE / "doc" / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## {PARK_MANIFEST['version']}\n" in changelog


def test_the_park_package_leaves_the_publisher_and_files_to_the_builder() -> None:
    assert PARK_MANIFEST["publisher"] == "PLACEHOLDER"
    assert PARK_MANIFEST["files"] == []
