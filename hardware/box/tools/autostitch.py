"""After routing: GND stitching vias on a grid, and solid (not thermal) pour connections on the
supply's ground pads. KiCad's Python, from the board's directory: autostitch.py <board> [pitch mm].

A via (0.6/0.3) goes wherever both outer pours are GND around it (the point and a ring 0.5 mm
out); then DRC runs and every via it flags is removed, until none is. Keep-outs (antenna, edge,
silk) are rule areas, so DRC takes those vias out too."""
import json, os, subprocess, sys, pcbnew

K = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
SOLID = ("U1", "C1", "C2", "C4", "C35", "D2", "U12", "U2.28", "R2.2")  # REF or REF.PAD; U2.28: a header GND pin left with one spoke  # U12: its GND pad gets one spoke only  # the buck and its input/output caps, the TVS
path = sys.argv[1]
pitch = float(sys.argv[2]) if len(sys.argv) > 2 else 2.5
mm = pcbnew.FromMM

b = pcbnew.LoadBoard(path)
gnd = b.FindNet("GND")
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() == "GND" and (fp.GetReference() in SOLID or f"{fp.GetReference()}.{p.GetNumber()}" in SOLID):
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
pours = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND"]
pcbnew.ZONE_FILLER(b).Fill(b.Zones())

def gnd_at(x, y):
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zs = [z for z in pours if z.IsOnLayer(layer)]
        for dx, dy in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5)):
            q = pcbnew.VECTOR2I(mm(x + dx), mm(y + dy))
            if not any(z.HitTestFilledArea(layer, q) for z in zs): return False
    return True

bb = b.GetBoardEdgesBoundingBox()
x0, y0, x1, y1 = (pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
grid = []
y = y0 + pitch / 2
while y < y1:
    x = x0 + pitch / 2
    while x < x1: grid.append((x, y)); x += pitch
    y += pitch
normal = {q for q in grid if gnd_at(*q)}
# Then fill with islands kept: a pour piece the route cut off (island removal drops it) gets
# vias too, every other grid point, and they join it back; the modes come back after.
modes = [z.GetIslandRemovalMode() for z in pours]
for z in pours: z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
added = 0
have = [(pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
# drilled pads: a via's 0.3 mm drill keeps 0.25 mm (the hole-to-hole rule) plus a margin off them
holes = [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), pcbnew.ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2)
         for fp in b.GetFootprints() for p in fp.Pads() if p.GetDrillSize().x > 0]
def near_hole(x, y): return any(((hx - x) ** 2 + (hy - y) ** 2) ** 0.5 < r + 0.15 + 0.3 for hx, hy, r in holes)
for i, (x, y) in enumerate(grid):
    if True:
        coarse = round((x - x0) / pitch) % 2 == 0 and round((y - y0) / pitch) % 2 == 0
        if ((x, y) in normal or (coarse and gnd_at(x, y))) and not near_hole(x, y) and not any(abs(vx - x) < 0.9 and abs(vy - y) < 0.9 for vx, vy in have):  # run twice: no doubles
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(gnd); b.Add(v); added += 1
for z, m in zip(pours, modes): z.SetIslandRemovalMode(m)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(path)
print("candidates:", added)

# DRC out what doesn't fit (clearance, keep-outs, holes too close, silk)
for rnd in range(8):
    subprocess.run([K, "pcb", "drc", "--format", "json", "-o", "/tmp/autostitch-drc.json", path],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = json.load(open("/tmp/autostitch-drc.json"))
    bad = set()
    for v in d["violations"]:
        if v["type"] == "lib_footprint_mismatch": continue  # warnings too: hole_to_hole is one
        for it in v["items"]:
            if it["description"].startswith("Via ") and "[GND]" in it["description"]:
                bad.add((round(it["pos"]["x"], 3), round(it["pos"]["y"], 3)))
    for u in d["unconnected_items"]:  # a via pair in islands cut off on both sides: floating
        for it in u["items"]:
            if it["description"].startswith("Via ") and "[GND]" in it["description"]:
                bad.add((round(it["pos"]["x"], 3), round(it["pos"]["y"], 3)))
    if not bad: break
    b = pcbnew.LoadBoard(path)
    gone = 0
    for t in list(b.GetTracks()):
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            if (round(pcbnew.ToMM(p.x), 3), round(pcbnew.ToMM(p.y), 3)) in bad: b.Remove(t); gone += 1
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)
    print(f"round {rnd + 1}: removed {gone}")
b = pcbnew.LoadBoard(path)
print("GND vias now:", sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"))
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):  # route.sh checks these against a floor
    a = sum(z.GetFilledPolysList(layer).Area() for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.IsOnLayer(layer))
    print(f"GND fill {b.GetLayerName(layer)}: {a / 1e12:.0f} mm2")
sys.stdout.flush(); os._exit(0)  # pcbnew crashes tearing down
