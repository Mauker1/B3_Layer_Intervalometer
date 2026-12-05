# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""How the page saves settings: the header's switch, the plan card's button, the timer card's,
and since 0.0.20 the box card's outputs. A list setting is compared as JSON.

Each posts only its own settings to `./settings` as `application/json`, and fills back only the
fields it posted, so a change waiting in another card is never overwritten (see
`page_settings_view.py`). A refused or failed switch is put back the way it was.

A card whose fields differ from what the service last said is in force says "Not saved yet"
beside its Save button, and leaving or reloading the page then asks first (his ask, 2026-11-29:
a typed change was lost on a reload, with nothing on the page saying it had not been saved).

Function declarations only, placed inside the page script's own scope after the settings view.
"""

from __future__ import annotations

SETTINGS_SAVING_SCRIPT = """  var savedSettings = {};
  var UNSAVED_TEXT = "Not saved yet.";
  function rememberSaved(settings, names) {
    names.forEach(function (name) { savedSettings[name] = settings[name]; });
  }
  function isUnsaved(names) {
    var typed = postedSettings(names);
    return names.some(function (name) {
      return JSON.stringify(typed[name]) !== JSON.stringify(savedSettings[name]);
    });
  }
  function markUnsaved(resultId, names) {
    var result = document.getElementById(resultId);
    var unsaved = isUnsaved(names);
    result.classList.toggle("unsaved", unsaved);
    if (unsaved) { result.textContent = UNSAVED_TEXT; }
    else if (result.textContent === UNSAVED_TEXT) { result.textContent = ""; }
  }
  function showUnsaved() {
    markUnsaved("settings-result", PLAN_SETTINGS);
    markUnsaved("timer-settings-result", TIMER_SETTINGS);
    markUnsaved("outputs-result", OUTPUT_SETTINGS);
  }
  function postedSettings(names) {
    var posted = {};
    names.forEach(function (name) {
      var field = fieldOf(name);
      var kind = SETTING_FIELDS[name];
      if (kind === "checkbox") { posted[name] = field.checked; }
      else if (kind === "number") { posted[name] = Number(field.value); }
      else if (kind === "list") { posted[name] = listValueOf(name); }
      else { posted[name] = field.value; }
    });
    return posted;
  }
  function postSettings(posted) {
    return fetch("./settings", {
      method: "POST",
      cache: "no-store",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(posted)
    }).then(jsonOf);
  }
  function saveSettings(names, button, resultId) {
    button.disabled = true;
    setText(resultId, "Saving...");
    postSettings(postedSettings(names))
      .then(function (answer) {
        if (answer.error) { setText(resultId, "Not saved: " + answer.error + "."); return; }
        fillFields(answer.settings, names);
        setText(resultId, ("Saved. " + keptText(answer)).trim());
        showUnsaved();
      })
      .catch(function (problem) { setText(resultId, problem.message); })
      .finally(function () { button.disabled = false; });
  }
  function switchedText(answer) {
    if (answer.error) { return "Not switched: " + answer.error + "."; }
    return keptText(answer);
  }
  function switchPictures() {
    var wanted = picturesSwitch.checked;
    picturesSwitch.disabled = true;
    setText("pictures-result", "Saving...");
    postSettings({ take_pictures: wanted })
      .then(function (answer) {
        picturesSwitch.checked = answer.error ? !wanted : answer.settings.take_pictures;
        if (!answer.error) { rememberSaved(answer.settings, ["take_pictures"]); }
        setText("pictures-result", switchedText(answer));
      })
      .catch(function (problem) {
        picturesSwitch.checked = !wanted;
        setText("pictures-result", problem.message);
      })
      .finally(function () {
        picturesSwitch.disabled = false;
        showHeaderAgain();
      });
  }
  picturesSwitch.addEventListener("change", switchPictures);
  document.getElementById("save-settings").addEventListener("click", function (event) {
    saveSettings(PLAN_SETTINGS, event.currentTarget, "settings-result");
  });
  PLAN_SETTINGS.concat(["timer_interval_s"]).forEach(function (name) {
    fieldOf(name).addEventListener("input", showPlan);
  });
  PLAN_SETTINGS.concat(TIMER_SETTINGS, OUTPUT_SETTINGS).forEach(function (name) {
    fieldOf(name).addEventListener("input", showUnsaved);
    fieldOf(name).addEventListener("change", showUnsaved);
  });
  window.addEventListener("beforeunload", function (event) {
    var cards = [PLAN_SETTINGS, TIMER_SETTINGS, OUTPUT_SETTINGS];
    if (!cards.some(isUnsaved)) { return; }
    event.preventDefault();
    event.returnValue = "";
  });
"""
