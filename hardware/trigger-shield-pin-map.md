# Trigger shield pin map (board A00285-04, "ShieldX13")

The shield of a commercial timelapse trigger kit, used here as test hardware only: it lets the
first shots happen before our own carrier board exists (DESIGN.md, section 7).

State on 2026-11-16. Everything under "Measured" comes from the maintainer's worksheet, collected
14 to 16 November 2026 with a multimeter, and was checked against close-up photos of the board
where a photo can show it. Everything under "Not measured yet" is open.

Socket holes are named by strip and position: the L strip is the one nearer the jack, the R strip
the other, and hole 1 of each is the one nearest the antenna mark printed on the board.

## Measured

| Function | Socket hole | Core label (GPIO) | How it is wired | Level |
| --- | --- | --- | --- | --- |
| Shutter (K1) | L1 | 3 | pin, 1 kohm, J3Y transistor, optocoupler | high = fire |
| Focus, likely (K2) | L2 | 4 | same | high = on |
| Servo signal (K3) | L7 | 10 | same, the servo side of K3 not traced yet | not known yet |
| Button | L5 | 7 | 10 kohm pull-up to 3V3 on the shield, button to GND | low = pressed |
| RS-485 receive (U1 leg 1) | R8 | 2 | the chip drives this line whenever powered | leave unconnected |
| RS-485 direction (U1 legs 2 and 3) | R7 | 1 | 10 kohm pull-down | leave unconnected |
| Ground | L8 | GND | | |
| 3.3 V | R3 | 3V3 | feeds the optocoupler lights (1 kohm each) and the button pull-up | |
| 5 V | R2 | 5V | does not reach the servo header's 5 V pin | |

Other facts:

- Socket: two strips of 8 holes at 2.0 mm pitch. Standard 2.54 mm jumper wires and boards do not
  fit. A 2.0 mm pitch pin header does.
- Parts: K1, K2, K3 are 357C optocouplers, each with a J3Y transistor beside it. U1 is a
  CA-IF4820HS RS-485 transceiver. The converter chip is marked GW 80D5L.
- Servo header P1, from the jack side: signal, 5 V, ground. Ground reaches the GND hole.
- Jack J1: both optocoupler emitters share one pad; the K1 collector and the K2 collector each
  have their own. Which plug contact (tip, ring, sleeve) each pad is stays open. On the camera's
  cable, tip is shutter, ring focus and sleeve common (DESIGN.md check 11, measured 2026-11-27),
  so the shared emitter pad is expected on the sleeve (inferred).
- The transistor bases have no pull-down, so our firmware sets these pins low first thing.
- The ET580 meter's diode test reads open across these optocoupler lights; they work.

## The Core's own pins

From CyberBrick's pinout diagram of the Controller Core, seen 2026-11-16. It confirms that the
labels beside the socket holes are GPIO numbers.

- The Core's own RGB light is on GPIO 8. It is on the Core, not on the shield, so a XIAO does not
  have it.
- The Core's user key is on GPIO 9, which is also the chip's boot pin. Hole L6 carries it.
- T0 is GPIO 21 (UART transmit) and R0 is GPIO 20 (UART receive).
- GPIO 0 and 1 (holes R6 and R7) double as the 32 kHz crystal pins.

## Not measured yet

1. Part C: the voltage on the servo header's 5 V pin with the kit on USB alone. Expected to be
   near zero, because that pin does not reach the core's 5V hole.
2. Which leg of K3 goes to the servo signal pin, and whether a resistor pulls that pin to 5 V or
   to ground. This decides whether the servo signal is inverted.
3. The RGB light's data hole. Candidates are the unmapped holes: L3 (5), L4 (6), L6 (9), R4 (T0),
   R5 (R0), R6 (0).
4. U1 legs 4, 5 and 8. Not needed for our board; only for completeness.
5. ~~Which jack pad goes to which plug contact~~: settled by function on 2026-11-28 (DESIGN.md
   check 5): K2's pad (GPIO 4, L2) is the ring, focus; K1's pad (GPIO 3, L1) is the tip,
   shutter; the shared emitter pad is the sleeve. Not traced with the meter; the camera's
   behaviour leaves no other assignment.

## Planned wiring to a Seeed XIAO ESP32-C3

The XIAO brings out the same GPIO numbers the shield uses, so the firmware can use one pin table
for both. The XIAO pad names are from Seeed's documentation and my memory of its pinout; check
them against the card in the box before soldering.

| Shield hole | Goes to XIAO pad | GPIO | For |
| --- | --- | --- | --- |
| L1 | D1 | 3 | shutter |
| L2 | D2 | 4 | focus |
| L7 | D10 | 10 | servo signal |
| L5 | D5 | 7 | button |
| R3 | 3V3 | | shield logic supply |
| L8 | GND | | ground |
| R7, R8 | nothing | | RS-485, unused |
| light's hole, once known | D3 or D4 | 5 or 6 | RGB light |

Parts this needs: two 1x8 pin headers at 2.0 mm pitch, and thin wire to solder between them and
the XIAO.
