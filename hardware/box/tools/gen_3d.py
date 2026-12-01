#!/usr/bin/env python3
"""Simple 3D models (VRML, boxes and cylinders) for the parts without one:
the COMTECH OBD-II plug, the Waveshare ESP32-S31-Zero, the PCM5102A module on its sockets,
the PJ-320D jack, the 1812 polyfuse (KiCad has no Fuse_1812 model).
Shapes from the footprints' outlines and the makers' drawings; for the
render, not for mechanical work. Run from hardware/link."""
import os

S = 1 / 2.54  # KiCad reads VRML in 0.1 inch

def mat(rgb, shine=0.2, alpha=0.0):
    r, g, b = rgb
    return f"appearance Appearance {{ material Material {{ diffuseColor {r} {g} {b} ambientIntensity 0.6 specularColor {shine} {shine} {shine} shininess 0.4 transparency {alpha} }} }}"

def mesh(verts, faces, rgb, shine, both=False, alpha=0.0):
    """KiCad's VRML reader takes IndexedFaceSets, not Box or Cylinder: every shape as faces."""
    pts = ", ".join(f"{x*S:.4f} {y*S:.4f} {z*S:.4f}" for x, y, z in verts)
    # y is flipped (footprint y down, VRML y up), which turns the faces inside out: wind them back
    if both: faces = list(faces) + [f[::-1] for f in faces]  # outlines of either turn: both sides
    idx = ", ".join(", ".join(str(i) for i in reversed(f)) + ", -1" for f in faces)
    return (f"Shape {{ {mat(rgb, shine, alpha)} geometry IndexedFaceSet {{ solid FALSE "
            f"coord Coordinate {{ point [ {pts} ] }} coordIndex [ {idx} ] }} }}")

def box(x0, y0, z0, x1, y1, z1, rgb, shine=0.2):
    """A box in footprint coordinates (mm, y down), z up from the board."""
    v = [(x, -y, z) for z in (z0, z1) for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(v, f, rgb, shine)

def cyl_x(x0, x1, y, z, r, rgb, shine=0.2, n=24):
    """A cylinder along x."""
    import math
    ring = [(y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    v = [(x0, -yy, zz) for yy, zz in ring] + [(x1, -yy, zz) for yy, zz in ring]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    return mesh(v, f, rgb, shine)

def cyl_y(y0, y1, x, z, r, rgb, shine=0.2, n=24):
    """A cylinder along y (footprint y)."""
    import math
    ring = [(x + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    v = [(xx, -y0, zz) for xx, zz in ring] + [(xx, -y1, zz) for xx, zz in ring]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    return mesh(v, f, rgb, shine, both=True)

def fan(ring, centre):
    """A cap over a star-shaped ring of vertex indices, fanned from the centre's index."""
    return [(centre, ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]

def prism_y(poly, y0, y1, rgb, shine=0.2, caps=(True, True), alpha=0.0):
    """A prism along y (footprint y, toward the face) over a star-shaped (x, z) outline."""
    n = len(poly); cx = sum(p[0] for p in poly) / n; cz = sum(p[1] for p in poly) / n
    v = [(x, -y0, z) for x, z in poly] + [(x, -y1, z) for x, z in poly] + [(cx, -y0, cz), (cx, -y1, cz)]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if caps[0]: f += [t[::-1] for t in fan(list(range(n)), 2 * n)]
    if caps[1]: f += fan(list(range(n, 2 * n)), 2 * n + 1)
    return mesh(v, f, rgb, shine, both=True, alpha=alpha)

def frame_y(outer, inner, y, rgb, shine=0.2):
    """The face between two outlines with the same number of corners, at y."""
    n = len(outer)
    v = [(x, -y, z) for x, z in outer] + [(x, -y, z) for x, z in inner]
    return mesh(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], rgb, shine, both=True)

def write(name, parts):
    os.makedirs("lib/navx.3dshapes", exist_ok=True)
    open(f"lib/navx.3dshapes/{name}.wrl", "w").write("#VRML V2.0 utf8\n" + "\n".join(parts) + "\n")

BLACK, DARK, METAL, GOLD = (0.16, 0.16, 0.17), (0.3, 0.3, 0.32), (0.78, 0.78, 0.8), (0.85, 0.68, 0.25)
BLUE, WHITE, RED = (0.05, 0.25, 0.65), (0.92, 0.92, 0.9), (0.75, 0.1, 0.1)

# ---- MF-MSMF050 polyfuse, 1812: 4.5 x 3.2 mm, 0.85 high, tinned ends 0.5 mm; along x as the footprint
p = [box(-1.75, -1.6, 0, 1.75, 1.6, 0.85, (0.82, 0.68, 0.25)),
     box(-2.25, -1.6, 0, -1.75, 1.6, 0.9, METAL, 0.8), box(1.75, -1.6, 0, 2.25, 1.6, 0.9, METAL, 0.8)]
write("Fuse_1812_MF-MSMF", p)

# ---- Waveshare ESP32-P4-WIFI6-DB on two 8.5 mm female headers; origin at its centre between the
# pin rows, the USB-C end at -y (its footprint). 70 x 21 mm, 1.6 mm board at z 8.5 + 3 (the male
# pins' collar); the C5 module's can and the PCB antenna past the +y end (5.89 mm). Shapes after
# Waveshare's size drawing; parts on top only roughly where the photo has them.
MW, MH, Z = 21.0, 70.0, 11.5
row = 17.78 / 2
p = [box(-row - 1.27, -MH/2 + 3.25, 0, -row + 1.27, -MH/2 + 4.52 + 19 * 2.54 + 1.27, 8.5, BLACK),   # sockets
     box(row - 1.27, -MH/2 + 3.25, 0, row + 1.27, -MH/2 + 4.52 + 19 * 2.54 + 1.27, 8.5, BLACK),
     box(-row - 0.32, -MH/2 + 3.25, 8.5, -row + 0.32, -MH/2 + 4.52 + 19 * 2.54 + 1.27, Z, BLACK),   # the pins' plastic
     box(row - 0.32, -MH/2 + 3.25, 8.5, row + 0.32, -MH/2 + 4.52 + 19 * 2.54 + 1.27, Z, BLACK),
     box(-MW/2, -MH/2, Z, MW/2, MH/2, Z + 1.6, (0.08, 0.08, 0.09)),                                  # the board
     box(-4.5, -MH/2 - 0.8, Z + 1.6, 4.5, -MH/2 + 6.5, Z + 4.8, METAL, 0.8),                        # USB-C
     box(-6.0, -MH/2 + 12, Z + 1.6, 6.0, -MH/2 + 20, Z + 3.0, DARK),                                 # buttons, inductor
     box(-4.5, -4.0, Z + 1.6, 4.5, 4.0, Z + 2.6, DARK),                                              # the P4's flash, connectors
     box(-8.0, MH/2 - 16.5, Z + 1.6, 8.0, MH/2 - 1.0, Z + 4.0, METAL, 0.7),                          # ESP32-C5-MINI-1
     box(-6.5, MH/2, Z, 6.5, MH/2 + 5.89, Z + 0.8, BLACK)]                                           # its antenna
# its underside (Waveshare's "onboard resources" photo; facing our board): the TF slot by the
# USB-C end (the card goes in from that end), the ESP32-P4 itself mid-board, the SPK connector
# near the antenna end; heights are guesses (no drawing gives them)
p += [box(-5.5, -MH/2 + 9.0, Z - 1.9, 6.0, -MH/2 + 23.0, Z, METAL, 0.8),                             # TF slot
      box(-5.0, -MH/2 + 25.0, Z - 1.0, 5.0, -MH/2 + 35.0, Z, DARK),                                    # ESP32-P4
      box(-4.0, MH/2 - 18.0, Z - 4.0, 2.0, MH/2 - 13.0, Z, WHITE)]                                     # SPK (JST)
p += [box(x - 0.4, -MH/2 + 4.52 + i * 2.54 - 0.4, Z + 1.6, x + 0.4, -MH/2 + 4.52 + i * 2.54 + 0.4, Z + 1.7, GOLD, 0.8)
      for i in range(20) for x in (-row, row)]
write("Waveshare_ESP32-P4-WIFI6-DB", p)

# ---- W5500 Lite on two 1x6 8.5 mm female headers (origin: its centre, the jack's opening at -y):
# 23 x 25 mm, 1.6 mm board on the male pins' 2.5 mm collar, the HR961160C jack on top (16.1 wide,
# about 13.5 high, past the -y edge by 2 mm)
WW, WH, WZ = 23.0, 25.0, 11.0
wr = 20.32 / 2
p = [box(x - 1.27, -WH/2 + 6.5 - 1.27, 0, x + 1.27, -WH/2 + 6.5 + 5 * 2.54 + 1.27, 8.5, BLACK) for x in (-wr, wr)]
p += [box(x - 0.32, -WH/2 + 6.5 - 1.27, 8.5, x + 0.32, -WH/2 + 6.5 + 5 * 2.54 + 1.27, WZ, BLACK) for x in (-wr, wr)]
p += [box(-WW/2, -WH/2, WZ, WW/2, WH/2, WZ + 1.6, BLUE),
      box(-8.05, -WH/2 - 2.0, WZ + 1.6, 8.05, -WH/2 + 15.0, WZ + 1.6 + 13.5, METAL, 0.8),
      box(-6.0, -WH/2 - 2.05, WZ + 4.0, 6.0, -WH/2 + 4.0, WZ + 12.0, BLACK),   # its opening
      box(-3.5, 4.0, WZ + 1.6, 3.5, 11.0, WZ + 2.6, BLACK)]                   # the W5500
write("W5500_Lite", p)

# ---- WE-SL2 common-mode choke (744232102): 6.7 x 4.0 mm, 3.5 mm high; terminals at the ends
p = [box(-3.0, -2.0, 0.1, 3.0, 2.0, 3.5, (0.25, 0.22, 0.2)),
     box(-3.9, -1.7, 0, -3.0, -0.85, 0.8, METAL, 0.8), box(-3.9, 0.85, 0, -3.0, 1.7, 0.8, METAL, 0.8),
     box(3.0, -1.7, 0, 3.9, -0.85, 0.8, METAL, 0.8), box(3.0, 0.85, 0, 3.9, 1.7, 0.8, METAL, 0.8)]
write("L_WE-SL2", p)
print("3d written")
