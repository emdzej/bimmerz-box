# Bimmerz Box board

*Draft, not built. State 2026-12-01: ERC 0 errors; routed on 2 layers, DRC 0 errors,
0 unconnected, 0 parity issues (2 warnings: J1's and J3's footprints differ from the
library, their edge silk removed). 786 GND vias (stitching between the pours, autostitch.py, which also joins pour pieces the route cut off; route.sh fails a route that leaves GND fill under 2700 mm2 on F.Cu or 2300 on B.Cu, or any DRC warning but the library mismatches; all vias 0.6/0.3);
the buck's, its caps', the TVS's, U12's and the module socket's pin 28 GND pads poured solid. The OBD plug sits on the
board's centre line (pins x −8..20, the board x −22.65..34.65); 5V runs 0.6 mm (Supply class). Circuit, placement and
the routed board reviewed through 5b110f4 (plug centred, 5V, L-line pin, both module variants).*

The car side of the Bimmerz Box: a carrier for the Waveshare
[ESP32-P4-WIFI6-DB](https://docs.waveshare.com/ESP32-P4-WIFI6-DB) with the OBD-II
plug, the K-line, CAN, DoIP Ethernet (a plug-in module) and the I-Bus. 57.3 x 85.25 mm, 2 layers. The spec is
[docs/hardware.md](../../docs/hardware.md); where the board departs from it, the
board wins (listed there under 1.2).

**Source of truth: [tools/design.py](tools/design.py)**: every part, its nets
and its place. The schematic and the board are generated from it; don't edit
the KiCad files by hand, or the next run overwrites them.

## The circuit

- **The module** sits on two 1x20 female headers (8.5 mm; rows 17.78 mm
  apart), its USB-C at the back edge, its antenna over the plug end. Either
  variant fits: the ESP32-P4-WIFI6-DB (ESP32-C5) or the ESP32-P4-WIFI6 (ESP32-C6): the
  same header pinout (all 26 GPIOs we use, the rails and RUN, checked against the WIFI6
  schematic) and the same mounting holes (1.4 and 55.6 mm from the USB-C end). The C6 board
  is 71 mm long and its C6-MINI-1 antenna runs from its end (y -11.0) to 5.5 mm in (y -16.5,
  off Waveshare's drawing); the C5's ends at -6.1. A keep-out from y -17.0 to -5.8 covers
  both, on every layer; U4, C11, C12 sit just behind it. It is populated on
  both sides, and its underside faces our board: the ESP32-P4 itself, the TF
  slot by the USB-C end, the SPK connector near the antenna end. That side
  sits about 11.5 mm up (the socket plus the male headers' plastic). Our parts
  under it are 2.65 mm at most (U6, SOIC-16W): keep anything placed there
  under 5 mm. The TF card goes in from the USB-C end, past the board's back
  edge, so the case needs a slot there beside the USB-C opening. The
  module's buttons are on its top and stay reachable; the SPK connector
  faces down and goes unused. Our 5 V goes into its VSYS; its MP1658 makes
  the 3.3 V (3 A) our logic runs on.
- **Power**: OBD pin 16 → F1 1812L075/33 → D1 SS34 (reverse battery) → VBAT;
  D2 SMBJ20A (load dump); C1/C2 10 µF 50 V. U1 AP63205WU 5 V buck, L1 4.7 µH
  SRN4018 (shielded, about 2 A saturation),
  C4 + C35 22 µF. R1/R2 (100k/21k) on its EN: an undervoltage cut-off at
  about 6.8 V rising (EN 1.18 V typ.), in place of the spec's comparator: low
  enough to ride through cranking and run on a weak battery.
  R3/R4 (100k/22k) bring VBAT to an ADC pin (16 V → 2.9 V).
- **K-line**: U3 L9637D, R5 510 Ω tester pull-up to VBAT, C6 1 nF on K. It reaches OBD
  pin 7 and pin 8 through K1/K2 CPC1017N PhotoMOS relays (60 V; the spec's
  TMUX1208 is a 5.5 V switch). K2 (pin 8) is driven by K8_EN AND NOT
  DOIP_ACT (U9 74LVC1G04, U10 74LVC1G08), so it can't close while DoIP
  activation has 12 V on pin 8.
- **DoIP activation**: Q1 AO3401 high side from VBAT, gate pulled by Q2
  2N7002 through R10/R11 10k/33k (Vgs 3.2 V at 14 V, 7.4 V at 32 V: inside
  its ±12 V), R13 510 Ω to OBD pin 8.
- **L-line**: Q3 2N7002 pulls OBD pin 15 low through R35 100 Ω (limits it if
  the pin sits at 12 V in some car).
- **CAN**: U4 TJA1051T/3, L2 744232102 common-mode choke, D4 NUP2105L, to OBD
  6/14. No termination (the car's gateway has it). S comes from GPIO51 with R36 10k to
  3V3: the transceiver is silent (listen-only) by default, through boot, a reset or a
  crash, until the firmware pulls S low to transmit (nothing goes onto the car's bus
  without the firmware saying so).
- **Ethernet (DoIP), optional**: a plug-in W5500 Lite module (J4: WIZnet W5500,
  HanRun HR961160C RJ45 with the magnetics inside, 23 x 25 mm, 3.3 V) on two
  1x6 female headers, its jack opening at the back wall beside the P4's USB-C.
  It uses SPI because the P4's RMII TXD0/TXD1 (GPIO34/35 or 41/42) don't reach
  the P4 module's headers. Pins, seen from above with the jack's opening away
  from you: left row GND, GND, MOSI, SCLK, CS, INT; right row GND, 3V3, 3V3, NC,
  RST, MISO, both counted from the jack end. RST is on R24/C28 (10k/1 µF),
  C13 10 µF on 3V3 at the socket. The car side: OBD 3/11 (TX) and 12/13 (RX)
  run to J5, a 1x4 header, and a short RJ45 pigtail goes from there into the
  module's jack. There are no magnetics on our board; the jack has them.
  The pigtail, in RJ45 terms: plug pin 1 → J5-1 (OBD 3, TX+), 2 → J5-2 (OBD 11, TX−),
  3 → J5-3 (OBD 12, RX+), 6 → J5-4 (OBD 13, RX−); keep each pair twisted.
  Height: on 8.5 mm sockets the module stands about 26 mm above our board (socket,
  header plastic, its PCB, the 13.5 mm jack), twice the P4 module; the case has to
  allow for it, or use low-profile sockets (or solder the module) to bring it down.
  Everything else works with the sockets empty (bom.csv's Fit column marks the
  optional parts). DoIP activation (Q1, Q2, R10, R11, R13) only makes sense with
  the module and is a second optional group. R12 stays fitted, because it also
  holds the K-line relay interlock's DOIP_ACT input low. The firmware has to cope
  with a missing module: probe the W5500 over SPI at start, and pull ETH_INT up
  internally so it doesn't float.
- **I-Bus**: U6 TH3122 (Melexis' application circuit: VS from VBAT through D5 1N4148W, 10 µF + 47 nF;
  VCC 10 µF, bus 33 µH + 82 pF, 100 pF). Its 5 V outputs RxD and SEN/STA
  reach the P4 through 10k/20k dividers. TxD is driven through U12
  74AHCT1G125 at 5 V, because the TH3122 wants 0.75·VCC on TxD. R34 100k
  holds IBUS_TX high, so the bus stays recessive while the P4 is in reset,
  booting or being flashed. To J3, a
  3-pin JST-PH: bus, GND, +12 V. The +12 V can feed the Box through F2
  (1812L050/30) and
  D3 when it isn't on the OBD port.
- PWR/WIFI/COMM/FAULT LEDs; SW1 RESET (the module's RUN), SW2 MULTI.

Module pins (Waveshare's numbering: 1–20 down the left column from the USB-C
end, 21–40 up the right):

| Pin | GPIO | Net |
|---|---|---|
| 1 | GPIO52 | CAN_TX |
| 2 | GPIO51 | CAN_S |
| 4 | GPIO31 | LED_WIFI |
| 5 | GPIO30 | IBUS_SEN |
| 6 | GPIO29 | IBUS_EN |
| 7 | GPIO28 | IBUS_RX |
| 9 | GPIO50 | IBUS_TX |
| 10 | GPIO49 | ETH_INT |
| 11 | GPIO5 | ETH_CS |
| 12 | GPIO4 | ETH_MISO |
| 14 | GPIO3 | ETH_MOSI |
| 15 | GPIO2 | ETH_SCLK |
| 21 | GPIO48 | KTX |
| 22 | GPIO47 | KRX |
| 24 | GPIO46 | K7_EN |
| 25 | GPIO33 | K8_EN |
| 26 | GPIO32 | DOIP_ACT |
| 27 | GPIO27 | LED_FAULT |
| 29 | GPIO26 | LED_COMM |
| 30 | RUN | RUN |
| 31 | GPIO23 | CAN_RX |
| 32 | GPIO22 | MULTI |
| 34 | GPIO21 | LLINE_DRV |
| 35 | GPIO20 | VBAT_SENSE |
| 36 | 3V3 | 3V3 |
| 39 | VSYS | 5V |

GPIO7/8 (the module's I2C, with its codec and 2.2k pull-ups) and GPIO24/25
(its USB) are left alone. GPIO26/27 are the P4's second USB FS PHY: at reset they are
in USB mode (the datasheet: their pull-ups follow the USB block), so they drive only the COMM
and FAULT LEDs (a blink at boot is harmless). Everything that reaches the car is on plain pins:
CAN_TX GPIO52, CAN_S GPIO51, LLINE_DRV GPIO21 (it was on GPIO27, where a USB pull-up at reset
could have pulled OBD 15 low). The module's own USB-C is GPIO24/25 (USB Serial/JTAG).

## Building it

```sh
python3 tools/gen_lib.py         # lib/: navx symbols, the module socket footprint
python3 tools/gen_3d.py          # lib/navx.3dshapes: P4 module, W5500 Lite, WE-SL2 (VRML)
python3 tools/gen_sch.py         # box.kicad_sch: blocks laid out, a label per pin
python3 tools/check_sch.py       # its netlist against design.py → tools/pad-nets.json
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
$KP tools/gen_pcb.py             # box.kicad_pcb: placement, outline, pours, keep-outs
tools/route.sh                   # Freerouting CLI, then widen.py, pours filled; tries until
                                 # DRC is clean (TRIES); on 2 layers then autostitch.py
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$K sch erc box.kicad_sch
$K pcb drc box.kicad_pcb --schematic-parity
python3 tools/gen_bom.py         # bom.csv
sh tools/render.sh               # renders/: top, bottom, iso, front, schematic.pdf
$KP tools/print_pdf.py           # print/: the board at 1:1 for laying parts on
$K pcb export gerbers box.kicad_pcb -o fab/gerbers/ --subtract-soldermask --check-zones \
   -l F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts
$K pcb export drill box.kicad_pcb -o fab/gerbers/ --format excellon --excellon-separate-th \
   --generate-map --map-format gerberx2   # then zip fab/gerbers → fab/box-gerbers.zip
```

Layers: 2 since the Ethernet went onto a module (design.py's LAYERS; at 4, In1 becomes a GND
plane and gndfanout.py drops a via from every SMD GND pad to it), GND poured on both.
The supply is routed 0.4 mm (VBAT_IN, VBAT_F, VBAT, 5V, SW, IBUS_12V/12F); GND,
the bus lines and 3V3 0.3 mm; the rest 0.25 mm.

## To check before ordering

- The C6 variant's antenna position on a real ESP32-P4-WIFI6 (taken from Waveshare's
  drawing): its meander within y -17.0..-11.0 on our board.
- The module footprint against a real ESP32-P4-WIFI6-DB: pin 1 4.52 mm from
  the USB-C end, rows 17.78 mm apart, the mounting holes (1.43 and 55.59 mm
  from that end, on the row lines). Taken from Waveshare's size drawing.
- The undervoltage cut-off: R1/R2 give about 6.8 V rising (chosen 2026-12-01).
  Check it against the AP63205's EN thresholds and hysteresis.
- The TH3122 block follows Melexis' datasheet (3901003122 Rev 004, Dec/04: pinout,
  TxD/SEN/STA V_IH 0.75·VCC, Figure 8's application circuit). One deviation: VS has
  10 µF + 47 nF where Figure 8 shows 100 µF; decide whether a 100 µF electrolytic
  is worth the room.
- The Ethernet pairs' spacing (routed-board review M2): Freerouting doesn't keep pairs, so
  ERX may still run looser than ETX; check it on the board (about 0.45 mm within a pair,
  1.5 mm or more between the pairs) and nudge by hand if needed.
- The OBD Ethernet pairs to J5 (about 55 mm, line side, no magnetics on the board):
  each pair side by side on one layer, clear of the buck's SW node.
- J4's right row (GND 3V3 3V3 NC RST MISO) comes from the module's drawing only;
  the photo shows the left row's silk. Check it on the module in hand.
- The module's underside heights (TF slot, SPK connector) on a real board, against the
  5 mm rule above; and that a card goes in and out with the module seated.
- The OBD plug's mating face and the antenna end: the housing has to be
  plastic over the antenna.
