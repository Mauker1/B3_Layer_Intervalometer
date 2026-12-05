# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Asking Moonraker whether a print is running, and restarting Klipper when none is.

Placing or removing the park macro only takes effect once Klipper reloads its config, and a
restart ends a print, so the installer asks first and changes nothing while a print runs (his
call, 2026-11-29: the installer restarts Klipper itself, refusing while printing). Both requests
go to Moonraker on the printer's own loopback, through `curl`, which both printers it was measured
on carry, behind the same command seam as everything else (`system_commands.py`).
"""

from __future__ import annotations

import json

from refusal import InstallRefusedError
from system_commands import CommandRunner

MOONRAKER = "http://127.0.0.1:7125"
STATE_QUERY = f"{MOONRAKER}/printer/objects/query?print_stats=state"
RESTART_REQUEST = f"{MOONRAKER}/printer/restart"
BUSY_STATES = frozenset({"printing", "paused"})
# Klipper answered, but has no print state to give: starting up, or stopped on an error.
NO_PRINT_STATE = ""


def print_state(runner: CommandRunner) -> str | None:
    """Klipper's print state; NO_PRINT_STATE when Klipper is not ready; None with no Moonraker."""
    outcome = runner.run(["curl", "-s", "--max-time", "5", STATE_QUERY])
    if not outcome.succeeded:
        return None
    try:
        answer = json.loads(outcome.output)
    except ValueError:
        return None
    try:
        return str(answer["result"]["status"]["print_stats"]["state"])
    except (KeyError, TypeError):
        return NO_PRINT_STATE


def refuse_while_printing(runner: CommandRunner, what: str) -> None:
    """Stop, before anything has changed, when a restart of Klipper could end a print."""
    state = print_state(runner)
    if state is None:
        raise InstallRefusedError(
            f"Moonraker did not answer, so it is not known whether a print is running, and "
            f"{what} restarts Klipper. Nothing was changed. Run this again once Moonraker is up, "
            f"or add --no-park."
        )
    if state in BUSY_STATES:
        raise InstallRefusedError(
            f"A print is {state}, and {what} restarts Klipper, which would end it. Nothing was "
            f"changed. Run this again after the print, or add --no-park."
        )


def restart_klipper(runner: CommandRunner) -> str:
    """Ask for the restart. The sentence to report, whether it went or not."""
    outcome = runner.run(["curl", "-s", "--max-time", "10", "-X", "POST", RESTART_REQUEST])
    if outcome.succeeded:
        return "Klipper is restarting to load the change; it is ready again in a few seconds."
    return (
        "Klipper could not be asked to restart. Restart it yourself before the next print "
        "(FIRMWARE_RESTART in the console, or the restart button of the web interface)."
    )
