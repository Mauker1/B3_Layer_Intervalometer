# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""How the print follower words what it did.

A shot's occasion, for the log; a reading from Moonraker, as `/status` carries it.
"""

from __future__ import annotations

from typing import Any

from layer_intervalometer.moonraker import MoonrakerReading
from layer_intervalometer.shot_policy import LAYER_SHOT, START_SHOT, TIME_SHOT, DueShot

READING_OK = "ok"


def occasion_of(due: DueShot) -> str:
    """How the log names a shot."""
    if due.occasion == LAYER_SHOT:
        return f"layer {due.layer} shot"
    if due.occasion == START_SHOT:
        return "start shot"
    if due.occasion == TIME_SHOT:
        return f"time shot (layer {due.layer})"
    return f"last shot ({due.ending})"


def reading_report(reading: MoonrakerReading) -> dict[str, Any]:
    """A reading as `/status` carries it: whether Moonraker answered, and the print if it did."""
    if reading.status is None:
        return {"moonraker": reading.problem, "detail": reading.detail, "print": None}
    status = reading.status
    return {
        "moonraker": READING_OK,
        "detail": "",
        "print": {
            "state": status.state,
            "filename": status.filename,
            "current_layer": status.current_layer,
            "total_layer": status.total_layer,
        },
    }
