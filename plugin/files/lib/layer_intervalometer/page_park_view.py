# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Parked shots on the page: the plan card's rows, and the line saying how parking is going.

The rows sit in the plan card and save with it (`page_settings_view.py` lists their settings). The
line under the switch reads `parking` from `./status` (`parked_shots.py`): whether the macro is on
the printer, a park armed now, how many parks were made, and why the last picture was taken
without parking. The script part is function declarations only, inside the page script's scope.
"""

from __future__ import annotations

from layer_intervalometer.park_macro import END_LINE

SLICER_LINE = "LI_PARK_SHOT LAYER={layer_num}"

PARK_ROWS = f"""  <p><label><input id="park-for-shots" type="checkbox"> Move the head out of the way
    for each picture</label></p>
  <div id="park-rows" hidden>
    <p id="park-state" class="hint"></p>
    <p><label>Park at X <input id="park-x" type="number" min="-1" max="2000" step="0.1"></label>
      <label>Y <input id="park-y" type="number" min="-1" max="2000" step="0.1"></label>
      <span class="hint">(-1 for the back of the bed)</span></p>
    <p><label>Lift the head <input id="park-lift-mm" type="number" min="0" max="20" step="0.5">
      mm</label> <label>and wait <input id="park-dwell-s" type="number" min="0.5" max="10"
      step="0.1"> seconds there for the picture</label></p>
    <p class="hint">Needs the layer-intervalometer-park package on the printer, and this line in
      the slicer's Timelapse G-code, once per printer profile: <code>{SLICER_LINE}</code>. For
      the last picture, of the finished part, to be parked too, before the printer moves away
      at the end, also put <code>{END_LINE}</code> at the very top of the End G-code. The first
      picture, of the empty bed, is not parked. Keep the slicer's print sequence "by layer":
      "by object" is not tested and not supported for now.</p>
  </div>
"""

PARK_VIEW_SCRIPT = """  function showParkRows() {
    document.getElementById("park-rows").hidden = !fieldOf("park_for_shots").checked;
  }
  function parkingText(parking) {
    if (!parking.macro_installed) {
      return "The park macro is not on this printer: install the layer-intervalometer-park " +
        "package first. Until then pictures are taken where the head is.";
    }
    if (!parking.macro_arms_itself) {
      return "The park macro is older than 0.1.0: update layer-intervalometer-park, or the " +
        "shortest layers can pass without their picture.";
    }
    if (parking.problem) {
      return "The last picture was taken without parking: " + parking.problem;
    }
    if (parking.armed_for_layer !== null) {
      return "Ready to park at the end of layer " + parking.armed_for_layer + ".";
    }
    if (parking.parks > 0) {
      return "Parked " + parking.parks + " times since the service started.";
    }
    return "The park macro is on this printer.";
  }
  function showParking(status) {
    setText("park-state", status.parking ? parkingText(status.parking) : "");
  }
"""
