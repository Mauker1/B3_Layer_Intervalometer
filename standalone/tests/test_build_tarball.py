# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The tarball carries the plugin's own files and the installer, and nothing else."""

from __future__ import annotations

import json
import tarfile
from pathlib import Path

from printer_stand_ins import REPO_ROOT

from build_tarball import build_standalone_tarball

VERSION = json.loads((REPO_ROOT / "plugin" / "manifest.json").read_text())["version"]
TOP_FOLDER = f"layer-intervalometer-{VERSION}-standalone"


def test_the_tarball_is_named_for_the_plugin_version_and_holds_one_folder(tmp_path: Path) -> None:
    tarball = build_standalone_tarball(REPO_ROOT, tmp_path)

    assert tarball.name == f"{TOP_FOLDER}.tar.gz"
    with tarfile.open(tarball) as archive:
        names = archive.getnames()
    assert all(name == TOP_FOLDER or name.startswith(f"{TOP_FOLDER}/") for name in names)
    assert f"{TOP_FOLDER}/manifest.json" in names
    assert f"{TOP_FOLDER}/files/bin/layer-intervalometer.py" in names
    assert f"{TOP_FOLDER}/standalone/install.py" in names
    assert f"{TOP_FOLDER}/standalone/templates/u1-boot-script.sh" in names


def test_no_cache_no_test_and_no_build_script_go_to_a_printer(tmp_path: Path) -> None:
    with tarfile.open(build_standalone_tarball(REPO_ROOT, tmp_path)) as archive:
        members = archive.getmembers()

    names = [member.name for member in members]
    assert not [name for name in names if "__pycache__" in name or "/tests" in name]
    assert f"{TOP_FOLDER}/standalone/build_tarball.py" not in names
    assert {(member.uid, member.gid) for member in members} == {(0, 0)}
