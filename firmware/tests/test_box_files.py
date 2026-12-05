# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the box's files may import, checked by reading them.

The tests run on the Python of a development machine and the files run on MicroPython, which has
a much smaller library. A file can import `typing` or `dataclasses`, pass every test here, and
fail on the box at its first line. So the imports are read off the source and held to a list.
"""

from __future__ import annotations

import ast
from pathlib import Path

BOX_FILES = sorted((Path(__file__).resolve().parent.parent / "box").glob("*.py"))

# Modules the box's files may import besides each other. A module goes in here in the change that
# first needs it, once it is known to exist on the board. binascii, bluetooth, json, machine,
# micropython and time: used on an ESP32-S3 by the Bluetooth bench check on 2026-11-17. select
# and sys: part of MicroPython's ESP32 port (read), first used by box_main.py, which is the run
# that proves them on the board. network: on the ESP32-C5, 2026-11-27, read for its address only.
# esp32: its RMT unit sent the infrared release on the XIAO ESP32-C3, 2026-11-28 (bench check).
# os: on every MicroPython port (read); mpremote's own `ls` and `cat` use it on the board. First
# used by fault_log.py (box 0.4.1), for a file's size. neopixel: drove his ring on the carrier's
# GPIO 6 in the status light bench check on the XIAO ESP32-C3, 2026-12-03; first used by
# status_light.py (box 0.6.0). io: part of MicroPython's ports (read), its StringIO first used by
# fault_log.py (box 0.6.1) for the last fault's traceback; to be seen on the board with box 0.6.1.
MODULES_THE_BOARD_HAS = {
    "binascii",
    "bluetooth",
    "esp32",
    "io",
    "json",
    "machine",
    "micropython",
    "neopixel",
    "network",
    "os",
    "select",
    "sys",
    "time",
}


def modules_imported_by(box_file: Path) -> set[str]:
    """The top-level module names a file imports, by either form of import."""
    syntax_tree = ast.parse(box_file.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(syntax_tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        if isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    return imported


def test_there_are_box_files_to_check() -> None:
    # A wrong path would make the next test pass by checking nothing.
    assert BOX_FILES


def test_a_box_file_imports_only_what_the_board_has() -> None:
    allowed = MODULES_THE_BOARD_HAS | {box_file.stem for box_file in BOX_FILES}
    for box_file in BOX_FILES:
        assert modules_imported_by(box_file) <= allowed, box_file.name
