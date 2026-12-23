# electroNIX-USB — USB-C powered ESP32 nixie clock (4 or 6 × Z573M)

A new KiCad design: an ESP32 version of the TESTA-QUADRA **electroNIXclock 3**
(PCB-036, 2013). That was the micro-USB powered board; its schematic is filed as
`original electronix clock/z573m/schema_204xZ573M.pdf`. The tube is the RFT Z573M.
A Z566M variant comes later.

**Status (work in progress):** schematics are done for 4 and 6 tubes. The
4-tube PCB (`kicad/electroNIX-USB.kicad_pcb`, 102 × 66 mm, the original
kit's size, 2 layers) is **placed and routed**, saved in KiCad 10 format. It
has not been built or tested yet. The 6-tube PCB (`kicad-6tube/`,
150 × 66 mm) is **placed but not routed** and still has the old placement.
Don't run `source/pcb.py` on `kicad/`: it would put the old placement back.

| Path | Contents |
|---|---|
| `kicad/` | **4-tube** KiCad project (HH:MM): root sheet plus 4 sub-sheets, project symbol library (`electronix.kicad_sym`: Z573M, `+170V`) and footprint library (`electronix.pretty`: `Nixie_RFT_Z573M`) |
| `kicad-4tube-led/` | **4-tube, LED colon** variant: two SK6812MINI-E instead of the neons (see below). Outputs are `electroNIX-USB-4tube-led-*` |
| `kicad-6tube/` | **6-tube** KiCad project (HH:MM:SS), same layout of sheets |
| `electroNIX-USB-{4,6}tube-schematic.pdf` | Plots of all 5 sheets |
| `electroNIX-USB-{4,6}tube-bom.csv` | BOMs grouped by value and footprint |
| `electroNIX-USB-4tube-gerbers.zip` | Gerbers and drill files for the 4-tube base board |
| `electroNIX-USB-tube-adapter-gerbers.zip` | Tube adapter, Ø16 mm, 4 per clock. Same as the electroNIX-2 adapter but with 1.6 mm outer holes |
| `electroNIX-USB-pin-jig-gerbers.zip` | Gerbers for the pin-soldering jig (`jig/`, made by `source/jig.py`) |
| `HANDOFF.md` | Plans for the next boards: 6 x Z573M, stacked NL-8422 + IN-17, and IN-18 |
| `source/gen.py` | Generator: `python3 source/gen.py kicad` or `python3 source/gen.py kicad-6tube --tubes 6` |
| `source/pcb.py` | Board builder: places parts from the netlist, autoroutes with Freerouting, pours GND, runs DRC (`--place-only` stops after placement) |
| `source/fab.sh` | Gerbers, drill files and pick-and-place zip for a board |
| `source/footprint.py` | Writes the Z573M footprint: `python3 source/footprint.py kicad/electronix.pretty` |

Apart from the 4-tube board and project file (KiCad 10), the files are in
KiCad 7 format, so KiCad 7 and later open them (and upgrade on save). Once you start editing in KiCad, the KiCad files are the
source and the generator is only a record of the first pass. Don't re-run it
over hand edits.

## Sheets

1. **Power & USB:** USB-C receptacle wired as a 5 V sink (5k1 on CC1/CC2),
   polyfuse, SMBJ5.0CA TVS, 22 µF/35 V tantalum bulk, USBLC6-2SC6 on D+/D−, AMS1117-3.3, and CH340C
   for programming and serial log.
2. **ESP32:** ESP32-WROOM-32E, two-transistor DTR/RTS auto-reset, and the
   light sensor. **No switches:** the firmware is set up from its web UI
   and reads no button. The CH340C resets the chip and puts it into
   download mode, and unplugging USB is the reset. If auto-reset ever
   fails, short the IO0 pull-up to GND while plugging in. No buzzer and
   no RTC: time
   comes from NTP.
3. **HV supply:** the PCB-036 converter. IO2 drives an IRLR3110Z into a
   33 µH WE 7447715330 (22 µH on the 6-tube build). The switch node feeds a
   7-diode / 7-capacitor Cockcroft-Walton ladder (10MQ100N, 2.2 µF/100 V)
   that makes 170 V. Feedback is 430k/6k2, the same ratio as
   `HV_DIV_RATIO`.
4. **Display:** 4 or 6 × Z573M. Anodes are switched high-side (MMBTA42
   level shift into MMBTA92, 5k6 or 3k9 anode resistor). 10 shared MMBTA42
   cathode switches. The 1N4148 off-cathode clamp to a ~32 V bias is kept
   from PCB-036. Colon neons.

## LED colon variant (`kicad-4tube-led/`)

Same board as `kicad/` except for the colon. Routed, not built or tested.

- **LEDs:** D21 (upper) and D22 (lower), SK6812MINI-E, soldered on the bottom
  and shining up through 3.4 x 3.0 mm cutouts. The lens reaches 0.84 mm into
  the 1.6 mm board, so it sits about 0.76 mm below the top surface.
- **Removed:** NE1, NE2, Q22, Q23, R38-R41 and their +170 V tracks.
- **Supply:** +5 V through D23 (1N4148W), about 4.2 V. The LED is rated
  3.7-5.5 V. The drop also lowers the data threshold (0.7 x supply) to about
  3.0 V, so the ESP32's 3.3 V output drives it without a level shifter.
- **JP1** selects the LED supply and is bridged to 5 V in copper. For 3.3 V
  (below the LED's rating, experiment only) **cut the 5 V bridge first**, then
  solder the 3V3 side. Closing both feeds about 4.2 V into the +3V3 rail.
- **Data:** IO4 through R44 (330R) to D21, then D22. IO5 is unused.
- **Firmware:** set `BOARD 8` (`BOARD_ELECTRONIX_USB_LED`) in
  `electroNIX/board.h`. Colour, brightness and fades are set in the web UI.
  It compiles but hasn't run on hardware. Don't use the `BOARD_ELECTRONIX_3`
  profile here: it drives IO4 as a neon PWM output.

## Z573M (RFT data book p.101/103)

Source: [frank.pocnet.net/sheets/084/z/Z573M.pdf](https://frank.pocnet.net/sheets/084/z/Z573M.pdf).
Z5730M is the same tube without the contrast-filter coating.

- **Tube:** side-view, 13 mm digits, decimal point on the right. Bulb is
  Ø19 × 47.6 mm with 38 mm flying leads.
- **Pinout:** 1–3 = k1–k3, 4 = ic (internal, leave open), 5–9 = k4–k8,
  10 = dp, 11 = k9, 12 = k0, 13 = anode. This matches the symbol.
- **Lead layout:** 13 leads on a **Ø9.53 mm** circle in 14 equal
  positions (25.7°), with the gap opposite **wire 7, which faces the
  front**.
- **Electrical:** V_ign 150 V, V_maint 140 V, V_ext 120 V, minimum supply
  170 V. **Cathode current 1.5–2.5 mA continuous, 12 mA pulse maximum.**

### Footprint `electronix:Nixie_RFT_Z573M`

- **Geometry:** a top view with wire 7 toward +Y, so the board's front
  edge goes toward +Y. The data book draws the leads from below,
  numbered clockwise; on the footprint they run counter-clockwise. Pad 1
  is square.
- **Pads:** 0.8 mm drill, 1.35 mm pad, 2.12 mm centre spacing.
- **Silkscreen:** references are 0.8 mm. Each sits right beside its own
  part (within ~1 mm, and closer to its own part than to any other) or,
  where there's no room, inside the part between its pads (the ladder
  caps). Labels never overlap other labels, part outlines, pads or the
  board edge.
- **KBIAS network** (430k, 100k, 4 × 470 nF series string) sits in the
  free space under the colon, between the tube 2 and tube 3 anode
  clusters.
- **ESP32 footprint:** the stock footprint's 48 mm-wide keep-out and
  matching courtyard are replaced by a body-sized courtyard plus a board
  keep-out under the antenna. The module sits 0.3 mm inside the back edge.
  Minimum drill is 0.2 mm for the module's exposed-pad vias.
- **Known DRC item:** the USB-C footprint's locating pegs are 0.19 mm from
  its own pads (stock GCT USB4105 footprint). Exclude it in DRC.
- **Net classes (4-tube board; clearance / track, mm):** HV_Switch 0.4/1.0
  (switch node, drawn as solid copper), HV 0.4/0.3 (+170 V, anodes, ladder,
  KBIAS, neons), Power_5V 0.2/0.8 (+5V, VBUS), Power_3V3 0.2/0.5,
  GND 0.2/0.5, USB 0.2/0.25 (D+/D- pair), Clock 0.3/0.25 (converter PWM),
  Analog 0.3/0.2 (HV sense, light sensor), Default 0.2/0.2. The 6-tube
  board still has only HV, Power and Default.
- **4-tube layout:** the converter runs outwards from the USB connector
  (fuse, bulk cap, L1, Q3, ladder, C19 at the left edge). No signal except
  PWM and VBUS uses the top layer above it, so the ground there stays whole.
  R10 sits at the converter so +170 V stays away from the ESP32.
- **Teardrops (both 4-tube boards):** on pads and vias where the track is
  narrower than the pad. The setting is stored on each pad and via. After
  moving tracks, run *Edit → Edit Teardrops*, refill zones and rerun DRC.
- **Tube mounting (4-tube board):** each tube is soldered to the inner ring of
  a round 13-pin adapter, which plugs into the base board. Both boards use the
  same socket pins (1.35 mm body, 1.48 mm ridge, 0.5 mm tail), collar on top:
  26 per tube, 104 per clock. Holes are 1.6 mm on both boards. The gap in the
  ring faces the USB edge. Base pins stick out about 5 mm underneath and carry
  up to 170 V, so trim them or leave room.
- **Pin jig:** `jig/pin-jig.kicad_pcb`, a blank 1.6 mm PCB with 0.65 mm holes
  that hold the pin tails upright. Stack from the bottom: jig, two bare spare
  clock PCBs (3.2 mm gap, needed because the pin bodies reach 1.9 mm below the
  board), then the clock PCB or a round adapter. Bolt the corners with M3 x 12,
  heads underneath: the tails stick out 0.3 mm below the jig, so it can't sit
  flat on the table. Solder the pins before any other part.
- **4-tube hand assembly:** 60 of the chip parts use KiCad's longer
  HandSolder pads (the strip beside the ESP32, C6-C9, C20, R3 and R11, has
  no room for them). The ESP32's ground pad has two 1.5 mm holes, so it can
  be soldered from the top side. These holes exist only on the board: if you
  run *Update PCB from Schematic*, don't replace the U4 footprint. Test pads:
  TP1 GND, TP2 +5 V, TP3 +3.3 V, TP4 +170 V. C1, C17, C18 and D8 have their
  labels under the part; use `electroNIX-USB-4tube-assembly.pdf`.

## Open points (check before or during layout)

- **Neon footprints** are still unassigned. Pick the lamp (NE-2 or INS-1)
  with the layout.
- **WE 7447715330:** the KiCad footprint is WE-PD "Typ LS" (12 × 12 mm),
  which is the same series as the 7447715906 in its datasheet link.
  Confirm 33 µH and the saturation current (≥ 2.5 A) when ordering. For
  the 6-tube build's 22 µH, `7447715220` is inferred from the same part
  numbering: check that it exists and that I_sat ≥ 3 A.
- **ERC:** the KiCad 7 command line here has no ERC, so I checked
  connectivity on the exported netlist instead. No single-pin nets, every
  driver chain was traced, and the multiplier matches PCB-036 diode for
  diode. Run *Inspect → ERC* once in KiCad. Expect a few "power input not
  driven" warnings that the PWR_FLAGs should already cover.

## Z566M and other tubes

Only sheet 5 changes: the tube symbol and footprint, and the anode
resistor. The tube count is already a generator option. The Z566M
(30 mm digits) still needs its data sheet for the pinout and lead layout.
