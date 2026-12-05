#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Uninstall Layer Intervalometer installed without Bespok3d. Run as root; see README.md."""

from __future__ import annotations

import sys

from standalone_cli import run_uninstall

if __name__ == "__main__":
    sys.exit(run_uninstall(sys.argv[1:]))
