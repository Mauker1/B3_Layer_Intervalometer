# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A video of a chosen length on the page: the plan card's row, and what it comes to.

The row sits in the plan card and saves with it. The line under it reads `video_plan` from
`./status` (`video_length.py`): for the print being followed, how many layers apart the pictures
are, how many there will be and how long the video. Before a print there is no layer count, so
the line says when it will be worked out. The script part is function declarations only, inside
the page script's scope.
"""

from __future__ import annotations

VIDEO_MODE_OPTION = (
    '    <option value="video-length">a video of a chosen length</option>\n'
)

VIDEO_ROW = """  <p id="by-video-row" hidden><label>A video of <input id="video-length-s"
    type="number" min="1" max="3600" step="1"> seconds</label> <label>at <input id="video-fps"
    type="number" min="1" max="120" step="1"> frames a second</label></p>
  <p id="video-estimate" class="hint" hidden></p>
"""

VIDEO_VIEW_SCRIPT = """  function videoEveryText() {
    return "A video of " + fieldOf("video_length_s").value + " seconds at " +
      fieldOf("video_fps").value + " frames a second";
  }
  function videoPlanText(plan) {
    if (!plan) {
      return "Worked out when a print starts, from its number of layers: at most one picture " +
        "a layer, so a print with few layers gives a shorter video.";
    }
    var spacing = plan.layers_between_shots === 1 ? "every layer" :
      "every " + plan.layers_between_shots + " layers";
    var text = "This print, " + plan.total_layers + " layers: a picture " + spacing + ", " +
      plan.frames + " pictures, a video of " + plan.video_s.toFixed(1) + " seconds.";
    if (!plan.short) { return text; }
    return text + " Shorter than asked: the print has too few layers.";
  }
  function showVideoPlan(status) {
    var chosen = fieldOf("shot_mode").value === "video-length";
    var estimate = document.getElementById("video-estimate");
    estimate.hidden = !chosen;
    if (chosen) { estimate.textContent = videoPlanText(status ? status.video_plan : null); }
  }
"""
