#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# The box's files as the board runs them since box firmware 0.6.0: every file of firmware/box
# compiled to MicroPython bytecode (.mpy), except main.py, which the board runs by its name at
# power-up and which stays source.
#
# Why: the board compiles a .py where it imports it, in its own memory, and that memory is not
# given back. With 0.6.0's source (about 95 KB) the chip had 44 KB free and a largest block of
# 30 KB when the radio was first tried, and the radio would not start; from the prompt, with
# 108 KB free and a block of 64 KB, it did (measured, 2026-12-02 and 03). As bytecode the same
# files are about 23 KB and nothing is compiled on the board.
#
# mpy-cross must match the board's MicroPython (1.29 on his XIAO C3):
#     pipx install "mpy-cross==1.29.*"
# Writes firmware/build/box/ (git-ignored); a file there is replaced by each run.

set -euo pipefail

FIRMWARE_DIR="$(cd "$(dirname "$0")" && pwd)"
BOX_DIR="$FIRMWARE_DIR/box"
BUILD_DIR="$FIRMWARE_DIR/build/box"

if ! command -v mpy-cross >/dev/null; then
    echo "mpy-cross not found. Install the one matching the board:"
    echo "    pipx install \"mpy-cross==1.29.*\""
    exit 1
fi

mkdir -p "$BUILD_DIR"
for source_file in "$BOX_DIR"/*.py; do
    module_name="$(basename "$source_file" .py)"
    if [ "$module_name" = "main" ]; then
        cp "$source_file" "$BUILD_DIR/main.py"
        continue
    fi
    mpy-cross -o "$BUILD_DIR/$module_name.mpy" "$source_file"
done

mpy-cross --version
module_count="$(find "$BUILD_DIR" -name '*.mpy' | wc -l | tr -d ' ')"
echo "Built into $BUILD_DIR: $module_count .mpy files and main.py"
