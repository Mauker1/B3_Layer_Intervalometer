# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The one write this plugin makes: a G-code script that sets the park macro's variables.

Decided on 2026-11-29 (DESIGN.md 4.3 and 4.10): for parked shots the service may send
`SET_GCODE_VARIABLE` lines for its own macro, `LI_PARK_SHOT`, and nothing else. `park_arming.py`
writes those lines; this module only carries them to Moonraker's `/printer/gcode/script`, over
loopback, where Moonraker trusts the address as it does for the reads.

Moonraker answers once Klipper has run the script, and Klipper runs it between the print file's
own lines, so the answer can wait behind a long command such as a heat-up. A script that was not
answered in time may still run, so that is reported apart from a refusal: the caller keeps the
park armed and watches for it as for any other.
"""

from __future__ import annotations

import json
from urllib.error import HTTPError
from urllib.request import Request

from layer_intervalometer.moonraker import LOOPBACK

SCRIPT_PATH = "/printer/gcode/script"
SCRIPT_TIMEOUT_S = 3.0

SCRIPT_RAN = "ran"
SCRIPT_UNANSWERED = "unanswered"
SCRIPT_REFUSED = "refused"


def script_request(base_url: str, script: str) -> Request:
    return Request(  # noqa: S310  loopback http, the base URL is ours
        f"{base_url.rstrip('/')}{SCRIPT_PATH}",
        data=json.dumps({"script": script}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )


def refusal_detail(refusal: HTTPError) -> str:
    """Moonraker's own words for a refusal, as Klipper gave them, when it sent any."""
    try:
        answer = json.loads(refusal.read().decode("utf-8"))
        return str(answer["error"]["message"])
    except (OSError, ValueError, KeyError, TypeError):
        return f"HTTP {refusal.code}"


def run_gcode_script(
    base_url: str, script: str, timeout_s: float = SCRIPT_TIMEOUT_S
) -> tuple[str, str]:
    """Send the script once. Returns the outcome and its detail. Never raises."""
    try:
        with LOOPBACK.open(script_request(base_url, script), timeout=timeout_s):
            return SCRIPT_RAN, ""
    except HTTPError as refusal:
        return SCRIPT_REFUSED, refusal_detail(refusal)
    except OSError as unanswered:
        return SCRIPT_UNANSWERED, str(unanswered)
