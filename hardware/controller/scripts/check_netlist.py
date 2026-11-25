#!/usr/bin/env python3
"""Check every connection in the schematic netlist (and the PCB pads) against the
hand-written table sim/expected_connections.csv. Exit 1 on any mismatch.

Does NOT import design.py, so a mistake in design.py cannot hide itself.
"""
from __future__ import annotations
import csv, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJ = "vita-sauna-controller"
OUT = ROOT / "sim" / "netlist_check.json"


def norm(n: str) -> str:
    return "NC" if (not n or n.startswith("unconnected-")) else n.lstrip("/")


def schematic():
    net = Path("/tmp/%s-check.net" % PROJ)
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(net),
                    str(ROOT / ("%s.kicad_sch" % PROJ))], check=True, capture_output=True)
    txt = net.read_text()
    out, pins = {}, set()
    for blk in txt.split("(net (code")[1:]:
        name = re.search(r'\(name "([^"]*)"\)', blk).group(1)
        for ref, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', blk):
            out[(ref, pin)] = norm(name)
    return out


def pcb():
    import pcbnew
    b = pcbnew.LoadBoard(str(ROOT / ("%s.kicad_pcb" % PROJ)))
    out = {}
    for fp in b.Footprints():
        ref = fp.GetReference()
        if ref.startswith(("FID", "H")):
            continue
        for p in fp.Pads():
            if p.GetNumber():
                n = norm(p.GetNetname())
                prev = out.get((ref, p.GetNumber()))
                if prev and prev != n:
                    out[(ref, p.GetNumber())] = "CONFLICT:%s/%s" % (prev, n)
                else:
                    out[(ref, p.GetNumber())] = n
    return out


def main():
    exp = {}
    with open(ROOT / "sim" / "expected_connections.csv") as f:
        rows = [l for l in f if not l.startswith("#")]
    for row in csv.DictReader(rows):
        exp[(row["ref"], row["pin"])] = row["net"]
    errs = []
    sch = schematic()
    brd = pcb()
    for label, got in (("schematic", sch), ("pcb", brd)):
        for k, v in exp.items():
            g = got.get(k, "MISSING" if label == "schematic" else "NC")
            if label == "schematic" and k not in got and v == "NC":
                g = "NC"
            if g != v:
                errs.append("%s %s.%s: expected %s, got %s" % (label, k[0], k[1], v, g))
        for k, v in got.items():
            if k not in exp:
                errs.append("%s %s.%s on %s is not in the expected table" % (label, k[0], k[1], v))
    # Safety invariants (F4/F5), checked on the expected table itself
    inv = [
        ("panel and TX never share a node", exp[("K1", "4")] != exp[("K1", "2")]
         and "TX_DRV" not in {exp[k] for k in exp if exp[k] == "VIT_PANEL"}),
        ("aggregate white is relay COM A", exp[("K1", "3")] == "VIT_AGG" == exp[("J2", "3")]),
        ("NC contact goes to panel white", exp[("K1", "4")] == "VIT_PANEL" == exp[("J1", "3")]),
        ("buffer OE# pulled up to 5V", exp[("R8", "1")] == "TX_OE_N" and exp[("R8", "2")] == "+5V"),
        ("OE# only pulled low by contact B NO", exp[("K1", "7")] == "TX_OE_N" and exp[("K1", "6")] == "GND"),
        ("relay gate pulled down", exp[("R13", "1")] == "RELAY_G" and exp[("R13", "2")] == "GND"),
        ("flyback across coil", {exp[("D7", "1")], exp[("D7", "2")]} == {exp[("K1", "1")], exp[("K1", "8")]}),
        ("RGB channels are low side to GND", all(exp[(q, "2")] == "GND" for q in ("Q3", "Q4", "Q5"))),
        ("RGB gates pulled down", all(exp[(r, "2")] == "GND" for r in ("R32", "R33", "R34"))),
        ("RGB common + only via F2", exp[("J9", "1")] == "LED_12V" == exp[("F2", "2")] and exp[("F2", "1")] == "12V_IN"),
        ("green line straight through", exp[("J1", "4")] == exp[("J2", "4")] == "GRON"),
    ]
    for name, ok in inv:
        if not ok:
            errs.append("invariant failed: " + name)
    nets = sorted(set(exp.values()))
    res = dict(expected_pins=len(exp), schematic_pins=len(sch), pcb_pins=len(brd), nets=len(nets),
               invariants={n: bool(o) for n, o in inv}, errors=errs, passed=not errs)
    OUT.write_text(json.dumps(res, indent=1))
    print("expected %d pins / %d nets; schematic %d pins; pcb %d pads" % (len(exp), len(nets), len(sch), len(brd)))
    for e in errs:
        print("FAIL", e)
    print("PASS" if not errs else "FAIL (%d)" % len(errs))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
