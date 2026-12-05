# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The part of Klipper's `print_stats` this plugin follows, read out of Moonraker's answer.

Nothing here talks to a network: `print_status_in` takes the decoded answer to
`PRINT_STATS_QUERY`, so every shape Moonraker can send is a value in a test.

What the U1 says, as two sibling plugins measured it on the printer (DESIGN.md section 4.4 has
the sources):

- `state` is `printing` from the moment the file starts, through the minutes of homing, cleaning
  and meshing before the first line is laid. `complete` and `cancelled` are latches: they stay
  until the print is dismissed on the screen, and only then turn to `standby`.
- `info.current_layer` and `info.total_layer` are null on standby. Klipper sets the layer to 0
  when the slicer's `SET_PRINT_STATS_INFO TOTAL_LAYER` arrives, the first line of the start
  G-code, and the slicer's layer change G-code moves it on from there.
"""

from __future__ import annotations

from dataclasses import dataclass

PRINT_STATS_QUERY = "/printer/objects/query?print_stats=state,filename,info"

PRINTING = "printing"
# Still a print: the layer does not move, and nothing has ended.
PAUSED = "paused"
ACTIVE_PRINT_STATES = frozenset({PRINTING, PAUSED})


@dataclass(frozen=True)
class PrintStatus:
    """One reading of `print_stats`. The layers are None until the slicer has set them."""

    state: str
    filename: str
    current_layer: int | None
    total_layer: int | None

    @property
    def active(self) -> bool:
        return self.state in ACTIVE_PRINT_STATES


def whole_number(value: object) -> int | None:
    """A layer number as JSON gave it, or None for null and anything that is not one.

    `bool` is refused by name: Python counts `True` as the integer 1.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def print_status_in(answer: object) -> PrintStatus | None:
    """The print's status in Moonraker's answer, or None when the answer carries none.

    None is what an answer looks like while Klipper is not ready: Moonraker still answers, with
    no `print_stats` in it. The caller treats that as no reading, never as a print that ended.
    """
    if not isinstance(answer, dict):
        return None
    result = answer.get("result")
    status = result.get("status") if isinstance(result, dict) else None
    stats = status.get("print_stats") if isinstance(status, dict) else None
    if not isinstance(stats, dict):
        return None
    info = stats.get("info")
    layers = info if isinstance(info, dict) else {}
    return PrintStatus(
        state=str(stats.get("state") or ""),
        filename=str(stats.get("filename") or ""),
        current_layer=whole_number(layers.get("current_layer")),
        total_layer=whole_number(layers.get("total_layer")),
    )
