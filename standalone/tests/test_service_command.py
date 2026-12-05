# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The service's command comes from the plugin's own manifest, with this install's folders."""

from __future__ import annotations

import copy

import pytest
from printer_stand_ins import REPO_ROOT

from install_layout import u1_layout
from refusal import InstallRefusedError
from service_command import read_manifest, service_command

MANIFEST = read_manifest(REPO_ROOT / "plugin" / "manifest.json")


def test_every_variable_of_the_real_manifest_is_placed() -> None:
    words = service_command(MANIFEST, u1_layout())

    assert words[0] == "/usr/bin/python3"
    assert "/userdata/layer-intervalometer/files/bin/layer-intervalometer.py" in words
    assert "/userdata/layer-intervalometer/var/settings.json" in words
    assert "/userdata/layer-intervalometer/var/shots.json" in words
    assert not any("$" in word for word in words)


def test_a_variable_the_installer_does_not_know_is_refused() -> None:
    newer_manifest = copy.deepcopy(MANIFEST)
    newer_manifest["install"]["service"][0]["args"].append("$BESPOK3D_SOMETHING_NEW/file")

    with pytest.raises(InstallRefusedError, match="does not know how to place"):
        service_command(newer_manifest, u1_layout())
