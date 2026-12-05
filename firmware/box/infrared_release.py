# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The infrared remote releases the light can send, as the light's on and off times and the
carrier each is sent on (DESIGN.md check 13): Nikon's, Canon's, Pentax's and Sony's.

**Nikon (measured).** The burst is the one two hobbyists captured from Nikon's ML-L3 and a clone of
it (`hardware/nikon-d7000.md`), sent twice with its gap, on a 38.4 kHz carrier. Our light sent it
on the bench on 2026-11-28, the receiver read it back within a few percent, and the D7000 fired
from it up to 3.8 m (measured, `firmware/bench/infrared_shutter_check.py`).

**Canon (read, not yet tried on a camera; since 0.5.0).** Canon's RC-1 sends two bursts of 16
cycles of a watch crystal's 32768 Hz; the time between the bursts' starts picks the mode, about
7.8 ms for "release now" and about 5.9 ms for "release in 2 s" (reverse-engineered by hobbyists:
doc-diy.net's RC-1 page, and r6500's MSP430 trigger, which measured 7.82 ms and 5.86 ms). Only
"release now" is sent. The duty is Nikon's, the one our light was measured with. Many Canon
bodies have no infrared receiver at all (the 1000D among them, by Canon's own support page).

**Pentax (read, not yet tried on a camera; since 0.5.0).** 13 ms of the light, 3 ms off, then
seven pulses of 1 ms each with 1 ms between, on 38 kHz: the same in two captures made apart,
one with an oscilloscope on a Pentax remote (pentaxuser.com forum, 2004), one through a receiver
into a sound card (an Instructables time-lapse remote).

**Sony (read, not yet tried on a camera; since 0.5.0).** Sony's remote protocol on 40 kHz: 2.4 ms
on and 0.6 ms off to start, then each bit as 1.2 ms on for a one or 0.6 ms on for a zero, each
followed by 0.6 ms off; a frame repeated three times, 45 ms from start to start (Ken Shirriff's
righto.com, picprojects.org.uk). The shutter's 20 bits, `B4B8F` in the order sent, are from a
sketch that fired a Sony A230 (Arduino Playground, "SonyShutterIR"), whose own timings were
adjusted to that camera; the standard timings are used here.

The repo copies no other project's code or tables for these (his call, 2026-12-02): a timing is
a fact, taken from where it was measured, and compared with others only as a fact.

Each part is given with the light's level for it, the form the RMT unit's `write_pulses` takes,
so Nikon's 63 ms gap can be two parts of the light off in a row: the unit counts one part in at
most `RMT.PULSE_MAX` ticks, 32767 on the C3 (measured, 2026-11-28), and at a tick per microsecond
the gap is longer than that.

This file runs on MicroPython, so it imports nothing (see `line_protocol.py`). Its codes are
named as `board_table.INFRARED_CODES` names them; a test holds the two to each other.
"""

TICKS_PER_SECOND = 1000000
CARRIER_DUTY_PERCENT = 33
LIGHT_ON = 1
LIGHT_OFF = 0
LONGEST_PART_TICKS = 32767

NIKON_CARRIER_HZ = 38400
# Light on, off, on, off, on, off, on, in microseconds; then the gap, and the same burst again.
NIKON_BURST_US = (2000, 28000, 400, 1580, 400, 3580, 400)
NIKON_REPEAT_GAP_US = 63200

CANON_CARRIER_HZ = 32768
# 16 cycles of the carrier, then the light off until the second burst starts 7.82 ms after the
# first: "release now".
CANON_BURST_US = 488
CANON_RELEASE_NOW_START_TO_START_US = 7820


def nikon_release() -> tuple[list[int], list[int]]:
    """The durations and the light's level for each: the burst, the gap in two halves, the burst."""
    burst_levels = [
        LIGHT_ON if index % 2 == 0 else LIGHT_OFF for index in range(len(NIKON_BURST_US))
    ]
    first_half_of_gap = NIKON_REPEAT_GAP_US // 2
    gap = [first_half_of_gap, NIKON_REPEAT_GAP_US - first_half_of_gap]
    durations = list(NIKON_BURST_US) + gap + list(NIKON_BURST_US)
    levels = burst_levels + [LIGHT_OFF, LIGHT_OFF] + burst_levels
    return durations, levels


def canon_release() -> tuple[list[int], list[int]]:
    """The first burst, the light off until the second burst's start, the second burst."""
    gap = CANON_RELEASE_NOW_START_TO_START_US - CANON_BURST_US
    return [CANON_BURST_US, gap, CANON_BURST_US], [LIGHT_ON, LIGHT_OFF, LIGHT_ON]


PENTAX_CARRIER_HZ = 38000
PENTAX_LEAD_US = (13000, 3000)
PENTAX_PULSE_US = 1000
PENTAX_PULSES = 7

SONY_CARRIER_HZ = 40000
SONY_HEADER_US = 2400
SONY_ONE_US = 1200
SONY_ZERO_US = 600
SONY_SPACE_US = 600
SONY_FRAME_START_TO_START_US = 45000
SONY_FRAMES = 3
SONY_SHUTTER_BITS = "10110100101110001111"


def pentax_release() -> tuple[list[int], list[int]]:
    """The 13 ms lead and its 3 ms gap, then seven 1 ms pulses 1 ms apart."""
    durations = list(PENTAX_LEAD_US)
    for _ in range(PENTAX_PULSES - 1):
        durations.extend([PENTAX_PULSE_US, PENTAX_PULSE_US])
    durations.append(PENTAX_PULSE_US)
    return durations, alternating_levels(len(durations))


def sony_release() -> tuple[list[int], list[int]]:
    """One frame: the header and each bit's light then its space, the last space left off. It is
    sent three times, 45 ms from start to start (`FRAMES_BY_CODE`)."""
    durations = [SONY_HEADER_US, SONY_SPACE_US]
    for bit in SONY_SHUTTER_BITS:
        durations.extend([SONY_ONE_US if bit == "1" else SONY_ZERO_US, SONY_SPACE_US])
    durations = durations[:-1]
    return durations, alternating_levels(len(durations))


def alternating_levels(parts: int) -> list[int]:
    return [LIGHT_ON if index % 2 == 0 else LIGHT_OFF for index in range(parts)]


# Each code's release and the carrier it is sent on, by the code's name.
RELEASES = {
    "nikon": nikon_release,
    "canon": canon_release,
    "pentax": pentax_release,
    "sony": sony_release,
}
# A release sent as frames, each its own write to the light, and the time from one frame's start to
# the next: (frames, microseconds). A code not listed is one write. Sony's three frames in one
# write would be 125 parts, past the 48 symbols (96 parts) an RMT channel holds on the C3
# (Espressif's figure for the chip, not checked on the board); one frame is 41.
FRAMES_BY_CODE = {"sony": (SONY_FRAMES, SONY_FRAME_START_TO_START_US)}
CARRIERS_HZ = {
    "nikon": NIKON_CARRIER_HZ,
    "canon": CANON_CARRIER_HZ,
    "pentax": PENTAX_CARRIER_HZ,
    "sony": SONY_CARRIER_HZ,
}
