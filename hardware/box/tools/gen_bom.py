#!/usr/bin/env python3
"""bom.csv from design.py: one line per part kind, the references grouped. The value and the
footprint come from design.py; the rating and the part numbers below are ours (any part with the
same package and rating will do where no maker is named). Run from hardware/box."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from design import PARTS

# ref → (what it must be rated for, a part that fits)
SPEC = {
    "J1": ("OBD-II (J1962) male, right angle, PCB", "COMTECH C-OBD-II-16M"),
    "F1": ("PTC fuse, 0.75 A hold, >= 30 V, 1812", "Littelfuse 1812L075/33"),
    "F2": ("PTC fuse, 0.5 A hold, >= 30 V, 1812", "Littelfuse 1812L050/30"),
    "D1": ("Schottky 3 A 40 V, SMA", "SS34"),
    "D3": ("Schottky 3 A 40 V, SMA", "SS34"),
    "D2": ("TVS 20 V standoff, 600 W, SMB", "SMBJ20A"),
    "D4": ("CAN bus TVS, SOT-23", "onsemi NUP2105L"),
    "D5": ("small-signal diode, SOD-123", "1N4148W"),
    "U1": ("buck 5 V 2 A, TSOT-23-6", "Diodes AP63205WU-7"),
    "L1": ("4.7 uH shielded, saturation >= 2 A, 4x4 mm", "Bourns SRN4018-4R7M"),
    "R35": ("100 R, 0.25 W, 1206", ""),
    "U2": ("ESP32-P4 board with headers", "Waveshare ESP32-P4-WIFI6-DB-M (headers fitted)"),
    "U3": ("K-line transceiver, SOIC-8", "ST L9637D (L9637D013TR on reel)"),
    "R5": ("510 R, 0.5 W, 1210", ""),
    "R13": ("510 R, 0.5 W, 1210", ""),
    "K1": ("PhotoMOS 60 V, SOP-4", "IXYS CPC1017NTR"),
    "K2": ("PhotoMOS 60 V, SOP-4", "IXYS CPC1017NTR"),
    "U4": ("CAN transceiver, 3.3 V I/O, SOIC-8", "NXP TJA1051T/3"),
    "L2": ("CAN common-mode choke", "Wurth 744232102"),
    "J4": ("W5500 Ethernet module, 23 x 25 mm, 2x 1x6 pins, RJ45 with magnetics, 3.3 V", "W5500 Lite (HanRun HR961160C jack)"),
    "J5": ("1x4 pin header, 2.54 mm", "for a short RJ45 pigtail into J4's jack: 1/2 OBD 3/11 (TX), 3/4 OBD 12/13 (RX)"),
    "U6": ("I-Bus transceiver, SOIC-16W", "Melexis TH3122.4 KDF"),
    "L3": ("33 uH, 1210", ""),
    "J3": ("JST-PH 3-pin, side entry", "JST S3B-PH-K-S"),
    "SW1": ("tact switch, SMD", "C&K PTS810"),
    "SW2": ("tact switch, SMD", "C&K PTS810"),
}
# Ethernet is optional, a plug-in W5500 Lite module: a board without it works (CAN, K-line,
# I-Bus), the firmware finds no W5500 and goes on. DoIP activation only makes sense with it. R12 stays: it also holds the K2
# interlock's DOIP_ACT input low.
ETH = {"J4", "J5", "C13", "R24", "C28"}
DOIP = {"Q1", "Q2", "R10", "R11", "R13"}
def fit(ref):
    if ref in ETH: return "optional: Ethernet"
    if ref in DOIP: return "optional: with Ethernet (DoIP activation)"
    return "always"

def spec(ref, value):
    if ref in SPEC: return SPEC[ref]
    if ref.startswith("C"):
        if "V" in value.split()[-1]: return ("X7R" if "pF" not in value else "C0G", "")
        return ("C0G, 16 V" if "pF" in value else "X7R, 16 V", "")
    if ref.startswith("R"): return ("1%, 0.125 W" if "1%" in value else "5%, 0.125 W", "")
    return ("", "")

def pkg(fp):
    n = fp.split(":")[1]
    for k in ("ESP32-P4-WIFI6-DB", "0603", "0805", "1206", "1210", "1808", "1812", "SMA", "SMB", "SOD-123", "TSOT-23-6", "SOT-23-5", "SOT-23", "SOP-4", "SOIC-8", "SOIC-16W", "LQFP-48", "H1102N", "WE-SL2", "3225", "PTS810", "S3B-PH"):
        if k in n: return k
    return n

rows = {}
for ref, _, value, fp, _, _ in PARTS:
    rating, mpn = spec(ref, value)
    key = (fit(ref), value.split(" (")[0].replace(" 1210", ""), pkg(fp), rating, mpn)
    rows.setdefault(key, []).append(ref)
order = lambda r: (r[0].rstrip("0123456789"), int(r[0][len(r[0].rstrip("0123456789")):] or 0))
with open("bom.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Fit", "Qty", "References", "Value", "Package", "Rating / kind", "Part (or equivalent)"])
    grp = {"always": 0, "optional: Ethernet": 1, "optional: with Ethernet (DoIP activation)": 2}
    for key, refs in sorted(rows.items(), key=lambda kv: (grp[kv[0][0]], order(sorted(kv[1], key=lambda r: order([r]))[:1]))):
        refs = sorted(refs, key=lambda r: order([r]))
        w.writerow([key[0], len(refs), " ".join(refs), *key[1:]])
    # not on the board as parts: the module's sockets (its pins go in, it comes off)
    w.writerow(["always", 2, "(U2)", "1x20 female header", "2.54 mm, THT", "8.5 mm tall", ""])
    w.writerow(["optional: Ethernet", 2, "(J4)", "1x6 female header", "2.54 mm, THT", "8.5 mm tall", ""])
print("bom.csv:", sum(len(v) for v in rows.values()), "parts,", len(rows), "lines")
