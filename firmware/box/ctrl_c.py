# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Whether a Ctrl-C byte on the USB console stops the program (DESIGN.md section 6).

MicroPython stops a running program on one 0x03 byte. One stray byte from a printer would then
leave the box at its prompt, so since 0.4.2 (his call, 2026-12-01) Ctrl-C is switched off once the
box serves, and 0x03 reaches the program as any other byte. Two ways back in remain:

- the `exit-to-prompt` line (`line_protocol.py`), which switches Ctrl-C back on and ends the
  program, so mpremote works as before;
- the first GRACE_AFTER_START_MS of the program, when Ctrl-C still works: unplug, plug back in
  and run mpremote at once. That is the way in if the program is ever broken.

A class because the grace runs across rounds of the loop and ends once.

This file runs on MicroPython. It imports `micropython` for `kbd_intr`.
"""

import micropython  # type: ignore[import-not-found]  # MicroPython's; tests stand one in
from board_clock import ms_since, now_ms

CTRL_C = 0x03
NO_INTERRUPT_CHARACTER = -1
GRACE_AFTER_START_MS = 5000


def allow_ctrl_c() -> None:
    micropython.kbd_intr(CTRL_C)


def ignore_ctrl_c() -> None:
    micropython.kbd_intr(NO_INTERRUPT_CHARACTER)


class CtrlCGrace:
    """Ctrl-C works until GRACE_AFTER_START_MS after the program started serving, then no more."""

    def __init__(self) -> None:
        self.started_ms = now_ms()
        self.ignoring = False

    def end_when_due(self) -> None:
        if self.ignoring or ms_since(self.started_ms) < GRACE_AFTER_START_MS:
            return
        ignore_ctrl_c()
        self.ignoring = True
