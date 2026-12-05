# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The "Box faults" card (since 0.0.27), folded on every screen as the guides are: the faults
the boxes got past, newest first, each with its traceback folded under it, and an "Ask the box
now" button.

It reads `./box/faults` when the page opens and whenever the box card's count of faults changes,
and posts to `./box/faults/ask` on the button (`box_faults.py`, `fault_history.py`). It takes the
place of reading `faults.txt` off the box with mpremote (his calls, 2026-11-30 and 2026-12-05).
A traceback is whatever the box wrote, so it is set as text, never as markup.

Function declarations only, placed inside the page script's own scope; `startFaults` is called
once when the script starts.
"""

from __future__ import annotations

FAULTS_CARD = """<details id="faults-card" class="card guide">
  <summary><h2>Box faults</h2></summary>
  <p class="hint">Faults the box got past and kept going, newest first, each with its traceback.
    They are kept on the printer, so they stay after the box is unplugged. A box on firmware
    older than 0.6.1 does not tell them.</p>
  <div class="buttons"><button id="ask-faults" class="btn" type="button">Ask the box
    now</button><span id="ask-faults-result" class="hint" aria-live="polite"></span></div>
  <p id="faults-problem" class="hint"></p>
  <ul id="fault-history" class="rows"></ul>
</details>
"""

FAULTS_VIEW_SCRIPT = """  var faultCountShown = null;
  function faultHeading(fault) {
    var parts = [new Date(fault.seen_at * 1000).toLocaleString()];
    if (fault.board) { parts.push(fault.board + (fault.firmware ? " " + fault.firmware : "")); }
    parts.push("fault " + fault.count + " since it started");
    if (fault.name) { parts.push(fault.name); }
    if (fault.place) { parts.push(fault.place); }
    if (fault.at_ms !== null) {
      parts.push(Math.round(fault.at_ms / 1000) + " s after it started");
    }
    return parts.join(", ");
  }
  function faultItem(fault) {
    var item = document.createElement("li");
    var heading = document.createElement("p");
    heading.textContent = faultHeading(fault);
    item.appendChild(heading);
    if (!fault.trace) { return item; }
    var folded = document.createElement("details");
    var summary = document.createElement("summary");
    summary.textContent = "Traceback";
    var trace = document.createElement("pre");
    trace.className = "trace";
    trace.textContent = fault.trace;
    folded.appendChild(summary);
    folded.appendChild(trace);
    item.appendChild(folded);
    return item;
  }
  function showFaultHistory(answer) {
    var list = document.getElementById("fault-history");
    var faults = answer.faults || [];
    list.replaceChildren.apply(list, faults.map(faultItem));
    if (!faults.length) { listItems("fault-history", ["None seen yet."]); }
    setText("faults-problem", answer.problem || "");
  }
  function loadFaults() {
    fetch("./box/faults", { cache: "no-store", credentials: "same-origin" })
      .then(jsonOf)
      .then(showFaultHistory)
      .catch(function (problem) { setText("faults-problem", problem.message); });
  }
  function askedText(answer) {
    if (answer.outcome === "asked") {
      return answer.box_faults ? "Asked." : "Asked: this box's firmware does not tell its faults.";
    }
    return "No box is found right now.";
  }
  function askFaults() {
    var button = document.getElementById("ask-faults");
    button.disabled = true;
    fetch("./box/faults/ask", {
      method: "POST",
      cache: "no-store",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: "{}"
    })
      .then(jsonOf)
      .then(function (answer) {
        setText("ask-faults-result", askedText(answer));
        showFaultHistory(answer);
      })
      .catch(function (problem) { setText("ask-faults-result", problem.message); })
      .finally(function () { button.disabled = false; });
  }
  function followFaultCount(box) {
    var count = box.state === "found" && box.faults ? box.faults.count : null;
    if (count === faultCountShown) { return; }
    faultCountShown = count;
    if (count) { loadFaults(); }
  }
  function startFaults() {
    document.getElementById("ask-faults").addEventListener("click", askFaults);
    loadFaults();
  }
"""
