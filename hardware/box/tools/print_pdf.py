#!/usr/bin/env python3
"""print/top-1to1.pdf and print/bottom-1to1.pdf: the board at 1:1 on A4 to lay the parts on,
with a 50 mm scale bar to check the printer didn't scale it. A copy of the board gets the bar
(Fab layers), kicad-cli plots it, the copy is deleted. KiCad's Python, from hardware/box."""
import os, subprocess, sys, pcbnew
K = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
COPY = "print-copy.kicad_pcb"
b = pcbnew.LoadBoard("box.kicad_pcb"); mm = pcbnew.FromMM
def seg(a, c, layer):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); s.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1]))); s.SetLayer(layer); s.SetWidth(mm(0.2)); b.Add(s)
def txt(t, x, y, layer, mirror=False):
    p = pcbnew.PCB_TEXT(b); p.SetText(t); p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); p.SetLayer(layer); p.SetTextSize(pcbnew.VECTOR2I(mm(1.5), mm(1.5))); p.SetTextThickness(mm(0.2)); p.SetMirrored(mirror); b.Add(p)
for layer, mirror, y in ((pcbnew.F_Fab, False, 140.0), (pcbnew.B_Fab, True, 140.0)):
    x0 = 85.0
    seg((x0, y), (x0 + 50, y), layer)
    for i in range(0, 51, 10): seg((x0 + i, y - (1.5 if i % 50 == 0 else 1.0)), (x0 + i, y), layer)
    txt("50 mm: check with a ruler", x0 + 25, y + 2.5, layer, mirror)
b.Save(COPY)
common = ["--mode-single", "--scale", "1", "--include-border-title", "--black-and-white", "--exclude-value"]
for out, layers, extra in (("print/top-1to1.pdf", "F.Mask,F.Fab,F.SilkS,Edge.Cuts", []),
                           ("print/bottom-1to1.pdf", "B.Mask,B.Fab,B.SilkS,Edge.Cuts", ["--mirror"])):
    subprocess.run([K, "pcb", "export", "pdf", COPY, "-l", layers, "-o", out] + common + extra, check=True, capture_output=True)
    print(out)
for f in os.listdir("."):
    if f.startswith("print-copy."): os.remove(f)
sys.stdout.flush(); os._exit(0)  # pcbnew crashes tearing down
