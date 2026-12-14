#!/usr/bin/env bash
# Whole vita-sauna-dongle chain. Run from anywhere:
#   bash build.sh                  CONN=VH396 (default): schematic, ERC, PCB (reuses routing/*.ses
#                                  if present), DRC, netlist check, JLC files, live BOM, STEP, case,
#                                  renders, simulation
#   ROUTE=1 bash build.sh          new Freerouting run instead of reusing the SES
#   CONN=KK396 bash build.sh       other connector variant (design.CONNECTORS): only variants with
#                                  PCB placement data (setback) get a board; for the others the chain
#                                  stops after schematic + ERC (their PCB is not routed)
#   VARIANTS=1 bash build.sh       also check every variant: footprint exists, pads match, ERC 0
# Nothing is ordered. Needs kicad-cli 9, Freerouting, a Python with CadQuery (override with CQ=...), ngspice.
set -euo pipefail
cd "$(dirname "$0")"
export CONN="${CONN:-VH396}"
PROJ=vita-sauna-dongle
CQ="${CQ:-python3}"
echo "== CONN=$CONN"

erc() {
  kicad-cli sch erc --severity-all -o "logs/erc-$1.rpt" $PROJ.kicad_sch >/dev/null
  grep -q "ERC messages: 0" "logs/erc-$1.rpt" || { cat "logs/erc-$1.rpt"; echo "ERC FAIL ($1)"; exit 1; }
  echo "ERC 0 ($1)"
}

mkdir -p logs 3d renders /tmp/dongle-case

if [ "${VARIANTS:-0}" = 1 ]; then
  for c in $(python3 -c "import sys; sys.path.insert(0,'scripts'); from design import CONNECTORS; print(' '.join(CONNECTORS))"); do
    CONN=$c python3 scripts/check_variants.py
    CONN=$c python3 scripts/gen_sch.py >/dev/null
    erc "$c"
  done
fi

python3 scripts/check_variants.py
python3 scripts/gen_sch.py
erc "$CONN"
if ! python3 -c "import sys; sys.path.insert(0,'scripts'); from design import CONNECTOR; sys.exit(0 if CONNECTOR.get('setback') else 1)"; then
  echo "CONN=$CONN: schematic + ERC only (no PCB placement data). Stop."
  exit 0
fi
if [ "${ROUTE:-0}" = 1 ] || [ ! -f routing/$PROJ.ses ]; then
  FR_PASSES="${FR_PASSES:-300}" python3 scripts/gen_pcb.py
else
  python3 scripts/gen_pcb.py --reuse-ses
fi
kicad-cli pcb drc --schematic-parity --severity-all -o logs/drc.rpt $PROJ.kicad_pcb >/dev/null
grep -q "Found 0 DRC violations" logs/drc.rpt && grep -q "Found 0 unconnected pads" logs/drc.rpt \
  && grep -q "Found 0 Footprint errors" logs/drc.rpt || { grep -E "Found|^\[" logs/drc.rpt; echo "DRC FAIL"; exit 1; }
echo "DRC 0"
python3 scripts/check_netlist.py | tail -1
python3 scripts/export_jlcpcb.py
python3 scripts/make_bom.py >/dev/null && grep "Komponentsumma" BOM.md
python3 scripts/verify_parts.py | tail -1
kicad-cli pcb export step --subst-models --include-pads -f -o 3d/$PROJ.step $PROJ.kicad_pcb >/dev/null
$CQ scripts/make_case.py
kicad-cli pcb export glb --subst-models --include-pads --include-silkscreen --include-soldermask \
    -f -o /tmp/dongle-case/board.glb $PROJ.kicad_pcb >/dev/null
python3 scripts/render_case.py /tmp/dongle-case/board.glb
R="kicad-cli pcb render -w 1600 -h 1208 --quality high --background opaque"
$R --side top -o renders/board-top.png $PROJ.kicad_pcb >/dev/null
$R --side bottom -o renders/board-bottom.png $PROJ.kicad_pcb >/dev/null
$R --perspective --zoom 0.9 --rotate 315,0,45 -o renders/board-iso-front.png $PROJ.kicad_pcb >/dev/null   # no negative angles
$R --perspective --zoom 0.9 --rotate 315,0,225 -o renders/board-iso-back.png $PROJ.kicad_pcb >/dev/null
if [ -n "${EXTRA_RENDER_DIR:-}" ] && [ -d "$EXTRA_RENDER_DIR" ]; then for f in renders/*.png; do cp "$f" "$EXTRA_RENDER_DIR/dongle-$(basename "$f")"; done; fi
[ "${SIM:-1}" = 1 ] && python3 sim/run_sim.py | tail -3
echo "== done (CONN=$CONN)"
