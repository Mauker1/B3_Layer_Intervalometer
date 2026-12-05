# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The pairing keys the box and its phones agree on, kept in a file on the box's own flash.

The Bluetooth stack hands a key over to be kept, and asks for it back later: by its kind and its
own key, or, with no key, by its position among the keys of one kind. Keeping them in a file is
what lets a phone that paired once reconnect after the box was unplugged, without pairing again.
That is the bond.

The keys are filed as JSON, each under its kind and its key in hexadecimal. They are the box's
and its phones' own; the file never leaves the box.

Moved here from the bench check of DESIGN.md check 14, where it kept the bonds of an Android
phone and an iPhone across restarts of an ESP32-S3 (measured, 2026-11-17). Copying the stack's
own buffers before handing them in here is the radio code's job.

This file runs on MicroPython. It imports `binascii` and `json`, which that bench check used on
the board.
"""

import binascii
import json


def secret_name(secret_kind: int, secret_key: bytes) -> str:
    """How a key is filed: its kind, then its own key, as text that JSON can hold."""
    return f"{secret_kind}:{binascii.hexlify(secret_key).decode()}"


class BondStore:
    """The keys, in memory and in their file. Every change is written to the file at once."""

    def __init__(self, file_name: str) -> None:
        self.file_name = file_name
        self.secrets = self.read_file()

    def read_file(self) -> dict[str, str]:
        """The keys in the file; none when there is no file, or it holds anything else."""
        try:
            with open(self.file_name) as secrets_file:
                stored = json.load(secrets_file)
        except (OSError, ValueError):
            return {}
        if not isinstance(stored, dict):
            return {}
        return stored

    def write_file(self) -> None:
        with open(self.file_name, "w") as secrets_file:
            json.dump(self.secrets, secrets_file)

    def count(self) -> int:
        return len(self.secrets)

    def forget_all(self) -> None:
        """Drop every key, in memory and in the file: no phone is paired any more."""
        self.secrets = {}
        self.write_file()

    def stored_secret(self, secret_kind: int, index: int, secret_key: bytes | None) -> bytes | None:
        """A key by kind and key, or, with no key, the index'th key of that kind."""
        if secret_key is None:
            return self.secret_at_index(secret_kind, index)
        hex_value = self.secrets.get(secret_name(secret_kind, secret_key))
        return None if hex_value is None else binascii.unhexlify(hex_value)

    def secret_at_index(self, secret_kind: int, index: int) -> bytes | None:
        prefix = f"{secret_kind}:"
        names_of_kind = sorted(name for name in self.secrets if name.startswith(prefix))
        if index >= len(names_of_kind):
            return None
        return binascii.unhexlify(self.secrets[names_of_kind[index]])

    def store_secret(self, secret_kind: int, secret_key: bytes, value: bytes | None) -> bool:
        """File a key, or forget it when the value is None. The stack expects True back."""
        name = secret_name(secret_kind, secret_key)
        if value is None:
            self.secrets.pop(name, None)
        else:
            self.secrets[name] = binascii.hexlify(value).decode()
        self.write_file()
        return True
