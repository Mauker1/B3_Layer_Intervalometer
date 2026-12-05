# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The infrared codes' rows on the box card (0.0.20): one row per code the plugin knows, in the
order the codes are sent, each with a box to send it or not and its place as a number.

A row is moved by dragging it, or by typing its place (his ask, 2026-12-02), which also works
where dragging does not, as on a phone. Either way the places are written again from the rows'
order, and the list says it changed, so the card can say "Not saved yet". The rows are made
once; filling them from the settings only reorders and ticks them (`page_outputs_view.py`).
The fold's line shows the ticked codes in their order (0.0.21). What was tried on which camera is
in the guide, not on the rows (his call, 2026-12-02).

Function declarations and the list's own variables only, placed inside the page script's scope
before the outputs card's script, which reads `INFRARED_CODES` from here.
"""

from __future__ import annotations

CODE_ORDER_SCRIPT = """  var INFRARED_CODES = [
    ["nikon", "Nikon"], ["canon", "Canon"], ["pentax", "Pentax"], ["sony", "Sony"]
  ];
  var codeList = document.getElementById("infrared-codes");
  var draggedCodeRow = null;
  function codeRow(code) {
    var row = document.createElement("li");
    row.draggable = true;
    row.dataset.code = code[0];
    var sent = document.createElement("input");
    sent.type = "checkbox";
    sent.className = "code-sent";
    var place = document.createElement("input");
    place.type = "number";
    place.className = "code-place";
    place.min = "1";
    place.max = String(INFRARED_CODES.length);
    place.setAttribute("aria-label", code[1] + "'s place");
    place.addEventListener("change", function () { moveCodeRow(row, Number(place.value)); });
    row.append(place, labelled(sent, code[1]));
    row.addEventListener("dragstart", function () {
      draggedCodeRow = row;
      row.classList.add("dragging");
    });
    row.addEventListener("dragend", function () {
      row.classList.remove("dragging");
      draggedCodeRow = null;
      codesMoved();
    });
    return row;
  }
  function codeRows() {
    return Array.prototype.slice.call(codeList.children);
  }
  function codesMoved() {
    codeRows().forEach(function (row, index) {
      row.querySelector(".code-place").value = index + 1;
    });
    codeList.dispatchEvent(new Event("change", { bubbles: true }));
  }
  function moveCodeRow(row, place) {
    var others = codeRows().filter(function (other) { return other !== row; });
    var index = Math.min(Math.max(Math.round(place) || 1, 1), others.length + 1) - 1;
    codeList.insertBefore(row, others[index] || null);
    codesMoved();
  }
  function dragOverCodes(event) {
    var target = event.target.closest ? event.target.closest("li") : null;
    if (!draggedCodeRow || !target || target === draggedCodeRow) { return; }
    event.preventDefault();
    var middle = target.getBoundingClientRect();
    var below = event.clientY > middle.top + middle.height / 2;
    codeList.insertBefore(draggedCodeRow, below ? target.nextSibling : target);
  }
  function showFiringOrder() {
    var sent = codeRows().filter(function (row) {
      return row.querySelector(".code-sent").checked;
    }).map(function (row) { return row.querySelector("label span").textContent; });
    setText("infrared-order", sent.length ? sent.join(", ") : "none");
  }
  codeList.append.apply(codeList, INFRARED_CODES.map(codeRow));
  codeList.addEventListener("change", showFiringOrder);
  codeList.addEventListener("dragover", dragOverCodes);
  codeList.addEventListener("drop", function (event) { event.preventDefault(); });
"""
