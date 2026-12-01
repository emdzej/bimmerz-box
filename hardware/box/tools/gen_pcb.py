#!/usr/bin/env python3
"""box.kicad_pcb from design.py: the outline, every footprint at its
place with its nets, and the ground pours. Routing comes after (route.sh:
Freerouting through Specctra DSN/SES).

Run with KiCad's Python (it has pcbnew), from hardware/box:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/gen_pcb.py
"""
import os, sys
import pcbnew
sys.path.insert(0, os.path.dirname(__file__))
import json
from design import LAYERS, PARTS, BOARD, ANTENNA_KEEPOUT
PAD_NETS = json.load(open("tools/pad-nets.json"))  # check_sch.py: the schematic's netlist, its names
MODELS = {  # our own models (gen_3d.py) where KiCad has none
    "J1": "COMTECH_C-OBD-II-16M", "U2": "Waveshare_ESP32-P4-WIFI6-DB", "F1": "Fuse_1812_MF-MSMF", "F2": "Fuse_1812_MF-MSMF", "J4": "W5500_Lite", "L2": "L_WE-SL2"}

KFP = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/"
OX, OY = 100.0, 100.0  # board coordinates → page (KiCad likes positive)
mm = pcbnew.FromMM

def pt(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

board = pcbnew.BOARD()
board.SetCopperLayerCount(LAYERS)

nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]

for ref, lib_id, value, fp_id, pins, (x, y, rot, side) in PARTS:
    lib, name = fp_id.split(":")
    path = os.path.join("lib", "navx.pretty") if lib == "navx" else KFP + lib + ".pretty"
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None: raise SystemExit(f"no footprint {fp_id}")
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    board.Add(fp)
    fp.SetPosition(pt(x, y))
    fp.SetOrientationDegrees(rot)
    if side == "B": fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for pad in fp.Pads():
        n = PAD_NETS[ref].get(pad.GetNumber())
        if n: pad.SetNet(net(n))
    if ref in ("J1", "J3"):  # their outlines run along (SW1: past) the board edge: the Fab layer has them
        for g in list(fp.GraphicalItems()):
            if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and g.GetClass() != "PCB_FIELD": fp.Remove(g)
    if ref in MODELS:
        fp.Models().clear()
        m = pcbnew.FP_3DMODEL(); m.m_Filename = "${KIPRJMOD}/lib/navx.3dshapes/" + MODELS[ref] + ".wrl"
        fp.Models().append(m)

# the outline, rounded corners
x0, y0, x1, y1 = BOARD
r = 2.0
def seg(a, b):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(*a)); s.SetEnd(pt(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
def arc(c, start, mid, end):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(pt(*start), pt(*mid), pt(*end)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
k = r * (1 - 2 ** -0.5)
seg((x0 + r, y0), (x1 - r, y0)); seg((x1, y0 + r), (x1, y1)); seg((x1, y1), (x0, y1)); seg((x0, y1), (x0, y0 + r))
arc(None, (x1 - r, y0), (x1 - k, y0 + k), (x1, y0 + r))
arc(None, (x0, y0 + r), (x0 + k, y0 + k), (x0 + r, y0))

# ground on every layer, filled after routing (route.sh)
for layer in ((pcbnew.F_Cu, pcbnew.B_Cu) if LAYERS == 2 else (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(net("GND")); z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.4)); z.SetThermalReliefSpokeWidth(mm(0.5))
    o = z.Outline(); o.NewOutline()
    for p in ((x0 + 0.3, y0 + 0.3), (x1 - 0.3, y0 + 0.3), (x1 - 0.3, y1 - 0.3), (x0 + 0.3, y1 - 0.3)): o.Append(pt(*p))
    board.Add(z)

# a 0.55 mm strip inside the outline without tracks or vias: the router keeps the 0.5 mm edge clearance
e = 0.55
for (a, b, c, d) in ((x0, y0, x1, y0 + e), (x0, y1 - e, x1, y1), (x0, y0, x0 + e, y1), (x1 - e, y0, x1, y1)):
    k = pcbnew.ZONE(board); k.SetIsRuleArea(True); k.SetLayerSet(pcbnew.LSET.AllCuMask())
    k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowZoneFills(False); k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    o = k.Outline(); o.NewOutline()
    for p in ((a, b), (c, b), (c, d), (a, d)): o.Append(pt(*p))
    board.Add(k)

texts = []
def text(s, x, y, layer, size=1.0, angle=0):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(pt(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * 0.15)); t.SetTextAngleDegrees(angle)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    board.Add(t); texts.append(t)
text("///B Bimmerz Box", 14.0, -62.0, pcbnew.B_SilkS, 1.0)
text("bimmerz.app", 14.0, -64.0, pcbnew.B_SilkS, 0.8)
text("1 bus 2 GND 3 +12V", -12.0, -38.5, pcbnew.B_SilkS, 0.8)  # J3, the I-Bus connector

# In1 is a ground plane: no tracks there, so the router leaves it whole (vias go through)
if LAYERS == 4:
  k = pcbnew.ZONE(board); k.SetIsRuleArea(True); ls = pcbnew.LSET(); ls.AddLayer(pcbnew.In1_Cu); k.SetLayerSet(ls)
  k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(False); k.SetDoNotAllowZoneFills(False); k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
  o = k.Outline(); o.NewOutline()
  for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(pt(*p))
  board.Add(k)

# no copper under the module's antenna (its overhang past the board's front end): every layer
k = pcbnew.ZONE(board); k.SetIsRuleArea(True); k.SetLayerSet(pcbnew.LSET.AllCuMask())
k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowZoneFills(True); k.SetDoNotAllowPads(True); k.SetDoNotAllowFootprints(False)
o = k.Outline(); o.NewOutline()
ax0, ay0, ax1, ay1 = ANTENNA_KEEPOUT
for p in ((ax0, ay0), (ax1, ay0), (ax1, ay1), (ax0, ay1)): o.Append(pt(*p))
board.Add(k)


# ---- the references: on the part's side, level, where they clear every pad on that side, the
# other parts' bodies, the other references and the edge; the first place that does, of eight
# around the part
def bbox_of(item):
    b = item.GetBoundingBox(); return (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())
def grow(b, d): return (b[0] - d, b[1] - d, b[2] + d, b[3] + d)
def hits(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
fps = list(board.GetFootprints())
def side(fp): return pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu
def body(fp):
    fp.BuildCourtyardCaches()
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd)
    if cy.OutlineCount() and fp.GetReference() != "J1":  # J1: on the board only its pins, the body is past the edge
        b = cy.BBox(); return (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())
    xs = [bbox_of(p) for p in fp.Pads()]
    return (min(b[0] for b in xs), min(b[1] for b in xs), max(b[2] for b in xs), max(b[3] for b in xs))
edge = (mm(OX + x0 + 0.4), mm(OY + y0 + 0.4), mm(OX + x1 - 0.4), mm(OY + y1 - 0.4))
taken = [grow(bbox_of(t), mm(0.2)) for t in texts]  # the board's own texts first
unplaced = []
for fp in fps:
    r = fp.Reference()
    r.SetLayer(pcbnew.B_SilkS if fp.IsFlipped() else pcbnew.F_SilkS)
    r.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8))); r.SetTextThickness(mm(0.13))
    r.SetTextAngleDegrees(0); r.SetKeepUpright(True)
    me = body(fp)
    pads = [grow(bbox_of(p), mm(0.25)) for f in fps for p in f.Pads() if p.IsOnLayer(side(fp))]
    bodies = [grow(body(f), mm(0.1)) for f in fps if f is not fp and side(f) == side(fp)]
    cx, cy = (me[0] + me[2]) // 2, (me[1] + me[3]) // 2
    g, e = mm(0.25), mm(1.0)
    placed = False
    # beside the part, nearest ring first; after two rings, between its pads (under the body,
    # readable until it's soldered) before going further out
    for step in (0, 1, "in") + tuple(range(2, 12)):
        if step == "in":
            cands = [(cx, cy, 0), (cx, cy, 90)]
        else:
            d = g + mm(0.8) * step
            cands = [(px, py, ang) for ang in (0, 90) for (px, py) in (
                (cx, me[1] - d), (cx, me[3] + d), (me[0] - d, cy), (me[2] + d, cy),
                (me[0] - d, me[1] - d), (me[2] + d, me[1] - d), (me[0] - d, me[3] + d), (me[2] + d, me[3] + d),
                # beside a long part, toward either end
                (me[0] - d, me[1] + e), (me[0] - d, me[3] - e), (me[2] + d, me[1] + e), (me[2] + d, me[3] - e),
                (me[0] + e, me[1] - d), (me[2] - e, me[1] - d), (me[0] + e, me[3] + d), (me[2] - e, me[3] + d))]
        best = None
        for (px, py, ang) in cands:
            r.SetTextAngleDegrees(ang)  # level or upright beside a tall part
            r.SetPosition(pcbnew.VECTOR2I(int(px), int(py)))
            bb = bbox_of(r)
            # the text's box grows away from the part: shift it so its near edge sits at (px, py)
            w, h = bb[2] - bb[0], bb[3] - bb[1]
            if py < me[1]: py -= h // 2
            elif py > me[3]: py += h // 2
            if px < me[0]: px -= w // 2
            elif px > me[2]: px += w // 2
            r.SetPosition(pcbnew.VECTOR2I(int(px), int(py)))
            bb = grow(bbox_of(r), mm(0.05))
            if not (edge[0] <= bb[0] and bb[2] <= edge[2] and edge[1] <= bb[1] and bb[3] <= edge[3]): continue
            if any(hits(bb, q) for q in pads + taken + ([] if step == "in" else bodies)): continue
            dist = ((bb[0] + bb[2]) / 2 - cx) ** 2 + ((bb[1] + bb[3]) / 2 - cy) ** 2
            if best is None or dist < best[0]: best = (dist, px, py, ang, bb)
        if best:
            _, px, py, ang, bb = best
            r.SetTextAngleDegrees(ang); r.SetPosition(pcbnew.VECTOR2I(int(px), int(py)))
            taken.append(bb); placed = True; break
    if not placed: unplaced.append(fp.GetReference()); r.SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
if unplaced: print("references on Fab (no room on silk):", unplaced)

# no vias under the board texts (a via-only keep-out; tracks may pass). Not under every reference
# as on NavX Link: with ~100 of them they cut the router's room apart; a via may clip a reference.
for t in texts:
    b0 = grow(bbox_of(t), mm(0.1))
    k = pcbnew.ZONE(board); k.SetIsRuleArea(True); k.SetLayerSet(pcbnew.LSET.AllCuMask())
    k.SetDoNotAllowVias(True); k.SetDoNotAllowTracks(False); k.SetDoNotAllowZoneFills(False)
    k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    o = k.Outline(); o.NewOutline()
    for q in ((b0[0], b0[1]), (b0[2], b0[1]), (b0[2], b0[3]), (b0[0], b0[3])): o.Append(pcbnew.VECTOR2I(int(q[0]), int(q[1])))
    board.Add(k)

board.Save("box.kicad_pcb")
print("board:", len(PARTS), "footprints,", len(nets), "nets")
sys.stdout.flush(); os._exit(0)  # pcbnew crashes tearing down
