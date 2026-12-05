# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the box watch learned, in the shape the page reads: a greeting, or a test shot.

Plain dictionaries, because they go out as JSON and nothing on this side reads them back.
"""

from __future__ import annotations

from typing import Any

from layer_intervalometer.box_protocol import Greeting
from layer_intervalometer.box_shot import ShotResult

# How many unexpected lines a report quotes. The first few say what the device is; more is noise.
QUOTED_LINES = 3


def report_of(greeting: Greeting, port_path: str) -> dict[str, Any]:
    """A greeting as the page shows it."""
    report: dict[str, Any] = {"state": greeting.outcome, "port": port_path}
    if greeting.identity is not None:
        report["firmware"] = greeting.identity.firmware_version
        report["board"] = greeting.identity.board
        report["outputs"] = list(greeting.identity.outputs)
    if greeting.unexpected_lines:
        report["detail"] = quoted(greeting.unexpected_lines)
    return report


def shot_report_of(shot: ShotResult) -> dict[str, Any]:
    """A test shot as the page shows it: the outcome, the shot's number, and each output."""
    report: dict[str, Any] = {"outcome": shot.outcome, "shot": shot.shot_number}
    if shot.output_results:
        report["outputs"] = dict(shot.output_results)
    if shot.unexpected_lines:
        report["detail"] = quoted(shot.unexpected_lines)
    return report


def quoted(unexpected_lines: tuple[str, ...]) -> str:
    return " / ".join(unexpected_lines[:QUOTED_LINES])
