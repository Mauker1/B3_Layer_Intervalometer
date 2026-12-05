# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The bond store: keys filed, found, forgotten, and still there after a restart."""

from __future__ import annotations

from pathlib import Path

import bond_store

# Kinds as the stack numbered them on the S3: 10 for the box's own key, 1 and 2 for a phone's.
BOX_OWN_KIND, PHONE_KIND, OTHER_PHONE_KIND = 10, 1, 2


def store_in(tmp_path: Path) -> bond_store.BondStore:
    return bond_store.BondStore(str(tmp_path / "bluetooth_secrets.json"))


def test_a_new_box_has_no_keys(tmp_path: Path) -> None:
    assert store_in(tmp_path).count() == 0


def test_a_key_is_found_again_by_its_kind_and_key(tmp_path: Path) -> None:
    store = store_in(tmp_path)
    assert store.store_secret(PHONE_KIND, b"\xaa\xbb", b"\x01\x02") is True
    assert store.stored_secret(PHONE_KIND, 0, b"\xaa\xbb") == b"\x01\x02"
    assert store.stored_secret(OTHER_PHONE_KIND, 0, b"\xaa\xbb") is None


def test_with_no_key_the_stack_gets_the_keys_of_one_kind_by_position(tmp_path: Path) -> None:
    store = store_in(tmp_path)
    store.store_secret(PHONE_KIND, b"\x02", b"\x22")
    store.store_secret(PHONE_KIND, b"\x01", b"\x11")
    store.store_secret(OTHER_PHONE_KIND, b"\x03", b"\x33")
    found = [store.stored_secret(PHONE_KIND, index, None) for index in range(3)]
    assert found == [b"\x11", b"\x22", None]


def test_kind_one_is_not_mistaken_for_kind_ten(tmp_path: Path) -> None:
    # Both exist on a bonded box, and "10:" starts with the same digit as "1:".
    store = store_in(tmp_path)
    store.store_secret(BOX_OWN_KIND, b"\x01", b"\xbb")
    assert store.stored_secret(PHONE_KIND, 0, None) is None


def test_a_key_given_none_is_forgotten(tmp_path: Path) -> None:
    store = store_in(tmp_path)
    store.store_secret(PHONE_KIND, b"\x01", b"\x11")
    assert store.store_secret(PHONE_KIND, b"\x01", None) is True
    assert store.count() == 0
    assert store_in(tmp_path).count() == 0


def test_forgetting_all_empties_the_file_too(tmp_path: Path) -> None:
    store = bond_store.BondStore(str(tmp_path / "bonds.json"))
    store.store_secret(1, b"\xaa", b"\x01")
    store.store_secret(2, b"\xbb", b"\x02")
    store.forget_all()
    assert store.count() == 0
    assert bond_store.BondStore(str(tmp_path / "bonds.json")).count() == 0


def test_the_keys_survive_a_restart(tmp_path: Path) -> None:
    store_in(tmp_path).store_secret(PHONE_KIND, b"\xaa", b"\x01\x02\x03")
    assert store_in(tmp_path).stored_secret(PHONE_KIND, 0, b"\xaa") == b"\x01\x02\x03"


def test_a_damaged_file_means_no_keys_rather_than_a_box_that_does_not_start(
    tmp_path: Path,
) -> None:
    secrets_file = tmp_path / "bluetooth_secrets.json"
    for damaged in ("{not json", "[1, 2]", ""):
        secrets_file.write_text(damaged, encoding="utf-8")
        assert bond_store.BondStore(str(secrets_file)).count() == 0
