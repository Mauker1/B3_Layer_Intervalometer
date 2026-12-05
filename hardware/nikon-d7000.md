# Nikon D7000: what is known about the test camera

The maintainer's own camera, used here as the test camera for the cable, infrared and USB outputs
(DESIGN.md, sections 4.8 and 6). Nothing in this file makes the plugin a D7000 plugin.

State on 2026-11-17, brought up to date on 2026-11-27. It began as desk research, done before
the shutter cable arrived, and every line says where it comes from:

- **(Nikon p. N)**: Nikon's D7000 User's Manual, printed page N. It was read through a third-party
  mirror of the manual whose text lost the menu option lists and the body diagrams, so an option
  list or a position on the body is never from this source.
- **(Nikon news)**: Nikon's own announcement of the camera, 2010-09-15.
- **(community)**: a forum post, a project's own page or a hobbyist write-up, listed under
  "Sources". "Other model" means the post is about a different Nikon body.
- **(inferred)**: a conclusion, or a recollection with no source behind it.
- **(measured)**: read off the maintainer's own camera; the entry under "Measured" at the end
  has the date and the details.

What a camera does is read off the camera, the same as a board. A line here becomes a fact when
its check in DESIGN.md section 8 has run; the answer then goes under "Measured" at the end of this
file, with its date, and the line above it is corrected.

## What this changes in the design

1. **Manual focus is the advice, for a different reason than first thought.** The manual says
   that with autofocus on the camera refuses a release it cannot focus for. On his camera, as it
   is set, a cable shot on autofocus focused and then released even when focusing failed
   **(measured)**, so what autofocus costs there is a frame out of focus and a release delayed by
   the focus hunt, not a lost frame. Which setting makes the difference was not read (Custom
   Setting a2, AF-S priority selection, is the likely one; inferred).
2. **Infrared excludes the cable and the servo on this body** **(measured)**. Infrared needs the
   release-mode dial on its remote position, and in that position neither the camera's own
   shutter button nor the cable releases; both only focus.
3. **Infrared has a ceiling.** The camera leaves remote mode after a wait of 1 minute by default,
   and the longest choice is 15 minutes **(measured)**. A layer longer than the wait loses the
   camera.
4. **On the cable, the focus line is the wake signal.** The only sleep found in the manual is the
   exposure meters switching off, and a half-press brings them back. Closing the cable's focus
   line wakes the camera, and the shutter line is dead while it sleeps **(measured)**.
5. **Nikon says not to connect the camera through a USB hub.** The third story plans exactly that.
6. **Every layer is one cycle of a mechanical shutter** that Nikon tested to 150,000 cycles.

## Shutter cable (the accessory terminal)

What Nikon says is little: the terminal takes the MC-DC2 remote cord and the GP-1 GPS unit
(Nikon p. 281), and the cord can hold the shutter open on the bulb setting (Nikon p. 73). No
pinout and no voltages.

The pinout, from one hobbyist page (community: pinouts.ru):

| Pin | Signal | Note |
| --- | --- | --- |
| 3 | Ground | |
| 4 | +5 V | not needed for a release |
| 5 | Focus | short to ground to focus |
| 6 | Shutter | short to ground to take the picture |
| 7 | GPS data in | 4800 baud, TTL, NMEA |
| 8 | +5 V while the meter is on | the page itself marks this one with a question mark |

The same page says the plug has 10 contacts, not 8, and lists nothing for pins 1, 2, 9 and 10.

Three claims had no source; check 11 settled all three on 2026-11-27 (the tables are under
"Measured"):

- **The plug of his Vikye cable:** tip shutter, ring focus, sleeve common, the usual convention
  **(measured)**. Which pad of the trigger shield's jack goes to which contact is still item 5 of
  the open list in `trigger-shield-pin-map.md`.
- **Both lines:** from sleep, closing the shutter line alone does nothing; focus first and then
  the shutter, or both at once, takes the picture **(measured)**. Whether the shutter line alone
  fires while the camera is already awake was not tried.
- **The voltages:** focus about 2.8 V to sleeve, awake or asleep; shutter about 3 V while awake
  and 0 V asleep. Closed, about 0.6 mA flows on focus and about 1.1 mA at most on shutter
  **(measured)**. An earlier research sheet of the maintainer's
  (`nikon-d7000-shutter-release-handoff-v3.pdf`, kept outside this repo) said 3.3 to 5 V with no
  source.

Other notes:

- **The focus lead.** DESIGN.md proposes 200 ms and the earlier sheet used 500 ms. On manual
  focus none is needed: both lines closed at the same moment released a sleeping camera
  **(measured)**. On autofocus the camera holds the release itself until focus is found or fails
  **(measured)**, so a lead changes nothing there either (inferred).
- **Autofocus refuses shots.** The default for single-servo autofocus is focus priority
  (Nikon p. 296), and "the camera is not in focus" is a listed cause of a disabled shutter release
  (Nikon p. 300). On his camera, as it is set, a cable shot on autofocus released after a failed
  focus **(measured)**; Custom Setting a2 was not read.
- **For our own carrier board:** a PC817 has four pins, 1 anode, 2 cathode, 3 emitter, 4 collector
  (inferred: recalled from the part's datasheet and not looked up, so check it before soldering).
  The earlier sheet gives emitter 4 and collector 5, which is the numbering of the six-pin 4N35.

## Infrared remote (ML-L3)

Switching it on: release-mode dial to the remote position, then "Remote control mode" in the
shooting menu (Nikon p. 80), which offers:

| Mode | What the remote's button does | Source |
| --- | --- | --- |
| Delayed remote | The picture is taken 2 s after the press | Nikon p. 80, 81 |
| Quick-response remote | The picture is taken at once | Nikon p. 80, 81 |
| Remote mirror-up | First press raises the mirror; a second press, or 30 s, takes the picture | Nikon p. 80, 81 |

How long the camera stays in remote mode:

- Custom Setting c5, "Remote on duration", default 1 min (Nikon p. 215, 296). With no operations
  for that period, remote shooting ends and the exposure meters turn off (Nikon p. 215).
- The choices under c5 are 1, 5, 10 and 15 minutes, and his camera is set to 5 **(measured)**. A
  thread about the D7500 lists the same four (community, other model).
- Whether each shot restarts the wait: the manual does not say. A D7500 owner writes that a
  picture taken with the remote restarts it (community, other model).
- After the wait has run out, the remote does nothing until the camera's own shutter button is
  pressed halfway (Nikon p. 215, 300). Whether closing the cable's focus line counts as that
  half-press was not found.
- There is no harmless signal to keep the camera in remote mode with: the remote has one command,
  and it takes a picture (inferred, as DESIGN.md section 6 already says).

Where the sensors are: the body has two, named "infrared receiver (front)" and "infrared receiver
(rear)" (Nikon p. 3, 5), and the remote works from 5 m or less, aimed at either (Nikon p. 81). The
diagrams did not come through. Going by the order of the part numbers, the rear one sits in the
right-hand group of controls on the back, and the front one is remembered as being on the grip
(inferred, both).

What else the manual says about remote mode:

- With single-servo autofocus the camera focuses before the picture, and returns to stand-by
  without taking one if it cannot focus. It does not adjust focus in continuous-servo autofocus or
  in remote mirror-up (Nikon p. 82).
- Pressing the camera's own shutter button all the way down "will not release the shutter"
  (Nikon p. 82). Neither does the cable: with the dial on remote, the button and the cable both
  only focus **(measured)**. A servo pressing that button can do no more than the button
  (inferred).
- If the flash is needed, the camera answers the remote only once the flash has charged
  (Nikon p. 82). Keep the flash down.
- Bright light can interfere with the remote (Nikon p. 300).
- Remote mode costs battery: Nikon advises a shorter c5 time for longer battery life
  (Nikon p. 215), and a D7500 owner says it runs the battery down quickly (community, other
  model).

The burst a remote sends, as two hobbyists captured it. Carrier about 38 kHz, durations in
microseconds, and the whole burst is sent twice:

| Capture | On | Off | On | Off | On | Off | On | Gap before the repeat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| From a clone of the remote (community: cuvoodoo) | 2000 | 28000 | 400 | 1580 | 400 | 3580 | 400 | 63200 |
| From an ML-L3, in a sketch written for a D50 (community: Adafruit) | 2080 | 27000 | 440 | 1500 | 460 | 3440 | 480 | 65000 |

Neither capture was tried on a D7000.

## USB

- Nikon's own Camera Control Pro 2 controls this camera from a computer and can save the pictures
  straight to the computer's disk (Nikon p. 281). So the camera does take a release command over
  its USB cable.
- "Connect the camera directly to the computer; do not connect the cable via a USB hub or
  keyboard" (Nikon p. 180). The steps on that page offer no choice of USB mode.
- Which USB mode the camera speaks is unsettled. An owner's list of his Setup menu has no USB
  entry, and another poster in the same thread says the protocol is fixed with no menu
  (community: Nikonites). A review's specification table says "Mass storage / PTP" (community:
  DPReview). What is remembered is the picture transfer protocol only, with no menu (inferred).
- His camera's Setup menu has no USB entry **(measured)**, so there is no mode to choose there.
- Tools: the gphoto project's own page on remote control lists the D7000 with every control and
  live view (community). digiCamControl, on Windows, lists it as compatible (community: Tether
  Tools).
- Where the picture lands was not found for this body. On a Nikon D700, a write-up of 3D print
  timelapses sets gphoto2's `capturetarget=1` to keep pictures on the card, fires
  `--trigger-capture` once per layer, and collects the card after the print (community, other
  model: Jeff Geerling). That write-up is the third story's shape, done with OctoPrint.

## Power and staying awake

- **Meters off.** Custom Setting c2, "Auto meter-off delay", default 6 s: with no operations the
  displays and the exposure meters switch off, and a half-press of the shutter button brings them
  back (Nikon p. 39, 214, 296). The choices under c2 are 4 s, 6 s, 8 s, 16 s, 30 s, 1 min, 5 min, 10 min, 30 min and No limit; his camera is set to 8 s
  **(measured)**. With No limit the meters never switch off, so the cable's shutter line would
  stay powered and nothing would need waking, at a cost in battery not yet known (inferred).
- **Monitor off.** Custom Setting c4, defaults: playback 10 s, menus 20 s, information display
  10 s, image review 4 s, live view 10 min (Nikon p. 215, 296). His camera: playback 10 s, menus
  20 s, information display 20 s, image review 1 min, live view 10 min **(measured)**.
- **No deeper sleep was found.** c2, c4 and c5 are the only timers in the pages that were read
  (Nikon, by absence). So on the cable the focus line should always wake the camera (inferred).
- **Battery.** One EN-EL15 gives about 1050 shots by the CIPA test, which fires the flash on every
  other shot, and about 4500 by Nikon's own test (Nikon p. 321). What shortens it: the monitor, a
  half-press held down, repeated autofocus, NEF (RAW) pictures, slow shutter speeds, vibration
  reduction (Nikon p. 321). No figure was found for hours of idling, which is what a long print
  is.
- **Mains.** An EP-5B power connector goes into the battery chamber and an AC adapter plugs into
  it (Nikon p. 282). The adapter is the EH-5a (Nikon news); the EH-5b is remembered as its later
  equivalent (inferred). Nikon recommends a full battery or the adapter for long exposures
  (Nikon p. 73).
- **Shutter wear.** The shutter was tested for 150,000 cycles (Nikon news). The body is remembered
  as having a mechanical shutter only, with no silent way to take a still (inferred).

## Camera settings for a timelapse

| Setting | Value | Why | Source |
| --- | --- | --- | --- |
| Focus | Manual, on the body and on the lens | A release the camera cannot focus for is refused | Nikon p. 82, 300 |
| Exposure | Mode M, fixed ISO, automatic ISO off | Frames that match each other | inferred; the D700 write-up does the same (community) |
| White balance | A fixed setting, not automatic | The same | inferred |
| Image review | Off | The monitor shortens battery life | Nikon p. 321 for the cost; the choice is inferred |
| Long exposure noise reduction | Off | Listed cause of "camera is slow to record photos" | Nikon p. 300 |
| Viewfinder | Eyepiece cap on | Light through the eyepiece can change the exposure | Nikon p. 81, 157 |
| Flash | Down | The camera waits for it to charge | Nikon p. 82 |
| Exposure delay mode (d11) | Off, which is the default | It adds about a second per shot | Nikon p. 296 for the default; the second is from Ken Rockwell (community) |

What limits the pace: the body shoots up to 6 frames a second (Nikon news), so at one picture per
layer it is never the limit. What adds time to a shot is delayed remote mode (2 s), exposure
delay mode, long exposure noise reduction and autofocus (inferred from the pages above).

## The built-in interval timer

What it is (Nikon p. 155 to 158): it starts at once (about 3 s after the settings are confirmed)
or at a clock time, then takes a chosen number of shots at a fixed interval, for a chosen number
of intervals. It cannot be used with the remote or the self-timer release mode. Its settings
cannot be changed while it runs. It skips an interval that is 8 s overdue (the previous shots not
done, the buffer full, or no focus), and turning the release-mode dial pauses it.

Why it does not do this plugin's job (inferred): it runs on the clock, and nothing outside the
camera can start it, pace it or pause it. Layers are not equal in time, a paused print would keep
being photographed, and the camera never learns that the print has ended.

Where it does help (inferred): as a rehearsal. It can run the camera for hours with no box and no
printer, which is check 10.

## Not found

- Whether a shot restarts the c5 wait on this body.
- Whether closing the cable's focus line brings back an expired remote mode.
- Exactly where on the body the two receivers are.
- Anything from Nikon on the terminal's pins or voltages (check 11 measured them, on one cable
  and one body).
- The D7000's entry in libgphoto2's source, which would say what that library can do with it.
- On USB: where the picture lands, whether the camera stays awake, whether its own buttons are
  locked meanwhile, how long a shot takes, and whether it works through a hub.
- How long a battery lasts while the camera idles.
- The interval timer's largest counts, and whether a press on the cable during a run adds a
  frame.

## Measured

- **2026-11-27, the shutter cable fires the camera from Bambu's kit** (reported by Mauricio):
  the Vikye MC-DC2 cable from the 2.5 mm socket of Bambu's trigger shield into the camera's
  accessory terminal, the kit's Core on its stock firmware, three presses of the button on the
  shield, three pictures. So the cable is good, and the camera releases on a cable closure
  made by the kit. The camera's mode was on automatic and the kit ran on USB power alone. The
  lens was on manual focus (corrected by him the same evening; it was first reported as
  autofocus). Not known: which contacts the kit closes, so this does not answer check 5 (our own
  pins).

- **2026-11-27, check 11, the bare cable** (reported by Mauricio): the Vikye cable in the
  camera, release mode S, the multimeter and a piece of wire on the 2.5 mm plug. Each closure was
  made after the displays had gone dark (meters off), once with the lens on manual focus and once
  on autofocus.

  | Between | Awake (just after a half-press) | Asleep (meters off) |
  | --- | --- | --- |
  | Tip and sleeve | about 3 V | 0 V |
  | Ring and sleeve | about 2.8 V | 2.8 V |
  | Tip and ring | 0 V | 0 V |

  | Closed, from sleep | Manual focus | Autofocus |
  | --- | --- | --- |
  | Tip to sleeve alone | nothing seen | nothing seen |
  | Ring to sleeve alone | the camera wakes (its information light on for a moment) | the camera wakes and focuses |
  | Ring, then tip while ring is held | a picture | focuses, then a picture, also when focusing fails |
  | All three at once | a picture | the same as the line above |

  Current through the meter in place of the wire: about 0.58 mA on focus, about 1.1 mA at most
  on shutter. What it settles: tip is shutter, ring is focus, sleeve is common; the focus line
  wakes the camera; from sleep the shutter line alone does nothing, so focus has to close first
  or at the same moment; on manual focus no focus lead is needed. Tip to ring reading 0 V while
  asleep, with ring at 2.8 V, suggests the shutter line floats while the camera sleeps
  (inferred).
- **2026-11-28, check 13, first half** (reported by Mauricio): our own infrared light (TSAL6200,
  about 95 mA, 38.4 kHz, the cuvoodoo timings sent twice with the 63.2 ms gap), dial on remote,
  quick-response remote: aimed straight at the front or the rear receiver, it fired the camera up
  to 3.8 m every time and sometimes at 4 m.
- **2026-11-28, check 12, short run** (reported by Mauricio): manual focus, live view off, 22
  minutes untouched (17:44 to 18:06), then the box's button: picture taken in under a second, a
  second press faster. Then untouched from 18:06 to 20:12 (2 h 6 min): the first press took the
  picture.
- **2026-11-28, check 5, through the box** (XIAO C3 on the trigger shield, pins driven by hand
  at the board's prompt; reported by Mauricio): focus alone (GPIO 4, 2 s) on autofocus: the
  camera focused, no picture. Shutter alone (GPIO 3) with the camera awake: no picture, so on
  this body the shutter line does nothing without the focus line, awake or asleep. On manual
  focus, focus held 2 s, then shutter 300 ms: a picture. On autofocus the same with a 2 s lead
  gave no picture while the lens was still hunting; with a 3 s lead it took the picture. Both of
  those were in live view (contrast-detect, slow). Retested through the viewfinder (phase-detect),
  a 2 s lead on autofocus took the picture. So the camera releases only once focus has finished
  (found, or given up, as check 11 saw), and a shot whose focus lead is shorter than the focus
  takes is lost while the box still reports `cable=ok`; live view makes that much more likely.
- **2026-11-27, check 8, the dial on remote** (reported by Mauricio): a full press of the
  camera's own button only focused, and so did the cable; no picture either way. So infrared
  excludes the cable and the servo on this body.
- **2026-11-27, check 7, the menus** (read off the camera by Mauricio): c2, auto meter-off delay,
  set to 8 s, choices 4 s, 6 s, 8 s, 16 s, 30 s, 1 min, 5 min, 10 min, 30 min and No limit (the list sent the same evening). c4, monitor off delay: playback 10 s, menus 20 s,
  information display 20 s, image review 1 min, live view 10 min. c5, remote on duration, set to
  5 min, choices 1, 5, 10 and 15 min. No USB entry in the Setup menu. Firmware version A 1.02,
  B 1.03, and a third line 1.006 (reported as "C"; on Nikon bodies that line is usually "L", the
  lens distortion data; inferred).

Checks 9, 10, 12 and 13 of DESIGN.md section 8 fill in the rest.

## Sources

Read on 2026-11-17.

- Nikon D7000 User's Manual, through a mirror: https://www.manualsdir.com/manuals/431226/nikon-d7000.html
- Nikon's announcement of the D7000: https://www.nikon.com/company/news/2010/0915_d7000_02/
- pinouts.ru, the accessory terminal: https://pinouts.ru/DigitalCameras/nikon_d90.shtml
- Nikonites, "Remote on Duration (ML-L3) Limit too Short" (D7500): https://nikonites.com/forum/posts/678132/
- Nikonites, "Does the D7000 have a PTP mode?": https://nikonites.com/forum/goto/post?id=498241
- DPReview's D7000 review, specifications: https://www.dpreview.com/reviews/nikond7000/9
- gphoto, "Remote controlling cameras": https://gphoto.sourceforge.io/doc/remote/
- Tether Tools, digiCamControl compatibility: https://tethertools.com/tethering-software/digicamcontrol/
- Jeff Geerling, 3D print time-lapses with a Nikon D700: https://www.jeffgeerling.com/blog/2021/beautiful-3d-print-time-lapses-my-nikon-d700-and-octolapse/
- Adafruit, "Making an intervalometer": https://learn.adafruit.com/ir-sensor/making-an-intervalometer
- cuvoodoo, `ir_nikon.c`: https://git.cuvoodoo.info/kingkevin/stm32f1/src/branch/clock_jockey/lib/ir_nikon.c
- Ken Rockwell, D7000 custom setting menus: https://www.kenrockwell.com/nikon/d7000/users-guide/menus-custom.htm
