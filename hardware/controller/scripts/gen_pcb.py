#!/usr/bin/env python3
"""Place, autoroute (Freerouting) and pour the Vita sauna controller PCB."""
from __future__ import annotations
import os, subprocess, sys
from pathlib import Path
import pcbnew
from pcbnew import FromMM, VECTOR2I, EDA_ANGLE, DEGREES_T

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import PARTS, PROJ

ROOT = Path(__file__).resolve().parents[1]
FP_DIR = Path("/usr/share/kicad/footprints")
FREEROUTING = Path(os.environ.get("FREEROUTING_JAR", "freerouting-1.9.0.jar"))  # set FREEROUTING_JAR to the Freerouting jar
W, H = 86.0, 62.0
HOLES = {"H1": (3.5, 3.5), "H2": (82.5, 3.5), "H3": (3.5, 58.5), "H4": (82.5, 58.5)}

# ref: (x, y, rot[, side])  KiCad coords, origin top-left, y down
PLACE = {
    # module, antenna flush with the top edge (antenna keep-out x 19..67, y 0..6)
    "U3": (43.0, 12.75, 0),
    "C8": (30.5, 10.0, 90), "C9": (30.5, 14.0, 90),
    "R23": (56.5, 9.5, 0), "C10": (56.5, 11.5, 0),
    "SW2": (61.5, 15.5, 0), "SW1": (61.5, 22.5, 0),
    "R24": (56.5, 19.0, 0),
    "D8": (79.0, 9.0, 0), "R25": (75.0, 9.0, 0),
    # IR receiver, top-left corner, lens toward the top edge
    "U7": (11.0, 4.6, 270), "R17": (15.5, 3.0, 0), "C12": (15.5, 5.0, 0),
    # terminals
    "J1": (5.6, 40.0, 270), "J2": (80.4, 40.0, 90),
    "J3": (16.5, 56.6, 0),
    "J4": (32.0, 58.35, 0),
    "J6": (48.0, 57.5, 0), "J7": (57.5, 57.5, 0),
    "J8": (72.0, 56.4, 0),
    # power chain, left column
    "F1": (16.0, 12.0, 90), "D1": (16.0, 19.5, 90), "D2": (21.0, 19.5, 90),
    "C1": (25.0, 19.5, 90), "C2": (25.0, 14.5, 90),
    "U1": (16.5, 27.0, 0), "C3": (16.5, 30.5, 0), "L1": (22.0, 27.0, 0),
    "C4": (27.0, 25.0, 90), "C5": (27.0, 30.0, 90),
    "U4": (20.0, 37.0, 0), "C6": (14.0, 35.0, 90), "C7": (26.0, 37.0, 90),
    # USB
    "U5": (32.0, 49.0, 0), "R21": (27.0, 50.0, 90), "R22": (37.0, 50.0, 90), "D6": (24.0, 46.0, 0),
    # UART front-end near J1 (panel) and J2 (aggregat)
    "D3": (13.0, 44.0, 90), "R3": (16.0, 44.0, 90), "R4": (18.5, 44.0, 90),
    "D4": (13.0, 49.5, 90), "R5": (16.0, 49.5, 90), "R6": (18.5, 49.5, 90),
    "D5": (72.5, 44.0, 90), "R11": (72.5, 48.5, 90),
    "U2": (62.0, 35.0, 0), "C11": (62.0, 31.5, 0), "R7": (57.5, 33.5, 90), "R1": (66.5, 35.0, 0),
    "R8": (67.5, 32.5, 0), "R9": (57.5, 37.5, 90), "R10": (55.0, 37.5, 90),
    # relay
    "K1": (64.0, 42.0, 0), "Q1": (55.5, 45.0, 0), "R12": (55.5, 41.5, 0), "R13": (52.0, 45.0, 90),
    "D7": (52.5, 48.5, 0),
    # IR LED driver next to J7
    "Q2": (59.5, 51.0, 0), "R14": (59.5, 48.3, 0), "R15": (63.0, 48.3, 0),
    "R16": (66.5, 49.3, 0), "R20": (66.5, 51.4, 0),
    # audio next to J6
    "U6": (46.0, 45.0, 180), "R18": (42.0, 42.5, 0), "R19": (45.9, 41.4, 90),
    "C13": (42.4, 46.0, 90), "C14": (49.5, 42.0, 90),
    "R26": (56.5, 7.5, 0), "R27": (59.7, 7.5, 0),
    # RGB strip: J9 on the east edge above J2, F2 between them, low-side FETs next to J9
    "J9": (82.0, 21.0, 90), "F2": (70.2, 28.4, 0),
    "Q5": (75.0, 16.0, 0), "Q4": (75.0, 19.75, 0), "Q3": (75.0, 23.5, 0),
    "R31": (71.2, 15.0, 0), "R30": (71.2, 18.75, 0), "R29": (71.2, 22.5, 0),
    "D11": (70.9, 16.9, 0), "D10": (70.9, 20.65, 0), "D9": (70.9, 24.4, 0),
    "R34": (67.8, 16.0, 90), "R33": (67.8, 19.75, 90), "R32": (67.8, 23.5, 90),
}
PLACE.update({k: (x, y, 0) for k, (x, y) in HOLES.items()})
FIDS = ((10.0, 58.0), (76.0, 3.0), (5.0, 20.0))

LED_NETS = ["12V_IN", "LED_12V", "LED_R", "LED_G", "LED_B"]   # up to 3 A (F2 hold)
POWER_NETS = ["12V_FUSED", "VIN", "+5V", "SW", "IR_LED_A", "IR_LED_K",
              "RELAY_COIL", "+3V3"]


def sch_netlist():
    """(ref, pad) -> net name, straight from the schematic (kicad-cli export)."""
    import re
    net = Path("/tmp/%s.net" % PROJ)
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(net),
                    str(ROOT / ("%s.kicad_sch" % PROJ))], check=True, capture_output=True)
    txt = net.read_text()
    out = {}
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)\n\s*\)(?=\n\s*\(net |\n\s*\)\s*\n\s*\)?)', txt, re.S):
        pass
    # robust: walk net blocks by splitting
    for blk in txt.split("(net (code")[1:]:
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
    led = pcbnew.NETCLASS("Led3A")      # IPC-2221 outer 1 oz: 3 A at ~10 C rise needs ~1.2 mm
    led.SetTrackWidth(FromMM(1.2)); led.SetClearance(FromMM(0.25))
    led.SetViaDiameter(FromMM(1.0)); led.SetViaDrill(FromMM(0.5))
    ns.SetNetclass("Led3A", led)
    for n in LED_NETS:
        ns.SetNetclassPatternAssignment(n, "Led3A")
    aud = pcbnew.NETCLASS("Speaker")    # 0.35 mm: fits the 0.5 mm-pitch TQFN pins, ~1 A peak for a few cm
    aud.SetTrackWidth(FromMM(0.35)); aud.SetClearance(FromMM(0.15))
    aud.SetViaDiameter(FromMM(0.8)); aud.SetViaDrill(FromMM(0.4))
    ns.SetNetclass("Speaker", aud)
    for n in ("SPK_P", "SPK_N"):
        ns.SetNetclassPatternAssignment(n, "Speaker")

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
        r.SetLayer(pcbnew.F_Fab); r.SetTextSize(VECTOR2I(FromMM(0.7), FromMM(0.7))); r.SetTextThickness(FromMM(0.1))
        fp.Value().SetLayer(pcbnew.F_Fab); fp.Value().SetVisible(False)
        # footprint silk -> fab; board-level labels are added by hand and DRC-checked
        for gi in list(fp.GraphicalItems()):
            if gi.GetLayer() == pcbnew.F_SilkS:
                gi.SetLayer(pcbnew.F_Fab)
        for pad in fp.Pads():
            if pad.HasHole() and pad.GetDrillSize().x < FromMM(0.3):   # ESP EP thermal vias -> JLC 0.3 mm
                pad.SetDrillSize(VECTOR2I(FromMM(0.3), FromMM(0.3)))
                if pad.GetSize(pcbnew.F_Cu).x < FromMM(0.5):
                    pad.SetSize(pcbnew.F_Cu, VECTOR2I(FromMM(0.5), FromMM(0.5)))
        board.Add(fp)
        for pad in fp.Pads():
            n = pad.GetNumber()
            if (ref, n) in schnet:
                pad.SetNet(net(schnet[(ref, n)]))
                want = p["pins"].get(n)
                if want and want != schnet[(ref, n)]:
                    raise SystemExit("net mismatch %s.%s: design %s vs schematic %s" % (ref, n, want, schnet[(ref, n)]))
        if ref in ("J1", "J2", "J3"):  # DORABO DB128L datasheet hole 1.6 mm
            for pad in fp.Pads():
                pad.SetDrillSize(VECTOR2I(FromMM(1.6), FromMM(1.6)))
                pad.SetSize(pcbnew.F_Cu, VECTOR2I(FromMM(2.6), FromMM(2.6))) if hasattr(pad, "SetSize") and pad.GetSize().x < FromMM(2.6) else None

    for i, (x, y) in enumerate(FIDS, 1):
        fp = pcbnew.FootprintLoad(str(FP_DIR / "Fiducial.pretty"), "Fiducial_1mm_Mask2mm")
        fp.SetReference("FID%d" % i); fp.SetValue("FID")
        fp.SetBoardOnly(True); fp.SetExcludedFromBOM(True); fp.SetExcludedFromPosFiles(False)
        fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
        fp.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
        board.Add(fp)
        ka = pcbnew.ZONE(board)          # keep tracks/vias/pour 1.5 mm away from the fiducial
        ka.SetIsRuleArea(True); ka.SetDoNotAllowTracks(True); ka.SetDoNotAllowVias(True)
        ka.SetDoNotAllowCopperPour(True); ka.SetDoNotAllowPads(False); ka.SetDoNotAllowFootprints(False)
        ka.SetLayerSet(pcbnew.LSET.AllCuMask())
        ka.Outline().NewOutline()
        for k in range(16):
            a = 2 * 3.14159265 * k / 16
            ka.Outline().Append(FromMM(x + 1.6 * __import__("math").cos(a)), FromMM(y + 1.6 * __import__("math").sin(a)))
        board.Add(ka)

    def seg(x1, y1, x2, y2, layer=pcbnew.Edge_Cuts, w=0.1):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(layer)
        s.SetStart(VECTOR2I(FromMM(x1), FromMM(y1))); s.SetEnd(VECTOR2I(FromMM(x2), FromMM(y2)))
        s.SetWidth(FromMM(w))
        board.Add(s)

    for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
        seg(*a, *b)

    def silk(txt, x, y, size=1.0, rot=0, layer=pcbnew.F_SilkS):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(txt); t.SetLayer(layer)
        t.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
        t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size * 0.15))
        t.SetTextAngle(EDA_ANGLE(rot, DEGREES_T))
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        board.Add(t)

    # Pre-route: tie the two USB-C VBUS pad pairs (A4/B9 left, A9/B4 right) on B.Cu, locked.
    vb = nets["VBUS"]
    def trk(x1, y1, x2, y2, layer, w=0.4):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(VECTOR2I(FromMM(x1), FromMM(y1))); t.SetEnd(VECTOR2I(FromMM(x2), FromMM(y2)))
        t.SetWidth(FromMM(w)); t.SetLayer(layer); t.SetNet(vb); t.SetLocked(True)
        board.Add(t)
    def via(x, y):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(VECTOR2I(FromMM(x), FromMM(y))); v.SetWidth(FromMM(0.7)); v.SetDrill(FromMM(0.35))
        v.SetNet(vb); v.SetLocked(True)
        board.Add(v)
    j4 = PLACE["J4"]
    padsy = j4[1] - 4.045
    vy = padsy - 1.75
    for dx in (-2.45, 2.45):
        x = j4[0] + dx
        trk(x, padsy, x, vy, pcbnew.F_Cu)
        via(x, vy)
    trk(j4[0] - 2.45, vy, j4[0] + 2.45, vy, pcbnew.B_Cu)

    # Pre-route: LED_12V trunk joining the D9-D11 cathodes to F2 pad 2 (0.5 mm, diode transients only)
    l12 = nets["LED_12V"]
    f2x = PLACE["F2"][0] + 3.3
    trunk_x = PLACE["D11"][0] - 1.05 - 0.55
    pts = [(trunk_x, PLACE["D11"][1]), (trunk_x, PLACE["D9"][1] + 0.9), (f2x, PLACE["D9"][1] + 0.9), (f2x, PLACE["F2"][1] - 2.0)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(VECTOR2I(FromMM(x1), FromMM(y1))); t.SetEnd(VECTOR2I(FromMM(x2), FromMM(y2)))
        t.SetWidth(FromMM(0.5)); t.SetLayer(pcbnew.F_Cu); t.SetNet(l12); t.SetLocked(True)
        board.Add(t)
    for d_ in ("D9", "D10", "D11"):
        dx_, dy_, _ = PLACE[d_]
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(VECTOR2I(FromMM(trunk_x), FromMM(dy_))); t.SetEnd(VECTOR2I(FromMM(dx_ - 1.05), FromMM(dy_)))
        t.SetWidth(FromMM(0.5)); t.SetLayer(pcbnew.F_Cu); t.SetNet(l12); t.SetLocked(True)
        board.Add(t)
    # Pre-route: freewheel diode anode -> FET drain, passing between pin 1 (gate) and pin 2 (source)
    for q, d_ in (("Q3", "D9"), ("Q4", "D10"), ("Q5", "D11")):
        qx, qy, _ = PLACE[q]; dx_, dy_, _ = PLACE[d_]
        nn = nets[PARTS[q]["pins"]["3"]]
        for (x1, y1), (x2, y2) in (((dx_ + 1.05, dy_), (qx - 2.0, qy)), ((qx - 2.0, qy), (qx + 0.94, qy))):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(VECTOR2I(FromMM(x1), FromMM(y1))); t.SetEnd(VECTOR2I(FromMM(x2), FromMM(y2)))
            t.SetWidth(FromMM(0.4)); t.SetLayer(pcbnew.F_Cu); t.SetNet(nn); t.SetLocked(True)
            board.Add(t)

    silk("vita-sauna-controller rev 2  frahlg/vita-sauna-re", W / 2, H - 1.2, 0.8, layer=pcbnew.B_SilkS)
    # Terminal pin labels. Top: short names above each terminal; back: full pinout beside each pad.
    B = pcbnew.B_SilkS
    silk("PANEL", 5.6, 27.6, 1.0)
    silk("AGGREGAT", 80.4, 52.4, 0.8)
    for y, t in ((47.62, "12V"), (42.54, "GND"), (37.46, "VIT"), (32.38, "GRON")):
        silk(t, 9.4, y, 0.9, layer=B)
    for y, t in ((32.38, "12V"), (37.46, "GND"), (42.54, "VIT"), (47.62, "GRON")):
        silk(t, 76.6, y, 0.9, layer=B)
    silk("PANEL", 5.6, 27.6, 1.0, layer=B)
    silk("AGGREGAT", 80.4, 52.4, 0.8, layer=B)
    silk("12V  GND", 16.5, 52.6, 0.9, layer=B)
    silk("SPK+ SPK-", 48.0, 53.4, 0.8, layer=B)
    silk("IR (DNP)", 57.5, 53.4, 0.8, layer=B)
    silk("RGB", 82.0, 12.6, 1.0)
    silk("RGB", 82.0, 12.6, 1.0, layer=B)
    for y, t in ((26.25, "+12V"), (22.75, "R"), (19.25, "G"), (15.75, "B")):
        silk(t, 77.8, y, 0.9, layer=B)
    silk("SCL SDA 3V3 GND", 72.0, 50.8, 0.8, layer=B)
    silk("GAIN R19: 0R=12dB 100k=15dB open=9dB", 43.0, 31.5, 0.8, layer=B)
    silk("IR RX", 11.0, 9.8, 0.8)
    silk("BOOT", 61.5, 26.0, 0.8)
    silk("RST", 61.5, 12.0, 0.8)
    board.Save(str(path))
    return board, path


def autoroute(board, path, reuse=False):
    dsn = Path("/tmp/%s.dsn" % PROJ)
    ses = ROOT / "routing" / ("%s.ses" % PROJ)
    ses.parent.mkdir(exist_ok=True)
    if reuse and ses.exists():
        if not pcbnew.ImportSpecctraSES(board, str(ses)):
            raise SystemExit("SES import failed")
        return
    if ses.exists():
        ses.unlink()
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        raise SystemExit("DSN export failed")
    cmd = ["xvfb-run", "-a", "java", "-jar", str(FREEROUTING), "-de", str(dsn), "-do", str(ses), "-mp", "60"]
    print(" ".join(cmd))
    subprocess.run(cmd, check=False, timeout=1500, stdout=open("/tmp/freerouting.log", "w"), stderr=subprocess.STDOUT)
    if not ses.exists():
        raise SystemExit("Freerouting produced no SES, see /tmp/freerouting.log")
    if not pcbnew.ImportSpecctraSES(board, str(ses)):
        raise SystemExit("SES import failed")


def pour(board):
    gnd = board.FindNet("GND")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer); z.SetNet(gnd)
        z.SetLocalClearance(FromMM(0.3))
        z.SetMinThickness(FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(FromMM(0.3)); z.SetThermalReliefSpokeWidth(FromMM(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        o = z.Outline(); o.NewOutline()
        for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
            o.Append(FromMM(x), FromMM(y))
        board.Add(z)
    for fp in board.Footprints():
        for pad in fp.Pads():
            if pad.GetNetname() == "GND" and not pad.HasHole():
                sz = pad.GetSize(pcbnew.F_Cu)
                if min(sz.x, sz.y) < FromMM(1.0):
                    pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    for fp in board.Footprints():
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                pad.SetLocalClearance(FromMM(0.3))
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def models(board):
    j4 = board.FindFootprintByReference("J4")
    ms = j4.Models()
    while len(ms):
        ms.pop()
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = "${KIPRJMOD}/lib/lcsc.3dshapes/USB-C_SMD-TYPE-C-31-M-12_1.step"
    m.m_Offset = pcbnew.VECTOR3D(0, 1.42, 0)
    ms.append(m)
    for fp in board.Footprints():
        for m in fp.Models():
            m.m_Filename = m.m_Filename.replace("lib/lcsc.3dshapes", "${KIPRJMOD}/lib/lcsc.3dshapes") \
                if m.m_Filename.startswith("lib/") else m.m_Filename


def main():
    board, path = build()
    if "--no-route" not in sys.argv:
        autoroute(board, path, reuse="--reuse-ses" in sys.argv)
    pour(board)
    models(board)
    board.BuildConnectivity()
    board.Save(str(path))
    print("saved", path)


if __name__ == "__main__":
    main()
