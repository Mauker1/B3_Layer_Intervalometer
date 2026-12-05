# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A small JSON object kept in a file: read leniently, written whole or not at all.

The settings and the shot record both live in one of these, under the plugin's own data
directory. A file that is missing, unreadable or not a JSON object reads as nothing, with the
reason, and the service goes on with its defaults: a broken file must never keep the service
from starting, because then nothing on the page could say what is wrong.

A write goes to a sibling file first and replaces the real one in a single rename, so a power cut
in the middle leaves the old file or the new one, never half of either. The way print-scheduler
writes its heartbeat. A write that fails is reported, never raised: the value stays in memory and
the page says it was not saved.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

WRITING_SUFFIX = ".writing"


@dataclass(frozen=True)
class JsonFileReading:
    """What a file held, or None with the reason; a missing file is not a problem."""

    content: dict[str, Any] | None
    problem: str | None = None


def read_json_object(path: Path) -> JsonFileReading:
    """The JSON object in the file, or None and why when there is no usable one."""
    if not path.exists():
        return JsonFileReading(None)
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as unreadable:
        return JsonFileReading(None, f"{path} could not be read: {unreadable}")
    if not isinstance(content, dict):
        return JsonFileReading(None, f"{path} does not hold a JSON object")
    return JsonFileReading(content)


def write_json_object(path: Path, content: dict[str, Any]) -> str | None:
    """Write the object to the file in one rename. None when written, otherwise why not."""
    being_written = path.with_name(path.name + WRITING_SUFFIX)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        being_written.write_text(json.dumps(content, indent=1) + "\n", encoding="utf-8")
        being_written.replace(path)
    except OSError as unwritable:
        return f"{path} could not be written: {unwritable}"
    return None
