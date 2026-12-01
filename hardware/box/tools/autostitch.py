"""After routing: GND stitching vias on a grid, and solid (not thermal) pour connections on the
supply's ground pads. KiCad's Python, from the board's directory: autostitch.py <board> [pitch mm].

A via (0.6/0.3) goes wherever both outer pours are GND around it (the point and a ring 0.5 mm
out); then DRC runs and every via it flags is removed, until none is. Keep-outs (antenna, edge,
silk) are rule areas, so DRC takes those vias out too."""
import json, os, subprocess, sys, pcbnew

K = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
SOLID = ("U1", "C1", "C2", "C4", "C35", "D2", "U12", "U2.28")  # REF or REF.PAD; U2.28: a header GND pin left with one spoke  # U12: its GND pad gets one spoke only  # the buck and its input/output caps, the TVS
path = sys.argv[1]
pitch = float(sys.argv[2]) if len(sys.argv) > 2 else 2.5
mm = pcbnew.FromMM

b = pcbnew.LoadBoard(path)
gnd = b.FindNet("GND")
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() == "GND" and (fp.GetReference() in SOLID or f"{fp.GetReference()}.{p.GetNumber()}" in SOLID):
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pours = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND"]

def gnd_at(x, y):
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zs = [z for z in pours if z.IsOnLayer(layer)]
        for dx, dy in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5)):
            q = pcbnew.VECTOR2I(mm(x + dx), mm(y + dy))
            if not any(z.HitTestFilledArea(layer, q) for z in zs): return False
    return True

bb = b.GetBoardEdgesBoundingBox()
x0, y0, x1, y1 = (pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
added = 0
have = [(pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
y = y0 + pitch / 2
while y < y1:
    x = x0 + pitch / 2
    while x < x1:
        if gnd_at(x, y) and not any(abs(vx - x) < 0.9 and abs(vy - y) < 0.9 for vx, vy in have):  # run twice: no doubles
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(gnd); b.Add(v); added += 1
        x += pitch
    y += pitch
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(path)
print("candidates:", added)

# DRC out what doesn't fit (clearance, keep-outs, holes too close, silk)
for rnd in range(5):
    subprocess.run([K, "pcb", "drc", "--format", "json", "-o", "/tmp/autostitch-drc.json", path],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = json.load(open("/tmp/autostitch-drc.json"))
    bad = set()
    for v in d["violations"]:
        if v["severity"] != "error": continue
        for it in v["items"]:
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
sys.stdout.flush(); os._exit(0)  # pcbnew crashes tearing down
