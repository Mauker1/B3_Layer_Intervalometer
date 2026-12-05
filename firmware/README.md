<!--
SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# The box's firmware

The box is the microcontroller on a USB cable that fires the camera. Its program is MicroPython,
one program for every board, and it shares nothing with the plugin but the line protocol of
`DESIGN.md` section 5.

## What is here, and what is not

**The first box program, for the ESP32-S3 with Bluetooth as its one output** (since
2026-11-17, `DESIGN.md` section 2), and the plain logic it is made of. The plain logic is text,
bytes and lists, tested with no hardware. The radio code and the program are tested here against
stand-ins for the board's own modules (`tests/board_stand_ins.py`), and run under MicroPython
for Linux; what the real radio does was measured in check 14 of `DESIGN.md`.

| File | Its one job |
| --- | --- |
| `box/line_protocol.py` | What a line from the printer asks for, and the one line that answers it. Knows `hello` and `fire`, and since 0.4.0 `status` and `forget` (neither fires anything); `configure` is answered `unknown` until the change that first needs it. Since 0.5.0 `fire` may name the outputs and their order, `fire 12 cable,infrared:canon`; a list that is not well formed makes the line no `fire` |
| `box/cable_shot.py` | One shot through the shutter cable, as an ordered list of steps: which line closes or opens, and how long to wait afterwards |
| `box/board_table.py` | The pin table per board (test button, cable lines, infrared light, pins held low at start) and how the board file's name picks a row. Since 0.2.0; the carrier board and its light since 0.3.0. Since 0.5.0 the infrared codes, each an output of its own (`infrared:nikon`, `infrared:canon`, `infrared:pentax`, `infrared:sony`) |
| `box/cable_output.py` | The cable's two lines on their pins, and one shot walked on them, every line open again afterwards even if a step fails. Since 0.2.0 |
| `box/infrared_release.py` | The infrared remote releases as the light's on and off times, with each one's carrier: Nikon's (measured; the 63 ms gap in two halves so no part is longer than the RMT unit counts), since 0.3.0, and since 0.5.0 Canon's "release now", Pentax's and Sony's (read, not yet tried on a camera; Sony's as three frames, one write each) |
| `box/servo_shot.py` | One shot by the servo, as an ordered list of pulse widths (rest, press and hold, rest), and a width as the `duty_u16` a 50 Hz PWM takes. Since 0.6.0 |
| `box/servo_output.py` | The servo's pin as 50 Hz pulses walked through one shot, the pulses stopped and the pin low again afterwards even if a step fails. The rest and press angles are proposals until a mount is measured. Since 0.6.0 |
| `box/status_light.py` | The status light (his 12-LED ring on the carrier): one dim colour per radio state, amber starting, blue ready, green with a phone, red when the radio would not start, and a white flash on every shot. A fault in it is noted and never costs a shot. Since 0.6.0 |
| `box/infrared_output.py` | The infrared light's RMT channel on its pin, made as the bench check made it on Nikon's 38.4 kHz carrier, and one release sent and waited for, answered `ok` or `still-sending`. Needs the board's `esp32` module. Since 0.3.0. Since 0.5.0 the channel is remade when a release needs another carrier (Canon 32768 Hz, Pentax 38 kHz, Sony 40 kHz) |
| `box/box_outputs.py` | What the box can fire, held from start to stop: the phone, then the cable, then the light, each the board has; stopping switches the radio off and releases the light. Since 0.3.0. Since 0.4.1 an output that raises answers `error-<name>` and the others still fire. Since 0.5.0 it fires the outputs a `fire` names, in their order (`not-on-this-board` for one it lacks, 100 ms between two infrared releases); the button and a `fire` with no list still fire everything |
| `box/fault_log.py` | The faults the box survived since it started: how many, and the last one's name, place, time and traceback, kept in memory and told to the printer when it asks `faults` and `fault-trace`; the printer keeps the history. Since 0.4.1; from 0.4.1 to 0.6.0 written to `faults.txt` on the flash instead, for the hunt of 2026-11-30. Since 0.6.1 nothing is written |
| `box/board_clock.py` | The board's wrapping millisecond tick. Since 0.4.1 (moved out of `box_main.py`) |
| `box/output_failure.py` | A fault in words: `error-<name>` for an output, `error <name>` for a request whose answer raised. Since 0.4.1 |
| `box/button_watch.py` | The box's own button as the loop watches it. Since 0.4.1 (moved out of `box_main.py`) |
| `box/this_board.py` | What the box reads off itself at start: the board its board file names, that board's cable lines and infrared light, and the name a phone lists. Since 0.2.0 |
| `box/shutter_remote_advertisement.py` | What the box sends while a phone looks for it as a Bluetooth shutter remote: discoverable, a HID device, and its name, `Layer shutter` and the last two bytes of the chip's base address (`Layer shutter AB:CD`, the address read in `box_main.py` from the Wi-Fi station, Wi-Fi left off), whole in the scan response and shortened in the advertisement |
| `box/shutter_remote_values.py` | The bytes a phone reads from the remote: the report map, the one-byte report (volume up on bit 0), and the other values HID over GATT asks for. Its tests read the report map back item by item |
| `box/bond_store.py` | The pairing keys, kept in a file on the box's flash, so a phone reconnects after a restart without pairing again. Since 0.4.0 it can forget them all |
| `box/shutter_remote_services.py` | The three Bluetooth services the remote offers, in the form the radio takes. Needs the board's `bluetooth` module |
| `box/bluetooth_remote.py` | The radio: pairing, the bond, re-advertising after a phone drops, and one press of volume-up when asked, answered `ok` or the reason it was not sent; since 0.4.0 what it is doing (silent, advertising, connected, encrypted), whether a phone is paired, and forgetting every phone. Prints nothing |
| `box/radio_start.py` | Starting the radio from the loop 5, 10 and 30 s after the program starts (every try in the first seconds failed on the bench XIAO, 2026-12-02), each failure in the fault log; until then a stand-in answers `status` with `bluetooth=starting`, and after the last failed try with `not-started`, while the cable and the infrared light go on. Since 0.5.1, tried from the loop since 0.5.2 |
| `box/board_memory.py` | The chip's free memory outside MicroPython's, where the radio's controller is made, as one phrase; written with every radio start that fails. Since 0.5.2 |
| `box/line_assembler.py` | Characters from the USB serial into whole lines; `\r`, `\n` and `\r\n` each end one line. Since 0.4.2 a line can be dropped, up to its ending |
| `box/unexpected_bytes.py` | Which bytes can be part of a request line, and a burst of the others gathered until the console is quiet. Since 0.4.2 |
| `box/console_reader.py` | The USB serial read as bytes, one at a time without blocking, into request lines; a burst of bytes that are no text goes to the fault log in hex. Since 0.4.2 (until then the serial was read as text, and a byte that was not UTF-8 raised) |
| `box/ctrl_c.py` | Ctrl-C works in the program's first 5 s and is then switched off; `exit-to-prompt` switches it back on. Since 0.4.2 |
| `box/button_presses.py` | When a reading of the box's own button is a new press |
| `box/box_main.py` | The program: answers `hello` and `fire` over the USB serial, one line per line and nothing else, and fires a test shot on the BOOT button. Since 0.4.1 a fault never ends it (a request is answered `error <name>`, a round of the loop that raised is waited out). Since 0.4.2 it ends on `exit-to-prompt`, or on Ctrl-C in its first 5 s |
| `box/main.py` | Starts the program by itself at power-up, which is what lets the printer find the box with nobody at its prompt |

Not here yet: `configure` (the servo's angles and the light's colours as settings). It needs a
board on the bench, and what a board
does is read off the board. Since 0.4.2 the way out of the program is the `exit-to-prompt` line,
or Ctrl-C in its first 5 s (decided 2026-12-01, DESIGN.md section 6).

## Running the box program on the S3

From the repo root on the Mac. Every file of `box/` goes onto the board, and again after any
change. Since 0.4.2 a running program ignores Ctrl-C after its first 5 s, so mpremote cannot
interrupt it: end it first with its own line (it answers `exiting` and leaves the board at its
prompt), then use mpremote as usual. The `/dev/cu.` name is the Mac's; PORTNAME as below:

```
printf 'exit-to-prompt\n' > PORTNAME
```

If that does not work (a broken program, say), unplug the board, plug it back in and run the
mpremote command at once, within 5 s.

**Since box firmware 0.6.0 the box runs as bytecode.** The board compiles a `.py` in its own
memory when it imports it, and does not give that memory back: with 0.6.0 as source the chip had
44 KB free and a largest block of 30 KB when the radio was tried, and the radio would not start.
As bytecode (`.mpy`, about 23 KB instead of 95) nothing is compiled on the board, and the radio
started on his U1's power-up (measured, 2026-12-03). `build-box.sh` compiles every file of
`box/` but `main.py` into `firmware/build/box/` (git-ignored), with an `mpy-cross` of the
board's own MicroPython version (1.29 on his XIAO C3; on the Mac,
`pipx install "mpy-cross==1.29.*"`):

```
bash firmware/build-box.sh
```

A `.py` on the board is loaded before a `.mpy` of the same name, so the copies of earlier
firmware go first (this removes every `.py` but `main.py`; `board.txt`, the pairing keys and
an old `faults.txt` stay):

```
mpremote connect PORTNAME exec "import os; [os.remove(name) for name in os.listdir() if name.endswith('.py') and name != 'main.py']"
```

Since 0.6.1 the box writes no `faults.txt`; one left by an earlier firmware can go too, once
read:

```
mpremote connect PORTNAME rm :faults.txt
```

Then the copy:

```
mpremote connect PORTNAME cp firmware/build/box/*.mpy :
```

```
mpremote connect PORTNAME cp firmware/build/box/main.py :main.py
```

Then the board file, one line naming the board (since 0.2.0). Without it the box runs as the
S3 dev board: Bluetooth only, its BOOT button on GPIO 0, no pin driven. The names are
`esp32-s3`, `esp32-c5`, `xiao-c3` (the XIAO alone, BOOT on GPIO 9), `xiao-c3-shield` (the
XIAO wired into the trigger shield: the cable on GPIO 3 and 4, the shield's button on GPIO 7) and,
since 0.3.0, `xiao-c3-carrier` (our own carrier board: the shield's GPIO numbers for the cable and
the button, plus the infrared light's transistor on GPIO 5; the breadboard bench of 2026-11-28
runs as it until the carrier is built).
For the XIAO on the shield:

```
echo xiao-c3-shield > /tmp/board.txt
```

```
mpremote connect PORTNAME cp /tmp/board.txt :board.txt
```

With `main.py` among them, the program starts by itself on the next power-up or reset, and the
box is ready for the printer's service. To talk to it by hand instead, end the program with its
line (above), open the board's prompt, and start it again there:

```
mpremote connect PORTNAME repl
```

```
import box_main, fault_log; box_main.run(fault_log.FaultLog())
```

From then on, what you type goes to the program as the printer's lines would. It does not echo
what you type; it answers each line with one line. `hello`, then `fire 1`, are the two it
knows. Ctrl-C stops it in its first 5 s; after that, type `exit-to-prompt` (the radio is switched
off either way). Ctrl-] leaves mpremote.

The order of the steps in `cable_shot.py` is the one of `DESIGN.md` section 6, focus first, and
check 11 of section 8 confirmed it on the test camera (2026-11-27).

## Bench checks, under `bench/`

A bench check is a script that answers one question about a board, run from the Mac with
`mpremote run`. It is not part of the box and nothing loads it on a printer.

| File | The question |
| --- | --- |
| `bench/bluetooth_shutter_check.py` | Check 14 of `DESIGN.md` section 8, steps 3 and 4: does the board pair and bond with a phone as a shutter remote, and does the phone take a picture per press of BOOT |
| `bench/infrared_receiver_check.py` | Prints every burst a TSOP38238 on GPIO 20 hears, as mark and space lengths: for recording a remote, and for reading back our own light (toward check 13) |
| `bench/infrared_shutter_check.py` | Sends Nikon's remote release from our infrared light on GPIO 5 at each press of BOOT, on the RMT unit's 38.4 kHz carrier, and prints what the receiver heard (check 13's first half) |
| `bench/infrared_codes_check.py` | Box firmware 0.5.0's four codes (Nikon, Canon, Pentax, Sony, then Nikon again) sent through the box's own `InfraredLight` at each press of BOOT, the channel remade for each carrier, and what the receiver heard, per release and per Sony frame. Needs the box's files on the board |
| `bench/radio_start_check.py` | Which step of the box's start keeps the radio from switching on: `up_to(0)` to `up_to(5)`, one per soft reset, from the radio alone to the whole program imported, each printing the chip's free memory and whether the radio came on. Written for the radio that would not start, 2026-12-02. Needs the box's files on the board |
| `bench/status_light_check.py` | The carrier's ring on GPIO 6: dark, LED 0 red, one green LED walking round, all blue, all dim white, dark. Measured 2026-12-03: LED 0 red as asked (the colour order is right), all white right, but single colours scrambled and a LED left lit at the end: the ring misreads bits of 3.3 V data while it runs on 5 V. The fix to try: a silicon diode (1N4001) in place of wire 25, dropping the ring to about 4.3 V |
| `bench/servo_check.py` | The carrier's servo on GPIO 10: 1500, 1000, 2000 and 1500 us, 2 s each. Measured 2026-12-03 with his MG90S, bare: all four moves, held, the board stayed up on USB. On MicroPython 1.29 on the C3 a 50 Hz PWM given `duty_ns` raises "PWM is inactive"; `duty_u16` works |

Running one, from the repo root on the Mac. `bluetooth_shutter_check.py` is now the box's own
radio code with a voice (it prints what the box keeps quiet), so the files of `box/` go onto the
board first, and again after any change to them:

```
mpremote connect PORTNAME cp firmware/box/*.py :
```

```
mpremote connect PORTNAME run firmware/bench/bluetooth_shutter_check.py
```

A bench script imports the board's own modules (`bluetooth`, `machine`), which the Python of
a development machine does not have. So the gate runs ruff over `bench/` and nothing else: mypy
and pytest have nothing to load those modules with. What proves a bench script is the board.

On 2026-11-17 `bluetooth_shutter_check.py` was run under MicroPython 1.22 for Linux with
stand-ins for those two modules: it registers the services with the handle layout the stand-in
returns, sends nothing until the link is encrypted, files and finds pairing keys, and advertises
again after a disconnect. That run found a line MicroPython refuses and Python accepts (see the
last rule below). It says nothing about the real radio.

A bench script started with `mpremote run` keeps running on the board after mpremote ends,
until the board is reset or the next mpremote command interrupts it. A script that holds a
radio switches it off when it is interrupted, or a phone stays connected to a program that is
gone. Interrupting it that way can make that first mpremote command fail with `could not
enter raw repl` (seen 2026-11-17, while the radio was switching off); run the command again.
The same error came once more that day, with mpremote receiving nothing at all on the usual
port while the board's second port showed it answering. Pressing RESET cleared it, and the
command then worked. `DESIGN.md` check 14 has the details.

When a bench check passes, the parts of it the box needs move into `box/` with tests of their
own. Check 14 did that on 2026-11-17: its advertisement, values and bond store are in `box/`,
and the bench script imports them instead of carrying copies. All three were then run under
MicroPython for Linux, the bond store's file included, and the bench script with them and its
stand-ins. The same day they went onto the S3 with the `cp` command above and the bench script
ran with them: 5 keys found, a bonded phone reconnected without pairing, and a press took a
picture, as before the move.

## Rules for a file under `box/`

It runs on MicroPython, which is not the Python the tests run on:

- **It imports only what the board has.** No `typing`, no `dataclasses`, no `__future__`.
  `tests/test_box_files.py` reads the imports off the source and holds them to a list, which is
  empty today.
- **Type hints use built-in names only** (`str`, `int`, `list[str]`, `int | None`). MicroPython
  never evaluates a hint, so these cost nothing on the box, and mypy still checks them here.
- **Where the two Pythons can disagree, the code does not ask them.** A number is read digit by
  digit and not by `int()` alone, for that reason.
- **No two f-strings written side by side.** Python joins them into one; MicroPython stops with
  a syntax error, and neither ruff nor the tests notice. Build the text in a variable instead.
  This holds for `bench/` too.

## Tests

`bash scripts/check.sh` at the repo root runs ruff, mypy and pytest over this folder, on the same
Python 3.11 as the plugin. CI runs the same pytest on every pull request and branch push
(`.github/workflows/tests.yml`, since 2026-11-18); it does not run ruff or mypy over them.

The tests prove the logic, not the interpreter. On 2026-11-17 the two files were also run under
MicroPython 1.22 for Linux, with the same lines the tests use, and every answer matched. That is
still not a board.
