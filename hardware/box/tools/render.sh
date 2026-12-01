#!/bin/sh
# renders/: the board top, bottom, two isometric views, the front (plug end), and the schematic PDF.
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
B=box.kicad_pcb; O="--width 1600 --height 1200 --quality high --background opaque"
for v in top bottom; do $K pcb render $B -o renders/$v.png --side $v $O; done
$K pcb render $B -o renders/iso.png --rotate "-50,0,35" --zoom 0.8 $O
$K pcb render $B -o renders/iso-bottom.png --side bottom --rotate "-50,0,-35" --zoom 0.8 $O
$K pcb render $B -o renders/front.png --rotate "-80,0,0" --zoom 0.8 $O
$K sch export pdf box.kicad_sch -o renders/schematic.pdf
