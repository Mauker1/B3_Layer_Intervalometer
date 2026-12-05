<!--
SPDX-FileCopyrightText: Copyright (C) 2026 Mauker and the Bespok3d contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Development changelog

Every version made before the first release, 0.1.0, kept as it was written at the time. They were
built by hand and installed on the maintainer's printers and test machines; none was published.
Each package's public changelog, in its `doc/CHANGELOG.md`, starts at 0.1.0 and is the one that
ships in the package; this file stays in the repository. `DESIGN.md` has the reasoning behind each
change.

## The plugin (`plugin/`), 0.0.1 to 0.0.28

### 0.0.28

- **The Recent prints card links to the video tool,** a web page that makes the timelapse from
  the camera's pictures on your own computer, with nothing uploaded: "Make the video" opens it in
  a new tab. It is a link, not part of the plugin, because browsers make videos only on an
  https page or on the computer's own, and the printer's page is neither, so served from the
  printer the tool could not make a video. The link only opens a page: the plugin's own page
  still loads nothing from the internet.

### 0.0.27

- **The page shows the faults the box got past, with their tracebacks.** A box keeps firing
  through faults rather than stopping, which also hid them. With box firmware 0.6.1 the box card
  says how many there were since the box started and what the last one was, or that there were
  none. A new "Box faults" card lists every fault the printer has seen, newest first, each with
  its traceback, and keeps them after the box is unplugged; "Ask the box now" asks at once
  instead of waiting for the next look, every half minute. Before, the only way to see them was
  to read a file off the box with a computer.
- **Box firmware 0.6.1 no longer writes that file,** so a box does not wear its memory for it:
  it keeps the last fault and its traceback in memory, and the printer keeps the history. A box
  on older firmware shows nothing about faults.
- **The infrared guide names every code the box sends,** Nikon's, Canon's, Pentax's and
  Sony's as ticked on the box card, and says that only Nikon's has been tried on a camera so
  far. It used to name Nikon's alone.

### 0.0.26

- **The servo is a choice on the box card, off until ticked.** Box firmware 0.6.0 adds a servo
  output on our carrier board, for a servo that presses the camera's own shutter button. A box
  cannot tell whether a servo is plugged in, and a servo shot takes about a second, so it fires
  only once "Servo" is ticked under "What fires on each shot"; choices saved before stay as they
  were.
- **A box gets longer to answer a shot.** With the cable, the servo and every infrared code
  chosen, a shot takes over 2 seconds, and the printer used to give up on the box after 2. It now
  waits up to 5.
- **A guide for the servo,** linked from the box card's "Fires through" like the others: what it
  is for, how to plug it in and mount it, and what a shot does.
- **A box whose radio did not start says its other outputs still fire,** rather than naming
  only the cable and the infrared light, now that a box can have a servo too.

### 0.0.25

- **A box's radio starts a few seconds after it is plugged in.** Box firmware 0.5.2 answers the
  printer at once and switches its Bluetooth radio on about 5 seconds later, because on our test
  box every try in the first seconds failed. Meanwhile the box card's Bluetooth line says it is
  starting, and a shot's Bluetooth result reads "the box's radio was still starting"; the cable
  and the infrared light fire as usual.

### 0.0.24

- **A box whose radio did not start says so, and keeps firing.** With box firmware 0.5.1, a
  box whose Bluetooth radio will not start no longer stops: the cable and the infrared light
  still fire, the box card's Bluetooth line says the radio did not start and to plug the box in
  again (on another USB port if it keeps happening), and a shot's Bluetooth result reads "the
  box's radio did not start". Before, the whole box stopped at power-up and the printer could
  not find it.

### 0.0.23

- **The box card's outputs, laid out again.** "What fires on each shot" and "Infrared firing
  order" are two folds side by side instead of one inside the other, with "Save the outputs"
  under both, and the section has more room: a line above it, space between and inside the
  folds, and wider gaps between each tick and its name.

### 0.0.22

- **The box card's outputs can be opened again with the USB camera found.** 0.0.21 hid them,
  and with them every way to change what a box fires. They are now a fold, "What fires on each
  shot": open when a box is found, folded when the USB camera is, with a note that these choices
  are for a box, and still there to open and save.

### 0.0.21

- **The infrared codes fold away.** On the box card they sit under "Infrared firing order",
  folded by default, and the folded line shows the codes ticked to send, in their order. The rows
  are only the code's name now; which codes were tried on which camera is in the guide.
- **The USB camera's box card shows only what applies to it.** With the USB camera companion
  found, the Bluetooth line, "Forget paired phones" and the choice of outputs are hidden: it has
  no radio, and it fires the camera on every shot whatever is chosen. The Bluetooth line used to
  say its firmware does not report Bluetooth, which was wrong for it.

### 0.0.20

- **Choose what fires on each shot, and the infrared codes sent.** The box card has a switch for
  each kind of output (phone over Bluetooth, shutter cable, infrared light) and a list of infrared
  codes, Nikon's and now Canon's, Pentax's and Sony's, each ticked to send and put in the order you want by dragging
  it or by typing its place. The choice goes to the box with every shot, the test shot included,
  so the page's test shot tries exactly your setup. Needs box firmware 0.5.0 or later; an older
  box fires everything it has, as before, and the card says so. With every output switched off,
  nothing is fired and the shot is counted as missed for that reason. By default nothing is
  switched off and the light sends every code, Nikon's first.
- **Canon's, Pentax's and Sony's infrared codes** come with box firmware 0.5.0, each read from
  people's measurements of the makers' own remotes and not yet tried on a camera. Canon's is the
  one the RC-1 and RC-6 send to release at once; many Canon bodies have no infrared receiver, the
  EOS 1000D among them. Turn on the camera's infrared remote setting where it has one.

### 0.0.19

- **A camera on the printer's USB, with no box.** With the new companion package
  `layer-intervalometer-usb` installed, a camera plugged into the printer by its own USB cable is
  found as one more box, with the output "usb", and fired on every shot like a box. A box plugged
  in still comes first. Without the companion nothing changes. The page words the companion's
  answers: no camera connected, the camera still busy, or slow to take the trigger. Not yet tried
  on a printer.

### 0.0.18

- **The install without Bespok3d now starts the service at boot on a U1.** On a stock U1 the
  service ran after the install but not after a reboot, so the page answered "502 Bad Gateway".
  The U1 lists its boot scripts before it mounts the layer our own script lives in, so that script
  was never run at boot. The installer now adds one marked line to the U1's last stock boot
  script, `S99input-event-daemon`, which starts the service, and the uninstaller takes it out
  again. If that script is not the one the installer expects, it says so and changes nothing.
  Run the installer from this version once on a U1 that has an earlier standalone install.

### 0.0.17

- **The last picture can be parked too.** Add `LI_PARK_SHOT LAYER={total_layer_count}` at the
  very top of your slicer's End G-code, and the picture of the finished part is taken parked,
  before the end G-code moves anything. Until now it was taken when the printer said the print
  was over: on a U1 the bed had dropped by then, and the picture showed the back of the printer.
  Without the line the last picture is taken as before, and the plan card says which line is
  missing.
- **Print sequence "by object" is not supported for now**, and the page and guide now say so:
  keep the slicer's print sequence "by layer" (the default). "By object" prints each part to the
  top before the next, so layer numbers repeat per part and pictures and parks would follow the
  wrong layers. It has not been tested.

### 0.0.16

- **A box whose program has stopped is said plainly, with what to do.** When the box stops
  running its program (it then sits at its MicroPython prompt), the page used to say only "A
  device answered, but not as a box." It now says the box's program has stopped, and the Next step
  card says to unplug the box from the printer and plug it back in, which starts it again. Seen on
  the bench box on a U1 after an idle night; the cause is being looked into.
- **A fault on one of the box's outputs is shown with its name.** Box firmware 0.4.1 no longer
  stops when firing an output fails: it answers for that output with the error's name and still
  fires the others. The page shows it as "the box hit an error firing it (OSError)", say, in the
  test shot's result and in a print's missed shots.
- **What the box says unasked goes to the log.** Before each question the plugin clears whatever
  the box sent that nobody asked for. That is where a stopped box's last words went, so they are
  now written to the plugin's log first.
- **Parked pictures go at the printer's own speed.** With layer-intervalometer-park 0.0.2 the head
  goes to the spot and back at the printer's top speed and acceleration, and the print's own are
  put back afterwards; the park no longer crawls on the first layers. The plugin no longer asks
  for 150 mm/s.

### 0.0.15

- **A video of a chosen length**: a third way to plan a print's pictures. Say how many seconds of
  video you want and at how many frames a second (10 s at 30 by default), and the plugin works
  out from each print's own number of layers how many layers apart the pictures go, so one
  setting suits a small part and a 12-hour print alike. The plan card shows what it comes to for
  the print running now: the spacing, the number of pictures and the video's length. Pictures are
  only ever taken at layer changes, so a print with few layers gives a shorter video, and the card
  says so. It works with parked pictures.
- **The install without Bespok3d can add the park macro too**: the standalone installer asks
  (yes by default), places the same macro the layer-intervalometer-park package does, includes
  it in printer.cfg (on a U1 also in the firmware's own copy, so a reboot does not take it away)
  and restarts Klipper once. It changes nothing while a print is running. Its uninstall takes it
  back out.

### 0.0.14

- **Parked pictures**: switch on "Move the head out of the way for each picture" in the plan, and
  for each picture during a print the head is lifted a little, moved to a spot out of the
  camera's way, held there for the picture, and put back, so the timelapse shows the part and not
  the head. The spot is the back of the bed unless you type one; the lift and the wait are yours
  to set too. It needs the new companion package **layer-intervalometer-park** (the Klipper macro
  that does the moving; it lives apart so this plugin's updates never restart Klipper) and one
  line in your slicer's Timelapse G-code, once per printer profile: `LI_PARK_SHOT LAYER={layer_num}`.
  How often the head parks is set here on the page, never in the slicer, so no reslicing.
- **The one exception to "never sends G-code"**: with parking on, the plugin sets the values of
  its own park macro (`SET_GCODE_VARIABLE`) before each park, and nothing else.
- **No picture is lost to parking**: when the head cannot park (no macro, the slicer line missing,
  a spot the printer cannot reach, a Klipper restart), the picture is taken where the head is and
  the plan card says why. The empty bed and the finished print are never parked.

### 0.0.13

- **The box card says what the box's Bluetooth is doing**, every few seconds: ready to pair and
  the name a phone lists it under, waiting for its paired phone, a phone connecting, or a paired
  phone connected. This needs box firmware 0.4.0; an older box is said not to report it.
- **Forget paired phones**, on the box card: two presses, then the box drops every phone it was
  paired with, for a new phone or before the box changes hands. Each phone also has to remove the
  box from its own Bluetooth list before pairing again.
- **"Go through setup again" scrolls up** to the Next step card it brings back.

### 0.0.12

- **A "Next step" card** shows the one thing left between you and a print being shot: plug the
  box in, press Test shot, then "Did your camera take the test shot?" with Yes and No. It makes
  no guess about which camera you use, or how many: any way of firing that sent the shot is
  enough. No shows the guide for each way the box fires. Your Yes is kept on the printer for that
  box, so another device does not ask again, and a different box does.
- **The card turns into "Needs attention"** when the last print missed shots (with what to look
  at, and OK to clear it), or when a print by layer has said no layer number in ten minutes. When
  all is well it is not there at all, and the plan takes its room.
- **Guides**, folded at the bottom: first setup, the shutter cable, infrared, a phone over
  Bluetooth, layer numbers, before each print, and when shots are missed. The box card's outputs
  and the Next step card link straight into them. "Go through setup again" there asks for a test
  shot and your answer again, for a new camera or a new box.
- **"Not saved yet"** shows beside the plan's and the timer's Save buttons as soon as a field
  differs from what is in force, and goes away once it is saved or put back. Leaving or reloading
  the page with a change not saved asks first.
- **Buttons no longer touch** in the folded cards on Safari, and each Save has its result beside
  it.

### 0.0.11

- **The print card keeps the last print's counts once it is over**, under "Last print" with
  which print it was and how it ended, until the next print starts. In 0.0.10 the card emptied
  the moment the printer said complete, before the picture at the end was counted, so that
  picture never showed on it.

### 0.0.10

A new page, easier to read at a glance on a computer and easier to use on a phone at the printer.
Nothing changes in how or when pictures are taken.

- **On a computer, the page is a set of cards:** the print with a bar of its layers and its shots
  counted, the box and what each of its outputs needs, the plan, the setup, the recent prints,
  the free timer, and help with the diagnostics.
- **On a phone, one column:** a large Test shot button with a sentence saying what is happening,
  then the setup, the plan and the print, with the rest folded below.
- **Take pictures is a switch at the top, and it saves the moment you flip it.** The plan and the
  free timer each have their own Save button, and saving one leaves a change waiting in the other
  as it is.
- **The plan says what it will do in a sentence**, such as "A picture every 2 layers, the empty
  bed first, and one of the finished print", and shows only the fields of the mode you chose.
- **A setup card ticks off what the page has seen:** the box found, a test shot answered, the
  slicer's layer numbers during a print, Take pictures on, and a reminder about manual focus.
- **Bespok3d's colours, light and dark** following the device's setting. The page still loads
  nothing from the internet.
- The box's infrared output (box firmware 0.3.0) has words for its one answer that is not `ok`.

### 0.0.9

Two fixes from the first run on a printer other than the Snapmaker U1, an Ender 2 Pro with
Mainsail.

- **By time, the first picture is taken when the print starts.** On a printer whose slicer never
  says which layer it is on, there was no picture of the empty bed: the first came one interval
  in. Now a print followed from its start opens with a picture within a few seconds of starting.
  On a printer that does say its layer, this picture takes the place of the one at layer 0, so
  the empty bed is still taken once. A print picked up halfway, after a restart of the printer,
  does not get one. Every N layers is unchanged.
- **A cancelled print is called cancelled** on printers that leave the cancelled state within a
  second, as that Ender 2 Pro does. When a print goes straight back to idle, the plugin now asks
  the printer's own job history how it ended, and says it stopped without the printer saying how
  only when the history does not know either. The picture at the end of the print was taken
  either way.

### 0.0.8

Pictures by time as well as by layer, and a timer that runs whether anything is printing or not.

- **During a print, a picture every few seconds** instead of every few layers, if you choose it
  under Settings: 10 seconds unless you change it. The clock starts at layer 1, after the
  picture of the empty bed, so the minutes of homing and levelling are not filmed, and it stops
  while the print is paused, so a pause does not end in a burst of pictures. A printer that never
  says which layer it is on still gets its pictures: the clock then starts with the print.
- **A free-running timer**, started and stopped on the page: a picture every few seconds (10
  unless you change it), printing or not, for a timelapse of an assembly or a session at the
  bench. It takes its first picture when you start it, stops by itself after 8 hours unless you
  set another limit (0 for none), and ends with a restart of the printer. When a print starts
  while it runs, it either keeps going beside the print's pictures (the default) or pauses until
  the print is over, as you choose. It does not wait for Take pictures, which is about prints.
- The minimum gap now keeps the timer's pictures apart from the print's too.
- The settings show roughly how many pictures an hour an interval makes, which matters for a
  camera with a mechanical shutter.

### 0.0.7

Settings, so you choose when the camera fires, and a shot record that survives a restart.

- **Take pictures is a switch now, and it starts off.** Nothing is fired during a print until you
  switch it on in the settings on the plugin's page. Updating from 0.0.6 counts as a fresh start:
  switch it on once. The test shot works either way.
- **A picture every N layers.** One means every layer, as before. With more, a picture is taken
  whenever a new block of N layers begins, so a layer too short to be seen does not cost its
  block's picture. Layer 0, the empty bed, is always taken.
- **A minimum gap between pictures**, two seconds unless you change it, for a camera that needs
  time to write. A picture due sooner waits until the gap has passed and then fires, so none is
  lost; the test shot keeps the gap too.
- **The picture at the end of a print is a setting**, on unless you switch it off.
- **The record of shots per print is kept in a file** and read back when the service starts, so a
  restart of the printer no longer clears it. A print that was being followed when the service
  stopped is shown as such. For each print it also counts the pictures that were due while
  Take pictures was off.
- The settings and the record live in the plugin's own data directory on the printer. If either
  cannot be written, the page says so, and the settings still apply until the next restart.

### 0.0.6

The first pictures during a print: one per layer, and one more when the print is over.

- While a box is found, every print gets a picture at each new layer, starting with layer 0,
  which on a Snapmaker U1 is the empty bed before it heats, and one more when the print is over,
  whether it completed, was cancelled, failed, or was cut off by a Klipper restart. That last
  frame is the one that shows how a print that went wrong ended.
- There is no switch yet. Unplugging the box stops it; a setting to turn it on and off comes
  with the settings page.
- The page shows how the print is going (the file, and the layer out of how many), and for each
  print since the service started: the shots asked for, the ones the box sent, and the ones
  missed, with the reason: no box, the box did not answer, no phone connected, or a layer too
  short to be seen between two looks. The record is kept until the service restarts.
- If the printer never says which layer it is on, the page says so: the slicer has to send
  `SET_PRINT_STATS_INFO` for layer pictures to work. If the printer cannot be asked, the page
  says that too, and a print is never taken as over because one question went unanswered.
- The plugin asks Moonraker how the print is going, about once a second during a print and
  every few seconds otherwise. It still sends the printer no commands and changes nothing on it.
- A paused print takes no pictures, because its layer does not move.

### 0.0.5

The ESP32-S3 box is now found when it is plugged into a Snapmaker U1.

- On the first try on a U1, on 2026-11-19, the page listed the S3 among the printer's serial
  devices but said "not a box name" and never spoke to it. MicroPython on the S3 names its USB
  serial after Espressif, not after MicroPython as was guessed. The plugin now also speaks to a
  device whose name starts that way, still only with `hello`, and still never to one whose name
  says Klipper.
- Nothing else changed: no pictures during a print yet, no G-code, no change to the printer.

### 0.0.4

The test shot now reports what the box answered, instead of saying it did not answer.

- In 0.0.3 the box fired the camera but the page said "The box did not answer", whether the
  phone was connected or not. The box's answer can arrive over USB in more than one piece, and
  the plugin read only the first piece and gave up on the rest. It now waits for the whole
  line, up to the same 2 seconds. Found the first time the button was pressed with a real box,
  on 2026-11-18.
- Finding the box is more reliable for the same reason: its first answer to `hello` can arrive
  in pieces too, and before this it was found only because `hello` is asked more than once.

### 0.0.3

A test shot button: the first time the page can make the camera take a picture.

- With a box found, press **Fire a test shot** on the page. The printer asks the box to fire
  once, and the page says what the box answered for each of its outputs. Over Bluetooth that is
  "sent", or why not: no phone connected, or a phone connected on a link that is not encrypted
  yet. The box cannot know whether the camera took the picture, so the page never claims it did.
- Worth having before anything fires during a print: it shows the whole chain, from the page
  through the printer and the box to the camera, working or not, while you are standing next
  to it.
- A box that does not answer a test shot is let go and looked for again a few seconds later,
  as a box that stops answering already was.
- The button sits behind the same login as the rest of the printer's web interface, and it
  only takes a request sent as JSON, so a page on another site cannot fire your camera.
- Still no pictures during a print, and still no G-code and no change to the printer.

### 0.0.2

The plugin now looks for the box, the small USB board that will fire the camera, and shows on
its page what it finds.

- Every few seconds the service looks through the printer's serial devices by name. It opens
  only a device whose name starts like a box's, says `hello`, and keeps it if the device
  answers as a box. It never opens a device whose name says Klipper, and nothing but `hello`
  is ever sent to a device that has not answered as a box.
- A box that stops answering is closed and reported, not waited on. It is looked for again
  on the next round.
- The page shows the box (its board, firmware and outputs) and lists every serial device on
  the printer by name, with whether it may be a box. That list comes from `/status`, which is
  guarded by the same login as the rest of the printer's web interface, because the names
  carry the devices' serial numbers.
- If the printer's Python cannot open serial ports, the page says so and the plugin keeps
  running.
- Still no pictures: the box is found and named, nothing more.

### 0.0.1

The first package: it installs, and that is all it does.

- Places a small supervised service on the printer and a page at `/layer-intervalometer/` that
  says which version is running.
- Adds a health check at `/layer-intervalometer/health`, which answers without asking the printer
  anything, so it still answers when Moonraker is the thing that is broken.
- Takes no pictures yet. It sends the printer no commands and changes nothing on it, and
  installing it restarts the web server only, never Klipper or Moonraker.

This version exists so that everything after it is added to something that is already known to
install, start and uninstall cleanly.

## The park macro (`park-macro/`), 0.0.1 and 0.0.2

### 0.0.2

The head now goes to the spot and back at your printer's own top speed and acceleration (the
`max_velocity` and `max_accel` in printer.cfg), instead of whatever the slicer had set for the
layer. On the first layers that was a slow first-layer acceleration, and the park crawled. The
speed and acceleration the print had are put back as soon as the head is back. Works with every
Layer Intervalometer from 0.0.14 on; 0.0.14 and 0.0.15 still ask for 150 mm/s, which is kept.

### 0.0.1

The first version: the `LI_PARK_SHOT` macro, for parked pictures with Layer Intervalometer 0.0.14
or newer. It does nothing unless the plugin has asked for a park, so a file sliced with the line
prints as before without the plugin. It lives in its own package so that the plugin's updates
never restart Klipper; this one restarts Klipper when it is installed.

## The USB camera companion (`usb-camera/`), 0.0.1 and 0.0.2

### 0.0.2

- **A crash in the camera library no longer ends the companion.** The camera now runs in a
  process of its own. If gphoto2's library crashes there (it did once, on a computer, with a
  Canon EOS 1000D), that shot is answered "camera crashed", the companion stays up, and the
  camera process is started again within a few seconds, so the next shot goes through. Before,
  the whole companion ended, and Layer Intervalometer lost the box until it was restarted.
- **The camera is left alone between shots.** The camera's messages are read only for a few
  seconds after each shot, to log the new file, instead of all the time. Reading them all the
  time is where the crash happened.
- 0.0.1 took 7 pictures on a Canon EOS 1000D from a computer, each logged as a file on the card.

### 0.0.1

- **First version: a camera on the printer's USB, for Layer Intervalometer 0.0.19 and later.** It
  finds a camera gphoto2 can release on the printer's USB, and presses its shutter whenever Layer
  Intervalometer asks, answering it as a box does with the output "usb". The pictures stay on the
  camera's card, and the log says which shot became which file. Tried with pretend cameras only;
  not yet with a real camera or on a printer.
