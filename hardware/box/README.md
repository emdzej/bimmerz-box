# Bimmerz Box board

*Draft, not built. State 2026-12-01: schematic done (ERC 0 errors, its netlist
matches design.py) and reviewed at circuit level; parts placed (DRC: 0 errors
besides the open connections, 0 parity issues). **Not routed yet**: Freerouting
doesn't finish this board so far, so there are no Gerbers.*

The car side of the Bimmerz Box: a carrier for the Waveshare
[ESP32-P4-WIFI6-DB](https://docs.waveshare.com/ESP32-P4-WIFI6-DB) with the OBD-II
plug, the K-line, CAN, DoIP Ethernet and the I-Bus. 41.3 x 85.25 mm, 4 layers. The spec is
[docs/hardware.md](../../docs/hardware.md); where the board departs from it, the
board wins (listed there under 1.2).

**Source of truth: [tools/design.py](tools/design.py)**: every part, its nets
and its place. The schematic and the board are generated from it; don't edit
the KiCad files by hand, or the next run overwrites them.

## The circuit

- **The module** sits on two 1x20 female headers (8.5 mm; rows 17.78 mm
  apart), its USB-C at the back edge, its ESP32-C5 antenna over the plug end. A
  keep-out under the antenna's overhang covers every layer. It is populated on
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
- **CAN**: U4 TJA1051T/3 (S tied low: always on), L2 744232102 common-mode
  choke, D4 NUP2105L, to OBD 6/14. No termination (the car's gateway has it).
- **Ethernet (DoIP)**: U5 W5500 on SPI. The P4's RMII TXD0/TXD1 are on
  GPIO34/35 or 41/42, and none of them reach the module's headers. T1 H1102NL
  transformer to OBD 3/11/12/13, as WIZnet's W5500 external-magnetics
  reference: 49.9 Ω TX terminations to 3V3A, TX centre tap through 10 Ω with
  22 nF; RX through 6.8 nF, 82 Ω to RXBIAS with 10 nF; Bob Smith 75 Ω to
  4.7 nF 2 kV. EXRES1 12.4k 1%, 1V2O 10 nF, TOCAP 4.7 µF, 25 MHz crystal with
  18 pF and 1 MΩ, FB1 120 Ω from 3V3 to 3V3A, RSTn on a 10k/1 µF power-on delay.
  PMODE open: all modes advertised. The reserved pins
  (23, 38–42) are tied to GND, as the datasheet asks.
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
| 2 | GPIO51 | LED_COMM |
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
| 27 | GPIO27 | LLINE_DRV |
| 30 | RUN | RUN |
| 31 | GPIO23 | CAN_RX |
| 32 | GPIO22 | MULTI |
| 34 | GPIO21 | LED_FAULT |
| 35 | GPIO20 | VBAT_SENSE |
| 36 | 3V3 | 3V3 |
| 39 | VSYS | 5V |

GPIO7/8 (the module's I2C, with its codec and 2.2k pull-ups) and GPIO24/25
(its USB) are left alone. GPIO26 is free: it is one of the P4's USB
FS PHY pins, so CAN_TX went to GPIO52 instead (a PHY pin's level at reset isn't known; low
on TXD would hold CAN dominant until the TJA1051's time-out).

## Building it

```sh
python3 tools/gen_lib.py         # lib/: navx symbols, the module socket footprint
python3 tools/gen_3d.py          # lib/navx.3dshapes: module, H1102NL, WE-SL2 (VRML)
python3 tools/gen_sch.py         # box.kicad_sch: blocks laid out, a label per pin
python3 tools/check_sch.py       # its netlist against design.py → tools/pad-nets.json
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
$KP tools/gen_pcb.py             # box.kicad_pcb: placement, outline, pours, keep-outs
tools/route.sh                   # Freerouting CLI, then widen.py, pours filled; tries until
                                 # DRC is clean (TRIES). In1 goes out as a GND plane.
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$K sch erc box.kicad_sch
$K pcb drc box.kicad_pcb --schematic-parity
python3 tools/gen_bom.py         # bom.csv
```

Layers: F.Cu signals, In1 a solid GND plane (no tracks), In2 and B.Cu signals,
GND poured on all four. The supply is routed 0.4 mm (VBAT_IN, VBAT_F, VBAT, 5V,
SW, IBUS_12V/12F); GND is a plane net, 0.25 mm stubs to its vias (the W5500's
0.5 mm pitch takes nothing wider); the bus lines and 3V3/3V3A 0.3 mm; the rest 0.25 mm.

## To check before ordering

- The module footprint against a real ESP32-P4-WIFI6-DB: pin 1 4.52 mm from
  the USB-C end, rows 17.78 mm apart, the mounting holes (1.43 and 55.59 mm
  from that end, on the row lines). Taken from Waveshare's size drawing.
- The undervoltage cut-off: R1/R2 give about 6.8 V rising (chosen 2026-12-01).
  Check it against the AP63205's EN thresholds and hysteresis.
- The TH3122 block follows Melexis' datasheet (3901003122 Rev 004, Dec/04: pinout,
  TxD/SEN/STA V_IH 0.75·VCC, Figure 8's application circuit). One deviation: VS has
  10 µF + 47 nF where Figure 8 shows 100 µF; decide whether a 100 µF electrolytic
  is worth the room.
- The Ethernet pairs aren't impedance-matched or length-matched. Across a few cm
  that should be fine at 100 Mbit, but check it.
- The module's underside heights (TF slot, SPK connector) on a real board, against the
  5 mm rule above; and that a card goes in and out with the module seated.
- The OBD plug's mating face and the antenna end: the housing has to be
  plastic over the antenna.
