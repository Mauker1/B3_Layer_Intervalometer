# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The box's radio, against the stand-in radio of `board_stand_ins.py`.

What these prove is the box's own logic around the radio: when it sends, what it answers, what it
does on a disconnect and on a switch-off. That the real radio behaves like the stand-in is what
check 14 of DESIGN.md measured on the ESP32-S3, and what it will measure on every new board.
"""

from __future__ import annotations

import time
from pathlib import Path

import bluetooth_remote
import pytest
import shutter_remote_advertisement
import shutter_remote_values
from board_stand_ins import StandInRadio

PHONE_CONNECTION = 7
REMOTE_NAME = "Layer shutter AB:CD"
CONNECT, DISCONNECT, ENCRYPTION_UPDATE, GET_SECRET, SET_SECRET = 1, 2, 28, 29, 30
STACK_BUFFER = memoryview(b"\x00" * 6)


@pytest.fixture
def remote(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> bluetooth_remote.ShutterRemote:
    # MicroPython's time has sleep_ms; this Python's does not.
    monkeypatch.setattr(time, "sleep_ms", lambda duration_ms: None, raising=False)
    return bluetooth_remote.ShutterRemote(str(tmp_path / "bluetooth_secrets.json"), REMOTE_NAME)


def radio_of(remote: bluetooth_remote.ShutterRemote) -> StandInRadio:
    radio = remote.radio
    assert isinstance(radio, StandInRadio)
    return radio


def connect_paired_phone(remote: bluetooth_remote.ShutterRemote) -> None:
    remote.on_bluetooth_event(CONNECT, (PHONE_CONNECTION, 0, STACK_BUFFER))
    radio_of(remote).connected_handle = PHONE_CONNECTION
    remote.on_bluetooth_event(ENCRYPTION_UPDATE, (PHONE_CONNECTION, 1, 0, 1, 16))


def calls_named(remote: bluetooth_remote.ShutterRemote, call_name: str) -> list[tuple[object, ...]]:
    return [call for call in radio_of(remote).calls if call[0] == call_name]


def test_the_report_map_gets_room_before_it_is_written(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    # A value holds 20 bytes unless told otherwise; the report map is 27.
    calls = radio_of(remote).calls
    report_map = shutter_remote_values.REPORT_MAP
    buffer_index = next(index for index, call in enumerate(calls) if call[0] == "set_buffer")
    _, map_handle, buffer_length = calls[buffer_index]
    assert buffer_length == len(report_map)
    assert buffer_index < calls.index(("write", map_handle, report_map))


def test_the_report_and_its_reference_go_to_their_own_handles(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    writes = {call[1]: call[2] for call in calls_named(remote, "write")}
    assert writes[remote.report_handle] == shutter_remote_values.NOTHING_PRESSED
    assert writes[remote.report_handle + 1] == shutter_remote_values.REPORT_REFERENCE


def test_it_pairs_without_a_code_and_keeps_the_bond(remote: bluetooth_remote.ShutterRemote) -> None:
    settings = calls_named(remote, "config")[0][1]
    assert settings == {"gap_name": REMOTE_NAME, "bond": True, "le_secure": True, "io": 3}


def test_every_advertisement_carries_the_whole_name_in_its_scan_response(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    remote.advertise()
    _, _, advertisement, scan_response = calls_named(remote, "advertise")[0]
    assert advertisement == shutter_remote_advertisement.shutter_remote_advertisement()
    assert scan_response == shutter_remote_advertisement.shutter_remote_scan_response(REMOTE_NAME)


def test_nothing_is_sent_with_no_phone(remote: bluetooth_remote.ShutterRemote) -> None:
    assert remote.send_volume_up() == bluetooth_remote.NO_PHONE
    assert calls_named(remote, "notify") == []


def test_nothing_is_sent_before_the_link_is_encrypted(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    remote.on_bluetooth_event(CONNECT, (PHONE_CONNECTION, 0, STACK_BUFFER))
    assert remote.send_volume_up() == bluetooth_remote.LINK_NOT_ENCRYPTED
    assert calls_named(remote, "notify") == []


def test_a_press_is_the_key_down_then_up(remote: bluetooth_remote.ShutterRemote) -> None:
    connect_paired_phone(remote)
    assert remote.send_volume_up() == "ok"
    assert calls_named(remote, "notify") == [
        ("notify", PHONE_CONNECTION, remote.report_handle, b"\x01"),
        ("notify", PHONE_CONNECTION, remote.report_handle, b"\x00"),
    ]


def test_a_send_the_radio_refuses_is_reported_not_raised(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    connect_paired_phone(remote)
    radio_of(remote).notify_error = OSError(-1)
    assert remote.send_volume_up() == bluetooth_remote.SEND_FAILED


def test_a_dropped_phone_is_followed_by_advertising_again(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    remote.advertise()
    connect_paired_phone(remote)
    remote.on_bluetooth_event(DISCONNECT, (PHONE_CONNECTION, 0, STACK_BUFFER))
    adverts = calls_named(remote, "advertise")
    assert len(adverts) == 2
    assert adverts[-1][2] == shutter_remote_advertisement.shutter_remote_advertisement()
    assert adverts[-1][3] == shutter_remote_advertisement.shutter_remote_scan_response(REMOTE_NAME)
    assert remote.send_volume_up() == bluetooth_remote.NO_PHONE


def test_advertising_that_fails_in_the_handler_does_not_escape(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    # Seen on the S3: the stack going down under the handler, OSError -30.
    radio_of(remote).switched_on = False
    remote.on_bluetooth_event(DISCONNECT, (PHONE_CONNECTION, 0, STACK_BUFFER))


def test_switching_off_drops_the_phone_without_advertising_again(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    connect_paired_phone(remote)
    remote.switch_off()
    assert calls_named(remote, "active")[-1] == ("active", False)
    assert calls_named(remote, "advertise") == []


def test_pairing_keys_are_copied_out_of_the_stack_and_kept(
    remote: bluetooth_remote.ShutterRemote, tmp_path: Path
) -> None:
    stack_key = memoryview(bytearray(b"\xaa\xbb"))
    assert remote.on_bluetooth_event(SET_SECRET, (1, stack_key, memoryview(b"\x01\x02"))) is True
    stack_key[0] = 0  # the stack reuses its buffer as soon as the handler returns
    assert remote.on_bluetooth_event(GET_SECRET, (1, 0, memoryview(b"\xaa\xbb"))) == b"\x01\x02"
    assert remote.on_bluetooth_event(GET_SECRET, (1, 0, None)) == b"\x01\x02"


def test_an_event_it_does_not_handle_is_answered_with_none(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    mtu_exchanged = 21
    assert remote.on_bluetooth_event(mtu_exchanged, (PHONE_CONNECTION, 247)) is None


def test_the_radio_says_what_it_is_doing_as_a_phone_comes_and_goes(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    assert remote.radio_state() == "silent"
    remote.advertise()
    assert remote.radio_state() == "advertising"
    remote.on_bluetooth_event(CONNECT, (PHONE_CONNECTION, 0, STACK_BUFFER))
    radio_of(remote).connected_handle = PHONE_CONNECTION
    assert remote.radio_state() == "connected"
    remote.on_bluetooth_event(ENCRYPTION_UPDATE, (PHONE_CONNECTION, 1, 0, 1, 16))
    assert remote.radio_state() == "encrypted"
    remote.on_bluetooth_event(DISCONNECT, (PHONE_CONNECTION, 0, STACK_BUFFER))
    assert remote.radio_state() == "advertising"


def test_an_advertisement_that_failed_is_reported_as_silent(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    remote.advertise()
    radio_of(remote).switched_on = False
    remote.on_bluetooth_event(DISCONNECT, (PHONE_CONNECTION, 0, STACK_BUFFER))
    assert remote.radio_state() == "silent"


def test_forgetting_drops_every_key_and_the_phone_connected_now(
    remote: bluetooth_remote.ShutterRemote, tmp_path: Path
) -> None:
    remote.advertise()
    remote.on_bluetooth_event(SET_SECRET, (1, memoryview(b"\xaa"), memoryview(b"\x01")))
    connect_paired_phone(remote)
    assert remote.has_paired_phone()
    remote.forget_phones()
    assert not remote.has_paired_phone()
    assert calls_named(remote, "disconnect") == [("disconnect", PHONE_CONNECTION)]
    assert remote.radio_state() == "advertising"
    reread = bluetooth_remote.ShutterRemote(str(tmp_path / "bluetooth_secrets.json"), REMOTE_NAME)
    assert not reread.has_paired_phone()


def test_forgetting_with_no_phone_connected_disconnects_nothing(
    remote: bluetooth_remote.ShutterRemote,
) -> None:
    remote.forget_phones()
    assert calls_named(remote, "disconnect") == []
