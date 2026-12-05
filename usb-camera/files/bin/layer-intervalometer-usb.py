#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Entry point, and nothing else.

The manifest names this file. It puts the package's own lib directory on the path and calls main;
everything worth testing lives in the layer_intervalometer_usb package beside it.
"""

from __future__ import annotations

import sys
from pathlib import Path

PLUGIN_LIB = Path(__file__).resolve().parent.parent / "lib"

# append, never insert: at the front this would shadow the venv's own packages.
if str(PLUGIN_LIB) not in sys.path:
    sys.path.append(str(PLUGIN_LIB))

from layer_intervalometer_usb.cli import main  # noqa: E402  the path must be set up before this import

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
