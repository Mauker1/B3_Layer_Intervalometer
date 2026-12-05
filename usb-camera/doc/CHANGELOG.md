<!--
SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Changelog: Layer Intervalometer, camera on USB

## 0.0.2

- **A crash in the camera library no longer ends the companion.** The camera now runs in a
  process of its own. If gphoto2's library crashes there (it did once, on a computer, with a
  Canon EOS 1000D), that shot is answered "camera crashed", the companion stays up, and the
  camera process is started again within a few seconds, so the next shot goes through. Before,
  the whole companion ended, and Layer Intervalometer lost the box until it was restarted.
- **The camera is left alone between shots.** The camera's messages are read only for a few
  seconds after each shot, to log the new file, instead of all the time. Reading them all the
  time is where the crash happened.
- 0.0.1 took 7 pictures on a Canon EOS 1000D from a computer, each logged as a file on the card.

## 0.0.1

- **First version: a camera on the printer's USB, for Layer Intervalometer 0.0.19 and later.** It
  finds a camera gphoto2 can release on the printer's USB, and presses its shutter whenever Layer
  Intervalometer asks, answering it as a box does with the output "usb". The pictures stay on the
  camera's card, and the log says which shot became which file. Tried with pretend cameras only;
  not yet with a real camera or on a printer.
