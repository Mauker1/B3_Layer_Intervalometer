# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The live settings, and the file they survive a restart in.

Read by the print follower and the shot spacing on their threads, changed by the page through
`/settings` on a request thread, so every read and change happens under one lock and hands out
the whole settings at once: a shot is never decided on half of one change and half of another.

With no file (development, or `--settings-file` not given) the settings live in memory only.
A change that cannot be written is still applied, and the page is told it was not saved.
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any

from layer_intervalometer.json_file import read_json_object, write_json_object
from layer_intervalometer.settings import (
    IntervalometerSettings,
    changed_settings,
    settings_from_saved,
)

_log = logging.getLogger("bespok3d.layer_intervalometer")


class SettingsStore:
    """The settings in force, and why they could not be read or saved, if so."""

    def __init__(self, settings_file: Path | None) -> None:
        self.settings_file = settings_file
        self.lock = threading.Lock()
        self.settings = IntervalometerSettings()
        self.problem: str | None = None
        if settings_file is not None:
            self.load(settings_file)

    def load(self, settings_file: Path) -> None:
        reading = read_json_object(settings_file)
        if reading.content is not None:
            self.settings = settings_from_saved(reading.content)
        self.problem = reading.problem
        if reading.problem is not None:
            _log.warning("settings kept at their defaults: %s", reading.problem)

    def current(self) -> IntervalometerSettings:
        with self.lock:
            return self.settings

    def change(self, posted: dict[str, Any]) -> IntervalometerSettings:
        """Apply a posted change and save it. BadRequestError, and no change, if refused."""
        with self.lock:
            self.settings = changed_settings(self.settings, posted)
            self.problem = self.saved()
            _log.info("settings changed: %s", self.settings.as_report())
            return self.settings

    def saved(self) -> str | None:
        if self.settings_file is None:
            return None
        problem = write_json_object(self.settings_file, self.settings.as_report())
        if problem is not None:
            _log.warning("settings applied but not saved: %s", problem)
        return problem

    def report(self) -> dict[str, Any]:
        """What `/settings` answers: the settings, whether they are kept, and any problem."""
        with self.lock:
            return {
                "settings": self.settings.as_report(),
                "kept_in_a_file": self.settings_file is not None,
                "problem": self.problem,
            }
