#!/usr/bin/env python3
"""After route.py import: Freerouting necks tracks down near small pads and often keeps them
narrow all the way. Give every track its net class's width, check DRC, and step back only the
segments that then break a clearance (class width → 0.5 → 0.4 → 0.3 → as routed). KiCad's Python,
from hardware/box."""
import json, os, subprocess, sys, pcbnew
sys.path.insert(0, os.path.dirname(__file__))
from design import NETCLASSES
K = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
PCB = "box.kicad_pcb"
mm = pcbnew.FromMM
WIDTH = {p + n: mm(w) for w, ns in NETCLASSES.values() for n in ns for p in ("", "/")}
def class_width(t): return WIDTH.get(t.GetNetname(), mm(0.25))

b = pcbnew.LoadBoard(PCB)
steps = {}  # uuid → widths still to try, widest first
for t in b.GetTracks():
    if t.GetClass() != "PCB_TRACK": continue
    want = class_width(t)
    if want > t.GetWidth():
        steps[t.m_Uuid.AsString()] = sorted({w for w in (want, mm(0.5), mm(0.4), mm(0.3)) if t.GetWidth() < w <= want}, reverse=True) + [t.GetWidth()]
tracks = {t.m_Uuid.AsString(): t for t in b.GetTracks()}
for u, ws in steps.items(): tracks[u].SetWidth(ws.pop(0))
for rnd in range(6):
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    subprocess.run([K, "pcb", "drc", "--format", "json", "-o", "/tmp/widen.json", PCB], capture_output=True)
    bad = set()
    for v in json.load(open("/tmp/widen.json"))["violations"]:
        if v["severity"] != "error": continue
        bad |= {i["uuid"] for i in v["items"] if i["uuid"] in steps and steps[i["uuid"]]}
    print(f"round {rnd}: {len(bad)} segments step back")
    if not bad: break
    for u in bad: tracks[u].SetWidth(steps[u].pop(0))
n = sum(1 for u in steps if tracks[u].GetWidth() >= class_width(tracks[u]))
print(f"widened {len(steps)} segments, {n} at their class width")
# the supply and the K-line (GND has the pours) not below 0.3 mm anywhere: 1.2 A at 10 °C rise
# on 1 oz copper, the fuse holds 0.5 A; else route again
thin = {}
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK" and t.GetNetname() in WIDTH and t.GetNetname() != "GND" and t.GetWidth() < mm(0.3):
        thin[t.GetNetname()] = thin.get(t.GetNetname(), 0) + pcbnew.ToMM(t.GetLength())
# a neck under 1 mm in all (squeezing past a pad) carries the current: it is short and the copper
# either side sinks its heat; only longer thin runs mean route again (as the Link boards)
thin = {n: v for n, v in thin.items() if v >= 1.0}
print("below 0.3 mm:", {n: round(v, 1) for n, v in thin.items()} or "none")
sys.stdout.flush(); os._exit(2 if thin else 0)  # os._exit: pcbnew crashes tearing down
