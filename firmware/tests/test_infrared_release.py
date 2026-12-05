# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Nikon's release as the light's parts: what the bench sent and the D7000 answered (check 13)."""

from __future__ import annotations

import infrared_release
from board_stand_ins import StandInRMT

BURST = [2000, 28000, 400, 1580, 400, 3580, 400]
LIGHT_PATTERN = [1, 0, 1, 0, 1, 0, 1]


def test_the_release_is_the_burst_the_gap_in_two_halves_and_the_burst_again() -> None:
    durations, levels = infrared_release.nikon_release()
    assert durations == BURST + [31600, 31600] + BURST
    assert levels == LIGHT_PATTERN + [0, 0] + LIGHT_PATTERN


def test_no_part_is_longer_than_the_rmt_unit_can_count() -> None:
    durations, _levels = infrared_release.nikon_release()
    assert max(durations) <= infrared_release.LONGEST_PART_TICKS == StandInRMT.PULSE_MAX


def test_the_light_starts_and_ends_on_so_the_idle_level_ends_it() -> None:
    _durations, levels = infrared_release.nikon_release()
    assert levels[0] == infrared_release.LIGHT_ON
    assert levels[-1] == infrared_release.LIGHT_ON


def test_the_whole_release_takes_about_136_ms() -> None:
    durations, _levels = infrared_release.nikon_release()
    assert sum(durations) == 2 * sum(BURST) + 63200 == 135920


def test_canons_release_is_two_bursts_of_16_cycles_7_82_ms_apart() -> None:
    durations, levels = infrared_release.canon_release()
    assert levels == [1, 0, 1]
    burst, gap, second_burst = durations
    assert burst == second_burst == 488
    # 16 cycles of 32768 Hz is 488.3 us; the bursts' starts are 7.82 ms apart ("release now").
    assert round(16 * 1000000 / infrared_release.CANON_CARRIER_HZ) == burst
    assert burst + gap == 7820


def test_every_code_the_box_names_has_a_release_and_a_carrier() -> None:
    import board_table

    assert set(infrared_release.RELEASES) == set(board_table.INFRARED_CODES)
    assert set(infrared_release.CARRIERS_HZ) == set(board_table.INFRARED_CODES)
    assert infrared_release.CARRIERS_HZ == {
        "nikon": 38400,
        "canon": 32768,
        "pentax": 38000,
        "sony": 40000,
    }


def test_no_part_of_any_release_is_longer_than_the_rmt_unit_can_count() -> None:
    for release in infrared_release.RELEASES.values():
        durations, levels = release()
        assert max(durations) <= infrared_release.LONGEST_PART_TICKS
        assert len(durations) == len(levels)
        assert levels[0] == levels[-1] == infrared_release.LIGHT_ON


def test_pentaxs_release_is_a_13_ms_lead_then_seven_1_ms_pulses() -> None:
    durations, levels = infrared_release.pentax_release()
    assert durations == [13000, 3000] + [1000, 1000] * 6 + [1000]
    assert levels == [1, 0] * 7 + [1]


def test_sonys_frame_is_the_header_then_b4b8f_bit_by_bit() -> None:
    durations, levels = infrared_release.sony_release()
    assert durations[:2] == [2400, 600]
    lights = durations[2::2]
    spaces = durations[3::2]
    bits = "".join("1" if light == 1200 else "0" for light in lights)
    assert bits == "10110100101110001111"
    assert int(bits, 2) == 0xB4B8F
    assert set(lights) == {600, 1200}
    assert spaces == [600] * 19
    assert levels == [1, 0] * 20 + [1]


def test_sony_is_sent_as_three_frames_45_ms_apart_each_fitting_the_channel() -> None:
    frames, start_to_start_us = infrared_release.FRAMES_BY_CODE["sony"]
    durations, _levels = infrared_release.sony_release()
    assert (frames, start_to_start_us) == (3, 45000)
    assert sum(durations) < start_to_start_us
    # 48 symbols of two parts each on the C3: every write must fit in one channel's memory.
    for release in infrared_release.RELEASES.values():
        assert len(release()[0]) <= 96
