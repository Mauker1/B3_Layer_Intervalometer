# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The promises that only fail after an install, and the one the plugin and the companion share."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import layer_intervalometer_usb
from layer_intervalometer_usb.line_server import SOCKET_PATH

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PACKAGE_ROOT.parent
MANIFEST: dict[str, Any] = json.loads((PACKAGE_ROOT / "manifest.json").read_text(encoding="utf-8"))
SERVICE: dict[str, Any] = MANIFEST["install"]["service"][0]
INSTALLED_PREFIX = "$BESPOK3D_PLUGINS/layer-intervalometer-usb/"
PLUGIN_SOCKET_SOURCE = (
    REPO_ROOT / "plugin" / "files" / "lib" / "layer_intervalometer" / "socket_line.py"
)

UNSHIPPABLE_NAMES = frozenset({"__pycache__", ".DS_Store", ".mypy_cache", ".ruff_cache"})
UNSHIPPABLE_SUFFIXES = frozenset({".pyc", ".pyo", ".orig", ".rej"})


def test_the_names_agree_everywhere_the_daemon_reads_one() -> None:
    assert MANIFEST["name"] == layer_intervalometer_usb.SERVICE_NAME
    assert SERVICE["name"] == layer_intervalometer_usb.SERVICE_NAME


def test_the_service_reports_the_manifest_version() -> None:
    assert MANIFEST["version"] == layer_intervalometer_usb.SERVICE_VERSION


def test_a_missing_manifest_reads_as_unknown(tmp_path: Path) -> None:
    assert layer_intervalometer_usb.version_in(tmp_path / "nothing-here.json") == "unknown"


def test_every_version_has_its_changelog_entry() -> None:
    changelog = (PACKAGE_ROOT / MANIFEST["changelog"]).read_text(encoding="utf-8")
    assert f"## {MANIFEST['version']}" in changelog


def test_the_publisher_and_integrity_list_are_left_for_the_builder() -> None:
    assert MANIFEST["publisher"] == "PLACEHOLDER"
    assert MANIFEST["files"] == []


def test_the_service_runs_on_its_own_venv_and_its_entry_point_exists() -> None:
    assert SERVICE["command"] == "$PLUGIN_VENV/bin/python3"
    script = SERVICE["args"][-1]
    assert script.startswith(INSTALLED_PREFIX)
    assert (PACKAGE_ROOT / script[len(INSTALLED_PREFIX) :]).is_file()


def test_the_only_dependency_is_gphoto2_pinned_exactly() -> None:
    requirement_lines = [
        line.strip()
        for line in (PACKAGE_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    assert requirement_lines == ["gphoto2==2.6.4"]


def test_nothing_restarts_klipper_moonraker_or_the_web_server() -> None:
    assert MANIFEST["install"]["restart"] == []


def test_the_socket_is_the_one_the_plugin_looks_for() -> None:
    # Two constants, one in each package, because neither imports the other: this is the drift
    # test that keeps them one value.
    plugin_constant = re.search(
        r'^COMPANION_SOCKET_PATH = "([^"]+)"$',
        PLUGIN_SOCKET_SOURCE.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert plugin_constant is not None
    assert plugin_constant.group(1) == SOCKET_PATH


def test_nothing_that_should_not_ship_is_under_files() -> None:
    strays = sorted(
        str(path.relative_to(PACKAGE_ROOT))
        for path in (PACKAGE_ROOT / "files").rglob("*")
        if path.name in UNSHIPPABLE_NAMES or path.suffix in UNSHIPPABLE_SUFFIXES
    )
    assert strays == []
