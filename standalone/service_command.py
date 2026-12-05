# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The command that starts the service, read from the plugin's own manifest.

The manifest is the one place the service's arguments are written. Bespok3d's daemon fills in its
variables; here the installer fills them in with this install's folders, so the two installs run
the same command and a change to it is made once.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from install_layout import InstallLayout
from refusal import InstallRefusedError

PLUGIN_DIR_VARIABLE = "$BESPOK3D_PLUGINS/layer-intervalometer"
DATA_DIR_VARIABLE = "$BESPOK3D/var/lib/layer-intervalometer"


def read_manifest(manifest_file: Path) -> dict[str, Any]:
    try:
        loaded = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as failure:
        unreadable = f"The plugin's manifest could not be read: {failure}"
        raise InstallRefusedError(unreadable) from failure
    if not isinstance(loaded, dict):
        raise InstallRefusedError("The plugin's manifest is not what this installer expects.")
    return loaded


def plugin_version(manifest: dict[str, Any]) -> str:
    return str(manifest.get("version", "unknown"))


def service_command(manifest: dict[str, Any], layout: InstallLayout) -> list[str]:
    """The service's command line, every variable replaced by a folder of this install."""
    service = manifest["install"]["service"][0]
    words = [str(service["command"]), *(str(argument) for argument in service["args"])]
    placed_words = [placed_word(word, layout) for word in words]
    unknown_words = [word for word in placed_words if "$" in word]
    if unknown_words:
        raise InstallRefusedError(
            f"The manifest names {unknown_words[0]}, which this installer does not know how to "
            "place. The installer is older than the plugin."
        )
    return placed_words


def placed_word(word: str, layout: InstallLayout) -> str:
    return word.replace(PLUGIN_DIR_VARIABLE, str(layout.code_dir)).replace(
        DATA_DIR_VARIABLE, str(layout.data_dir)
    )
