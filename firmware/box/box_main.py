# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The box's program: it answers the printer's lines over USB serial and fires every output the
board has, or those a `fire` names (since 0.5.0): the phone over Bluetooth, the shutter cable
on the trigger shield and the carrier board, and the infrared light on the carrier board, one
output per maker's code (`box_outputs.py`).

Which board it runs on, and its name, come from `this_board.py`. Its pins that could fire
something are driven low before anything else.

It reads the USB serial one byte at a time without blocking (`console_reader.py`), so the box's
own button is watched in the same loop. Every line gets exactly one line back (DESIGN.md section
5), and nothing else is ever written to the serial: no greeting, no event, no debug output. Since
0.4.1 a fault never ends the program: a line whose answer raised is answered `error <name>`, an
output that raised answers `error-<name>` in the `fired` line, and a round of the loop that
raised is waited out. Since 0.4.2 a byte that is no text is not a fault at all: it is gathered
and noted in the fault log in hex. Since 0.6.1 the fault log is kept in memory and told to the
printer when it asks `faults`, the last traceback when it asks `fault-trace` (`fault_log.py`);
nothing is written to the flash.

Since 0.5.1 a radio that will not start costs Bluetooth alone: the program goes on with the cable
and the infrared light, and says so in its `status` line (`radio_start.py`). Since 0.5.2 the radio
is tried from the loop a few seconds after the start, so the box answers the printer at once.

Since 0.6.0 the carrier's servo is an output, and its status light shows the radio's state and
flashes on every shot (`servo_output.py`, `status_light.py`).

Since 0.4.2 (DESIGN.md section 6, his call 2026-12-01) Ctrl-C stops it only in its first seconds
(`ctrl_c.py`); after that the `exit-to-prompt` line is the way out, and how mpremote gets the
board back: the program answers `exiting`, switches Ctrl-C back on and ends.

Started by `main.py` at power-up, or by hand from the board's prompt:

    import box_main, fault_log; box_main.run(fault_log.FaultLog())
"""

import select
import sys
import time

from bluetooth_remote import ShutterRemote
from board_table import button_gpio, gpios_held_low, outputs_of
from box_outputs import BoxOutputs
from button_watch import ButtonWatch
from cable_output import hold_low
from console_reader import ConsoleReader
from ctrl_c import CtrlCGrace, allow_ctrl_c
from fault_log import FaultLog, place_of_answer
from line_protocol import (
    EXIT_REQUEST,
    FAULTS_REQUEST,
    FORGET_REQUEST,
    STATUS_REQUEST,
    TRACE_REQUEST,
    answer_that_fires_nothing,
    faults_answer,
    fired_answer,
    hello_answer,
    is_request,
    requested_shot,
    status_answer,
    trace_answer,
)
from machine import Pin  # type: ignore[import-not-found]  # MicroPython's; tests stand one in
from output_failure import failed_answer
from radio_start import RadioNotStarted, RadioStart
from this_board import board_of_this_box, remote_name_of_this_board

FIRMWARE_VERSION = "0.6.1"
SECRETS_FILE = "bluetooth_secrets.json"
POLL_MS = 10
# After a round that raised, so a fault that repeats every round cannot spin the loop flat out.
PAUSE_AFTER_A_FAULT_MS = 500


def radio_status_line(remote: ShutterRemote | RadioNotStarted) -> str:
    return status_answer(remote.radio_state(), remote.has_paired_phone(), remote.remote_name)


def answer_about_faults(request_line: str, faults: FaultLog) -> str | None:
    """The answer to `faults` or `fault-trace` (since 0.6.1), or None for any other line."""
    if is_request(request_line, FAULTS_REQUEST):
        return faults_answer(faults.count, faults.last_name, faults.last_at_ms, faults.last_place)
    if is_request(request_line, TRACE_REQUEST):
        return trace_answer(faults.count, faults.last_trace)
    return None


def answer_to(request_line: str, board_name: str, outputs: BoxOutputs) -> str:
    """The one line that answers a request, firing first when it is a `fire`: the outputs it
    names in their order, or every output when it names none (since 0.5.0)."""
    shot = requested_shot(request_line)
    if shot is not None:
        shot_number, chosen = shot
        results = outputs.fire_every_output() if chosen is None else outputs.fire_outputs(chosen)
        return fired_answer(shot_number, results)
    if is_request(request_line, FORGET_REQUEST):
        outputs.remote.forget_phones()
    if is_request(request_line, STATUS_REQUEST) or is_request(request_line, FORGET_REQUEST):
        return radio_status_line(outputs.remote)
    hello_line = hello_answer(FIRMWARE_VERSION, board_name, outputs_of(board_name))
    return answer_about_faults(request_line, outputs.faults) or answer_that_fires_nothing(
        request_line, hello_line
    )


def pause_ms(duration_ms: int) -> None:
    time.sleep_ms(duration_ms)  # type: ignore[attr-defined]


def answer_or_error(request_line: str, board_name: str, outputs: BoxOutputs) -> str:
    """The answer to a line, or `error <name>` when answering it raised: still one line back."""
    try:
        return answer_to(request_line, board_name, outputs)
    except Exception as answer_error:  # noqa: BLE001 - any fault is answered, never raised
        outputs.faults.note(place_of_answer(request_line), answer_error)
        return failed_answer(answer_error)


def serve_one_round(
    reader: ConsoleReader, board_name: str, outputs: BoxOutputs, button: ButtonWatch
) -> bool:
    """Answer the line one more byte completes, if any, and watch the button.

    True when that line was `exit-to-prompt`: it is answered, and then the program ends.
    """
    line = reader.waiting_line()
    if line is not None:
        sys.stdout.write(answer_or_error(line, board_name, outputs) + "\n")
    if button.is_new_press():
        outputs.fire_every_output()
    return line is not None and is_request(line, EXIT_REQUEST)


def serve(board_name: str, outputs: BoxOutputs, radio_start: RadioStart) -> None:
    """Answer lines and watch the button, until `exit-to-prompt` (or Ctrl-C in the first seconds).

    A fault in one round (the console, the button) is waited out and the next round goes on: no
    Exception ends the program, and once the grace is over Ctrl-C does not either (`ctrl_c.py`).
    A fault while answering a line or firing an output is answered in words instead
    (`output_failure.py`). Every one is counted in the fault log (`fault_log.py`).
    """
    console = select.poll()
    console.register(sys.stdin, select.POLLIN)
    reader = ConsoleReader(console, outputs.faults)
    button = ButtonWatch(Pin(button_gpio(board_name), Pin.IN, Pin.PULL_UP))
    grace = CtrlCGrace()
    while True:
        grace.end_when_due()
        start_radio_when_due(outputs, radio_start)
        show_the_box_state(outputs)
        if serve_one_round_waiting_out_a_fault(reader, board_name, outputs, button):
            return
        pause_ms(POLL_MS)


def start_radio_when_due(outputs: BoxOutputs, radio_start: RadioStart) -> None:
    """Try the radio when a try is due (since 0.5.2, `radio_start.py`). A fault here is counted
    and the box goes on: the radio is the one output it may have to do without."""
    if not radio_start.is_due():
        return
    try:
        outputs.remote = radio_start.try_now()
        outputs.remote.advertise()
    except Exception as radio_fault:  # noqa: BLE001 - the cable and the light go on regardless
        outputs.faults.note("starting the radio", radio_fault)


def show_the_box_state(outputs: BoxOutputs) -> None:
    """The radio's state on the status light, when the board has one (since 0.6.0)."""
    outputs.status_light.show_radio_state(outputs.remote.radio_state())


def serve_one_round_waiting_out_a_fault(
    reader: ConsoleReader, board_name: str, outputs: BoxOutputs, button: ButtonWatch
) -> bool:
    """One round; a fault in it is counted and waited out. True when the program ends."""
    try:
        return serve_one_round(reader, board_name, outputs, button)
    except Exception as round_fault:  # noqa: BLE001 - no line to answer it on; it goes on
        outputs.faults.note("in a round of the loop", round_fault)
        pause_ms(PAUSE_AFTER_A_FAULT_MS)
        return False


def run(faults: FaultLog) -> None:
    """The program, from the pins held low to the radio switched off. `main.py` starts it."""
    board_name = board_of_this_box()
    hold_low(gpios_held_low(board_name))
    radio_start = RadioStart(SECRETS_FILE, remote_name_of_this_board(), faults)
    outputs = BoxOutputs(radio_start.waiting(), board_name, faults)
    try:
        serve(board_name, outputs, radio_start)
    finally:
        # First, so the board's prompt always takes Ctrl-C again, whatever ended the program.
        allow_ctrl_c()
        outputs.switch_off()
