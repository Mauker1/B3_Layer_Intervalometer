# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripts sent from their own thread: the caller never waits, and they go out in order."""

from __future__ import annotations

import threading

from layer_intervalometer.background_scripts import BackgroundScripts
from layer_intervalometer.moonraker_script import SCRIPT_RAN, SCRIPT_REFUSED

WAIT_S = 5.0


def test_sending_returns_at_once_while_klipper_has_not_run_the_script_yet() -> None:
    # Moonraker answers a script during a park only after the macro's wait: seconds.
    klipper_free = threading.Event()
    sent: list[str] = []

    def run_once_klipper_is_free(script: str) -> tuple[str, str]:
        klipper_free.wait(WAIT_S)
        sent.append(script)
        return SCRIPT_RAN, ""

    scripts = BackgroundScripts(run_once_klipper_is_free)
    scripts.send("first")
    scripts.send("second")
    assert sent == []
    klipper_free.set()
    scripts.waiting.join()
    assert sent == ["first", "second"]


def test_a_refused_script_is_not_retried_and_the_next_one_still_goes() -> None:
    sent: list[str] = []

    def refuse_the_first(script: str) -> tuple[str, str]:
        sent.append(script)
        return (SCRIPT_REFUSED, "Unknown command") if script == "first" else (SCRIPT_RAN, "")

    scripts = BackgroundScripts(refuse_the_first)
    scripts.send("first")
    scripts.send("second")
    scripts.waiting.join()
    assert sent == ["first", "second"]
