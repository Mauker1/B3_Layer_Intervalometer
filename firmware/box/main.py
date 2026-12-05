# SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the box runs at power-up: the box program.

MicroPython runs a file named `main.py` by itself after every start, so with this file on the board
the box answers the printer without anyone typing at its prompt. Since 0.4.2 Ctrl-C stops it only
in its first few seconds; after that, the `exit-to-prompt` line ends it, and then mpremote takes
the board back to copy new files as before (`ctrl_c.py`, DESIGN.md section 6, decided 2026-12-01).

From 0.4.1 to 0.6.0 a fault that ended the program anyway (one while it starts, before it answers
anything) was written to `faults.txt` before the board dropped to its prompt. Since 0.6.1 the
fault log is kept in memory for the `faults` request (`fault_log.py`), which a program that ended
cannot answer: such a fault shows as the traceback at the board's prompt, which the printer
reads as a box at its prompt and says so.
"""

import box_main
from fault_log import FaultLog

box_main.run(FaultLog())
