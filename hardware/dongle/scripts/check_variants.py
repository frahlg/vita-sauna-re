#!/usr/bin/env python3
"""Check the selected connector variant (CONN=..., design.CONNECTORS): the KiCad footprint exists,
it has exactly the pads the pin map uses (plus unnumbered mechanical pads), every signal 1-4 is
mapped once, and a given 3D model file exists. Exit 1 on error. ERC is run by build.sh."""
from __future__ import annotations
import os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import CONN, CONNECTOR as C

ROOT = Path(__file__).resolve().parents[1]
FP_DIR = Path("/usr/share/kicad/footprints")
errs = []
lib, name = C["fp"].split(":", 1)
f = FP_DIR / ("%s.pretty" % lib) / ("%s.kicad_mod" % name)
if not f.exists():
    errs.append("footprint missing: %s" % f)
else:
    pads = set(re.findall(r'\(pad "([^"]*)"', f.read_text())) - {""}
    if pads != set(C["pads"]):
        errs.append("footprint pads %s != pin map %s" % (sorted(pads), sorted(C["pads"])))
if sorted(C["pads"].values()) != [1, 2, 3, 4]:
    errs.append("pin map must use signals 1..4 once: %s" % C["pads"])
if C.get("model"):
    m = C["model"][0].replace("${KIPRJMOD}", str(ROOT)).replace("${KICAD9_3DMODEL_DIR}", "/usr/share/kicad/3dmodels")
    if not Path(m).exists():
        errs.append("3D model missing: %s" % m)
print("CONN=%s %s: footprint %s, LCSC %s, JLC %s, PCB placement %s -> %s" % (
    CONN, C["name"], C["fp"], C["lcsc"][0] if C["lcsc"] else "-", "ja" if C["jlc"] else "nej",
    "ja" if C.get("setback") else "nej (bara schema/ERC)", "FAIL: " + "; ".join(errs) if errs else "ok"))
sys.exit(1 if errs else 0)
