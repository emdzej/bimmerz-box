"""GND fan-out before routing: every SMD GND pad gets a short stub and a via down to In1 (the
ground plane), so the router never sees GND (route.py drops it from the DSN) and keeps all three
signal layers. KiCad's Python, from hardware/box: gndfanout.py [board].

For each pad it tries via spots around the pad (off its ends first, then its sides, stepping
out), and takes the first whose via and stub clear every other-net pad, the other vias, the
board edge and the via keep-outs by the board's clearance. Vias and stubs are locked; route.py
keeps locked items when it clears the board for a new run."""
import os, sys, math, pcbnew

path = sys.argv[1] if len(sys.argv) > 1 else "box.kicad_pcb"
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
VIA_D, VIA_DRILL, STUB = 0.5, 0.25, 0.25
CLR = 0.2  # a little over the 0.15 rule: keeps room for the router beside each via

b = pcbnew.LoadBoard(path)
gnd = b.FindNet("GND")

cu = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
others = []  # (shape, layers) of copper not on GND
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() != "GND" or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            others.append(p)
keepouts = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
edge = b.GetBoardEdgesBoundingBox()
ex0, ey0, ex1, ey1 = (tomm(v) for v in (edge.GetLeft(), edge.GetTop(), edge.GetRight(), edge.GetBottom()))

placed = []  # (x, y) mm of our vias

def clear_of_pads(shape, layers, own):
    for p in others:
        if p is own: continue
        for l in layers:
            if p.IsOnLayer(l) and p.GetEffectiveShape(l).Collide(shape, mm(CLR)):
                return False
    return True

def ok(px, py, vx, vy, pad):
    if not (ex0 + 0.8 < vx < ex1 - 0.8 and ey0 + 0.8 < vy < ey1 - 0.8): return False
    v = pcbnew.VECTOR2I(mm(vx), mm(vy))
    for z in keepouts:
        if z.Outline().Contains(v): return False
    for (qx, qy) in placed:
        if math.hypot(qx - vx, qy - vy) < VIA_D + CLR: return False
    via = pcbnew.SHAPE_CIRCLE(v, mm(VIA_D / 2))
    if not clear_of_pads(via, cu, None): return False
    # a GND pad of another part under the via is fine, but not one of ours on a different net
    layer = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
    stub = pcbnew.SHAPE_SEGMENT(pcbnew.VECTOR2I(mm(px), mm(py)), v, mm(STUB))
    return clear_of_pads(stub, [layer], pad)

done = fail = 0
plan = []
failed = []
for fp in b.GetFootprints():
    for pad in fp.Pads():
        if pad.GetNetname() != "GND" or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD: continue
        layer = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        c = pad.GetPosition(); px, py = tomm(c.x), tomm(c.y)
        sz = pad.GetSize(); ang = pad.GetOrientation().AsRadians()
        w, h = tomm(sz.x), tomm(sz.y)
        long_ax = 0.0 if w >= h else math.pi / 2  # the pad's long axis, in pad coordinates
        dirs = []
        for base in (long_ax, long_ax + math.pi, long_ax + math.pi / 2, long_ax - math.pi / 2):
            for d in (0, 0.5, -0.5):
                dirs.append(base + d)
        spot = None
        for step in (0.0, 0.3, 0.6, 1.0, 1.5):
            for a in dirs:
                a2 = a - ang  # KiCad's y is down, its angles are counter-clockwise on screen
                half = abs(math.cos(a)) * w / 2 + abs(math.sin(a)) * h / 2  # the pad's reach that way
                r = half + VIA_D / 2 + CLR + step
                vx, vy = px + r * math.cos(a2), py + r * math.sin(a2)
                if ok(px, py, vx, vy, pad):
                    spot = (vx, vy); break
            if spot: break
        if not spot:
            fail += 1; failed.append(f"{fp.GetReference()}.{pad.GetNumber()}"); continue
        plan.append((spot, (px, py), layer))
        placed.append(spot); done += 1

# the board only changes now (pcbnew's proxies go stale once items are removed): the last
# fan-out out, the new one in
old = [t for t in b.GetTracks() if t.IsLocked() and t.GetNetname() == "GND"]
for t in old: b.Remove(t)
for (vx, vy), (px, py), layer in plan:
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(vx), mm(vy)))
    v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetNet(gnd); v.SetLocked(True); b.Add(v)
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(px), mm(py))); t.SetEnd(pcbnew.VECTOR2I(mm(vx), mm(vy)))
    t.SetWidth(mm(STUB)); t.SetLayer(layer); t.SetNet(gnd); t.SetLocked(True); b.Add(t)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(path)
print(f"GND fan-out: {done} vias, {fail} pads without a spot {failed}")
sys.stdout.flush(); os._exit(0)
