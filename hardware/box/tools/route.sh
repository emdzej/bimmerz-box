#!/bin/sh
# Autoroute the board with Freerouting (its CLI, ~/.local/share/freerouting). From hardware/box.
# Freerouting is not deterministic, and when a pass can't finish a net at its class width it
# reroutes the whole net at 0.15 mm ("Necked retry"); widen.py widens what it can after. Run until
# the supply and the K-line are at least 0.3 mm (widen.py) and DRC passes. A ground pour island
# that reaches a pad on one layer only (starved thermal) is reported, not retried: stitch it with
# tools/stitch.py x,y.
set -e
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
FR=${FREEROUTING:-$HOME/.local/share/freerouting/freerouting-cli}
LAYERS=$(python3 -c "import sys; sys.path.insert(0, 'tools'); from design import LAYERS; print(LAYERS)")
for i in $(seq 1 ${TRIES:-10}); do
  [ "$LAYERS" = 4 ] && $KP tools/gndfanout.py 2>/dev/null | grep "GND fan-out"
  $KP tools/route.py export
  # 30 um more clearance for the router than DRC checks: Freerouting lands 45-degree
  # segments a few um inside its rule, and where two classes meet it takes the smaller
  python3 -c "import re; p = '/tmp/box.dsn'; s = open(p).read(); open(p, 'w').write(re.sub(r'\(clearance (\d+)\)', lambda m: '(clearance %d)' % (int(m.group(1)) + 30), s))"
  nice -n 10 "$FR" -de /tmp/box.dsn -do /tmp/box.ses -mp ${PASSES:-30} -mt ${THREADS:-2} -l en > /tmp/box-fr.log 2>&1
  $KP tools/route.py import
  [ "$LAYERS" = 4 ] && $KP tools/gndfanout.py 2>/dev/null | grep "GND fan-out"
  if ! $KP tools/widen.py; then echo "try $i: supply or K-line left thin, again"; continue; fi
  $K pcb drc --schematic-parity --format json -o /tmp/box-drc.json box.kicad_pcb > /dev/null
  if python3 -c "import json, sys; d = json.load(open('/tmp/box-drc.json')); e = [v for v in d['violations'] if v['type'] not in ('starved_thermal', 'lib_footprint_mismatch')]; [print('starved thermal (tools/stitch.py):', [i['description'] for i in v['items']]) for v in d['violations'] if v['type'] == 'starved_thermal']; sys.exit(bool(e or d['unconnected_items'] or d['schematic_parity']))"; then
    if [ "$LAYERS" = 2 ]; then
      $KP tools/autostitch.py box.kicad_pcb 1.25 2>/dev/null | grep "GND " | tee /tmp/box-stitch.log
      # a route that cuts a pour off leaves its layer short of ground: below the floor, again
      if ! python3 -c "import re, sys; a = dict(re.findall(r'GND fill (\S+): (\d+)', open('/tmp/box-stitch.log').read())); sys.exit(int(a.get('F.Cu', 0)) < ${FILL_F:-2700} or int(a.get('B.Cu', 0)) < ${FILL_B:-2300})"; then
        echo "try $i: GND fill under ${FILL_F:-2700}/${FILL_B:-2300} mm2, again"; continue
      fi
      $K pcb drc --schematic-parity --format json -o /tmp/box-drc.json box.kicad_pcb > /dev/null
      # after the stitch too: errors and warnings (hole_to_hole is a warning), library mismatches aside
      if ! python3 -c "import json, sys; d = json.load(open('/tmp/box-drc.json')); e = [v['type'] for v in d['violations'] if v['type'] != 'lib_footprint_mismatch']; print(*e) if e else None; sys.exit(bool(e or d['unconnected_items'] or d['schematic_parity']))"; then
        echo "try $i: DRC not clean after the stitch, again"; continue
      fi
    fi
    echo "try $i: routed, DRC clean"; exit 0
  fi
  echo "try $i: DRC not clean, again"
done
echo "no clean route in ${TRIES:-10} tries"; exit 1
