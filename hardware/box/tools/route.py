#!/usr/bin/env python3
"""Route box.kicad_pcb: Specctra DSN out, Freerouting, SES back in,
ground pours filled. KiCad's Python, from hardware/box; `export` or `import`."""
import os, sys, pcbnew
b = pcbnew.LoadBoard("box.kicad_pcb")
if sys.argv[1] == "export":
    # In1's pour goes out as a GND plane: Freerouting drops a via from each GND pad to it
    # instead of routing ground. The outer pours stay out (tracks would cut them into
    # islands); they're filled on top after.
    tracks = list(b.GetTracks())
    for t in tracks: b.Remove(t)  # each run from scratch, not from the last one's tracks
    for z in list(b.Zones()):
        if not z.GetIsRuleArea() and z.GetLayer() != pcbnew.In1_Cu: b.Remove(z)
    print("dsn:", pcbnew.ExportSpecctraDSN(b, "/tmp/box.dsn"))
else:
    print("ses:", pcbnew.ImportSpecctraSES(b, "/tmp/box.ses"))
    # Freerouting necks down to 0.15 mm leaving the TSOT pads; the fab and our rules want 0.2
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetWidth() < pcbnew.FromMM(0.2): t.SetWidth(pcbnew.FromMM(0.2))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save("box.kicad_pcb")
sys.stdout.flush(); os._exit(0)  # pcbnew crashes tearing down
