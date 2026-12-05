# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The chip's own free memory, outside MicroPython's: where the radio's controller is made.

On the ESP32, MicroPython's own memory can grow into it while code is loaded. Written down with
every radio start that fails (since 0.5.2, `radio_start.py`), because box 0.4.2 started its radio
in the first seconds and 0.5.0, which loads more code before its radio, did not (2026-12-02), and
the memory measured later from the prompt looked the same for both.

This file runs on MicroPython. It imports `esp32` for the figures.
"""

import esp32  # type: ignore[import-not-found]  # MicroPython's; tests stand one in


def memory_left() -> str:
    """The free bytes in the chip's data memory and its largest free block, as one phrase."""
    regions = esp32.idf_heap_info(esp32.HEAP_DATA)
    free_bytes = sum(region[1] for region in regions)
    largest_block = max(region[2] for region in regions)
    return f"{free_bytes} bytes free, largest block {largest_block}"
