# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What this box can fire, held from start to stop: the phone's remote, and the cable's lines, the
servo and the infrared light when the board has them (DESIGN.md section 6). Since 0.6.0 it also
holds the status light, which flashes as a shot starts (`status_light.py`).

A class because it holds the board's own resources for the program's whole run, and stopping has
to give them back: the radio is switched off and the light's RMT channel released, so the program
can be started again at the board's prompt.

Since 0.5.0 a `fire` may name the outputs to fire and their order (`line_protocol.py`); each
infrared code is an output of its own (`infrared:nikon`, `infrared:canon`). With no names it fires
every output in the board's order, and so does the box's button: the button is the test of
everything the board can do (his call, 2026-12-02).
"""

import time

from bluetooth_remote import ShutterRemote
from board_table import (
    BLUETOOTH_OUTPUT,
    CABLE_OUTPUT,
    INFRARED_CODES,
    SERVO_OUTPUT,
    STATUS_LIGHT_LEDS,
    infrared_output_name,
    servo_gpio,
    status_light_gpio,
)
from cable_output import fire_cable
from fault_log import FaultLog
from output_failure import failed_result
from radio_start import RadioNotStarted
from servo_output import fire_servo
from status_light import StatusLight
from this_board import cable_lines_of, infrared_light_of

NOT_ON_THIS_BOARD = "not-on-this-board"
# Between two infrared releases in one shot, so a camera hears them as two (his call: codes are
# sent in the order chosen, 2026-12-02). A proposal: no camera has been tried with two yet.
PAUSE_BETWEEN_RELEASES_MS = 100


class BoxOutputs:
    def __init__(
        self, remote: ShutterRemote | RadioNotStarted, board_name: str, faults: FaultLog
    ) -> None:
        """The board's parts, each None where the board lacks it (the light is dark there)."""
        self.faults = faults
        self.remote = remote
        self.cable_lines = cable_lines_of(board_name)
        self.infrared_light = infrared_light_of(board_name)
        self.servo_gpio = servo_gpio(board_name)
        self.status_light = StatusLight(status_light_gpio(board_name), STATUS_LIGHT_LEDS, faults)

    def names(self) -> list[str]:
        """The outputs this box has, in the board's order. A list: MicroPython's dict keeps no
        order."""
        names = [BLUETOOTH_OUTPUT]
        if self.cable_lines is not None:
            names.append(CABLE_OUTPUT)
        if self.servo_gpio is not None:
            names.append(SERVO_OUTPUT)
        if self.infrared_light is not None:
            names.extend(infrared_output_name(code) for code in INFRARED_CODES)
        return names

    def fire_every_output(self) -> list[tuple[str, str]]:
        """Every output the board has, in its order: the box's button, and `fire` with no list."""
        return self.fire_outputs(self.names())

    def fire_outputs(self, chosen: list[str]) -> list[tuple[str, str]]:
        """The chosen outputs in the order given; each one's `ok` or reason, in that order.

        The cable goes before the light whenever both are chosen in the board's order: on the
        D7000 closing the cable's focus line brings the camera's remote mode back after it has
        run out, and the light's release is then heard (check 13, measured 2026-11-29). The
        printer sends them in that order (plugin 0.0.20).

        An output this board does not have is answered `not-on-this-board`, and a name given twice
        fires once. An output that raises is answered `error-<its error's name>`, written to the
        fault log, and the next output still fires: one output's fault never costs the others
        their picture, and never stops the box's program (box firmware 0.4.1).
        """
        self.status_light.flash()
        has = self.names()
        results: list[tuple[str, str]] = []
        for name in chosen:
            if any(earlier == name for earlier, _ in results):
                continue
            if name not in has:
                results.append((name, NOT_ON_THIS_BOARD))
                continue
            if is_a_release_after_a_release(name, results):
                time.sleep_ms(PAUSE_BETWEEN_RELEASES_MS)  # type: ignore[attr-defined]
            results.append((name, self.result_of(name)))
        return results

    def result_of(self, name: str) -> str:
        try:
            return self.fire_one(name)
        except Exception as firing_error:  # noqa: BLE001 - any fault is answered, never raised
            self.faults.note(f"firing {name}", firing_error)
            return failed_result(firing_error)

    def fire_one(self, name: str) -> str:
        """Fire the one output of this name, which `names` lists."""
        if name == BLUETOOTH_OUTPUT:
            return self.remote.send_volume_up()
        if name == CABLE_OUTPUT:
            return self.fire_the_cable()
        if name == SERVO_OUTPUT:
            return self.fire_the_servo()
        return self.fire_infrared(name)

    def fire_the_cable(self) -> str:
        return NOT_ON_THIS_BOARD if self.cable_lines is None else fire_cable(self.cable_lines)

    def fire_the_servo(self) -> str:
        return NOT_ON_THIS_BOARD if self.servo_gpio is None else fire_servo(self.servo_gpio)

    def fire_infrared(self, name: str) -> str:
        """One maker's release, named `infrared:<code>`."""
        if self.infrared_light is None:
            return NOT_ON_THIS_BOARD
        return self.infrared_light.fire(name[len(infrared_output_name("")) :])

    def switch_off(self) -> None:
        self.remote.switch_off()
        if self.infrared_light is not None:
            self.infrared_light.switch_off()
        self.status_light.switch_off()



def is_a_release_after_a_release(name: str, results: list[tuple[str, str]]) -> bool:
    """Whether this output is an infrared release and one was already sent in this shot."""
    infrared_prefix = infrared_output_name("")
    if not name.startswith(infrared_prefix):
        return False
    return any(
        earlier.startswith(infrared_prefix) and result != NOT_ON_THIS_BOARD
        for earlier, result in results
    )
