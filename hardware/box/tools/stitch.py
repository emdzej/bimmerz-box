"""Ground stitching vias after routing: each (x, y) in board mm gets a GND via (0.6/0.3) and the
pours are refilled. For pour islands that reach a pad on one layer only (DRC's starved_thermal).
KiCad's Python, from hardware/box: tools/stitch.py x,y [x,y ...]"""
import os, sys, pcbnew
b = pcbnew.LoadBoard("box.kicad_pcb")
gnd = b.FindNet("GND")
for a in sys.argv[1:]:
    x, y = (float(v) for v in a.split(","))
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 + y)))
    v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNet(gnd); b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save("box.kicad_pcb")
sys.stdout.flush(); os._exit(0)
