#!/usr/bin/env python3
"""Check every connection in the schematic netlist (and the PCB pads) against the
hand-written table sim/expected_connections.csv. Exit 1 on any mismatch.

Does NOT import design.py, so a mistake in design.py cannot hide itself.

  --schematic-only   skip the PCB comparison (before the board exists)
"""
from __future__ import annotations
import csv, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJ = "vita-sauna-dongle"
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


def dnp_refs():
    """Refs marked (dnp yes) in the schematic, read straight from the .kicad_sch."""
    txt = (ROOT / ("%s.kicad_sch" % PROJ)).read_text()
    out = set()
    for m in re.finditer(r'\(symbol \(lib_id "[^"]+"\)[^\n]*\(dnp (yes|no)\)[\s\S]*?\(reference "([^"]+)"\)', txt):
        if m.group(1) == "yes":
            out.add(m.group(2))
    return out


def main():
    sch_only = "--schematic-only" in sys.argv[1:]
    exp = {}
    with open(ROOT / "sim" / "expected_connections.csv") as f:
        rows = [l for l in f if not l.startswith("#")]
    for row in csv.DictReader(rows):
        exp[(row["ref"], row["pin"])] = row["net"]
    errs = []
    sch = schematic()
    brd = {} if sch_only else pcb()
    checks = (("schematic", sch),) if sch_only else (("schematic", sch), ("pcb", brd))
    for label, got in checks:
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
    def nodes(net):
        return {k for k, v in exp.items() if v == net}

    dnp = dnp_refs()
    inv = [
        ("panel and TX never share a node",
         exp[("K1", "4")] == "VIT_PANEL" and exp[("K1", "2")] == "TX_DRV" and exp[("R1", "2")] == "TX_DRV"
         and nodes("TX_DRV") == {("K1", "2"), ("R1", "2")}
         and not ({r for r, _ in nodes("VIT_PANEL")} & {"U2", "R1"})),
        ("aggregate white is relay COM A", exp[("K1", "3")] == "VIT_AGG" == exp[("J2", "3")]),
        ("NC contact goes to panel white", exp[("K1", "4")] == "VIT_PANEL" == exp[("J1", "3")]),
        ("buffer OE# pulled up to 5V", exp[("R8", "1")] == "TX_OE_N" and exp[("R8", "2")] == "+5V"
         and exp[("U2", "1")] == "TX_OE_N"),
        ("OE# only pulled low by contact B NO", exp[("K1", "7")] == "TX_OE_N" and exp[("K1", "6")] == "GND"
         and exp[("K1", "5")] == "NC"),
        ("relay gate pulled down", exp[("R13", "1")] == "RELAY_G" and exp[("R13", "2")] == "GND"
         and exp[("Q1", "1")] == "RELAY_G"),
        ("flyback across coil", {exp[("D7", "1")], exp[("D7", "2")]} == {exp[("K1", "1")], exp[("K1", "8")]}
         and exp[("D7", "1")] == "+5V"),
        ("green line straight through", exp[("J1", "4")] == exp[("J2", "4")] == "GRON"),
        ("12V and GND straight through", exp[("J1", "1")] == exp[("J2", "1")] == "12V_IN"
         and exp[("J1", "2")] == exp[("J2", "2")] == "GND"),
        ("VIT_PANEL pull-up option is DNP", exp[("R2", "1")] == "VIT_PANEL" and exp[("R2", "2")] == "+5V"
         and "R2" in dnp),
        ("only R2 is DNP", dnp == {"R2"}),
        ("TX input idles high", exp[("R7", "1")] == "TX_3V3" and exp[("R7", "2")] == "+3V3"),
    ]
    for name, ok in inv:
        if not ok:
            errs.append("invariant failed: " + name)
    nets = sorted(set(exp.values()))
    res = dict(expected_pins=len(exp), schematic_pins=len(sch), pcb_pins=len(brd), nets=len(nets),
               invariants={n: bool(o) for n, o in inv}, errors=errs, passed=not errs)
    OUT.write_text(json.dumps(res, indent=1))
    res["mode"] = "schematic-only" if sch_only else "schematic+pcb"
    OUT.write_text(json.dumps(res, indent=1))
    print("expected %d pins / %d nets; schematic %d pins; pcb %s" % (
        len(exp), len(nets), len(sch), "skipped (--schematic-only)" if sch_only else "%d pads" % len(brd)))
    for name, ok in inv:
        print("  invariant %-40s %s" % (name, "ok" if ok else "FAIL"))
    for e in errs:
        print("FAIL", e)
    print("PASS" if not errs else "FAIL (%d)" % len(errs))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
