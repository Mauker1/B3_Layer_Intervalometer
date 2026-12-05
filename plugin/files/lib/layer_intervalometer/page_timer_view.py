# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The page's free-running timer card: its settings, its start and stop buttons, and the line that
says what it did.

Its settings are saved by their own button, through `saveSettings` of `page_settings_view.py`,
which posts only these three. Start and stop post `{}` as `application/json` to `./timer/start`
and `./timer/stop`, and the service answers with the timer as it then is. What it shows between
presses comes from `/status`, read every few seconds by the page script, which calls `showTimer`.

The script part is function declarations only, placed inside the page script's own scope.
"""

from __future__ import annotations

TIMER_CARD = """<details class="card fold timer">
  <summary><h2>Free timer <span id="timer-pill" class="pill idle">stopped</span></h2></summary>
  <p class="hint">A picture every so often, printing or not: for a timelapse of an assembly or a
    session at the bench. It does not wait for Take pictures, and a restart of the printer ends
    it.</p>
  <p><label>A picture every <input id="timer-interval-s" type="number" min="1" max="3600"
    step="1"> seconds</label> <span id="timer-estimate" class="hint"></span></p>
  <p><label>Stop by itself after <input id="timer-stop-after-h" type="number" min="0" max="72"
    step="0.5"> hours</label> <span class="hint">(0: only when stopped)</span></p>
  <p><label>When a print starts while it runs: <select id="timer-during-a-print">
    <option value="both-fire">keep going, beside the print's pictures</option>
    <option value="pause-timer">pause until the print is over</option>
  </select></label></p>
  <div class="buttons"><button id="save-timer-settings" class="btn" type="button" disabled>Save
    the timer</button>
  <span id="timer-settings-result" class="hint" aria-live="polite"></span></div>
  <div class="buttons"><button id="timer-start" class="btn primary" type="button">Start the
    timer</button>
  <button id="timer-stop" class="btn" type="button" disabled>Stop the timer</button></div>
  <p id="timer-state" aria-live="polite">Asking the service...</p>
</details>
"""

TIMER_VIEW_SCRIPT = """  var timerEndedText = {
    "stopped": "stopped from this page",
    "time-limit": "stopped by itself at its time limit"
  };
  function timeOf(seconds) {
    return new Date(seconds * 1000).toLocaleString();
  }
  function timerRunText(run) {
    var counts = run.asked + " pictures asked, " + run.confirmed + " sent."
      + missedSummary(run.missed);
    if (run.ended) {
      return "Last run: started " + timeOf(run.started_at) + ", "
        + (timerEndedText[run.ended] || run.ended) + ". " + counts;
    }
    var until = run.stops_at ? " It stops by itself at " + timeOf(run.stops_at) + "." : "";
    return "Running since " + timeOf(run.started_at) + ". " + counts + until;
  }
  function showTimer(timer) {
    document.getElementById("timer-start").disabled = timer.running;
    document.getElementById("timer-stop").disabled = !timer.running;
    var pill = document.getElementById("timer-pill");
    pill.className = "pill " + (timer.running ? "ok" : "idle");
    pill.textContent = timer.running ? "running" : "stopped";
    setText("timer-state", timer.run
      ? timerRunText(timer.run)
      : "Not started since the service started.");
  }
  function postTimer(action) {
    fetch("./timer/" + action, {
      method: "POST",
      cache: "no-store",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: "{}"
    })
      .then(jsonOf)
      .then(showTimer)
      .catch(function (problem) { setText("timer-state", problem.message); });
  }
  document.getElementById("timer-start").addEventListener("click", function () {
    postTimer("start");
  });
  document.getElementById("timer-stop").addEventListener("click", function () {
    postTimer("stop");
  });
  document.getElementById("save-timer-settings").addEventListener("click", function (event) {
    saveSettings(TIMER_SETTINGS, event.currentTarget, "timer-settings-result");
  });
"""
