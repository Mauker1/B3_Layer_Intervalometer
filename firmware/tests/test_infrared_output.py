# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The infrared output on a stand-in RMT unit: how the light is made, what one release sends, and
how the channel is remade for a release on another carrier (since 0.5.0)."""

from __future__ import annotations

import infrared_output
import infrared_release
import pytest
from board_stand_ins import StandInRMT

LIGHT_GPIO = 5


def channel_of(light: infrared_output.InfraredLight) -> StandInRMT:
    assert isinstance(light.channel, StandInRMT)
    return light.channel


def test_the_light_is_made_as_the_bench_made_it() -> None:
    # firmware/bench/infrared_shutter_check.py, which fired the D7000 on 2026-11-28.
    channel = channel_of(infrared_output.InfraredLight(LIGHT_GPIO))
    assert channel.channel == 0
    assert channel.settings["pin"].number == LIGHT_GPIO
    assert channel.settings["resolution_hz"] == 1000000
    assert channel.settings["idle_level"] == 0
    assert channel.settings["tx_carrier"] == (38400, 33, 1)


def test_a_nikon_release_sends_nikons_burst_once_on_the_first_channel() -> None:
    light = infrared_output.InfraredLight(LIGHT_GPIO)
    first_channel = channel_of(light)
    assert light.fire("nikon") == "ok"
    assert channel_of(light) is first_channel
    assert first_channel.sent == [infrared_release.nikon_release()]


def test_a_canon_release_remakes_the_channel_on_canons_carrier_first() -> None:
    light = infrared_output.InfraredLight(LIGHT_GPIO)
    nikon_channel = channel_of(light)
    assert light.fire("canon") == "ok"
    canon_channel = channel_of(light)
    assert nikon_channel.released
    assert nikon_channel.sent == []
    assert canon_channel.settings["tx_carrier"] == (32768, 33, 1)
    assert canon_channel.sent == [infrared_release.canon_release()]


def test_nikon_after_canon_goes_back_to_nikons_carrier() -> None:
    light = infrared_output.InfraredLight(LIGHT_GPIO)
    light.fire("canon")
    canon_channel = channel_of(light)
    light.fire("nikon")
    assert canon_channel.released
    assert channel_of(light).settings["tx_carrier"] == (38400, 33, 1)
    assert channel_of(light).sent == [infrared_release.nikon_release()]


def test_two_releases_on_one_carrier_keep_one_channel() -> None:
    light = infrared_output.InfraredLight(LIGHT_GPIO)
    light.fire("canon")
    canon_channel = channel_of(light)
    light.fire("canon")
    assert channel_of(light) is canon_channel
    assert len(canon_channel.sent) == 2


def test_a_release_not_finished_in_time_says_so() -> None:
    light = infrared_output.InfraredLight(LIGHT_GPIO)
    channel_of(light).finishes_in_time = False
    assert light.fire("nikon") == "still-sending"


def test_switching_off_releases_the_channel_in_use() -> None:
    light = infrared_output.InfraredLight(LIGHT_GPIO)
    light.fire("canon")
    light.switch_off()
    assert channel_of(light).released


def test_sony_is_three_writes_with_the_rest_of_45_ms_between(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import time

    waits: list[int] = []
    monkeypatch.setattr(time, "sleep_us", waits.append, raising=False)
    light = infrared_output.InfraredLight(LIGHT_GPIO)
    assert light.fire("sony") == "ok"
    frame = infrared_release.sony_release()
    assert channel_of(light).sent == [frame, frame, frame]
    assert waits == [45000 - sum(frame[0])] * 2
