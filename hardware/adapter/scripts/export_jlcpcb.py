#!/usr/bin/env python3
"""Export JLCPCB gerbers, drill, BOM and CPL, plus schematic/board PNGs."""
from __future__ import annotations
import csv
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJ = "vita-sauna-adapter"
SCH = ROOT / f"{PROJ}.kicad_sch"
PCB = ROOT / f"{PROJ}.kicad_pcb"
OUT = ROOT / "jlcpcb"
RENDERS = ROOT / "renders"


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True, **kw)


def export_gerbers_drill():
    OUT.mkdir(parents=True, exist_ok=True)
    for p in OUT.glob("*"):
        if p.is_file() and p.suffix.lower() in {
            ".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".gtp", ".gbp",
            ".gm1", ".gml", ".gd1", ".gg1", ".drl", ".txt", ".gbr", ".zip",
        }:
            p.unlink()
    layers = ",".join([
        "F.Cu", "B.Cu", "F.Paste", "B.Paste", "F.Silkscreen", "B.Silkscreen",
        "F.Mask", "B.Mask", "Edge.Cuts",
    ])
    run([
        "kicad-cli", "pcb", "export", "gerbers",
        "--output", str(OUT),
        "--layers", layers,
        "--subtract-soldermask",
        "--no-netlist",
        str(PCB),
    ])
    run([
        "kicad-cli", "pcb", "export", "drill",
        "--output", str(OUT),
        "--format", "excellon",
        "--excellon-units", "mm",
        "--excellon-zeros-format", "decimal",
        "--excellon-separate-th",
        "--generate-map",
        "--map-format", "pdf",
        str(PCB),
    ])


def write_bom():
    text = SCH.read_text()
    # Each symbol instance: Reference, Value, Footprint, LCSC, Class, dnp
    blocks = re.split(r"\n\t\(symbol\n", text)[1:]
    rows = []
    for b in blocks:
        def prop(name, default=""):
            m = re.search(r'\(property "%s" "([^"]*)"' % re.escape(name), b)
            return m.group(1) if m else default
        ref = prop("Reference")
        if not ref or ref.startswith("#"):
            continue
        if ref.startswith("H") or ref.startswith("FID"):
            continue
        dnp = bool(re.search(r"\(dnp yes\)", b))
        rows.append({
            "Designator": ref,
            "Comment": prop("Value"),
            "Footprint": prop("Footprint"),
            "LCSC": prop("LCSC"),
            "Class": prop("Class"),
            "DNP": "Yes" if dnp else "No",
        })
    rows.sort(key=lambda r: (re.match(r"([A-Za-z]+)", r["Designator"]).group(1), int(re.search(r"\d+", r["Designator"]).group())))
    path = OUT / "BOM-vita-sauna-adapter.csv"
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Comment", "Designator", "Footprint", "LCSC Part #", "Class", "DNP"])
        # JLC wants a bare C-number. Skip DNP (R2) and anything without a real LCSC.
        rows = [r for r in rows if r["DNP"] != "Yes" and str(r["LCSC"]).startswith("C")]
        w.writeheader()
        # JLCPCB groups by LCSC; keep one row per designator (they also accept grouped)
        for r in rows:
            w.writerow({
                "Comment": r["Comment"],
                "Designator": r["Designator"],
                "Footprint": r["Footprint"],
                "LCSC Part #": r["LCSC"],
                "Class": r["Class"],
                "DNP": r["DNP"],
            })
    # Also a grouped BOM
    grouped = {}
    for r in rows:
        key = (r["Comment"], r["Footprint"], r["LCSC"], r["DNP"])
        grouped.setdefault(key, []).append(r["Designator"])
    gpath = OUT / "BOM-grouped-vita-sauna-adapter.csv"
    with gpath.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity", "Class", "DNP"])
        class_by = {r["Designator"]: r["Class"] for r in rows}
        for (comment, fp, lcsc, dnp), refs in grouped.items():
            w.writerow([comment, ",".join(refs), fp, lcsc, len(refs), class_by[refs[0]], dnp])
    print("BOM", path, "rows", len(rows))
    return rows


def write_cpl():
    raw = OUT / "_pos_raw.csv"
    run([
        "kicad-cli", "pcb", "export", "pos",
        "--output", str(raw),
        "--side", "front",
        "--format", "csv",
        "--units", "mm",
        "--exclude-dnp",
        str(PCB),
    ])
    # KiCad CSV headers vary; normalise to JLCPCB
    text = raw.read_text()
    # Skip comment lines
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    reader = csv.DictReader(lines)
    fieldmap = {h.lower().strip(): h for h in (reader.fieldnames or [])}
    def col(*names):
        for n in names:
            if n in fieldmap:
                return fieldmap[n]
        return None
    c_ref = col("ref", "designator", "reference")
    c_val = col("val", "value", "comment")
    c_pkg = col("package", "footprint")
    c_x = col("posx", "mid x", "x", "position x")
    c_y = col("posy", "mid y", "y", "position y")
    c_rot = col("rot", "rotation")
    c_side = col("side", "layer")
    out = OUT / "CPL-vita-sauna-adapter.csv"
    rows_out = []
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for row in reader:
            ref = row[c_ref].strip()
            if ref.startswith("FID") or ref.startswith("H"):
                continue
            side = (row[c_side] if c_side else "top").strip().lower()
            layer = "T" if side in ("top", "front", "t") else "B"
            # KiCad pos often has units suffix; strip mm
            def num(s):
                return re.sub(r"[^0-9.+-]", "", s) or "0"
            x = float(num(row[c_x]))
            y = float(num(row[c_y]))
            # KiCad CSV is Y-up with origin at the top-left; JLCPCB wants lower-left, Y-up.
            y = 50.0 + y
            w.writerow([
                ref,
                row[c_val] if c_val else "",
                row[c_pkg] if c_pkg else "",
                f"{x:.6f}",
                f"{y:.6f}",
                num(row[c_rot]),
                layer,
            ])
            rows_out.append(ref)
    raw.unlink(missing_ok=True)
    print("CPL", out, "parts", len(rows_out))


def zip_gerbers():
    zpath = OUT / "gerber-vita-sauna-adapter.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.iterdir()):
            if p.name.endswith(".csv") or p.suffix == ".zip":
                continue
            if p.is_file():
                z.write(p, p.name)
    print("zip", zpath)


def render():
    RENDERS.mkdir(parents=True, exist_ok=True)
    pdf = RENDERS / "schematic.pdf"
    run(["kicad-cli", "sch", "export", "pdf", "--output", str(pdf), str(SCH)])
    run(["pdftoppm", "-png", "-r", "150", str(pdf), str(RENDERS / "schematic")])
    # pdftoppm writes schematic-1.png for multipage
    pngs = sorted(RENDERS.glob("schematic*.png"))
    if pngs and pngs[0].name != "schematic.png":
        target = RENDERS / "schematic.png"
        if target.exists():
            target.unlink()
        pngs[0].rename(target)
    run([
        "kicad-cli", "pcb", "render",
        "--output", str(RENDERS / "board-top.png"),
        "--width", "2000",
        "--height", "1400",
        "--side", "top",
        "--quality", "high",
        "--background", "opaque",
        "--zoom", "0.95",
        str(PCB),
    ])
    run([
        "kicad-cli", "pcb", "render",
        "--output", str(RENDERS / "board-iso.png"),
        "--width", "2000",
        "--height", "1400",
        "--side", "top",
        "--quality", "high",
        "--background", "opaque",
        "--perspective",
        "--rotate=-45,0,30",
        "--zoom", "0.9",
        "--floor",
        str(PCB),
    ])


def main():
    export_gerbers_drill()
    write_bom()
    write_cpl()
    zip_gerbers()
    render()
    print("done")


if __name__ == "__main__":
    main()
