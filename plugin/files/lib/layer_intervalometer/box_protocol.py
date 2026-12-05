# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The printer's side of the line protocol (DESIGN.md section 5): saying `hello` to a device and
deciding from the answer whether it is a box this service can work with.

`hello` is the only thing sent to a device until it has answered as a box. What it answers sorts
it into one outcome:

- `found`: it said it is a box, on a firmware major version this service knows.
- `unknown-firmware`: a box, on a major version this service does not know. Left alone.
- `box-at-prompt`: it answered from a MicroPython prompt, as a box does whose program has stopped:
  it echoes `hello` and fails on it with a traceback. Left alone; unplugging it starts the program
  again (box firmware 0.4.0 on the bench XIAO, 2026-11-30, about six hours into an idle night).
- `not-a-box`: it answered, with something else. Left alone.
- `not-answering`: nothing came back, after every attempt.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from layer_intervalometer.descriptor_line import DescriptorLine

PROTOCOL_NAME = "layer-intervalometer"
HELLO_REQUEST = "hello"
# box layer-intervalometer <firmware version> board=<name> outputs=<list>
HELLO_ANSWER_WORDS = 5
KNOWN_FIRMWARE_MAJORS = frozenset({"0"})

FOUND = "found"
UNKNOWN_FIRMWARE = "unknown-firmware"
BOX_AT_PROMPT = "box-at-prompt"
NOT_A_BOX = "not-a-box"
NOT_ANSWERING = "not-answering"

# A board may reset when its port is opened (check 4 of DESIGN.md section 8), and may then print a
# boot report. So the service waits a moment, forgets what came, and asks more than once.
OPEN_SETTLE_S = 0.3
REPLY_TIMEOUT_S = 2.0
HELLO_ATTEMPTS = 3

# What MicroPython's prompt says back to a word it does not know: the traceback's first line, and
# the prompt itself when it shows. Seen on the bench XIAO on his U1, 2026-11-30.
PROMPT_SIGNS = ("Traceback (most recent call last):", ">>>")


@dataclass(frozen=True)
class BoxIdentity:
    firmware_version: str
    board: str
    outputs: tuple[str, ...]


@dataclass(frozen=True)
class Greeting:
    """What saying hello to one device came to."""

    outcome: str
    identity: BoxIdentity | None = None
    unexpected_lines: tuple[str, ...] = field(default_factory=tuple)


def identity_in(answer_line: str) -> BoxIdentity | None:
    """The box an answer describes, or None when the line is not a box's hello answer."""
    words = answer_line.split()
    if len(words) != HELLO_ANSWER_WORDS or words[:2] != ["box", PROTOCOL_NAME]:
        return None
    board_word, outputs_word = words[3], words[4]
    if not board_word.startswith("board=") or not outputs_word.startswith("outputs="):
        return None
    outputs = tuple(output for output in outputs_word[len("outputs=") :].split(",") if output)
    return BoxIdentity(words[2], board_word[len("board=") :], outputs)


def greeting_for(identity: BoxIdentity) -> Greeting:
    major_version = identity.firmware_version.split(".")[0]
    if major_version not in KNOWN_FIRMWARE_MAJORS:
        return Greeting(UNKNOWN_FIRMWARE, identity)
    return Greeting(FOUND, identity)


def ask_once(line: DescriptorLine, reply_timeout_s: float) -> Greeting:
    """Say hello once and read until a box answers or the time runs out."""
    line.write_line(HELLO_REQUEST)
    deadline = time.monotonic() + reply_timeout_s
    unexpected: list[str] = []
    while (remaining_s := deadline - time.monotonic()) > 0:
        answer_line = line.read_line(remaining_s)
        if answer_line is None:
            break
        identity = identity_in(answer_line)
        if identity is not None:
            return greeting_for(identity)
        if answer_line.strip():
            unexpected.append(answer_line)
    return Greeting(outcome_of_other_lines(unexpected), unexpected_lines=tuple(unexpected))


def outcome_of_other_lines(unexpected: list[str]) -> str:
    """What a device that answered without a box's hello is: silent, at a prompt, or not a box."""
    if not unexpected:
        return NOT_ANSWERING
    if any(line.lstrip().startswith(PROMPT_SIGNS) for line in unexpected):
        return BOX_AT_PROMPT
    return NOT_A_BOX


def greet(
    line: DescriptorLine,
    reply_timeout_s: float = REPLY_TIMEOUT_S,
    attempts: int = HELLO_ATTEMPTS,
    settle_s: float = OPEN_SETTLE_S,
) -> Greeting:
    """Say hello up to `attempts` times; the first answer that settles it decides."""
    time.sleep(settle_s)
    line.discard_input()
    greeting = Greeting(NOT_ANSWERING)
    for _ in range(attempts):
        greeting = ask_once(line, reply_timeout_s)
        if greeting.outcome != NOT_ANSWERING:
            return greeting
    return greeting
