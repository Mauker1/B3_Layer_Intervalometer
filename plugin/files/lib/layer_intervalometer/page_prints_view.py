# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The page's card of the last few prints: one line each, with its shots counted and how it ended.

Function declarations only, placed inside the page script's own scope after the print view, whose
`showPrint` calls `listPrints`. Written as text, never markup.
"""

from __future__ import annotations

# Where the video tool is published (`video-tool/` in this repository, since 0.0.28). It is linked
# rather than served from the printer: browsers make videos only on an https page or on the
# computer's own, and this page is plain http on the printer's address, where the tool would have
# no encoder (measured in Chrome, 2026-12-05). A link loads nothing, so the page still works on a
# printer with no internet; the tool needs it only once, to open.
VIDEO_TOOL_ADDRESS = "https://mauker.com.br/tools/timelapse-video-maker/"

PRINTS_CARD = f"""<details class="card fold prints">
  <summary><h2>Recent prints</h2></summary>
  <ul id="prints" class="rows"></ul>
  <p id="record-problem" class="hint"></p>
  <p class="hint">Pictures copied off the camera? <a id="video-tool-link"
    href="{VIDEO_TOOL_ADDRESS}" target="_blank" rel="noopener">Make the video</a> on your own
    computer, with nothing uploaded.</p>
</details>
"""

PRINTS_VIEW_SCRIPT = """  function offSummary(picturesOff) {
    if (!picturesOff) { return ""; }
    return " " + picturesOff + " due while pictures were off.";
  }
  function printLine(followed) {
    var started = new Date(followed.started_at * 1000).toLocaleString();
    var ended = followed.ended
      ? " Ended: " + (endedText[followed.ended] || followed.ended) + "."
      : " Still being followed.";
    return followed.filename + ", started " + started + ". "
      + followed.asked + " shots asked, " + followed.confirmed + " sent."
      + missedSummary(followed.missed) + offSummary(followed.pictures_off) + ended;
  }
  function listPrints(prints) {
    listItems("prints", prints.length ? prints.map(printLine) : ["No print followed yet."]);
  }
"""
