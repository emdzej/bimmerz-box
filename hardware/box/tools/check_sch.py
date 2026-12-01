#!/usr/bin/env python3
"""Check the drawn schematic against design.py: KiCad's netlist of
box.kicad_sch must join exactly the pins design.py joins, and leave
the others unconnected. Writes tools/pad-nets.json (the netlist's names,
for gen_pcb.py). Run from hardware/box after gen_sch.py."""
import json, re, subprocess, sys
sys.path.insert(0, "tools")
from design import PARTS

K = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
subprocess.run([K, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", "/tmp/box.net", "box.kicad_sch"],
               check=True, capture_output=True)
def parse(t):
    toks = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', t)
    stack, cur = [], []
    for x in toks:
        if x == "(": stack.append(cur); cur = []
        elif x == ")": n = cur; cur = stack.pop(); cur.append(n)
        else: cur.append(x)
    return cur[0]
def kids(n, key): return [x for x in n if isinstance(x, list) and x and x[0] == key]
def val(n, key): return kids(n, key)[0][1].strip('"')
root = parse(open("/tmp/box.net").read())
got = {}  # net name → {(ref, pin)}
for net in kids(kids(root, "nets")[0], "net"):
    nodes = {(val(nd, "ref"), val(nd, "pin")) for nd in kids(net, "node")}
    nodes = {n for n in nodes if not n[0].startswith("#")}
    if nodes: got[val(net, "name")] = nodes
want = {}
for ref, _, _, _, nets, _ in PARTS:
    for pin, net in nets.items(): want.setdefault(net, set()).add((ref, pin))
bad = 0
by_nodes = {frozenset(v): k for k, v in got.items()}
for net, nodes in want.items():
    if frozenset(nodes) not in by_nodes:
        bad += 1
        near = [k for k, v in got.items() if v & nodes]
        print(f"net {net}: design {sorted(nodes)}; drawn {[(k, sorted(got[k])) for k in near]}")
for k, v in got.items():
    if len(v) > 1 and frozenset(v) not in {frozenset(n) for n in want.values()}:
        if not any(frozenset(n) == frozenset(v) for n in want.values()):
            print(f"drawn net {k} not in design: {sorted(v)}"); bad += 1
pad = {}
for k, v in got.items():
    for ref, pin in v: pad.setdefault(ref, {})[pin] = k
json.dump(pad, open("tools/pad-nets.json", "w"), indent=1, sort_keys=True)
print("schematic matches design.py" if not bad else f"{bad} mismatches")
sys.exit(1 if bad else 0)
