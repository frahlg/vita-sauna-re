#!/usr/bin/env python3
"""JLCPCB fab files: gerbers+drill zip, BOM CSV (LCSC column) and CPL (incl. THT), from the routed PCB."""
from __future__ import annotations
import csv, subprocess, sys, zipfile
from collections import defaultdict
from pathlib import Path
import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import PARTS, PROJ, CONN

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / ("%s.kicad_pcb" % PROJ)
OUT = ROOT / "jlcpcb"
GERB = OUT / "gerber"


def run(cmd):
    print("+", " ".join(map(str, cmd)))
    subprocess.run(cmd, check=True, capture_output=True)


def gerbers():
    GERB.mkdir(parents=True, exist_ok=True)
    for p in GERB.glob("*"):
        p.unlink()
    run(["kicad-cli", "pcb", "export", "gerbers", "--output", str(GERB) + "/",
         "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
         "--subtract-soldermask", "--no-netlist", str(PCB)])
    run(["kicad-cli", "pcb", "export", "drill", "--output", str(GERB) + "/", "--format", "excellon",
         "--excellon-units", "mm", "--excellon-zeros-format", "decimal", "--excellon-separate-th", str(PCB)])
    z = OUT / ("gerber-%s.zip" % PROJ)
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(GERB.iterdir()):
            zf.write(p, p.name)
    return z


def bom_cpl():
    b = pcbnew.LoadBoard(str(PCB))
    groups = defaultdict(list)
    cpl = []
    joints = dict(smt=0, tht=0)
    for fp in b.Footprints():
        ref = fp.GetReference()
        p = PARTS.get(ref)
        if not p or not p["lcsc"] or p["dnp"] or not p.get("jlc", True):
            continue   # not JLC-assembled (DNP, holes, or a connector variant JLC cannot place)
        groups[(p["fp"].split(":")[1], p["lcsc"][0])].append((ref, p["value"]))
        pos = fp.GetPosition()
        cpl.append([ref, "%.3fmm" % pcbnew.ToMM(pos.x), "%.3fmm" % (-pcbnew.ToMM(pos.y)),
                    "Top" if fp.GetLayer() == pcbnew.F_Cu else "Bottom", "%.1f" % fp.GetOrientationDegrees()])
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and pad.GetDrillSize().x >= pcbnew.FromMM(0.6):
                joints["tht"] += 1
            elif pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                joints["smt"] += 1
    key = lambda r: (r.rstrip("0123456789"), int(r[len(r.rstrip("0123456789")):] or 0))
    with open(OUT / ("BOM-%s.csv" % PROJ), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC"])
        for (fpn, lc), items in sorted(groups.items(), key=lambda kv: key(sorted(r for r, _ in kv[1])[0])):
            refs = sorted((r for r, _ in items), key=key)
            vals = "/".join(dict.fromkeys(v for _, v in sorted(items, key=lambda t: key(t[0]))))
            w.writerow([vals, ",".join(refs), fpn, lc])
    with open(OUT / ("CPL-%s.csv" % PROJ), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in sorted(cpl, key=lambda r: key(r[0])):
            w.writerow(r)
    return joints, len(cpl)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    print(gerbers())
    j, n = bom_cpl()
    (OUT / "joints.txt").write_text("CONN=%s\nplaced parts per board: %d\nSMT pads per board: %d\nTHT pads per board: %d\n" % (CONN, n, j["smt"], j["tht"]))
    print((OUT / "joints.txt").read_text())
