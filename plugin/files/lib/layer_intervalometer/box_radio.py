# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The box's radio as the page shows it: asking `status` now and then, and `forget` on request.

Box firmware 0.4.0 answers both with one line (DESIGN.md section 5):
`status bluetooth=<state> paired=<yes|no> name=<the name a phone lists>`, the name last because it
has a space in it. The states are `silent`, `advertising`, `connected` (a phone, still pairing) and
`encrypted` (a phone on a paired link), since firmware 0.5.1 `not-started` (the radio would
not start, the box goes on without it) and since 0.5.2 `starting` (its first seconds). `forget`
drops every paired phone first.

A box on an older firmware answers `unknown` to both, and the radio is then simply not shown: the
page has nothing to say about it, rather than something made up. The asking itself is
`box_question.py` (since 0.0.27, shared with `faults`).
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Any

from layer_intervalometer.box_question import ask_box
from layer_intervalometer.descriptor_line import DescriptorLine

STATUS_REQUEST = "status"
FORGET_REQUEST = "forget"
STATUS_ANSWER = "status"
NAME_FIELD = " name="
# `status`, then `bluetooth=...` and `paired=...`, before the name.
WORDS_BEFORE_THE_NAME = 3

_log = logging.getLogger("bespok3d.layer_intervalometer")

FORGOTTEN = "forgotten"
NOT_SUPPORTED = "not-supported"

RADIO_REPLY_TIMEOUT_S = 2.0
# How often a found box is asked: often enough that pairing a phone shows on the page within a
# few seconds, which is when someone is looking.
RADIO_INTERVAL_S = 5.0


@dataclass(frozen=True)
class RadioState:
    bluetooth: str
    paired: bool
    name: str

    def as_report(self) -> dict[str, Any]:
        return {"bluetooth": self.bluetooth, "paired": self.paired, "name": self.name}


def radio_in(answer_line: str) -> RadioState | None:
    """The radio a `status` answer describes, or None when the line is not one."""
    head, separator, name = answer_line.strip().partition(NAME_FIELD)
    words = head.split()
    if not separator or len(words) != WORDS_BEFORE_THE_NAME or words[0] != STATUS_ANSWER:
        return None
    bluetooth_word, paired_word = words[1], words[2]
    if not bluetooth_word.startswith("bluetooth=") or not paired_word.startswith("paired="):
        return None
    paired = paired_word[len("paired=") :]
    if paired not in ("yes", "no"):
        return None
    return RadioState(bluetooth_word[len("bluetooth=") :], paired == "yes", name)


def ask_radio(
    line: DescriptorLine, request: str, reply_timeout_s: float = RADIO_REPLY_TIMEOUT_S
) -> RadioState | None:
    """Send `status` or `forget` and read the answer; None for an older box or no answer."""
    return ask_box(line, request, radio_in, reply_timeout_s)


class RadioWatch:
    """The found box's radio as last asked. The box watch calls it with the port's lock held."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.radio: RadioState | None = None
        self.last_look = 0.0

    def report(self) -> dict[str, Any] | None:
        with self.lock:
            return None if self.radio is None else self.radio.as_report()

    def look_if_due(self, line: DescriptorLine) -> None:
        if time.monotonic() - self.last_look < RADIO_INTERVAL_S:
            return
        self.last_look = time.monotonic()
        self.keep(ask_radio(line, STATUS_REQUEST))

    def forget_phones(self, line: DescriptorLine) -> dict[str, Any]:
        radio = ask_radio(line, FORGET_REQUEST)
        self.keep(radio)
        if radio is None:
            return {"outcome": NOT_SUPPORTED}
        _log.info("paired phones forgotten: %s", radio.as_report())
        return {"outcome": FORGOTTEN, "radio": radio.as_report()}

    def clear(self) -> None:
        self.keep(None)
        self.last_look = 0.0

    def keep(self, radio: RadioState | None) -> None:
        with self.lock:
            self.radio = radio
