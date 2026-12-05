# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The settings store: changes kept in a file and read back, and a file that cannot be used."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from layer_intervalometer.request_body import BadRequestError
from layer_intervalometer.settings import IntervalometerSettings
from layer_intervalometer.settings_store import SettingsStore


def test_with_no_file_the_settings_live_in_memory() -> None:
    store = SettingsStore(None)
    store.change({"take_pictures": True})
    assert store.current().take_pictures is True
    assert store.report()["kept_in_a_file"] is False
    assert store.report()["problem"] is None


def test_a_change_survives_a_restart(tmp_path: Path) -> None:
    settings_file = tmp_path / "var" / "lib" / "layer-intervalometer" / "settings.json"
    SettingsStore(settings_file).change({"take_pictures": True, "every_n_layers": 4})
    restarted = SettingsStore(settings_file)
    assert restarted.current().take_pictures is True
    assert restarted.current().every_n_layers == 4


def test_the_file_holds_every_setting_by_name(tmp_path: Path) -> None:
    settings_file = tmp_path / "settings.json"
    SettingsStore(settings_file).change({"minimum_gap_s": 5})
    saved = json.loads(settings_file.read_text(encoding="utf-8"))
    assert saved == {**IntervalometerSettings().as_report(), "minimum_gap_s": 5.0}


def test_no_file_yet_means_the_defaults_and_no_problem(tmp_path: Path) -> None:
    # The update from 0.0.6, which never wrote one: pictures start off.
    store = SettingsStore(tmp_path / "settings.json")
    assert store.current() == IntervalometerSettings()
    assert store.report()["problem"] is None


def test_a_damaged_file_means_the_defaults_and_says_why(tmp_path: Path) -> None:
    settings_file = tmp_path / "settings.json"
    settings_file.write_text("[1, 2, 3]", encoding="utf-8")
    store = SettingsStore(settings_file)
    assert store.current() == IntervalometerSettings()
    problem = store.report()["problem"]
    assert problem is not None
    assert "does not hold a JSON object" in problem


def test_a_refused_change_leaves_the_settings_and_the_file_alone(tmp_path: Path) -> None:
    settings_file = tmp_path / "settings.json"
    store = SettingsStore(settings_file)
    store.change({"take_pictures": True})
    before = settings_file.read_text(encoding="utf-8")
    with pytest.raises(BadRequestError):
        store.change({"every_n_layers": -3})
    assert store.current().take_pictures is True
    assert settings_file.read_text(encoding="utf-8") == before


def test_a_change_that_cannot_be_saved_is_applied_and_reported(tmp_path: Path) -> None:
    in_the_way = tmp_path / "a-file-not-a-directory"
    in_the_way.write_text("", encoding="utf-8")
    store = SettingsStore(in_the_way / "settings.json")
    store.change({"take_pictures": True})
    assert store.current().take_pictures is True
    problem = store.report()["problem"]
    assert problem is not None
    assert "could not be written" in problem
