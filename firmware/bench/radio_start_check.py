# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The bench check for a radio that will not start (2026-12-02): which step of the box's start
leaves the radio unable to switch on.

This is a bench check, not box firmware. On the bench XIAO (12:34) the radio raised EIO at every
start of the box program, on the U1 and on the Mac alike, with its pairing keys set aside or not,
while the bare radio at the prompt started. The box program does four things before its radio: it
reads the board file and holds the pins low, makes the cable's lines, makes the infrared light's
RMT channel, and reads the chip's address through the Wi-Fi station for its name. Then it starts
the radio with its own event handler and pairing keys. `up_to(step)` repeats the start as far
as that step, then switches the radio on and prints whether it came on.

Copy it next to the box's files and run one step per soft reset, from the Mac:

    mpremote connect PORTNAME cp firmware/bench/radio_start_check.py :
    mpremote connect PORTNAME soft-reset exec "import radio_start_check; radio_start_check.up_to(0)"

and the same with 1, 2, 3, 4 and 5. A soft reset from mpremote does not run `main.py`. Each step
also prints the chip's free memory outside MicroPython's, which the radio's controller needs: on
the ESP32 MicroPython's own memory can grow into it, and step 5 imports the whole program first.
"""

import bluetooth
from board_memory import memory_left
from board_table import gpios_held_low
from cable_output import hold_low
from this_board import (
    board_of_this_box,
    cable_lines_of,
    infrared_light_of,
    remote_name_of_this_board,
)

STEP_NAMES = (
    "the radio alone",
    "after the board file, the pins held low and the cable's lines",
    "and the infrared light's RMT channel",
    "and the name read through the Wi-Fi station",
    "and the box's own remote, with its event handler and pairing keys",
    "and every file of the box program imported first, as main.py does",
)
SECRETS_FILE = "bluetooth_secrets.json"
STEP_PINS = 1
STEP_LIGHT = 2
STEP_NAME = 3
STEP_OWN_REMOTE = 4
STEP_WHOLE_PROGRAM = 5


def up_to(step: int) -> None:
    """Repeat the box's start as far as `step`, then switch the radio on and say what happened."""
    if step >= STEP_WHOLE_PROGRAM:
        import box_main  # noqa: F401  # every file the program imports, for the memory it takes
    board_name = board_of_this_box()
    if step >= STEP_PINS:
        hold_low(gpios_held_low(board_name))
        cable_lines_of(board_name)
    if step >= STEP_LIGHT:
        infrared_light_of(board_name)
    remote_name = remote_name_of_this_board() if step >= STEP_NAME else "Layer shutter check"
    print("step", step, STEP_NAMES[step], "on board", board_name)
    print("memory left for the radio:", memory_left())
    if step >= STEP_OWN_REMOTE:
        print("radio on:", own_remote_starts(remote_name))
        return
    print("radio on:", bare_radio_starts())


def bare_radio_starts() -> object:
    radio = bluetooth.BLE()
    try:
        radio.active(True)
    except OSError as start_error:
        return start_error
    started = radio.active()
    radio.active(False)
    return started


def own_remote_starts(remote_name: str) -> object:
    from bluetooth_remote import ShutterRemote

    try:
        remote = ShutterRemote(SECRETS_FILE, remote_name)
    except OSError as start_error:
        return start_error
    started = remote.radio.active()
    remote.switch_off()
    return started
