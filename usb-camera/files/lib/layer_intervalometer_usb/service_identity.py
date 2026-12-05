# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The service's name, and its version as the manifest states it."""

from __future__ import annotations

import json
from pathlib import Path

SERVICE_NAME = "layer-intervalometer-usb"

# Four levels up is the package root, in this repo and on the printer alike:
# <package>/files/lib/layer_intervalometer_usb/service_identity.py
MANIFEST_PATH = Path(__file__).resolve().parents[3] / "manifest.json"


def version_in(manifest_path: Path) -> str:
    """The package's version, or "unknown" when the manifest is not where it should be."""
    try:
        return str(json.loads(manifest_path.read_text(encoding="utf-8"))["version"])
    except (OSError, ValueError, KeyError, TypeError):
        return "unknown"


SERVICE_VERSION = version_in(MANIFEST_PATH)
