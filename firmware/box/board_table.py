# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Which pins a board uses, by the board name in the box's board file (DESIGN.md section 6).

One program runs on every board; only the pins differ. The box learns which board it is on from
a one-line file, `board.txt`, copied onto the board with the program. The chip alone cannot tell
it: a XIAO ESP32-C3 on the trigger shield and the same XIAO on a breadboard are the same chip,
and only the first may drive the shield's lines. A board with no file, or a name not listed here,
runs as the ESP32-S3 dev board did before the file existed: Bluetooth only, no pin driven.

The shield's pins are measured (`hardware/trigger-shield-pin-map.md`); the XIAO's pad for each
was read from Seeed's pinout. Our own carrier board keeps the shield's GPIO numbers, as DESIGN.md
section 7 asks, and adds the infrared light on GPIO 5 (D3), the pin the bench circuit drove on
2026-11-28. Since box 0.6.0 the carrier also has the servo on GPIO 10 (D10) and the status light,
his 12-LED ring, on GPIO 6 (D4); both were read off the soldered carrier with the bench checks of
2026-12-03 (`firmware/bench/servo_check.py`, `status_light_check.py`). None of them is a
strapping pin of the C3 (GPIO 2, 8 and 9), except the XIAO's own BOOT button, which is only ever
read.

This file runs on MicroPython, so it imports nothing (see `line_protocol.py`).
"""

BOARD_FILE = "board.txt"

ESP32_S3_DEV_BOARD = "esp32-s3"
ESP32_C5_DEV_BOARD = "esp32-c5"
XIAO_C3 = "xiao-c3"
XIAO_C3_ON_THE_SHIELD = "xiao-c3-shield"
XIAO_C3_ON_THE_CARRIER = "xiao-c3-carrier"
BOARD_WITHOUT_A_FILE = ESP32_S3_DEV_BOARD

BLUETOOTH_OUTPUT = "bluetooth"
CABLE_OUTPUT = "cable"
INFRARED_OUTPUT = "infrared"
SERVO_OUTPUT = "servo"
# The remote releases the light can send, each an output of its own named `infrared:<code>`, in
# the order a `fire` with no list sends them (since 0.5.0, his calls 2026-12-02). Nikon's is
# measured (check 13); Canon's, Pentax's and Sony's are read, not yet tried on a camera
# (`infrared_release.py`).
NIKON_CODE = "nikon"
CANON_CODE = "canon"
PENTAX_CODE = "pentax"
SONY_CODE = "sony"
INFRARED_CODES = (NIKON_CODE, CANON_CODE, PENTAX_CODE, SONY_CODE)
INFRARED_NAME_SEPARATOR = ":"

# The button that fires a test shot, low while pressed. S3: its BOOT. C5: its BOOT (read:
# Espressif's DevKitC-1 document). XIAO C3: its BOOT on GPIO 9 (measured: check 14, 2026-11-28).
# On the shield: the shield's button on hole L5, pulled up on the shield (measured). On the
# carrier: the same GPIO, pulled up by the chip (planned; the bench has no button there).
BUTTON_GPIO_BY_BOARD = {
    ESP32_S3_DEV_BOARD: 0,
    ESP32_C5_DEV_BOARD: 28,
    XIAO_C3: 9,
    XIAO_C3_ON_THE_SHIELD: 7,
    XIAO_C3_ON_THE_CARRIER: 7,
}

# The shutter cable's two lines, (shutter, focus), on a board that has the cable: the shield's
# holes L1 and L2, high to close (measured).
CABLE_GPIOS_BY_BOARD = {
    XIAO_C3_ON_THE_SHIELD: (3, 4),
    XIAO_C3_ON_THE_CARRIER: (3, 4),
}

# The infrared light's transistor, high to light (measured on the bench, 2026-11-28).
INFRARED_GPIO_BY_BOARD = {
    XIAO_C3_ON_THE_CARRIER: 5,
}

# The servo's signal, 50 Hz pulses (measured on the carrier, 2026-12-03: his MG90S on J2 followed
# them). The shield's servo header is on the same GPIO but was never tried, so it is not listed.
SERVO_GPIO_BY_BOARD = {
    XIAO_C3_ON_THE_CARRIER: 10,
}

# The status light's data line, his 12-LED ring on J3 (measured on the carrier, 2026-12-03: it
# lights, but misreads bits on 3.3 V data while it runs on 5 V; a diode in its feed is the fix).
STATUS_LIGHT_GPIO_BY_BOARD = {
    XIAO_C3_ON_THE_CARRIER: 6,
}
STATUS_LIGHT_LEDS = 12

# Driven low before anything else at start: the shield's transistor bases have no pull-down, so a
# floating pin could fire the camera or move the servo (measured). L1, L2 and L7, the servo's.
# The carrier: the same three, the infrared light's and, since 0.6.0, the status light's data
# line, which floated before and could light the ring at random.
GPIOS_HELD_LOW_BY_BOARD = {
    XIAO_C3_ON_THE_SHIELD: [3, 4, 10],
    XIAO_C3_ON_THE_CARRIER: [3, 4, 5, 6, 10],
}


def board_named(board_file_text: str | None) -> str:
    """The board the file names, or the one a box without a usable file runs as."""
    if board_file_text is None:
        return BOARD_WITHOUT_A_FILE
    board_name = board_file_text.strip()
    if board_name not in BUTTON_GPIO_BY_BOARD:
        return BOARD_WITHOUT_A_FILE
    return board_name


def button_gpio(board_name: str) -> int:
    return BUTTON_GPIO_BY_BOARD[board_name]


def cable_gpios(board_name: str) -> tuple[int, int] | None:
    """(shutter, focus) when the board has the cable, else None."""
    return CABLE_GPIOS_BY_BOARD.get(board_name)


def infrared_gpio(board_name: str) -> int | None:
    """The infrared light's pin when the board has the light, else None."""
    return INFRARED_GPIO_BY_BOARD.get(board_name)


def servo_gpio(board_name: str) -> int | None:
    """The servo's signal pin when the board has a servo, else None."""
    return SERVO_GPIO_BY_BOARD.get(board_name)


def status_light_gpio(board_name: str) -> int | None:
    """The status light's data pin when the board has the light, else None."""
    return STATUS_LIGHT_GPIO_BY_BOARD.get(board_name)


def gpios_held_low(board_name: str) -> list[int]:
    return GPIOS_HELD_LOW_BY_BOARD.get(board_name, [])


def infrared_output_name(code: str) -> str:
    return INFRARED_OUTPUT + INFRARED_NAME_SEPARATOR + code


def outputs_of(board_name: str) -> list[str]:
    """What the board can fire, in the order a `fire` with no list fires them: the phone, the
    cable, the servo, then each infrared code (the cable first: check 13, `box_outputs.py`)."""
    outputs = [BLUETOOTH_OUTPUT]
    if cable_gpios(board_name) is not None:
        outputs.append(CABLE_OUTPUT)
    if servo_gpio(board_name) is not None:
        outputs.append(SERVO_OUTPUT)
    if infrared_gpio(board_name) is not None:
        outputs.extend(infrared_output_name(code) for code in INFRARED_CODES)
    return outputs
