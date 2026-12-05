# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The box's side of the line protocol (DESIGN.md section 5): what a line from the printer asks
for, and the one line that answers it.

Text in, text out. Nothing here touches a pin, a clock or the serial port, so all of it is tested
on a desk with no board.

Reading a line is split in two on purpose. `requested_shot` says whether a line asks for a shot,
and which outputs; the caller fires and then builds the answer with `fired_answer`. Every other
line goes to `answer_that_fires_nothing`. That way the only path on which a camera can fire is
the one that starts with a well-formed `fire`.

This file runs on MicroPython. It imports nothing, and its type hints use built-in names only:
MicroPython never evaluates a hint, but it does run an import, and it has no `typing` module.

This version knows `hello`, `fire`, and since 0.4.0 `status` and `forget`. Neither of the last two
fires anything: `status` says what the radio is doing, and `forget` drops every paired phone,
then answers as `status` does. `configure` is answered `unknown` until the change that first
needs it. Since 0.4.2 it knows `exit-to-prompt`, answered `exiting`: the program then switches
Ctrl-C back on and ends, so mpremote can take the board (`ctrl_c.py`). The printer never sends it.

Since 0.6.1 it knows `faults`: the faults the box survived since it started, from `fault_log.py`,
as `faults count=<n>`, then, when there was one, the last one's `name=<exception name>` (none for
a fault with no exception), `at=<ms after start>` and, as the rest of the line, `where=<place>`
(it has spaces in it). It fires nothing. It replaces the `faults.txt` file of 0.4.1 to 0.6.0
(his call, 2026-11-30). Also since 0.6.1, `fault-trace` answers the last fault's traceback on
one line, `trace count=<n> <traceback>`, each backslash doubled and each line ending written as
a backslash and an `n`; just `trace count=<n>` when the last fault has none. The count says which
fault it is.

Since 0.5.0 `fire` may name the outputs to fire, in the order to fire them, as one word of names
separated by commas: `fire 12 cable,infrared:canon,infrared:nikon` (his call, 2026-12-02). The
names are the ones `hello` lists. `fire 12` alone still fires every output, as the box's button
does. A list that is not well formed makes the whole line no `fire` at all: it fires nothing and
is answered `unknown`, as any other line the box does not know.
"""

PROTOCOL_NAME = "layer-intervalometer"

HELLO_REQUEST = "hello"
FIRE_REQUEST = "fire"
STATUS_REQUEST = "status"
FORGET_REQUEST = "forget"
EXIT_REQUEST = "exit-to-prompt"
FAULTS_REQUEST = "faults"
TRACE_REQUEST = "fault-trace"
WORDS_IN_A_FIRE_LINE = 2
WORDS_IN_A_FIRE_LINE_WITH_OUTPUTS = 3
OUTPUT_SEPARATOR = ","
# An output's name: a lower-case letter first, then lower-case letters, digits, `-` or `:`.
FIRST_LETTERS_OF_A_NAME = "abcdefghijklmnopqrstuvwxyz"
LETTERS_OF_A_NAME = FIRST_LETTERS_OF_A_NAME + "0123456789-:"

UNKNOWN_ANSWER = "unknown"
OUTPUT_FIRED = "ok"
EXIT_ANSWER = "exiting"

DECIMAL_DIGITS = "0123456789"


def whole_number_in(word: str) -> int | None:
    """The number a word spells in plain decimal digits, or None when it spells anything else.

    Digit by digit, not `int()` alone: `int` takes a sign, spaces and underscores, and takes
    them differently on MicroPython and on the Python the tests run on.
    """
    if not word:
        return None
    if any(character not in DECIMAL_DIGITS for character in word):
        return None
    return int(word)


def is_an_output_name(word: str) -> bool:
    if not word or word[0] not in FIRST_LETTERS_OF_A_NAME:
        return False
    return all(character in LETTERS_OF_A_NAME for character in word)


def outputs_named_in(word: str) -> list[str] | None:
    """The outputs a list word names, in its order, or None when any name is not well formed."""
    names = word.split(OUTPUT_SEPARATOR)
    if not all(is_an_output_name(name) for name in names):
        return None
    return names


def fire_number_in(words: list[str]) -> int | None:
    """The shot number when the words are `fire <number>`, with or without a list after it."""
    if len(words) not in (WORDS_IN_A_FIRE_LINE, WORDS_IN_A_FIRE_LINE_WITH_OUTPUTS):
        return None
    if words[0] != FIRE_REQUEST:
        return None
    return whole_number_in(words[1])


def requested_shot(request_line: str) -> tuple[int, list[str] | None] | None:
    """For a well-formed `fire`: its shot number, and the outputs it names (None: every output).
    None for every other line."""
    words = request_line.split()
    shot_number = fire_number_in(words)
    if shot_number is None or len(words) == WORDS_IN_A_FIRE_LINE:
        return None if shot_number is None else (shot_number, None)
    chosen = outputs_named_in(words[2])
    return None if chosen is None else (shot_number, chosen)


def is_request(request_line: str, request: str) -> bool:
    """Whether a line is exactly that one-word request, spaces around it aside."""
    return request_line.split() == [request]


def answer_that_fires_nothing(request_line: str, hello_line: str) -> str:
    """The answer to a line that asks for no shot: the hello line for `hello`, `exiting` for
    `exit-to-prompt` (the program ends after it, `box_main.py`), else `unknown`."""
    if is_request(request_line, HELLO_REQUEST):
        return hello_line
    if is_request(request_line, EXIT_REQUEST):
        return EXIT_ANSWER
    return UNKNOWN_ANSWER


def hello_answer(firmware_version: str, board_name: str, outputs: list[str]) -> str:
    """The line that identifies the box: protocol, firmware version, board, and what it can fire."""
    return (
        f"box {PROTOCOL_NAME} {firmware_version} board={board_name} outputs={','.join(outputs)}"
    )


def status_answer(radio_state: str, has_paired_phone: bool, remote_name: str) -> str:
    """The answer to `status` and `forget`: the radio's state, whether a phone is paired, and the
    name a phone lists the box under. The name goes last, as the rest of the line, because it has
    a space in it (`Layer shutter AB:CD`).
    """
    paired = "yes" if has_paired_phone else "no"
    return f"status bluetooth={radio_state} paired={paired} name={remote_name}"


def fired_answer(shot_number: int, output_results: list[tuple[str, str]]) -> str:
    """The answer to `fire`: the number it came with, then `<output>=<ok or reason>` per output.

    The number goes back so the printer cannot take a late answer for a newer shot. A reason is
    one word with no space in it, because a space is what separates the outputs.
    """
    words = ["fired", str(shot_number)]
    words.extend(f"{output}={result}" for output, result in output_results)
    return " ".join(words)


def faults_answer(count: int, name: str | None, at_ms: int | None, place: str | None) -> str:
    """The answer to `faults`: how many since the start, then the last one, if any.

    `faults count=0` when there was none. The place goes last, as the rest of the line, because
    it has spaces in it (`answering 'fire 3'`), as the name does in the `status` line.
    """
    words = [f"faults count={count}"]
    if name is not None:
        words.append(f"name={name}")
    if at_ms is not None:
        words.append(f"at={at_ms}")
    if place is not None:
        words.append(f"where={place}")
    return " ".join(words)


def one_line_text(text: str) -> str:
    """Text written so it fits on one line and reads back exactly: each backslash doubled, each
    line ending as a backslash and an `n`, and each carriage return dropped."""
    return text.replace("\\", "\\\\").replace("\r", "").replace("\n", "\\n")


def trace_answer(count: int, trace: str | None) -> str:
    """The answer to `fault-trace`: the count, so the printer knows which fault, then the trace."""
    head = f"trace count={count}"
    return head if trace is None else f"{head} {one_line_text(trace)}"
