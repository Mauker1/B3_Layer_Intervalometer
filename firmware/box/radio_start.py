# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Starting the phone's remote a few seconds after the box starts, and what stands in its place
until it has started, or when it never does.

On his bench XIAO, 2026-12-02 (measured): switching the radio on (`active(True)` in
`bluetooth_remote.py`) raised `OSError` EIO at every start of the box program within the first
seconds after the chip started, after a power-up on the U1, on a charger and on the Mac, and after
`machine.reset()` with the power on (tries at 1.2 s to 2.6 s). The same program started its radio
when started by hand from the prompt minutes later, and the radio alone, the box's own radio code
and the whole program imported all started from the prompt with the same memory free. So it is the
moment, not the power, the memory as measured from the prompt, or the keys. Box 0.4.2 on the same
board started its radio after `machine.reset()` (measured the same night), so 0.5.0 brought it:
its start is the same as 0.4.2's but loads more code before the radio. Each failed try writes
down the chip's free memory at that moment (`board_memory.py`), to tell whether that is why.

Since 0.5.1 a radio that will not start costs Bluetooth alone. Since 0.5.2 the box answers the
printer from its first moment and tries the radio from its own loop at the times below, counted
from the program's start, each
failure noted in the fault log: `status` answers `bluetooth=starting` until a try works, and
`bluetooth=not-started` after the last one failed. A fire answers the phone's output
`radio-starting` or `radio-not-started` meanwhile; the cable and the infrared light fire as usual.
"""

from bluetooth_remote import ShutterRemote
from board_clock import ms_since, now_ms
from board_memory import memory_left
from bond_store import BondStore
from fault_log import FaultLog

RADIO_STARTING = "starting"
RADIO_NOT_STARTED = "not-started"
# Milliseconds since the program started, about 1.1 s after the chip at power-up. A proposal:
# tries up to 2.6 s after the chip started failed and minutes later worked; nothing in between has
# been tried yet.
RADIO_TRIES_AT_MS = (5000, 10000, 30000)
# What a fire answers for the phone's output while the radio is not on.
REMOTE_RESULT_BY_STATE = {
    RADIO_STARTING: "radio-starting",
    RADIO_NOT_STARTED: "radio-not-started",
}


class RadioNotStarted:
    """In the remote's place while the radio is not on: the same calls, none of them sends.

    The pairing keys stay on the flash, so the radio still knows its phone once it starts, and
    `forget` still drops them.
    """

    def __init__(self, secrets_file: str, remote_name: str, state: str) -> None:
        self.bonds = BondStore(secrets_file)
        self.remote_name = remote_name
        self.state = state

    def advertise(self) -> None:
        """Nothing to advertise with."""

    def radio_state(self) -> str:
        return self.state

    def has_paired_phone(self) -> bool:
        return self.bonds.count() > 0

    def forget_phones(self) -> None:
        self.bonds.forget_all()

    def switch_off(self) -> None:
        """Nothing was switched on."""

    def send_volume_up(self) -> str:
        return REMOTE_RESULT_BY_STATE[self.state]


class RadioStart:
    """When to try the radio next, and how many tries are left. A class because the tries made
    change over the program's first seconds."""

    def __init__(self, secrets_file: str, remote_name: str, faults: FaultLog) -> None:
        self.secrets_file = secrets_file
        self.remote_name = remote_name
        self.faults = faults
        self.started_ms = now_ms()
        self.tries_made = 0

    def waiting(self) -> RadioNotStarted:
        """The stand-in from the program's start until the first try."""
        return RadioNotStarted(self.secrets_file, self.remote_name, RADIO_STARTING)

    def is_due(self) -> bool:
        if self.tries_made >= len(RADIO_TRIES_AT_MS):
            return False
        return ms_since(self.started_ms) >= RADIO_TRIES_AT_MS[self.tries_made]

    def try_now(self) -> ShutterRemote | RadioNotStarted:
        """One try: the remote with its radio on, or the stand-in, `starting` while tries are
        left and `not-started` after the last."""
        self.tries_made += 1
        try:
            return ShutterRemote(self.secrets_file, self.remote_name)
        except OSError as start_error:
            try_count = f"try {self.tries_made} of {len(RADIO_TRIES_AT_MS)}"
            place = f"starting the radio, {try_count}, {memory_left()}"
            self.faults.note(place, start_error)
        tries_left = self.tries_made < len(RADIO_TRIES_AT_MS)
        state = RADIO_STARTING if tries_left else RADIO_NOT_STARTED
        return RadioNotStarted(self.secrets_file, self.remote_name, state)
