#!/usr/bin/env python3
"""The navx library for the Bimmerz Box board: symbols (navx.kicad_sym) and the
Waveshare ESP32-P4-WIFI6-DB socket footprint (navx.pretty). The COMTECH OBD-II
plug footprint is a copy of NavX Link's. Run from hardware/box."""
import uuid

def u(): return str(uuid.uuid4())

def pin(kind, x, y, ang, name, num, length=2.54):
    return f'''(pin {kind} line (at {x} {y} {ang}) (length {length})
        (name "{name}" (effects (font (size 1.27 1.27))))
        (number "{num}" (effects (font (size 1.27 1.27)))))'''

def symbol(name, ref, value, fp, desc, w, h, left, right, top=(), bottom=(), datasheet=""):
    """A box w×h (mm) with pins: left/right lists top→bottom, top/bottom lists left→right; each (kind, name, number)."""
    pins = []
    step = 2.54
    for side, lst in (("L", left), ("R", right)):
        y0 = (len(lst) - 1) * step / 2
        for i, (k, n, no) in enumerate(lst):
            y = round(y0 - i * step, 2)
            if side == "L": pins.append(pin(k, -w / 2 - 2.54, y, 0, n, no))
            else: pins.append(pin(k, w / 2 + 2.54, y, 180, n, no))
    for side, lst in (("T", top), ("B", bottom)):
        x0 = -(len(lst) - 1) * step / 2
        for i, (k, n, no) in enumerate(lst):
            x = round(x0 + i * step, 2)
            if side == "T": pins.append(pin(k, x, h / 2 + 2.54, 270, n, no))
            else: pins.append(pin(k, x, -h / 2 - 2.54, 90, n, no))
    body = f'(rectangle (start {-w/2} {h/2}) (end {w/2} {-h/2}) (stroke (width 0.254) (type default)) (fill (type background)))'
    return f'''  (symbol "{name}" (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "{ref}" (at 0 {h/2 + 3.8} 0) (effects (font (size 1.27 1.27))))
    (property "Value" "{value}" (at 0 {-h/2 - 3.8} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Datasheet" "{datasheet}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Description" "{desc}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (symbol "{name}_0_1" {body})
    (symbol "{name}_1_1" {" ".join(pins)}))
'''

P, I, O, B, PI, PO, NC = "passive", "input", "output", "bidirectional", "power_in", "power_out", "no_connect"

# The module's 2x20 header as Waveshare's schematic (U10, "Pico no debug") numbers it: 1-20 down
# the left column (USB-C end first), 21-40 up the right column (40 = VBUS by the USB-C).
LEFT = ["GPIO52", "GPIO51", "GND", "GPIO31", "GPIO30", "GPIO29", "GPIO28", "GND", "GPIO50", "GPIO49",
        "GPIO5", "GPIO4", "GND", "GPIO3", "GPIO2", "GPIO8", "GPIO7", "GND", "GPIO24", "GPIO25"]
RIGHT = ["GPIO48", "GPIO47", "GND", "GPIO46", "GPIO33", "GPIO32", "GPIO27", "GND", "GPIO26", "RUN",
         "GPIO23", "GPIO22", "GND", "GPIO21", "GPIO20", "3V3", "3V3_EN", "GND", "VSYS", "VBUS"]
MODULE_PINS = {i + 1: n for i, n in enumerate(LEFT)} | {i + 21: n for i, n in enumerate(RIGHT)}
def kind(n):
    if n == "GND": return PI
    if n == "3V3": return PO
    if n in ("VSYS",): return PI
    if n == "VBUS": return PO
    return B

syms = [
    symbol("ESP32-P4-WIFI6-DB", "U", "ESP32-P4-WIFI6-DB", "navx:Waveshare_ESP32-P4-WIFI6-DB_Socket",
           "Waveshare ESP32-P4-WIFI6-DB (ESP32-P4NRW32X + ESP32-C5), 2x20 at 2.54 mm on female headers", 25.4, 50.8,
           left=[(kind(MODULE_PINS[i]), MODULE_PINS[i], i) for i in range(1, 21)],
           right=[(kind(MODULE_PINS[i]), MODULE_PINS[i], i) for i in range(21, 41)],
           datasheet="https://docs.waveshare.com/ESP32-P4-WIFI6-DB"),
    symbol("L9637D", "U", "L9637D", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "ISO 9141 (K-line) transceiver, SO-8", 15.24, 12.7,
           left=[(I, "TX", 4), (O, "RX", 1), (O, "LO", 2), (I, "LI", 8)], right=[(B, "K", 6)],
           top=[(PI, "VCC", 3), (PI, "VS", 7)], bottom=[(PI, "GND", 5)],
           datasheet="https://www.st.com/resource/en/datasheet/l9637.pdf"),
    symbol("TH3122", "U", "TH3122", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
           "Melexis TH3122 BMW K-Bus / I-Bus transceiver with a 5 V 100 mA regulator, SOIC16 300 mil", 17.78, 20.32,
           left=[(I, "EN", 2), (I, "VTR", 3), (I, "TxD", 11), (O, "RxD", 10), (B, "SEN/STA", 9), (I, "SI", 7), (O, "SO", 8)],
           right=[(B, "BUS", 6), (O, "RESET", 14), (O, "SENSE", 15)],
           top=[(PI, "VS", 1), (PO, "VCC", 16)], bottom=[(PI, "GND", 4), (P, "GND", 5), (P, "GND", 12), (P, "GND", 13)],
           datasheet="https://www.melexis.com"),
    symbol("H1102NL", "T", "H1102NL", "Transformer_SMD:Transformer_Ethernet_CNDtek_H1102N",
           "10/100BASE-TX transformer, 1:1 with centre taps (Pulse H1102NL), SO-16", 15.24, 22.86,
           left=[(P, "TD+", 1), (P, "CT", 2), (P, "TD-", 3), (P, "RD+", 6), (P, "CT", 7), (P, "RD-", 8)],
           right=[(P, "TX+", 16), (P, "CT", 15), (P, "TX-", 14), (P, "RX+", 11), (P, "CT", 10), (P, "RX-", 9)],
           bottom=[(NC, "NC", 4), (NC, "NC", 5), (NC, "NC", 12), (NC, "NC", 13)],
           datasheet="https://productfinder.pulseelectronics.com/api/open/part-attachments/datasheet/H1102NL"),
    symbol("OBD-II_Plug", "J", "C-OBD-II-16M", "navx:COMTECH_C-OBD-II-16M", "OBD-II (SAE J1962) 16-pin male plug, right angle, PCB mount", 10.16, 22.86,
           left=[(P, str(i), i) for i in range(1, 9)], right=[(P, str(i), i) for i in range(9, 17)]),
]
open("lib/navx.kicad_sym", "w").write('(kicad_symbol_lib (version 20241209) (generator "navx_gen_lib")\n' + "".join(syms) + ")\n")

def line(x1, y1, x2, y2, layer, w):
    return f'(fp_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type solid)) (layer "{layer}") (uuid "{u()}"))'
def rect(x1, y1, x2, y2, layer, w):
    return f'(fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}") (uuid "{u()}"))'

# Waveshare ESP32-P4-WIFI6-DB (Waveshare's size drawing): 70 x 21 mm, the antenna 5.89 mm past the
# far end; pin rows 17.78 apart (1.61 in from the long edges), 2.54 pitch, pin 1 / 40 4.52 from the
# USB-C end; mounting holes on the pin-row lines, 1.43 and 55.59 from that end. Here on two 1x20
# female headers (8.5 mm), so the module comes off; its USB-C, TF slot and buttons stay usable.
# Origin: the module's centre between the rows, the USB-C end up (−y). Pin 1 at the left (−x).
MW, MH = 21.0, 70.0
row = 17.78 / 2
pads = []
for i in range(20):
    y = round(-MH / 2 + 4.52 + i * 2.54, 3)
    pads.append((i + 1, -row, y))     # left column, 1 at the USB-C end
    pads.append((40 - i, row, y))     # right column, 40 at the USB-C end
pad_s = " ".join(f'(pad "{n}" thru_hole {"rect" if n == 1 else "circle"} (at {x} {y}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (uuid "{u()}"))' for n, x, y in pads)
holes = " ".join(f'(pad "" np_thru_hole circle (at {x} {round(-MH/2 + d, 3)}) (size 2.2 2.2) (drill 2.2) (layers "*.Cu" "*.Mask") (uuid "{u()}"))'
                 for d in (1.43, 55.59) for x in (-row, row))
y1, y20 = -MH / 2 + 4.52, -MH / 2 + 4.52 + 19 * 2.54
fp = f'''(footprint "Waveshare_ESP32-P4-WIFI6-DB_Socket" (version 20241229) (generator "navx_gen_lib") (layer "F.Cu")
  (descr "Waveshare ESP32-P4-WIFI6-DB (70x21 mm, antenna 5.89 mm past the end) on two 1x20 female headers, 2.54 mm, rows 17.78 apart; pin 1 at the USB-C end, left. Mounting holes for 2.0 mm standoffs.")
  (property "Reference" "REF**" (at 0 {-MH/2 - 1.5} 0) (layer "F.SilkS") (uuid "{u()}") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "ESP32-P4-WIFI6-DB" (at 0 0 90) (layer "F.Fab") (uuid "{u()}") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  {rect(-MW/2, -MH/2, MW/2, MH/2, "F.Fab", 0.1)}
  {rect(-MW/2 + 3.5, MH/2, MW/2 - 3.5, MH/2 + 5.89, "F.Fab", 0.1)}
  (fp_text user "USB-C" (at 0 {-MH/2 + 3} 0) (layer "F.Fab") (uuid "{u()}") (effects (font (size 1 1) (thickness 0.15))))
  (fp_text user "ESP32-C5 / antenna" (at 0 {MH/2 - 6} 0) (layer "F.Fab") (uuid "{u()}") (effects (font (size 0.8 0.8) (thickness 0.12))))
  {rect(-row - 1.5, y1 - 1.5, -row + 1.5, y20 + 1.5, "F.CrtYd", 0.05)}
  {rect(row - 1.5, y1 - 1.5, row + 1.5, y20 + 1.5, "F.CrtYd", 0.05)}
  {rect(-row - 1.35, y1 - 1.35, -row + 1.35, y20 + 1.35, "F.SilkS", 0.12)}
  {rect(row - 1.35, y1 - 1.35, row + 1.35, y20 + 1.35, "F.SilkS", 0.12)}
  {line(-row - 2.2, y1 - 1.35, -row - 2.2, y1 + 1.35, "F.SilkS", 0.12)}
  {pad_s}
  {holes}
)
'''
open("lib/navx.pretty/Waveshare_ESP32-P4-WIFI6-DB_Socket.kicad_mod", "w").write(fp)
print("lib written")
