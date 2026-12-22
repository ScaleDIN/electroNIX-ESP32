# Handoff: the next three clock boards

Written 2026-12-22. Nothing below is started. Branch `claude/blissful-sagan-79r84o`.

| # | Board | Tubes | Form |
|---|---|---|---|
| A | 6-tube Z573M | 6 × Z573M (HH:MM:SS) | one board, 150 × 66 mm |
| B | Stacked flat-face clock | 4 × NL-8422 plus 2 × IN-17 for seconds, in line (IN-12 later) | two boards, stacked |
| C | IN-18 clock | 4 × IN-18 (HH:MM) | probably two boards or one large one |

**Do first:** build and test the 4-tube Z573M board (`kicad/`, routed, Gerbers
made). All three reuse its USB, ESP32, converter and driver circuits, so a
fault there would be copied. Suggested order after that: A, B, C. C runs
the stock firmware but needs about twice the HV current, at 200 V.

**Decided by the owner:** no buzzer and no RTC on any board; 2 layers where
possible; hand assembly; tubes in sockets; copper rules by net type.

"Unverified" below means: check against a real part or the original data
sheet before drawing copper.

## 1. Common to all three

- **Circuit:** as `source/gen.py`. 10 shared cathode switches (MMBTA42), one
  high-side anode switch per tube (MMBTA42 + MMBTA92), off-cathode clamp to
  about 32 V (KBIAS), USB-C, CH340C, ESP32-WROOM-32E, no buttons.
- **Net classes (clearance / track, mm):** HV_Switch 0.4/1.0 (draw as solid
  copper), HV 0.4/0.3, Power_5V 0.2/0.8, Power_3V3 0.2/0.5, GND 0.2/0.5,
  USB 0.2/0.25, Clock (PWM) 0.3/0.25, Analog 0.3/0.2, Default 0.2/0.2.
- **HV clearance** of 0.4 mm relies on solder mask. Bare pins, sockets and
  board-to-board connectors need more.
- **Converter placement:** fuse, bulk cap, L1, Q3, ladder, running away from
  the USB connector. Whole ground on the other side. Sense divider top
  (430k) at the converter, 100 nF at the ESP32 pin.
- **Hand assembly:** HandSolder footprints, thermal spokes on 5 V and
  switch-node parts except L1/Q3/regulator, vias clear of pads, two 1.5 mm
  holes under the ESP32, test pads for GND/5V/3V3/HV.
- **Firmware:** `BOARD_ELECTRONIX_3` (4 tubes) and `BOARD_ELECTRONIX_4_6T`
  (6 tubes) have the right GPIO map and should run as they are. Both have the
  buzzer enabled on GPIO0; with none fitted this is harmless. `BOARD_HAS_RTC`
  is already 0. Tidier: add USB profiles with `BOARD_HAS_BUZZER 0`,
  `BOARD_HAS_RTC 0`, and optionally `BOARD_USE_SERIAL 1` for a USB log.

## 2. Tube sockets for NL-8422 and IN-18 (owner's drawing)

Single-pin sockets for **1 mm tube pins**, 15 mm long:

| Section, top to bottom | Diameter | Length |
|---|---|---|
| Split contact | 1.5-1.55 mm | 5.0 mm |
| Shoulder, sits on the board | 1.9 mm | 1.8 mm |
| Body, goes in the hole | 1.5 mm | 3.5 mm |
| Tail | 0.6 mm | 4.7 mm (reference) |

- **Hole 1.6 mm, pad about 2.5 mm.** The shoulder overlaps the hole by only
  0.15 mm a side. No tolerances on the drawing: measure a few first.
- Socket top is 6.8 mm above the board. On a 1.6 mm board the body sticks out
  1.9 mm underneath and the tail reaches 6.6 mm. Trim it, or allow for it in
  the stack.
- **Jig:** same idea as `source/jig.py`, with 0.75 mm tail holes. Needs a gap
  of at least 1.9 mm; two 1.6 mm spare boards (3.2 mm) work. Tails then stick
  out 1.8 mm below the jig.
- These are **not** the pins used on the Z573M boards (1.35/1.48 mm body,
  0.5 mm tail).
- IN-12 pins are also 1 mm, so the same socket should suit if it's added.

## 3. Board A: 6 × Z573M

State: schematic done, `kicad-6tube/` has the old placement and no tracks.
145 parts. 6 adapters and 156 plug-in pins per clock.

Differences from the 4-tube layout:

| Part | Do | Why |
|---|---|---|
| Converter | Mirror it, to the left of USB (USB is at x = 75) | as on the 4-tube board |
| C19 | Move from the left edge to the free area at the back left | shorter HV path |
| D2 light sensor | Move from the left colon (x = 49) to the right (x = 101) | the converter needs its place; nearer the ESP32 |
| U3 CH340C | Move towards USB, about x = 94 | short USB pair, room by the ESP32 |
| Cathode drivers | Re-order for six tubes | fewer crossings |
| Adapter holes | 1.55 to 1.6 mm (board and library) | the pins used |

Tubes are at x = 12, 34, 64, 86, 116, 138 and y = 35.

Open points:
- L1 `WE 7447715220` (22 uH) was inferred from the 33 uH part's number. Check
  that it exists and that I_sat is at least 3 A.
- Total current is estimated at 0.5-0.8 A.
- Needs its own pin jig: `source/jig.py` reads the rings from the board, but
  its text assumes the 4-tube size.

## 4. Board B: 4 × NL-8422 + 2 × IN-17, stacked

**Owner's decisions:** NL-8422 only for now (IN-12 later, see the end of this
section); seconds beside HH:MM, in line; the tubes do have inner pins 13/14.

All of these tubes are read from the end, so the tube board is the clock's
face and the electronics board sits behind it.

### Tube data

| | NL-8422 (= Burroughs B-5991) | IN-17 |
|---|---|---|
| Face, mm | 20.1 × 25.9 max | 14 × 20 max |
| Digit height, mm | 15.5 | 9 |
| Glass height, mm | 21.9 seated, 28.4 with pins | 22 max |
| Connection | pins, 1 mm sockets | wire leads, 0.4 mm, at least 35 mm long |
| Strike, V max | 170 | 170 |
| Maintain, V | not given | 120 min at 1.5 mA |
| Supply, V min | 170 (200+ advised) | **200** |
| Current, DC | 3.5 mA max (1.5-3.0 in test) | 1.5-2.5 mA |
| Current, multiplexed | **not given** | **3.5-7 mA peak, 0.2-0.7 mA average** |
| Pulse | not given | at least 80 us, duty at least 1/25 |

**Pin order** (both data sheets number from below):

| Pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 8422 | anode | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 | internal |
| IN-17 | anode | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | cut short (key) |

The two tubes run in **opposite digit order**, so the cathode bus crosses over
between HH:MM and seconds.

**Pin positions**, mm from the tube centre, **seen from below**, y up.
Mirror x for the board's top view.

| 8422 pin | x, y | | IN-17 lead | x, y |
|---|---|---|---|---|
| 12 / 6 | 0, ±8.64 | | 10 / 3 | 1.2, ±5.63 |
| 1 / 5 | 3.79, ±7.76 | | 11 / 2 | 2.75, ±3.8 |
| 2 / 4 | 5.59, ±4.32 | | 12 / 1 | 2.75, ±1.4 |
| 3 | 5.59, 0 | | 9 / 4 | -1.2, ±5.63 |
| 11 / 7 | -3.79, ±7.76 | | 8 / 5 | -2.75, ±3.8 |
| 10 / 8 | -5.59, ±4.32 | | 7 / 6 | -2.75, ±1.4 |
| 9 | -5.59, 0 | | | |

- **8422 pins 12, 13, 14** are internal connections: connect them to nothing.
  13 and 14 sit on a 5.33 mm radius inside the ring. On the sockets they end
  about 0.3 mm above the board, so keep copper and tracks away and drill a
  2 mm unplated hole under each. **Measure their positions on a tube.**
- **8422 upright:** pin 12 at the top.
- **IN-17 upright:** the sheet says its digit position is only indicative.
  Light one tube before fixing the rotation.
- **IN-17 pads:** 0.8 mm hole, 1.5 mm pad (leads are 2.4 mm apart).

### Mounting
- 8422 in the sockets of section 2: the glass top is 28.7 mm above the board.
- IN-17: solder at least **8 mm from the glass**, bend at least 3 mm away. A
  6.7 mm spacer puts its top level with the 8422s and, soldered on the back
  of a 1.6 mm board, the joint 8.3 mm from the glass. That suits both rules.
- Leads are not sleeved: use a spacer that keeps the wires apart.

### Plan
- **Tube board (front):** sockets, IN-17s, colon neons, anode resistors.
  First guess 150 × 45 mm: four 8422s at about 23 mm pitch, two IN-17s at
  about 17 mm, plus colon gaps.
- **Electronics board (behind):** USB, ESP32, converter, all drivers. Reuse
  Board A's circuit.
- **Between them:** 10 cathodes, 6 anodes, colon lines and HV. Leave empty
  pins around the HV and anode contacts. Put a connector at each end, so the
  boards also support each other.
- **Gap:** at least the tallest part (C19 lying down is about 8 mm) plus
  trimmed tails. Start at 12 mm standoffs.

### Drive
- **HV: aim for 200 V.** The IN-17 sheet requires it, the 8422 sheet advises
  it, and 170 V is the maximum strike voltage of both. Check the ladder
  capacitors and diodes (100 V parts), C19 (250 V), the 300 V transistors,
  the feedback divider and the firmware's limits.
- **One slot in six.** For the IN-17, 0.7 mA average means at most **4.2 mA
  peak**, and the minimum is 3.5 mA: aim for about 3.8 mA. From 200 V with
  120-140 V across the tube that is roughly 15-22 k. Settle it on the bench.
- **8422:** no pulsed rating. Start near 8 mA peak (1.3 mA average), look at
  the glow, and stay under 3.5 mA average.
- **Timing fits:** the firmware's slot for 6 tubes is 1.65 ms. At very low
  brightness the pulse can drop under the IN-17's 80 us (5 % of a slot), so
  limit the minimum.

### Still needed
- Positions of 8422 pins 13/14, and one 8422 tried in the sockets.
- Which way up an IN-17 is.

### If IN-12 is added later
Same circuit, **separate tube board**. The pin order is the same as the 8422
(pin 12 is the decimal point on the IN-12B), but the pattern is larger:
0, ±9.00; 4.00, ±8.00; 5.75, ±4.50; 5.75, 0. That is 0.16-0.36 mm off per
pin, and a wrong socket can crack the glass. Face 21 × 31, digit 18, body
28 mm, 1 mm pins. DC 2.5-3.5 mA, supply 200 V min, strike 170 V max.

## 5. Board C: 4 × IN-18

| | Value |
|---|---|
| Glass | 31 mm max diameter |
| Height | 71 mm max above the pins |
| Digit | 40 mm, starting 13 mm above the glass base |
| Pins | 14, 1 mm (+0.03/-0.07), 7 mm long, РШ31 base |
| Glass tip under the base | **4 mm max diameter**, up to 11 mm long (longer than the pins) |
| Supply | **200 V min** |
| Strike | 170 V max new, **190 V max as the tube ages** |
| Maintain | about 150 V (not in the original sheet) |
| Current, DC | 4 min, 8 max mA |
| Current, 50 Hz pulsed | **2 min, 4 max mA average** |

Source: the original Soviet data sheet (section 7), except where noted.

**Pins: 18 mm circle, 24.5° steps (13 × 24.5 = 318.5°), wide gap between
pins 14 and 1.** The base drawing and the tube-tester.com drawing, both
supplied by the owner, agree. This replaces the 17.4 mm hobby figure.
**Pin 4 faces the viewer**: the original sheet says its digit position is only
schematic, so check this on a tube.

Positions for the board's **top view**, mm from the centre, x to the right,
y towards the viewer (KiCad's +y if the front edge is at the bottom):

| Pin | Connect | x | y | | Pin | Connect | x | y |
|---|---|---|---|---|---|---|---|---|
| 1 | leave open | -8.63 | 2.56 | | 8 | leave open | 8.91 | -1.25 |
| 2 | 4 | -6.79 | 5.90 | | 9 | 8 | 7.59 | -4.84 |
| 3 | 5 | -3.73 | 8.19 | | 10 | 2 | 4.90 | -7.55 |
| 4 | anode | 0.00 | 9.00 | | 11 | 1 | 1.33 | -8.90 |
| 5 | 6 | 3.73 | 8.19 | | 12 | anode | -2.48 | -8.65 |
| 6 | 7 | 6.79 | 5.90 | | 13 | 0 | -5.85 | -6.84 |
| 7 | 3 | 8.63 | 2.56 | | 14 | 9 | -8.16 | -3.80 |

- Pins 1 and 8: the original sheet says "not connected", another source says
  getter. Connect them to nothing.
- Pins 4 and 12 are both anode.
- Sockets are 3.8 mm apart, so 2.5 mm pads leave 1.3 mm.
- **Centre hole needed, 6 mm** (tip 4 mm max). With the glass resting on the sockets
  (6.8 mm), the 11 mm tip reaches 4.2 mm below the board's top face, so
  2.6 mm out of the bottom of a 1.6 mm board. Keep parts away under it.

### Drive: multiplexed, stock firmware
Chosen over direct drive because it keeps the firmware standard and reuses the
driver circuit.

- **Firmware:** `BOARD_ELECTRONIX_3`, as on the 4-tube Z573M board. 4 tubes at
  100 Hz, 2.5 ms slot each.
- **Current: about 10 mA peak, 2.5 mA average per tube.** The sheet's 2-4 mA
  average is for 50 Hz pulsed supply; if that is a half-wave sine, its peaks
  are about 6-13 mA. No rating was found for faster multiplexing. **Test one
  tube at 10 mA, 1/4 duty, for brightness and full digit glow first.**
- **Anode resistor:** start at 4.7 k, 1 W ((200 - 150 V) / 10 mA, less the
  switch drops). Settle it on the bench.

### HV supply: 200 V
- **Feedback divider: 430k / 5.23k 1 %** instead of 430k / 6.2k. The firmware
  only accepts 150-180 V (`hvSet` in `clock_core.cpp`) and assumes a ratio of
  70.35. With 5.23k the ratio is 83.2, so its 170 V setting gives **about
  201 V**, with no code change.
  - Leave the setting at 170 and the trim near 1.00. The web page reads low:
    1 V shown is about 1.18 V real. Trim by meter so that 170 shown = 201 V.
  - The over-voltage cut (setting + 12 V) is then about 215 V real.
  - Print the real voltage and this scaling on the silkscreen.
- **Load**, at 170 V for the Z573M and 200 V for the IN-18:

| | Average per tube | HV current | HV power | 5 V input at 75 % |
|---|---|---|---|---|
| 4-tube Z573M | about 1.35 mA | 5.4 mA | 0.9 W | 0.24 A |
| IN-18, 10 mA peak | 2.5 mA | 10 mA | 2.0 W | 0.53 A |

(75 % is a guess.)

- With the ESP32's 0.3-0.4 A the total is 0.8-0.9 A, close to the 1.1 A fuse.
  Check the fuse, L1, Q3 and the USB input, and what the source offers on CC.
- The diode/capacitor ladder sags with load. Simulate or measure it at 10 mA
  and 200 V before reusing it. If it can't cope, use a flyback or a plain
  boost with a 400 V FET.
- Check voltage ratings at 215 V: ladder parts (100 V), C19 (250 V), the
  300 V transistors, and KBIAS, which rises from about 32 V to 38 V.
- The supply can store enough charge to give a dangerous shock. Add a bleed
  resistor sized for the output capacitor.

### Mechanical
Tubes at least 34 mm apart plus a colon gap gives roughly 150-170 mm width.
Fit a tube board on top and electronics below, or one large board. The tubes
are tall (75 mm), so support the glass in the case, not only the sockets.

### Need before starting
- Sockets: body and shoulder diameter of 3-5, and one tried on an IN-18 pin.
- Which pin faces the viewer (pin 4 expected).
- Colon type; digits wanted (4 only?).
- Bench test of one tube at 10 mA peak, 1/4 duty.

## 6. How the 4-tube board was laid out

The scripts are in `source/layout-tools/`. They are a **record, not a tool**:
coordinates and file names are for the 4-tube board, and they expect working
folders (`k/`, `nH/`, `hs/`, `fin/`) that are not in the repo.

| Step | Script |
|---|---|
| Placement, net classes, hand-laid copper, ground stubs | `layout.py` |
| Router file, in a new process so the classes load | `exp.py` |
| Autoroute | `route.sh` (Freerouting 2.4.1, `-inc GND`) |
| Read the result back, clean up, pour ground | `ses2json.py`, `fin.py` |
| Last few nets | `patch.py` (moves only conflicting segments; better than `maze.py`) |
| Ground islands, labels | `hand4.py`, `last.py` |
| Hand-assembly changes | `hand2.py` to `hand5.py`, `prune.py` |

Lessons:
- Hand-laid tracks must end exactly on pad centres, or the router ignores them.
- Set net classes in the `.kicad_pro` first, then reload before exporting.
- KiCad's Python crashes with two boards open; use separate processes.
- Freerouting stopped improving after about 11 passes.
- Always finish with KiCad's DRC. Expected result: 0 unconnected and only the
  4 known USB connector errors.

## 7. Sources

- 8422 / B-5991: Burroughs Bulletin 1027 (1963), via
  <https://tubedatabase.co/tubes/8d1cb5b8/8422>
- IN-12A/B: original 1988 data sheet,
  <https://www.tube-tester.com/sites/nixie/dat_arch/IN-12A_IN-12B_03.pdf>
- IN-12 versus B-5991 fit:
  <https://www.mail-archive.com/neonixie-l@googlegroups.com/msg30515.html>
- IN-17: original data sheet,
  <https://www.tube-tester.com/sites/nixie/dat_arch/IN-17_02.pdf>
- IN-18: original data sheet (Russian),
  <https://www.tube-tester.com/sites/nixie/dat_arch/IN-18_04.pdf>;
  also <https://www.tube-tester.com/sites/nixie/data/in18.htm>
- Nixie footprints to compare with:
  <https://github.com/judge2005/Eagle-and-KiCAD-Nixie-Libs> (not checked)
