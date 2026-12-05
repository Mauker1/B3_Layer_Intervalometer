# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test setup: the companion's package lives under `files/lib`, where it lands on the printer."""

from __future__ import annotations

import sys
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
PACKAGE_LIB = PACKAGE_ROOT / "files" / "lib"

if str(PACKAGE_LIB) not in sys.path:
    sys.path.append(str(PACKAGE_LIB))
