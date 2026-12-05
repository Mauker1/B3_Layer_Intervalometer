# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""G-code scripts sent one after another from a thread of their own, so the sender never waits.

Since 0.1.0 the service acknowledges each parked picture to the park macro (`parked_shots.py`).
Moonraker answers a script only once Klipper has run it, and Klipper runs it after the macro that
is parking has finished its wait and brought the head back: two or three seconds in which the
print follower would read nothing. Sent from here, the acknowledgement takes that wait and the
readings go on (DESIGN.md 4.10).

In order, one at a time, with nothing dropped: a later acknowledgement never overtakes an earlier
one. A refused or unanswered script is logged, not retried: the next acknowledgement carries the
newer count, and a macro that heard none stops after a few parks by itself.
"""

from __future__ import annotations

import logging
import queue
import threading
from collections.abc import Callable

from layer_intervalometer.moonraker_script import SCRIPT_RAN

_log = logging.getLogger("bespok3d.layer_intervalometer")


class BackgroundScripts:
    """Takes scripts at once and sends them in order from its own thread."""

    def __init__(self, run_script: Callable[[str], tuple[str, str]]) -> None:
        self.run_script = run_script
        self.waiting: queue.Queue[str] = queue.Queue()
        self.thread = threading.Thread(
            target=self.send_each, name="layer-intervalometer-scripts", daemon=True
        )
        self.thread.start()

    def send(self, script: str) -> None:
        """Queue the script and return at once."""
        self.waiting.put(script)

    def send_each(self) -> None:
        while True:
            script = self.waiting.get()
            outcome, detail = self.run_script(script)
            if outcome != SCRIPT_RAN:
                _log.warning("park macro script %s: %s", outcome, detail)
            self.waiting.task_done()
