#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Install Layer Intervalometer without Bespok3d. Run as root on the printer; see README.md."""

from __future__ import annotations

import sys

from standalone_cli import run_install

if __name__ == "__main__":
    sys.exit(run_install(sys.argv[1:]))
