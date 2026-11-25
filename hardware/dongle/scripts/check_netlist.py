#!/usr/bin/env python3
"""Check every connection in the schematic netlist (and the PCB pads) against the
hand-written table sim/expected_connections.csv. Exit 1 on any mismatch.

Does NOT import design.py, so a mistake in design.py cannot hide itself.
K1 is also checked against sim/datasheet_relay_pins.json (Omron datasheet facts, written by hand),
so a mistake made identically in design.py AND the expected table is still caught.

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


DS_FILE = ROOT / "sim" / "datasheet_relay_pins.json"
FP_FILE = ROOT / "lib" / "lcsc.pretty" / "RELAY-SMD_G6K-2F-Y.kicad_mod"


def relay_datasheet(exp, sch, brd):
    """Compare K1 in the expected table, the schematic netlist and the PCB pads with the datasheet
    facts (pin role -> pin number) and the design intent (role -> net). Also check that the
    footprint's pad numbering is the datasheet's top view."""
    ds = json.loads(DS_FILE.read_text())
    errs = []
    P, intent = ds["pins"], ds["design_intent"]
    if sorted(P.values(), key=int) != [str(n) for n in range(1, 9)]:
        errs.append("datasheet_relay_pins.json: pin roles are not a permutation of 1..8")
    for role, pin in P.items():
        want = intent[role] or "NC"
        for label, got in (("expected table", exp), ("schematic", sch), ("pcb", brd)):
            if label == "pcb" and not brd:
                continue
            g = got.get(("K1", pin), "NC" if label != "expected table" else "MISSING")
            if g != want:
                errs.append("K1 %s (datasheet pin %s) in %s is %s, datasheet+intent say %s" % (role, pin, label, g, want))
    # footprint pad geometry: bottom row (y > 0) 1,2,3,4 left->right, top row 8,7,6,5 (datasheet TOP VIEW)
    pads = {m.group(1): (float(m.group(2)), float(m.group(3))) for m in
            re.finditer(r'\(pad (\S+) smd \S+ \(at (\S+) (\S+)', FP_FILE.read_text())}
    fp = ds["footprint"]
    for row, ysign in (("bottom_row_left_to_right", 1), ("top_row_left_to_right", -1)):
        names = fp[row]
        xs = [pads[n][0] for n in names] if all(n in pads for n in names) else []
        if not xs or xs != sorted(xs) or any((pads[n][1] > 0) != (ysign > 0) for n in names):
            errs.append("footprint %s: %s is not %s" % (FP_FILE.name, row, names))
    for a, b in zip(fp["bottom_row_left_to_right"], fp["top_row_left_to_right"]):
        if a in pads and b in pads and abs(pads[a][0] - pads[b][0]) > 0.01:
            errs.append("footprint: pad %s not above pad %s" % (b, a))
    return ds, errs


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
    # K1 pin roles come from the Omron datasheet (sim/datasheet_relay_pins.json), NOT from this table
    # or design.py. In rest (unpowered) the blade of COM_A rests on NC_A, COM_B on NC_B.
    ds, ds_errs = relay_datasheet(exp, sch, brd)
    errs += ds_errs
    P = ds["pins"]
    inv = [
        ("panel and TX never share a node",
         exp[("K1", P["NC_A"])] == "VIT_PANEL" and exp[("K1", P["NO_A"])] == "TX_DRV" and exp[("R1", "2")] == "TX_DRV"
         and nodes("TX_DRV") == {("K1", P["NO_A"]), ("R1", "2")}
         and not ({r for r, _ in nodes("VIT_PANEL")} & {"U2", "R1"})),
        ("aggregate white is relay COM A", exp[("K1", P["COM_A"])] == "VIT_AGG" == exp[("J2", "3")]),
        ("rest: panel white reaches aggregate via NC_A", exp[("K1", P["NC_A"])] == "VIT_PANEL" == exp[("J1", "3")]),
        ("buffer OE# pulled up to 5V", exp[("R8", "1")] == "TX_OE_N" and exp[("R8", "2")] == "+5V"
         and exp[("U2", "1")] == "TX_OE_N"),
        ("rest: OE# not pulled low (only NO_B)", exp[("K1", P["NO_B"])] == "TX_OE_N" and exp[("K1", P["COM_B"])] == "GND"
         and exp[("K1", P["NC_B"])] == "NC" and nodes("TX_OE_N") & {("K1", p) for p in P.values()} == {("K1", P["NO_B"])}),
        ("coil polarity: + to +5V, - to Q1 drain", exp[("K1", P["COIL_PLUS"])] == "+5V"
         and exp[("K1", P["COIL_MINUS"])] == "RELAY_COIL" == exp[("Q1", "3")]),
        ("K1 matches datasheet (sim/datasheet_relay_pins.json)", not ds_errs),
        ("relay gate pulled down", exp[("R13", "1")] == "RELAY_G" and exp[("R13", "2")] == "GND"
         and exp[("Q1", "1")] == "RELAY_G"),
        ("flyback across coil", {exp[("D7", "1")], exp[("D7", "2")]} == {exp[("K1", P["COIL_PLUS"])], exp[("K1", P["COIL_MINUS"])]}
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
