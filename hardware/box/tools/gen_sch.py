#!/usr/bin/env python3
"""box.kicad_sch from design.py: one sheet, the parts in blocks (power, the
module, K-line, DoIP/L-line, CAN, Ethernet, I-Bus, LEDs and buttons). Each
connected pin gets a short wire with a net label (the rails: power symbols), so
the drawing is the netlist by name; tools/check_sch.py checks it against
design.py after every run. Run from hardware/box."""
import re, uuid, copy, math
from design import PARTS, POWER_FLAGS

KLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/"

# ---- a small S-expression reader/writer
def parse(s):
    toks = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', s)
    stack, cur = [], []
    for t in toks:
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            node = cur; cur = stack.pop(); cur.append(node)
        else:
            cur.append(t)
    return cur[0]

def dump(n):
    if isinstance(n, list): return "(" + " ".join(dump(x) for x in n) + ")"
    return n

def q(s): return '"' + s.replace('"', '\\"') + '"'
def uq(s): return s[1:-1] if s.startswith('"') else s

_libs = {}
def lib(name):
    if name not in _libs:
        path = "lib/navx.kicad_sym" if name == "navx" else KLIB + name + ".kicad_sym"
        _libs[name] = parse(open(path).read())
    return _libs[name]

def find_symbol(libname, sym):
    for n in lib(libname):
        if isinstance(n, list) and n[0] == "symbol" and uq(n[1]) == sym: return n
    raise KeyError(f"{libname}:{sym}")

def flat_symbol(lib_id):
    """The symbol as a schematic embeds it: named Lib:Name, an `extends` resolved."""
    libname, sym = lib_id.split(":")
    node = copy.deepcopy(find_symbol(libname, sym))
    ext = next((x for x in node if isinstance(x, list) and x[0] == "extends"), None)
    if ext:
        parent = copy.deepcopy(find_symbol(libname, uq(ext[1])))
        pname = uq(parent[1])
        props = {uq(x[1]): x for x in node if isinstance(x, list) and x[0] == "property"}
        out = []
        for x in parent:
            if isinstance(x, list) and x[0] == "property" and uq(x[1]) in props: out.append(props[uq(x[1])])
            elif isinstance(x, list) and x[0] == "symbol": x[1] = q(uq(x[1]).replace(pname, sym, 1)); out.append(x)
            else: out.append(x)
        node = out
    node[1] = q(lib_id)
    return node

def pins_of(node):
    """(number, x, y, angle) of every pin in the symbol's unit 1 / body 1 or shared."""
    out = []
    def walk(n):
        for x in n:
            if isinstance(x, list):
                if x[0] == "pin":
                    at = next(a for a in x if isinstance(a, list) and a[0] == "at")
                    num = next(a for a in x if isinstance(a, list) and a[0] == "number")
                    out.append((uq(num[1]), float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0))
                elif x[0] == "symbol":
                    m = re.search(r"_(\d+)_(\d+)$", uq(x[1]))
                    if m and m.group(1) in ("0", "1") and m.group(2) in ("0", "1"): walk(x)
    walk(node)
    return out

def bounds(node):
    """The symbol body's extent incl. pins (x0, y0, x1, y1), symbol coordinates (y up)."""
    ps = pins_of(node)
    xs = [p[1] for p in ps] or [0]; ys = [p[2] for p in ps] or [0]
    return min(xs), min(ys), max(xs), max(ys)

def u(): return str(uuid.uuid4())
SHEET = u()
PART = {p[0]: p for p in PARTS}
items = []
_sc = {}
def sym(lid):
    if lid not in _sc: _sc[lid] = flat_symbol(lid)
    return _sc[lid]

def fnt(hide=False, just=None):
    return f'(effects (font (size 1.27 1.27)){" (justify " + just + ")" if just else ""}{" (hide yes)" if hide else ""})'

def place(ref, lid, value, fp, x, y, power=False, a=0):
    s = sym(lid)
    x0, y0, x1, y1 = bounds(s)
    inb = "no" if power else "yes"
    ra = (x + x1 + 1.27, y - y1) if not power else (x, y + 2.54)
    va = (x + x1 + 1.27, y - y1 + 2.54) if not power else (x, y + 5.08 if a == 0 else y - 5.08)
    out = [f'(symbol (lib_id {q(lid)}) (at {x} {y} {a}) (unit 1) (exclude_from_sim no) (in_bom {inb}) (on_board {inb}) (dnp no) (uuid {q(u())})',
           f'(property "Reference" {q(ref)} (at {ra[0]} {ra[1]} 0) {fnt(hide=power, just=None if power else "left")})',
           f'(property "Value" {q(value)} (at {va[0]} {va[1]} 0) {fnt(hide=power and value in ("GND", "PWR_FLAG"), just=None if power else "left")})',
           f'(property "Footprint" {q(fp)} (at {x} {y} 0) {fnt(hide=True)})',
           f'(property "Datasheet" "" (at {x} {y} 0) {fnt(hide=True)})']
    for n, *_ in pins_of(s): out.append(f'(pin {q(n)} (uuid {q(u())}))')
    out.append(f'(instances (project "box" (path {q("/" + SHEET)} (reference {q(ref)}) (unit 1)))))')
    items.append(" ".join(out))

RAILS = {"GND": ("power:GND", "GND"), "VBAT": ("power:+12V", "VBAT"), "5V": ("power:+5V", "5V"), "3V3": ("power:+3V3", "3V3")}
_pn = [0]
def power(net, x, y, dy):
    """A rail's power symbol with its pin at (x, y): GND hangs below, the others stand above;
    turned over when the stub points the other way (dy: the stub's direction, + down)."""
    lid, val = RAILS[net]
    _pn[0] += 1
    a = (180 if dy < 0 else 0) if net == "GND" else (180 if dy > 0 else 0)
    place(f"#PWR{_pn[0]:03d}", lid, val, "", x, y, power=True, a=a)
def flag(x, y):
    _pn[0] += 1
    place(f"#FLG{_pn[0]:03d}", "power:PWR_FLAG", "PWR_FLAG", "", x, y, power=True)

def wire(a, b): items.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid {q(u())}))')
def label(name, at, a):
    just = {0: "left", 180: "right", 90: "left", 270: "right"}[a]
    items.append(f'(label {q(name)} (at {at[0]} {at[1]} {a}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(u())}))')
def nc(at): items.append(f'(no_connect (at {at[0]} {at[1]}) (uuid {q(u())}))')
def note(s, at, size=2.0, bold=True):
    b = " (bold yes)" if bold else ""
    items.append(f'(text {q(s)} (exclude_from_sim no) (at {at[0]} {at[1]} 0) (effects (font (size {size} {size}) (thickness {0.3 if bold else 0.15}){b}) (justify left bottom)) (uuid {q(u())}))')
def box(x0, y0, x1, y1):
    items.append(f'(rectangle (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.15) (type dash)) (fill (type none)) (uuid {q(u())}))')

def snap(v): return round(round(v / 2.54) * 2.54, 2)
STUB = 2.54

def part(ref, x, y):
    """Place a design part at (x, y) and give every pin its stub and net (labels, rails, no-connects)."""
    _, lid, value, fp, nets, _ = PART[ref]
    place(ref, lid, value, fp, x, y)
    for n, px, py, pa in pins_of(sym(lid)):
        at = (round(x + px, 2), round(y - py, 2))
        net = nets.get(n)
        if net is None:
            nc(at); continue
        # the stub points away from the body: a pin at angle 0 points right into the body, so out to the left
        dx, dy = {0: (-STUB, 0), 180: (STUB, 0), 90: (0, STUB), 270: (0, -STUB)}[pa]
        end = (round(at[0] + dx, 2), round(at[1] + dy, 2))
        wire(at, end)
        if net in RAILS: power(net, end[0], end[1], dy)
        else: label(net, end, {0: 180, 180: 0, 90: 270, 270: 90}[pa])

# ---- the blocks: (title, note, columns, [refs]); parts flow left to right in rows. Each block is
# laid out first to get its size, then the blocks stack in three columns of the sheet
BLOCKS = [
    ("Power", "OBD pin 16 → F1 → D1 (reverse battery) → VBAT, D2 TVS; AP63205 5 V buck (EN: undervoltage cut-off ~10.1 V off, ~11 V on) → the module's VSYS; VBAT sense",
     0, 6, ["J1", "F1", "D1", "D2", "C1", "C2", "U1", "R1", "R2", "C3", "L1", "C4", "C35", "R3", "R4", "C5"]),
    ("The module", "Waveshare ESP32-P4-WIFI6-DB on 1x20 female headers; its MP1658 makes 3V3 (3 A) from VSYS; its USB-C, TF slot and C5 radio stay on the module",
     0, 3, ["U2", "SW1", "SW2"]),
    ("LEDs", "PWR on 3V3; WIFI, COMM, FAULT from GPIOs", 0, 4, ["D6", "R30", "D7", "R31", "D8", "R32", "D9", "R33"]),
    ("K-line", "L9637D (510 Ω tester pull-up, 1 nF), to OBD 7 and 8 through CPC1017N PhotoMOS relays; K2 closes only when K8_EN and not DOIP_ACT",
     1, 5, ["U3", "R5", "C6", "C7", "C8", "K1", "K2", "R6", "R7", "U9", "U10", "C9", "C10", "R8", "R9"]),
    ("DoIP activation and L-line", "Q1 switches VBAT through R13 (510 Ω) to OBD 8; Q3 pulls OBD 15 (L-line) low",
     1, 4, ["Q1", "R10", "R11", "Q2", "R12", "R13", "Q3", "R14", "R35"]),
    ("CAN", "TJA1051T/3 (S low: always on), L2 common-mode choke, D4 NUP2105L, to OBD 6/14 (no termination)",
     1, 5, ["U4", "L2", "D4", "C11", "C12"]),
    ("Ethernet (DoIP)", "W5500 on SPI, H1102NL to OBD 3/11/12/13, as WIZnet's W5500-Ref-ExternalMag",
     2, 6, ["U5", "T1", "R15", "R16", "R17", "C13", "C14", "C15", "R18", "R19", "C16", "R20", "R21", "C17", "R22", "C18", "C19",
            "FB1", "C20", "C21", "C22", "C23", "C24", "C25", "Y1", "C26", "C27", "R23", "R24", "C28"]),
    ("I-Bus", "TH3122 as Melexis' application circuit; TxD through U12 (5 V, TTL input), RxD and SEN/STA through 10k/20k",
     1, 5, ["U6", "D5", "C29", "C30", "C31", "C32", "L3", "C33", "U12", "C34", "R25", "R26", "R27", "R28", "R29", "R34", "J3", "F2", "D3"]),
]

def size(ref):
    x0, y0, x1, y1 = bounds(sym(PART[ref][1]))
    return x1 - x0, y1 - y0, x0, y1
def layout(cols, refs):
    """Positions relative to the block's corner, and the block's (w, h)."""
    out, x, y, rowh, col, right = [], 7.62, 15.24, 0, 0, 0
    for ref in refs:
        w, h, x0, y1 = size(ref)
        out.append((ref, x - x0 + 7.62, y + y1 + 5.08))
        x += w + 30.48; rowh = max(rowh, h + 20.32); col += 1; right = max(right, x)
        if col == cols: x, y, rowh, col = 7.62, y + rowh, 0, 0
    return out, right, y + rowh + 2.54
COLX = [12.7, 0, 0]
plans = [(t, n, c, *layout(k, refs)) for t, n, c, k, refs in BLOCKS]
for c in (1, 2): COLX[c] = COLX[c - 1] + max(w for t, n, cc, pl, w, h in plans if cc == c - 1) + 10.16
coly = [12.7, 12.7, 12.7]
for title, text, c, plan, w, h in plans:
    bx, by = snap(COLX[c]), snap(coly[c])
    note(title, (bx + 2.54, by + 5.08)); note(text, (bx + 2.54, by + 8.89), 1.27, bold=False)
    for ref, px, py in plan: part(ref, snap(bx + px), snap(by + py))
    box(bx, by, bx + w, by + h)
    coly[c] = by + h + 7.62

# PWR_FLAGs: on a label each, under the first column
fx, fy = snap(COLX[0] + 10.16), snap(coly[0] + 10.16)
note("PWR_FLAGs", (fx - 2.54, fy - 5.08), 1.27, bold=False)
for i, n in enumerate(POWER_FLAGS):
    x = fx + i * 20.32
    flag(x, fy); wire((x, fy), (x, fy + 5.08))
    if n in RAILS: power(n, x, fy + 5.08, 1)
    else: label(n, (x, fy + 5.08), 270)
PAPER_H = max(coly) + 30

notes = "Bimmerz Box (ESP32-P4-WIFI6-DB carrier). Generated by tools/gen_sch.py from tools/design.py: edit there, not here."
items.append(f'(text {q(notes)} (exclude_from_sim no) (at 12.7 {snap(PAPER_H - 12)} 0) (effects (font (size 1.524 1.524)) (justify left bottom)) (uuid {q(u())}))')

sch = f"""(kicad_sch (version 20250114) (generator "navx_gen_sch") (generator_version "10.0") (uuid {q(SHEET)}) (paper "User" {snap(COLX[2] + max(w for t, n, cc, pl, w, h in plans if cc == 2) + 15)} {snap(PAPER_H)})
  (title_block (title "Bimmerz Box") (company "bimmerz") (comment 1 "ESP32-P4-WIFI6-DB carrier: K-line, DoIP (W5500), CAN, I-Bus (TH3122), L-line; OBD-II plug on the board"))
  (lib_symbols {" ".join(dump(_sc[l]) for l in sorted(_sc))})
  {chr(10).join("  " + it for it in items)}
  (sheet_instances (path "/" (page "1")))
  (embedded_fonts no)
)
"""
open("box.kicad_sch", "w").write(sch)
drawn = {ref for b in BLOCKS for ref in b[4]}
assert drawn == set(PART), f"not drawn: {set(PART) - drawn}, unknown: {drawn - set(PART)}"
print("schematic:", len(PART), "parts")
