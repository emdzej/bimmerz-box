#!/usr/bin/env python3
"""Route box.kicad_pcb: Specctra DSN out, Freerouting, SES back in, ground pours filled.
KiCad's Python, from hardware/box; `export` or `import`.

GND is not routed: gndfanout.py gives every SMD GND pad a locked stub and via to In1 first.
On export the router gets no pours at all (with In1 as a plane, Freerouting leaves In2 unused),
the fan-out as keep-outs, and each GND pad as a net of its own (one pin: nothing to route, but
an obstacle with its clearance). After import, gndfanout.py puts the same vias back (it only
looks at pads, so they land where the keep-outs were) and the pours are filled.

On two layers (design.LAYERS) none of that: GND is routed like every other net, the pours are
filled on top after."""
import os, re, sys, pcbnew
sys.path.insert(0, os.path.dirname(__file__))
from design import LAYERS

DSN, SES = "/tmp/box.dsn", "/tmp/box.ses"
PAIRS = {f"/{n}{pn}": f"/{n}_{'a' if pn.endswith('P') else 'b'}x" for n, pns in
         (("ETX", ("_P", "_N")), ("ERX", ("_P", "_N")), ("TX", ("P", "N")), ("RX", ("P", "N")), ("RD", ("P", "N")))
         for pn in pns}
MARGIN = 0.18  # the router's clearance (0.15 + its 30 um)
b = pcbnew.LoadBoard("box.kicad_pcb")
tomm = pcbnew.ToMM

if sys.argv[1] == "export":
    # the fan-out's geometry, read before the board lets go of its items: (kind, mm values)
    fan = []
    for t in b.GetTracks():
        if not (t.IsLocked() and t.GetNetname() == "GND"): continue
        if t.GetClass() == "PCB_VIA":
            fan.append(("via", tomm(t.GetWidth()), tomm(t.GetPosition().x), tomm(t.GetPosition().y)))
        else:
            # from where the stub leaves its pad (a keep-out over the pad's centre would block the pad)
            ax, ay, ex, ey = tomm(t.GetStart().x), tomm(t.GetStart().y), tomm(t.GetEnd().x), tomm(t.GetEnd().y)
            pad = min((p for fp in b.GetFootprints() for p in fp.Pads()),
                      key=lambda p: (tomm(p.GetPosition().x) - ax) ** 2 + (tomm(p.GetPosition().y) - ay) ** 2)
            bb = pad.GetBoundingBox()
            x0, y0, x1, y1 = tomm(bb.GetLeft()), tomm(bb.GetTop()), tomm(bb.GetRight()), tomm(bb.GetBottom())
            k = 0.0
            while k < 1 and x0 <= ax + (ex - ax) * k <= x1 and y0 <= ay + (ey - ay) * k <= y1: k += 0.02
            fan.append(("stub", tomm(t.GetWidth()), ax + (ex - ax) * k, ay + (ey - ay) * k, ex, ey,
                        "F.Cu" if t.GetLayer() == pcbnew.F_Cu else "B.Cu"))
    pours = [b.GetArea(i) for i in range(b.GetAreaCount()) if not b.GetArea(i).GetIsRuleArea()]
    for z in pours: b.Remove(z)
    for t in list(b.GetTracks()): b.Remove(t)  # the router starts from bare pads
    print("dsn:", pcbnew.ExportSpecctraDSN(b, DSN))
    s = open(DSN).read()

    keep = []
    for f in fan:
        if f[0] == "via":
            _, w, x, y = f
            for layer in ("F.Cu", "In2.Cu", "B.Cu"):
                keep.append(f'    (keepout "" (circle {layer} {(w + 2 * MARGIN) * 1000:.1f} {x * 1000:.1f} {-y * 1000:.1f}))')
        else:  # the stub: a rectangle around it on its layer
            _, w, ax, ay, ex, ey, layer = f
            L = max(((ex - ax) ** 2 + (ey - ay) ** 2) ** 0.5, 1e-6)
            nx, ny = -(ey - ay) / L, (ex - ax) / L
            hw = w / 2 + MARGIN
            pts = [(ax + nx * hw, ay + ny * hw), (ex + nx * hw, ey + ny * hw), (ex - nx * hw, ey - ny * hw), (ax - nx * hw, ay - ny * hw)]
            keep.append(f'    (keepout "" (polygon {layer} 0 ' + " ".join(f"{x * 1000:.1f} {-y * 1000:.1f}" for x, y in pts) + "))")
    i = s.index("    (via ", s.index("(structure"))
    s = s[:i] + "\n".join(keep) + "\n" + s[i:]

    pins = []
    if LAYERS == 4:  # GND: one net per pin
        m = re.search(r"\(net GND\s*\(pins ([^)]*)\)\s*\)", s)
        pins = m.group(1).split()
        s = s[:m.start()] + " ".join(f"(net GND_{k} (pins {p}))" for k, p in enumerate(pins)) + s[m.end():]
        s = re.sub(r"(\(class [^(]*?)\sGND(?=[\s)])", r"\1", s)
    # Freerouting's own settings: In2 a routing layer like the outer two (by default it hardly
    # touches it), In1 off (the plane), vias cheap
    lr = lambda l, on, d: (f"      (layer_rule {l} (active {on}) (preferred_direction {d})"
                           f" (preferred_direction_trace_costs 1.0) (against_preferred_direction_trace_costs 1.8))")
    rules = [lr("F.Cu", "on", "horizontal"), lr("B.Cu", "on", "vertical")] if LAYERS == 2 else \
            [lr("F.Cu", "on", "horizontal"), lr("In1.Cu", "off", "vertical"), lr("In2.Cu", "on", "vertical"), lr("B.Cu", "on", "horizontal")]
    ars = ("    (autoroute_settings (fanout off) (autoroute on) (postroute on) (vias on) (via_costs 30)"
           " (plane_via_costs 5) (start_ripup_costs 100) (start_pass_no 1)\n"
           + "\n".join(rules) + ")\n")
    i = s.index("    (via ", s.index("(structure"))
    s = s[:i] + ars + s[i:]
    # Freerouting 2.6 pairs nets by their names (ETX_P/ETX_N, TXP/TXN, ...) and routes those
    # as differential pairs, which these short runs can't take: other names on the way out,
    # the real ones back in the SES (import)
    for k, v in PAIRS.items(): s = re.sub(rf"(?<=[\s(]){re.escape(k)}(?=[\s)])", v, s)
    open(DSN, "w").write(s)
    print(f"GND: {len(pins)} pins as their own nets, {len(keep)} keep-outs for the fan-out")
else:
    t = open(SES).read()
    for k, v in PAIRS.items(): t = re.sub(rf"(?<=[\s(]){re.escape(v)}(?=[\s)])", k, t)
    open(SES, "w").write(t)
    print("ses:", pcbnew.ImportSpecctraSES(b, SES))
    for t in list(b.GetTracks()):  # anything the router left on our per-pin GND nets
        if t.GetNetname().startswith("GND_"): b.Remove(t)
    # Freerouting necks down to 0.15 mm leaving the TSOT pads; the fab and our rules want 0.2
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetWidth() < pcbnew.FromMM(0.2): t.SetWidth(pcbnew.FromMM(0.2))
    if LAYERS == 2: pcbnew.ZONE_FILLER(b).Fill(b.Zones())  # on four, gndfanout.py fills after its vias
    b.Save("box.kicad_pcb")
sys.stdout.flush(); os._exit(0)  # pcbnew crashes tearing down
