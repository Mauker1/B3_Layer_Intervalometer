# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The box's radio: a Bluetooth shutter remote that a phone pairs with once, and that presses
volume-up when asked.

It holds the one connection, whether that link is encrypted, and the bond store, and it answers
the stack's events. It prints nothing: on the box, the USB serial carries the line protocol and
nothing else. What it would say goes to `note`, which does nothing here and which the bench check
overrides to print.

Moved here from the bench check of DESIGN.md check 14, with the fixes that check found: it does not
advertise again on the disconnect its own switch-off causes, and a failed advertisement is noted
instead of escaping into the stack.
"""

import time

import bluetooth  # type: ignore[import-not-found]  # MicroPython's own; the tests stand one in
from bond_store import BondStore
from line_protocol import OUTPUT_FIRED
from micropython import const  # type: ignore[import-not-found]  # the same
from shutter_remote_advertisement import (
    shutter_remote_advertisement,
    shutter_remote_scan_response,
)
from shutter_remote_services import SHUTTER_REMOTE_SERVICES
from shutter_remote_values import (
    BATTERY_LEVEL_FULL,
    HID_INFORMATION,
    NOTHING_PRESSED,
    PNP_ID_FOR_TESTING,
    PROTOCOL_MODE_REPORT,
    REPORT_MAP,
    REPORT_REFERENCE,
    VOLUME_UP_PRESSED,
)

# Event numbers and the I/O capability, from MicroPython's `bluetooth` documentation.
_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_ENCRYPTION_UPDATE = const(28)
_IRQ_GET_SECRET = const(29)
_IRQ_SET_SECRET = const(30)
# "No input, no output": the phone pairs without showing a code.
_IO_CAPABILITY_NO_INPUT_OUTPUT = const(3)

ADVERTISING_INTERVAL_US = 100000
# How long volume-up is held down before it is let go: a real key press, not a glitch.
KEY_HOLD_MS = 60

# What the radio is doing, as one word for the `status` answer of the line protocol.
RADIO_SILENT = "silent"
RADIO_ADVERTISING = "advertising"
RADIO_CONNECTED = "connected"
RADIO_ENCRYPTED = "encrypted"

# Why a press was not sent, as one word for the `fired` answer of the line protocol.
NO_PHONE = "no-phone"
LINK_NOT_ENCRYPTED = "not-encrypted"
SEND_FAILED = "send-failed"


class ShutterRemote:
    """The radio as a one-key remote. Holds the connection and whether it is safe to use."""

    def __init__(self, secrets_file: str, remote_name: str) -> None:
        self.bonds = BondStore(secrets_file)
        # What a phone lists the box as, `Layer shutter AB:CD`: told, not worked out here, so
        # the chip's address is read in one place (this_board.py).
        self.remote_name = remote_name
        self.connection: int | None = None
        self.encrypted = False
        # True from a successful advertisement until a phone connects. The stack stops
        # advertising by itself when a phone connects.
        self.advertising = False
        # Set while the radio is being switched off, so the disconnect that causes does not
        # start advertising again.
        self.stopping = False
        self.handlers = {
            _IRQ_CENTRAL_CONNECT: self.on_connect,
            _IRQ_CENTRAL_DISCONNECT: self.on_disconnect,
            _IRQ_ENCRYPTION_UPDATE: self.on_encryption_update,
            _IRQ_GET_SECRET: self.on_get_secret,
            _IRQ_SET_SECRET: self.on_set_secret,
        }
        self.radio = bluetooth.BLE()
        self.radio.irq(self.on_bluetooth_event)
        self.radio.active(True)
        self.radio.config(
            gap_name=remote_name,
            bond=True,
            le_secure=True,
            io=_IO_CAPABILITY_NO_INPUT_OUTPUT,
        )
        self.report_handle = self.register_services()

    def note(self, text: str) -> None:
        """What the remote would say. Silent on the box; the bench check prints it."""

    def register_services(self) -> int:
        """Register the services, give each value its content, return the report's handle."""
        hid_handles, battery_handles, device_handles = self.radio.gatts_register_services(
            SHUTTER_REMOTE_SERVICES
        )
        information, report_map, _control_point, report, report_reference, protocol = hid_handles
        # A value holds 20 bytes unless told otherwise, and the report map is longer.
        self.radio.gatts_set_buffer(report_map, len(REPORT_MAP))
        initial_values = (
            (information, HID_INFORMATION),
            (report_map, REPORT_MAP),
            (report, NOTHING_PRESSED),
            (report_reference, REPORT_REFERENCE),
            (protocol, PROTOCOL_MODE_REPORT),
            (battery_handles[0], BATTERY_LEVEL_FULL),
            (device_handles[0], PNP_ID_FOR_TESTING),
        )
        for handle, value in initial_values:
            self.radio.gatts_write(handle, value)
        return int(report)

    def advertise(self) -> None:
        self.radio.gap_advertise(
            ADVERTISING_INTERVAL_US,
            adv_data=shutter_remote_advertisement(),
            resp_data=shutter_remote_scan_response(self.remote_name),
        )
        self.advertising = True

    def radio_state(self) -> str:
        """One word for what the radio is doing: a phone on an encrypted link, a phone still
        pairing, advertising for one, or none of those (an advertisement that failed)."""
        if self.connection is not None:
            return RADIO_ENCRYPTED if self.encrypted else RADIO_CONNECTED
        return RADIO_ADVERTISING if self.advertising else RADIO_SILENT

    def has_paired_phone(self) -> bool:
        """Whether any pairing key is kept, so a phone that paired once can reconnect."""
        return self.bonds.count() > 0

    def forget_phones(self) -> None:
        """Drop every pairing key and the phone connected now, if any. The disconnect starts
        advertising again (`on_disconnect`). The phone keeps its own copy of the pairing and has
        to forget the box too before it can pair again."""
        self.bonds.forget_all()
        if self.connection is None:
            return
        try:
            self.radio.gap_disconnect(self.connection)
        except OSError as disconnect_error:
            self.note(f"could not drop the phone: {disconnect_error}")

    def switch_off(self) -> None:
        """Drop the phone and stop the radio, for a program that is about to end."""
        self.stopping = True
        self.radio.active(False)
        self.note("radio switched off")

    def send_volume_up(self) -> str:
        """Press and let go of volume-up. `ok`, or the one word for why nothing was sent.

        `ok` means the phone was sent the key over a paired, encrypted link. Whether its camera
        took the picture is the phone's business: nothing comes back to say so.
        """
        if self.connection is None:
            return NO_PHONE
        if not self.encrypted:
            return LINK_NOT_ENCRYPTED
        try:
            self.radio.gatts_notify(self.connection, self.report_handle, VOLUME_UP_PRESSED)
            time.sleep_ms(KEY_HOLD_MS)  # type: ignore[attr-defined]  # MicroPython's time
            self.radio.gatts_notify(self.connection, self.report_handle, NOTHING_PRESSED)
        except OSError as send_error:
            self.note(f"could not send the key: {send_error}")
            return SEND_FAILED
        return OUTPUT_FIRED

    def on_bluetooth_event(self, event: int, event_data: tuple) -> object:
        handler = self.handlers.get(event)
        if handler is None:
            self.note(f"other event {event}")
            return None
        return handler(event_data)

    def on_connect(self, event_data: tuple) -> None:
        self.connection = event_data[0]
        self.encrypted = False
        self.advertising = False
        self.note("connected")

    def on_disconnect(self, event_data: tuple) -> None:
        self.connection = None
        self.encrypted = False
        if self.stopping:
            self.note("disconnected; the radio is being switched off")
            return
        self.note("disconnected; advertising again")
        # Seen on 2026-11-17: while the stack was going down this raised OSError -30 inside the
        # event handler. It is noted here rather than escaping into the stack.
        try:
            self.advertise()
        except OSError as advertising_error:
            self.advertising = False
            self.note(f"could not advertise again: {advertising_error}")

    def on_encryption_update(self, event_data: tuple) -> None:
        _connection, encrypted, authenticated, bonded, key_size = event_data
        self.encrypted = bool(encrypted)
        # One f-string per string: MicroPython refuses two f-strings written side by side.
        link_state = f"encrypted={encrypted} authenticated={authenticated} bonded={bonded}"
        self.note(f"encryption: {link_state} key_size={key_size}")

    def on_get_secret(self, event_data: tuple) -> bytes | None:
        # The data points into the stack's own buffer and is gone after this call: copy it.
        secret_kind, index, secret_key = event_data
        key_copy = None if secret_key is None else bytes(secret_key)
        return self.bonds.stored_secret(secret_kind, index, key_copy)

    def on_set_secret(self, event_data: tuple) -> bool:
        secret_kind, secret_key, value = event_data
        value_copy = None if value is None else bytes(value)
        what_happened = "forgotten" if value is None else "stored"
        self.note(f"pairing key {what_happened} (kind {secret_kind})")
        return self.bonds.store_secret(secret_kind, bytes(secret_key), value_copy)
