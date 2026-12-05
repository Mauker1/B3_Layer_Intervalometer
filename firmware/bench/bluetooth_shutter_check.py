# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check 14 of DESIGN.md section 8, steps 3 and 4: does this board, on MicroPython, pair and bond
with a phone as a Bluetooth shutter remote?

This is a bench check, not box firmware. It is run from the Mac with `mpremote run`, shows up on
the phone as a remote named "Layer shutter" and the end of the chip's address, and sends the
volume-up key once per press of the board's BOOT button. Most Android camera apps take a picture
on volume-up. It prints everything it learns, and that output is the result of the check.

It was written from the Bluetooth specifications (HID over GATT, the HID usage tables) and from
MicroPython's `bluetooth` documentation. Nothing in it is copied from another project.

Since check 14 passed, everything but this script's own printing and button loop lives in
`firmware/box`, the radio code included: this script is the box's radio with a voice. The box
files have to be on the board before it runs; `firmware/README.md` says how.

The pairing keys go into `bluetooth_secrets.json` on the board's own flash, so a phone that paired
once can reconnect after the board was unplugged: that is the bond, step 4. The file holds the
keys of this board and one phone, and never leaves the board.

It runs until it is stopped. Ending mpremote on the Mac does not stop it: the board goes on
running it, phone connected, until the board is reset (RESET, unplugging it, or the next
mpremote command, which interrupts it). When it is interrupted it switches the radio off
before it ends, so a phone is never left connected to a board whose program is gone.
"""

from bluetooth_remote import ShutterRemote
from board_table import button_gpio
from box_main import SECRETS_FILE, ms_since, now_ms, pause_ms
from button_presses import is_new_press
from line_protocol import OUTPUT_FIRED
from machine import Pin
from this_board import board_of_this_box, remote_name_of_this_board

BUTTON_POLL_MS = 10


class SpokenRemote(ShutterRemote):
    """The box's radio, saying out loud everything the box keeps quiet."""

    def note(self, text: str) -> None:
        print(text)


def press_once(remote: SpokenRemote, presses_sent: int) -> int:
    """Send one volume-up, say how it went, and return the count of presses sent."""
    result = remote.send_volume_up()
    if result != OUTPUT_FIRED:
        print(f"BOOT pressed, nothing sent: {result}")
        return presses_sent
    print(f"press {presses_sent + 1} sent")
    return presses_sent + 1


def watch_boot_button(remote: SpokenRemote) -> None:
    """Send one volume-up per press of BOOT, for as long as the board runs."""
    button = Pin(button_gpio(board_of_this_box()), Pin.IN, Pin.PULL_UP)
    was_pressed = False
    last_press_ms = now_ms()
    presses_sent = 0
    while True:
        is_pressed = button.value() == 0
        if is_new_press(is_pressed, was_pressed, ms_since(last_press_ms)):
            last_press_ms = now_ms()
            presses_sent = press_once(remote, presses_sent)
        was_pressed = is_pressed
        pause_ms(BUTTON_POLL_MS)


def main() -> None:
    remote = SpokenRemote(SECRETS_FILE, remote_name_of_this_board())
    print("pairing keys already on this board:", remote.bonds.count())
    remote.advertise()
    print(f'advertising as "{remote.remote_name}"; press BOOT to send volume-up')
    try:
        watch_boot_button(remote)
    finally:
        remote.switch_off()


if __name__ == "__main__":
    main()
