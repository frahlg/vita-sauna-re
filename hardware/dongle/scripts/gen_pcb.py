#!/usr/bin/env python3
"""Place, pre-route, autoroute (Freerouting) and pour the vita-sauna-dongle PCB.

  python3 scripts/gen_pcb.py              place + Freerouting + GND pour
  python3 scripts/gen_pcb.py --no-route   place + pre-routes + pour only (placement check)
  python3 scripts/gen_pcb.py --reuse-ses  re-import routing/vita-sauna-dongle.ses instead of routing again

Connector variant: CONN=<key> from design.CONNECTORS (default VH396). Only variants with a
"setback" (pin row -> board edge, from the maker's PCB layout) can be placed; the others are
schematic/ERC-only (build.sh).

Board (KiCad coords, origin top-left, y down):
  * J1 PANEL on the left edge, J2 AGGREGAT on the right edge: two identical right-angle pin headers
    (JST S4P-VH), mating side facing out and overhanging the edge as JST's layout prescribes, so a
    pigtail housing plugs in from outside through the case wall. Same pin order on both: 1 12V,
    2 GND, 3 VIT, 4 GRON.
  * ESP32-C3-MINI-1 antenna flush with the top edge; copper keep-out under the antenna
    plus 2 mm on both sides (all copper layers, tracks, vias, pads, pour).
  * USB-C on the right edge above J2 (opening to the right), BOOT/RST at the bottom edge.
  * All SMD parts on the top side (one-sided JLC assembly), the two headers are THT.
"""
from __future__ import annotations
import json, math, os, subprocess, sys
from pathlib import Path
import pcbnew
from pcbnew import FromMM, VECTOR2I, EDA_ANGLE, DEGREES_T

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import PARTS, PROJ, CONN, CONNECTOR

ROOT = Path(__file__).resolve().parents[1]
FP_DIR = Path("/usr/share/kicad/footprints")
FREEROUTING = Path(os.environ.get("FREEROUTING_JAR", "freerouting-1.9.0.jar"))  # set FREEROUTING_JAR to the Freerouting jar
C = CONNECTOR
if not C.get("setback"):
    raise SystemExit("CONN=%s has no PCB placement data (schematic/ERC only). Use CONN=VH396." % CONN)
SETBACK = C["setback"]          # pin row -> board edge (JST eVH p.4: >= 5.7 for S*P-VH)
BACK = C["body_back"]           # body/courtyard behind the pin row (towards the board centre)
SPAN = 3 * C["pitch"]           # pin 1 -> pin 4
CY = 2.45                       # courtyard beyond the outer pins (KiCad footprint)
# Steg 11: the steg-10 layout (48 x 34, screw terminals) shifted DX to the right; the board grows
# 2*DX. DX = how much further in the ESD diode column sits (pin row + body_back + diode half).
DX = round(SETBACK + BACK + 1.67 - 9.16, 1)
W, H = round(48.0 + 2 * DX, 2), 34.0

# ESP32-C3-MINI-1: footprint origin = centre of the pad field, courtyard y -11.0 .. +5.6,
# antenna = y -11.0 .. about -5.35 (no pads there). Antenna edge flush with the board edge.
MX, MY = 24.0 + DX, 11.05
ANT = (MX - 6.6 - 2.0, 0.0, MX + 6.6 + 2.0, MY - 5.4)   # keep-out x0, y0, x1, y1
# headers: pin row SETBACK from the edge, courtyard bottom on the bottom edge.
# J1 rot 270: body/mating side to -x, pin 1 at the top; J2 rot 90: body to +x, pin 1 at the bottom.
JX1, JX2 = SETBACK, W - SETBACK
J1_P1Y = H - CY - SPAN   # J1 pad 1 (top)
J2_P1Y = H - CY          # J2 pad 1 (bottom)
HOLES = {"H1": (25.0 + DX, 31.2), "H2": (W - 2.6, 2.6)}
# ESD diodes (SOD-323, courtyard +-1.65 mm along the pads) right behind the header courtyard,
# in line with the signal pad.
D_X1, D_X2 = JX1 + BACK + 1.67, JX2 - BACK - 1.67

# ref: (x, y, rot) -- steg-10 coordinates, shifted by DX below
PLACE10 = {
    "U3": (MX, MY, 0),
    # input protection, top-left corner above J1
    "C12": (3.75, 4.95, 90), "D1": (1.95, 13.5, 270), "D2": (5.7, 13.5, 270),
    "F1": (11.6, 18.3, 180),
    # 3V3 LDO next to the module's 3V3 pad, tab to the top
    "U4": (11.5, 4.6, 90), "C7": (16.3, 7.6, 90), "C6": (11.6, 10.2, 0),
    "C8": (15.6, 10.5, 0), "C9": (15.8, 12.4, 0), "R16": (15.8, 14.0, 0), "C10": (15.8, 15.6, 0),
    "R19": (8.4, 11.2, 90),
    # 5 V buck
    "U1": (13.0, 22.5, 0), "C3": (16.0, 22.0, 270), "L1": (19.3, 22.4, 0),
    "C1": (13.3, 25.8, 0), "C2": (13.3, 28.1, 0),
    "C4": (18.4, 25.75, 0), "C5": (18.4, 28.2, 0),
    # buttons at the bottom edge (steg 9b: moved right to make room for D4), LED under the module
    "SW2": (13.6, 32.4, 0), "SW1": (19.6, 32.4, 0),
    "R20": (24.0, 18.0, 0), "D8": (24.0, 19.8, 0),
    "R18": (27.0, 18.4, 90), "R17": (28.8, 18.4, 90), "R7": (30.4, 18.3, 90),
    # RX dividers
    "R3": (23.5, 22.5, 0), "R4": (23.5, 24.1, 0), "R5": (26.6, 22.5, 0), "R6": (26.6, 24.1, 0),
    "R2": (23.5, 27.9, 0),
    # ESD diodes right at the connector pads (steg 9b, review point 10). Pin 1 (signal) faces the
    # connector pad, in line with it; courtyard flush with the connector courtyard. The GND pad gets
    # vias + a direct F.Cu GND track back to the connector's GND pin (see ESD_GND below).
    # relay + driver (steg 9b: K1 1.7 mm to the left so D5 fits between K1 and J2)
    "K1": (32.7, 28.6, 90), "Q1": (32.3, 21.6, 0), "D7": (35.0, 17.9, 0),
    "R13": (35.3, 20.9, 90), "R12": (37.0, 20.9, 90), "R11": (38.6, 20.9, 90),
    # TX buffer, top right next to the antenna keep-out
    "U2": (35.0, 2.6, 0), "C11": (38.2, 2.6, 90), "R1": (40.0, 2.6, 90), "R8": (41.7, 2.6, 90),
    "R9": (34.2, 6.4, 0), "R10": (34.2, 8.0, 0),
    # USB
    "U5": (34.5, 11.6, 90), "R14": (37.3, 12.6, 90), "R15": (37.3, 8.0, 90), "D6": (34.6, 15.4, 0),
}
PLACE = {k: (round(x + DX, 3), y, r) for k, (x, y, r) in PLACE10.items()}
PLACE.update({
    "J1": (JX1, J1_P1Y, 270), "J2": (JX2, J2_P1Y, 90),
    "J3": (W - 3.65, 10.7, 90),            # USB-C on the right edge, opening to the right
    # ESD diodes at the header signal pads: D3 at J1.3, D4 at J1.4, D5 at J2.3
    "D3": (D_X1, J1_P1Y + 2 * C["pitch"], 0), "D4": (D_X1, J1_P1Y + 3 * C["pitch"], 0),
    "D5": (D_X2, J2_P1Y - 2 * C["pitch"], 180),
})
PLACE.update({k: (x, y, 0) for k, (x, y) in HOLES.items()})

POWER_NETS = ["12V_IN", "12V_FUSED", "VIN", "+5V", "SW", "+3V3"]
WIDE = 0.8          # 12V_IN / GND pass-through J1 <-> J2


def sch_netlist():
    """(ref, pad) -> net name, straight from the schematic (kicad-cli export)."""
    import re
    net = Path("/tmp/%s.net" % PROJ)
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(net),
                    str(ROOT / ("%s.kicad_sch" % PROJ))], check=True, capture_output=True)
    out = {}
    for blk in net.read_text().split("(net (code")[1:]:
        name = re.search(r'\(name "([^"]*)"\)', blk).group(1)
        for ref, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', blk):
            out[(ref, pin)] = name
    return out


def load_fp(fp_id):
    lib, name = fp_id.split(":", 1)
    d = ROOT / "lib" / "lcsc.pretty" if lib == "lcsc" else FP_DIR / ("%s.pretty" % lib)
    fp = pcbnew.FootprintLoad(str(d), name)
    if fp is None:
        raise SystemExit("missing footprint %s" % fp_id)
    return fp


def write_netclasses():
    """KiCad 9 keeps net classes in the .kicad_pro; write them so DRC and the board agree."""
    pro = ROOT / ("%s.kicad_pro" % PROJ)
    d = json.loads(pro.read_text())
    ns = d["net_settings"]
    base = next(c for c in ns["classes"] if c["name"] == "Default")
    base.update(track_width=0.25, clearance=0.2, via_diameter=0.6, via_drill=0.3)

    def cls(name, tw, cl, vd, vdr):
        c = dict(base); c.update(name=name, track_width=tw, clearance=cl, via_diameter=vd, via_drill=vdr, priority=0)
        return c
    ns["classes"] = [base, cls("Power", 0.6, 0.2, 0.8, 0.4), cls("UsbPower", 0.4, 0.2, 0.8, 0.4)]
    ns["netclass_patterns"] = [{"netclass": "Power", "pattern": n} for n in POWER_NETS] + \
                              [{"netclass": "UsbPower", "pattern": "VBUS"}]
    ns["netclass_assignments"] = None
    pro.write_text(json.dumps(d, indent=2) + "\n")


def build():
    path = ROOT / ("%s.kicad_pcb" % PROJ)
    board = pcbnew.NewBoard(str(path))
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(FromMM(1.6))
    ds.m_TrackMinWidth = FromMM(0.15)
    ds.m_ViasMinSize = FromMM(0.6)
    ds.m_ViasMinDrill = FromMM(0.3)
    ds.m_MinClearance = FromMM(0.15)
    ds.m_CopperEdgeClearance = FromMM(0.3)
    ds.m_HoleClearance = FromMM(0.25)
    ds.m_HoleToHoleMin = FromMM(0.3)
    ds.m_SilkClearance = FromMM(0.0)
    ds.m_TentViasFront = True; ds.m_TentViasBack = True
    ns = ds.m_NetSettings
    dflt = ns.GetDefaultNetclass()
    dflt.SetTrackWidth(FromMM(0.25)); dflt.SetClearance(FromMM(0.2))
    dflt.SetViaDiameter(FromMM(0.6)); dflt.SetViaDrill(FromMM(0.3))
    pwr = pcbnew.NETCLASS("Power")
    pwr.SetTrackWidth(FromMM(0.6)); pwr.SetClearance(FromMM(0.2))
    pwr.SetViaDiameter(FromMM(0.8)); pwr.SetViaDrill(FromMM(0.4))
    ns.SetNetclass("Power", pwr)
    for n in POWER_NETS:
        ns.SetNetclassPatternAssignment(n, "Power")
    usb = pcbnew.NETCLASS("UsbPower")   # VBUS must escape between 0.3 mm USB-C pads
    usb.SetTrackWidth(FromMM(0.4)); usb.SetClearance(FromMM(0.2))
    usb.SetViaDiameter(FromMM(0.8)); usb.SetViaDrill(FromMM(0.4))
    ns.SetNetclass("UsbPower", usb)
    ns.SetNetclassPatternAssignment("VBUS", "UsbPower")

    nets = {}
    schnet = sch_netlist()

    def net(name):
        if name not in nets:
            item = pcbnew.NETINFO_ITEM(board, name)
            board.Add(item)
            nets[name] = item
        return nets[name]

    for ref, p in PARTS.items():
        if ref not in PLACE:
            raise SystemExit("no placement for %s" % ref)
    for ref in PLACE:
        if ref not in PARTS:
            raise SystemExit("placement for unknown part %s" % ref)

    for ref, p in PARTS.items():
        x, y, rot = PLACE[ref]
        fp = load_fp(p["fp"])
        lib, name = p["fp"].split(":", 1)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(p["value"][:40])
        fp.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
        fp.SetOrientation(EDA_ANGLE(rot, DEGREES_T))
        if p["dnp"]:
            fp.SetDNP(True)
        if not any(pd.HasHole() for pd in fp.Pads()):
            fp.SetAttributes((fp.GetAttributes() & ~pcbnew.FP_THROUGH_HOLE) | pcbnew.FP_SMD)
        if p["lcsc"]:
            for k, v in (("LCSC", p["lcsc"][0]), ("MPN", p["lcsc"][1])):
                fp.SetField(k, v)
                f = fp.GetFieldByName(k)
                f.SetVisible(False); f.SetLayer(pcbnew.F_Fab)
        r = fp.Reference()
        r.SetLayer(pcbnew.F_Fab); r.SetTextSize(VECTOR2I(FromMM(0.5), FromMM(0.5))); r.SetTextThickness(FromMM(0.08))
        fp.Value().SetLayer(pcbnew.F_Fab); fp.Value().SetVisible(False)
        # footprint silk -> fab; board-level labels are added by hand and DRC-checked
        for gi in list(fp.GraphicalItems()):
            if gi.GetLayer() == pcbnew.F_SilkS:
                gi.SetLayer(pcbnew.F_Fab)
        for pad in fp.Pads():
            if pad.HasHole() and pad.GetDrillSize().x < FromMM(0.3):
                pad.SetDrillSize(VECTOR2I(FromMM(0.3), FromMM(0.3)))
        # J1/J2: the KiCad footprint's pads are used as is (VH: drill 1.7 within JST's 1.65 +0.1/0, pad 2.7)
        board.Add(fp)
        for pad in fp.Pads():
            n = pad.GetNumber()
            if (ref, n) in schnet:
                pad.SetNet(net(schnet[(ref, n)]))
                want = p["pins"].get(n)
                if want and want != schnet[(ref, n)]:
                    raise SystemExit("net mismatch %s.%s: design %s vs schematic %s" % (ref, n, want, schnet[(ref, n)]))

    def padpos(ref, num):
        fp = board.FindFootprintByReference(ref)
        for pd in fp.Pads():
            if pd.GetNumber() == num:
                p = pd.GetPosition()
                return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
        raise SystemExit("no pad %s.%s" % (ref, num))

    # ---- board outline
    def seg(x1, y1, x2, y2, layer=pcbnew.Edge_Cuts, w=0.1):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(layer)
        s.SetStart(VECTOR2I(FromMM(x1), FromMM(y1))); s.SetEnd(VECTOR2I(FromMM(x2), FromMM(y2)))
        s.SetWidth(FromMM(w))
        board.Add(s)

    for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
        seg(*a, *b)

    # ---- antenna keep-out (module antenna + 2 mm each side), all copper
    ka = pcbnew.ZONE(board)
    ka.SetIsRuleArea(True); ka.SetDoNotAllowTracks(True); ka.SetDoNotAllowVias(True)
    ka.SetDoNotAllowCopperPour(True); ka.SetDoNotAllowPads(True); ka.SetDoNotAllowFootprints(False)
    ka.SetLayerSet(pcbnew.LSET.AllCuMask())
    ka.SetZoneName("ANTENNA_KEEPOUT")
    ka.Outline().NewOutline()
    x0, y0, x1, y1 = ANT
    for x, y in ((x0, y0 - 0.5), (x1, y0 - 0.5), (x1, y1), (x0, y1)):
        ka.Outline().Append(FromMM(x), FromMM(y))
    board.Add(ka)
    # Freerouting ignores the 0.3 mm copper-to-edge rule: fence tracks/vias 0.4 mm from the edge
    e = 0.4
    for (xa, ya, xb, yb) in ((0, 0, W, e), (0, H - e, W, H), (0, 0, e, H), (W - e, 0, W, H)):
        ke = pcbnew.ZONE(board)
        ke.SetIsRuleArea(True); ke.SetDoNotAllowTracks(True); ke.SetDoNotAllowVias(True)
        ke.SetDoNotAllowCopperPour(False); ke.SetDoNotAllowPads(False); ke.SetDoNotAllowFootprints(False)
        ke.SetLayerSet(pcbnew.LSET.AllCuMask())
        ke.Outline().NewOutline()
        for x, y in ((xa, ya), (xb, ya), (xb, yb), (xa, yb)):
            ke.Outline().Append(FromMM(x), FromMM(y))
        board.Add(ke)

    # ---- pre-routes (locked)
    def trk(pts, layer, netname, w):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(VECTOR2I(FromMM(xa), FromMM(ya))); t.SetEnd(VECTOR2I(FromMM(xb), FromMM(yb)))
            t.SetWidth(FromMM(w)); t.SetLayer(layer); t.SetNet(nets[netname]); t.SetLocked(True)
            board.Add(t)

    def via(x, y, netname, d=0.7, drill=0.35):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(VECTOR2I(FromMM(x), FromMM(y))); v.SetWidth(pcbnew.F_Cu, FromMM(d)); v.SetDrill(FromMM(drill))
        v.SetNet(nets[netname]); v.SetLocked(True)
        board.Add(v)

    # USB-C: tie the two VBUS pad pairs (A4/B9 and A9/B4) behind the connector on B.Cu
    vb = [padpos("J3", "A4"), padpos("J3", "A9")]
    vx = vb[0][0] - 1.55
    for (px, py) in vb:
        trk([(px, py), (vx, py)], pcbnew.F_Cu, "VBUS", 0.4)
        via(vx, py, "VBUS")
    trk([(vx, vb[0][1]), (vx, vb[1][1])], pcbnew.B_Cu, "VBUS", 0.4)

    # module: tie the top GND pad row (36..48, next to the antenna keep-out, unreachable for the
    # pour) together and down to the exposed pad 49
    top = [padpos("U3", str(n)) for n in (48, 36)]
    trk(top, pcbnew.F_Cu, "GND", 0.4)
    trk([(MX, top[0][1]), (MX, MY - 1.97)], pcbnew.F_Cu, "GND", 0.4)

    # USB-C D+/D-: the pads are interleaved (B6 DP, A7 DN, A6 DP, B7 DN). Join DP on the inner
    # side (under the receptacle body) and DN on the outer side, both on F.Cu, so they never cross.
    a6, b6, a7, b7 = (padpos("J3", n) for n in ("A6", "B6", "A7", "B7"))
    inner = a6[0] + 1.1      # pad length 1.45 -> pad end at +0.725, 0.275 mm clearance to A7
    outer = a6[0] - 1.1
    trk([b6, (inner, b6[1]), (inner, a6[1]), a6], pcbnew.F_Cu, "USB_DP", 0.2)
    trk([a7, (outer, a7[1]), (outer, b7[1]), b7], pcbnew.F_Cu, "USB_DN", 0.2)

    # 12V_IN and GND straight through J1 <-> J2 on B.Cu, WIDE mm.
    # J1 (pin 1 top) and J2 (pin 1 bottom) are mirrored, so 12V passes between J2.4/J2.3 and
    # runs down outside J2's pads (under the header body, towards the edge) to J2.1; GND enters J2.2 from the left.
    p11, p12 = padpos("J1", "1"), padpos("J1", "2")
    p21, p22, p23, p24 = (padpos("J2", n) for n in "1234")
    ymid = (p24[1] + p23[1]) / 2
    xo = p21[0] + 2.35
    trk([p11, (p11[0] + 1.75, ymid), (p24[0] - 2.0, ymid), (p24[0], ymid), (xo, ymid), (xo, p21[1]), p21],
        pcbnew.B_Cu, "12V_IN", WIDE)
    trk([p12, (p22[0] - 6.0, p12[1]), (p22[0] - 2.5, p22[1]), p22], pcbnew.B_Cu, "GND", WIDE)

    # ESD stubs (steg 9b): connector pad -> ESD diode pin 1, straight, F.Cu, 0.5 mm. GND side: short
    # F.Cu track + vias into both pours; on the PANEL side also a direct F.Cu GND track back to J1.2,
    # on the AGGREGAT side the via sits right on the B.Cu GND trunk (y = J2.3 row).
    for jref, jpin, dref, net in (("J1", "3", "D3", "VIT_PANEL"), ("J1", "4", "D4", "GRON"), ("J2", "3", "D5", "VIT_AGG")):
        trk([padpos(jref, jpin), padpos(dref, "1")], pcbnew.F_Cu, net, ESD_W)
        ESD_STUBS[dref] = (jref, jpin)
    d3g, d4g, d5g = padpos("D3", "2"), padpos("D4", "2"), padpos("D5", "2")
    trk([d4g, d3g, (d3g[0], p12[1] + 0.8), (d3g[0] - 0.8, p12[1]), p12], pcbnew.F_Cu, "GND", ESD_W)
    via(d3g[0], d3g[1] - 1.75, "GND")
    via(d3g[0], (d3g[1] + d4g[1]) / 2, "GND")
    via(d4g[0] - 0.3, d4g[1] + 0.9, "GND")
    trk([d4g, (d4g[0] - 0.3, d4g[1] + 0.9)], pcbnew.F_Cu, "GND", ESD_W)
    trk([d5g, (d5g[0], d5g[1] - 0.7)], pcbnew.F_Cu, "GND", ESD_W)
    via(d5g[0], d5g[1] - 0.7, "GND")

    # TX buffer corner (steg 9b/10): Freerouting walls R1/R8 in here. Pre-route:
    #  - TX_5V on F.Cu under C11 (U2.4 -> R1.1);
    #  - TX_OE_N from U2.1 down the left side of U2 (just right of the antenna keep-out) to R9.1, F.Cu;
    #    R8.1 -> TX_OE_N is left to Freerouting (it takes F.Cu under the corner);
    #  - +5V island U2.5/C11.1: via next to C11.1, B.Cu across, via right of R8, F.Cu up to R8.2
    #    (steg 10: in the first 9b run Freerouting left U2.5/C11.1 unconnected from R8.2).
    u4, r1a = padpos("U2", "4"), padpos("R1", "1")
    trk([u4, (u4[0] + 0.75, u4[1] + 0.75), (r1a[0] - 0.7, u4[1] + 0.75), r1a], pcbnew.F_Cu, "TX_5V", 0.25)
    u1, r9a = padpos("U2", "1"), padpos("R9", "1")
    xl = 32.85 + DX   # U2 pad edge 33.2 - 0.2 clearance - 0.125 half track; keep-out ends at 32.6
    trk([u1, (xl, u1[1] + 0.35), (xl, r9a[1] - 0.6), r9a], pcbnew.F_Cu, "TX_OE_N", 0.25)
    c11p, r8p = padpos("C11", "1"), padpos("R8", "2")
    v1, v2 = (c11p[0] - 0.95, c11p[1] - 0.45), (r8p[0] + 1.2, c11p[1] - 0.45)
    trk([c11p, v1], pcbnew.F_Cu, "+5V", 0.4)
    via(*v1, "+5V", 0.6, 0.3)
    trk([v1, v2], pcbnew.B_Cu, "+5V", 0.4)
    via(*v2, "+5V", 0.6, 0.3)
    trk([v2, (v2[0], r8p[1] + 0.3), r8p], pcbnew.F_Cu, "+5V", 0.4)

    # ---- silk
    def silk(txt, x, y, size=0.8, rot=0, layer=pcbnew.F_SilkS, bold=False):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(txt); t.SetLayer(layer)
        t.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
        t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
        t.SetTextThickness(FromMM(size * (0.2 if bold else 0.15)))
        t.SetTextAngle(EDA_ANGLE(rot, DEGREES_T))
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        board.Add(t)

    names = {"1": "12V", "2": "GND", "3": "VIT", "4": "GRON"}
    # top side: where an ESD diode sits in the label column (J1.3, J1.4, J2.3) the label is
    # written horizontally just above that diode instead (steg 9b)
    on_diode = {("J1", "3"): "D3", ("J1", "4"): "D4", ("J2", "3"): "D5"}
    for layer in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        for n, nm in names.items():
            for jref, lx in (("J1", LBL1), ("J2", LBL2)):
                x, y = padpos(jref, n)
                d = on_diode.get((jref, n)) if layer == pcbnew.F_SilkS else None
                if d:
                    fp = board.FindFootprintByReference(d)
                    p = fp.GetPosition()
                    dy = 1.5 if jref == "J2" else -1.5     # J2: below D5 (R11 sits above it)
                    silk(nm, pcbnew.ToMM(p.x), pcbnew.ToMM(p.y) + dy, 0.8, 0, layer)
                else:
                    silk(nm, lx, y, 0.8, 90, layer)
        silk("PANEL", PANEL_XY[0], PANEL_XY[1], 0.8, 0, layer, True)
        silk("AGGREGAT", AGG_XY[0], AGG_XY[1], 0.8, 0, layer, True)
    for t, (x, y, s, r) in SILK_TOP.items():
        silk(t, x, y, s, r)
    for t, (x, y, s, r) in SILK_BOT.items():
        silk(t, x, y, s, r, pcbnew.B_SilkS)
    board.Save(str(path))
    return board, path


# silk positions (tuned to the placement above, checked by DRC silk_over_copper / silk_overlap)
LBL1, LBL2 = JX1 + BACK + 0.5, JX2 - BACK - 0.5     # pin label column, just inside the header body
# "PANEL"/"AGGREGAT" just above the header courtyards (top of J1/J2 = pad 1 / pad 4 row - CY)
PANEL_XY = (4.6, J1_P1Y - CY + 0.1)
AGG_XY = (W - 4.6, J2_P1Y - SPAN - CY + 0.1)
ESD_W = 0.5          # ESD stub / ESD GND track width
ESD_STUBS: dict = {}  # filled by build(): diode -> (connector, pin)
SILK_TOP = {
    "USB": (W - 3.65, 5.1, 0.8, 0),
    "BOOT": (19.6 + DX, 30.1, 0.8, 0),
    "RST": (13.6 + DX, 30.1, 0.8, 0),
    "LED": (24.0 + DX, 21.0, 0.8, 0),
}
SILK_BOT = {
    "frahlg/vita-sauna-re": (W / 2, 23.0, 1.0, 0),
    "dongle rev 2": (W / 2, 25.0, 1.0, 0),
    "vit: K1 NC = bypass": (W / 2, 27.0, 0.8, 0),
}


OIT = os.environ.get("FR_OIT", "0.05")   # Freerouting optimisation improvement threshold
MAX_PASSES = os.environ.get("FR_PASSES", "100")


def autoroute(board, path, reuse=False):
    dsn = Path("/tmp/%s.dsn" % PROJ)
    ses = ROOT / "routing" / ("%s.ses" % PROJ)
    ses.parent.mkdir(exist_ok=True)
    log = ROOT / "logs" / "freerouting.log"
    log.parent.mkdir(exist_ok=True)
    if reuse and ses.exists():
        if not pcbnew.ImportSpecctraSES(board, str(ses)):
            raise SystemExit("SES import failed")
        return
    if ses.exists():
        ses.unlink()
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        raise SystemExit("DSN export failed")
    cmd = ["xvfb-run", "-a", "java", "-jar", str(FREEROUTING), "-de", str(dsn), "-do", str(ses), "-mp", MAX_PASSES, "-oit", OIT]
    print(" ".join(cmd))
    try:   # the optimiser can stall for a long time; -oit stops it once gains get small
        subprocess.run(cmd, check=False, timeout=600, stdout=open(log, "w"), stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        subprocess.run(["pkill", "-f", FREEROUTING.name])
        raise SystemExit("Freerouting timed out, see %s" % log)
    if not ses.exists():
        raise SystemExit("Freerouting produced no SES, see %s" % log)
    if not pcbnew.ImportSpecctraSES(board, str(ses)):
        raise SystemExit("SES import failed")


def pour(board):
    gnd = board.FindNet("GND")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer); z.SetNet(gnd)
        z.SetLocalClearance(FromMM(0.25))
        z.SetMinThickness(FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(FromMM(0.3)); z.SetThermalReliefSpokeWidth(FromMM(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        o = z.Outline(); o.NewOutline()
        for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
            o.Append(FromMM(x), FromMM(y))
        board.Add(z)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)   # first fill keeps islands
    for fp in board.Footprints():
        for pad in fp.Pads():
            if pad.GetNetname() == "GND" and not pad.HasHole():
                sz = pad.GetSize(pcbnew.F_Cu)
                if min(sz.x, sz.y) < FromMM(1.0):
                    pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                pad.SetLocalClearance(FromMM(0.3))
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    vias = stitch(board, gnd)
    for z in board.Zones():
        if not z.GetIsRuleArea():
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    # steg 11: a stitching via that only joined two islands loses both of them in the final fill
    # (island removal) and would dangle -> remove such vias and fill again
    for _ in range(3):
        fills = [z.GetFilledPolysList(z.GetLayer()) for z in board.Zones() if not z.GetIsRuleArea()]
        bad = [v for v in vias if not all(f.Contains(v.GetPosition()) for f in fills)]
        if not bad:
            break
        for v in bad:
            board.Remove(v)
            vias.remove(v)
        print("removed %d dangling stitching vias" % len(bad))
        board.BuildConnectivity()
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())


STITCH_PITCH = 3.5     # mm between GND stitching vias
STITCH_VIA = (0.6, 0.3)


def stitch(board, gnd):
    """GND vias wherever both pours (islands included) have room, so no B.Cu island is lost.
    The fill already keeps the zone clearance to every other net, so a via whose whole pad
    (plus 0.1 mm) lies inside both fills is legal; holes are checked separately."""
    fills = [z.GetFilledPolysList(z.GetLayer()) for z in board.Zones() if not z.GetIsRuleArea()]
    holes = []
    for fp in board.Footprints():
        for pd in fp.Pads():
            if pd.HasHole():
                p = pd.GetPosition()
                holes.append((pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), pcbnew.ToMM(max(pd.GetDrillSize().x, pd.GetDrillSize().y)) / 2))
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            holes.append((pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), pcbnew.ToMM(t.GetDrillValue()) / 2))
    keep = [(fp.GetPosition(), fp) for fp in board.Footprints() if fp.GetReference() in ("J3", "SW1", "SW2")]
    r = STITCH_VIA[0] / 2 + 0.1
    ring = [(r * math.cos(2 * math.pi * k / 12), r * math.sin(2 * math.pi * k / 12)) for k in range(12)] + [(0, 0)]
    placed, vias = [], []
    x0, y0, x1, y1 = ANT
    y = 1.0
    while y <= H - 1.0:
        x = 1.0
        while x <= W - 1.0:
            ok = not (x0 - 1 < x < x1 + 1 and y < y1 + 1)
            ok = ok and all(math.hypot(x - a, y - b) >= STITCH_PITCH for a, b in placed)
            ok = ok and all(math.hypot(x - a, y - b) >= hr + STITCH_VIA[1] / 2 + 0.35 for a, b, hr in holes)
            if ok:
                for _, fp in keep:
                    if fp.GetCourtyard(pcbnew.F_CrtYd).Contains(VECTOR2I(FromMM(x), FromMM(y))):
                        ok = False
            if ok:
                for f in fills:
                    if not all(f.Contains(VECTOR2I(FromMM(x + dx), FromMM(y + dy))) for dx, dy in ring):
                        ok = False
                        break
            if ok:
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
                v.SetWidth(pcbnew.F_Cu, FromMM(STITCH_VIA[0])); v.SetDrill(FromMM(STITCH_VIA[1]))
                v.SetNet(gnd)
                board.Add(v)
                vias.append(v)
                placed.append((x, y))
                holes.append((x, y, STITCH_VIA[1] / 2))
            x += 0.25
        y += 0.25
    print("GND stitching vias:", len(placed))
    return vias


def models(board):
    j3 = board.FindFootprintByReference("J3")
    ms = j3.Models()
    while len(ms):
        ms.pop()
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = "${KIPRJMOD}/lib/lcsc.3dshapes/USB-C_SMD-TYPE-C-31-M-12_1.step"
    m.m_Offset = pcbnew.VECTOR3D(0, 1.42, 0)
    ms.append(m)
    # ESP32-C3-MINI-1: the STEP body (13.2 x 16.6 mm) is centred on its own origin, but the
    # footprint origin is the pad-field centre; the module outline (courtyard) spans y -11.0 .. +5.6,
    # centre -2.7 mm. KiCad's 3D offset y points up (= -y on the PCB), so +2.7 mm moves the body
    # onto the outline (steg 7; before, the model sat 2.7 mm south, see case/README.md).
    ms = board.FindFootprintByReference("U3").Models()
    files = [m.m_Filename for m in ms]
    while len(ms):
        ms.pop()
    for fn in files:
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = fn
        m.m_Offset = pcbnew.VECTOR3D(0, ESP_MODEL_DY, 0)
        ms.append(m)
    # J1/J2: model from design.CONNECTORS (VH: easyeda STEP of C160356, origin = pin-row centre,
    # so +5.94 mm along the row; checked in the renders: mating side faces out, over the edge)
    for ref in ("J1", "J2"):
        ms = board.FindFootprintByReference(ref).Models()
        while len(ms):
            ms.pop()
        if C.get("model"):
            fn, (ox, oy, oz) = C["model"]
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = fn
            m.m_Offset = pcbnew.VECTOR3D(ox, oy, oz)
            ms.append(m)


ESP_MODEL_DY = 2.7   # (-11.0 + 5.6) / 2 = -2.7 mm courtyard centre, PCB y down -> 3D +2.7


def measure_esd(board):
    """Stub length connector pad -> ESD diode pin 1 (copper edge to copper edge, and centre to
    centre) plus the diode GND pad -> nearest GND via. Written to logs/esd_stubs.json; the
    ngspice ESD sensitivity run (sim/run_sim.py) reads it."""
    def pad(ref, num):
        for pd in board.FindFootprintByReference(ref).Pads():
            if pd.GetNumber() == num:
                return pd
    out = {}
    gvias = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
    for d, (j, jp) in ESD_STUBS.items():
        a, b = pad(j, jp), pad(d, "1")
        pa, pb = a.GetPosition(), b.GetPosition()
        cc = pcbnew.ToMM((pb - pa).EuclideanNorm())
        ux = abs(pcbnew.ToMM(pb.x - pa.x)) / cc if cc else 1
        half_b = pcbnew.ToMM(b.GetBoundingBox().GetWidth()) / 2 if ux > 0.7 else pcbnew.ToMM(b.GetBoundingBox().GetHeight()) / 2
        edge = cc - pcbnew.ToMM(a.GetSize(pcbnew.F_Cu).x) / 2 - half_b
        g = pad(d, "2").GetPosition()
        gv = min(pcbnew.ToMM((v.GetPosition() - g).EuclideanNorm()) for v in gvias)
        # where does the rest of the net attach? only the stub on the connector pad -> behind the diode
        n_at_term = 0
        for t in board.GetTracks():
            if t.GetNetCode() != a.GetNetCode():
                continue
            ends = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
            if any(a.HitTest(e) for e in ends) and not (t.Type() != pcbnew.PCB_VIA_T and any(b.HitTest(e) for e in ends)):
                n_at_term += 1
        out[d] = dict(connector="%s.%s" % (j, jp), net=b.GetNetname(), centre_mm=round(cc, 2), edge_mm=round(edge, 2),
                      gnd_via_mm=round(gv, 2), tap="kontaktdon" if n_at_term else "diod")
        print("ESD stub %s -> %s.%s: %.2f mm edge-to-edge (%.2f mm centre), GND via %.2f mm, circuit taps at %s" % (d, j, jp, edge, cc, gv, out[d]["tap"]))
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "logs" / "esd_stubs.json").write_text(json.dumps(out, indent=2) + "\n")


def main():
    write_netclasses()
    board, path = build()
    if "--no-route" not in sys.argv:
        autoroute(board, path, reuse="--reuse-ses" in sys.argv)
    pour(board)
    models(board)
    board.BuildConnectivity()
    board.Save(str(path))
    write_netclasses()
    measure_esd(board)
    print("saved", path)


if __name__ == "__main__":
    main()
