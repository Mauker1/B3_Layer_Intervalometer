# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test setup.

The box's files sit flat in `firmware/box`, the way they sit flat on the box's own file system,
where one imports another by its bare name. pytest would not find them there, so the folder goes
on the path here. Appended, never inserted, so it cannot shadow anything.
"""

from __future__ import annotations

import sys
from pathlib import Path

from board_stand_ins import board_modules

FIRMWARE_ROOT = Path(__file__).resolve().parent.parent
BOX_FILES = FIRMWARE_ROOT / "box"

if str(BOX_FILES) not in sys.path:
    sys.path.append(str(BOX_FILES))

# The box's radio code imports the board's own modules, which this Python does not have. Stand-ins
# take their names here, before any test imports a box file. setdefault: a real module of the
# same name, should one ever exist here, is left alone, and the tests would show it.
for module_name, stand_in in board_modules().items():
    sys.modules.setdefault(module_name, stand_in)
