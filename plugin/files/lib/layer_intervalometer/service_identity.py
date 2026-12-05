# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The service's name, and its version as the manifest states it."""

from __future__ import annotations

import json
from pathlib import Path

SERVICE_NAME = "layer-intervalometer"

# Four levels up is the plugin root, in this repo and on the printer alike:
# <plugin>/files/lib/layer_intervalometer/service_identity.py
MANIFEST_PATH = Path(__file__).resolve().parents[3] / "manifest.json"


def version_in(manifest_path: Path) -> str:
    """The plugin's version, or "unknown" when the manifest is not where it should be.

    Read rather than copied. The manifest is the release contract, so a second copy here would
    be a second thing to remember at a moment nobody is thinking about it, and it is the copy
    that gets forgotten: nothing breaks when it goes stale, it just starts lying quietly.

    It takes a path so the missing case can be tested. A service running from outside its plugin
    tree should say it does not know rather than invent a number: a wrong version in a bug report
    costs more than a missing one.
    """
    try:
        return str(json.loads(manifest_path.read_text(encoding="utf-8"))["version"])
    except (OSError, ValueError, KeyError, TypeError):
        return "unknown"


SERVICE_VERSION = version_in(MANIFEST_PATH)
