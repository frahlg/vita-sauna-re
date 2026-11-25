from __future__ import annotations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJ = "vita-sauna-adapter"
FP_DIR = Path("/usr/share/kicad/footprints")
BOARD_W = 70.0
BOARD_H = 50.0


def write_pcb(placed):
    import math
    import pcbnew
    from pcbnew import FromMM, VECTOR2I, EDA_ANGLE, DEGREES_T

    path = str(ROOT / ("%s.kicad_pcb" % PROJ))
    board = pcbnew.NewBoard(path)

    settings = board.GetDesignSettings()
    settings.SetBoardThickness(FromMM(1.6))
    settings.m_TrackMinWidth = FromMM(0.15)
    settings.m_ViasMinSize = FromMM(0.6)
    settings.m_ViasMinDrill = FromMM(0.3)
    settings.m_MinClearance = FromMM(0.15)
    settings.m_CopperEdgeClearance = FromMM(0.4)
    settings.m_HoleClearance = FromMM(0.3)
    settings.m_HoleToHoleMin = FromMM(0.35)
    settings.m_SilkClearance = FromMM(0.1)

    def net(name):
        existing = board.FindNet(name)
        if existing and existing.GetNetCode() > 0:
            return existing
        item = pcbnew.NETINFO_ITEM(board, name)
        board.Add(item)
        return item

    nets = {n: net(n) for n in [
        "GND", "12V_IN", "12V_FUSED", "12V_SAFE", "+5V",
        "VIT_PANEL", "VIT_AGG", "GRON",
        "TX_3V3", "TX_5V", "RX_W_3V3", "RX_G_3V3",
        "N_W_DIV", "N_W_MID", "N_G_DIV", "N_G_MID",
    ]}

    def load_fp(fp_id):
        lib, name = fp_id.split(":", 1)
        fp = pcbnew.FootprintLoad(str(FP_DIR / ("%s.pretty" % lib)), name)
        if fp is None:
            raise SystemExit("missing footprint %s" % fp_id)
        return fp

    def tidy(fp):
        # Designators on fab to keep silkscreen DRC clean; connector names are added by hand.
        ref = fp.Reference()
        ref.SetLayer(pcbnew.F_Fab)
        ref.SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8)))
        ref.SetTextThickness(FromMM(0.12))
        val = fp.Value()
        val.SetLayer(pcbnew.F_Fab)
        val.SetVisible(False)

    def place(ref, x, y, rot, pads):
        meta = placed[ref]
        fp = load_fp(meta["fp"])
        fp.SetReference(ref)
        fp.SetValue(meta["value"][:40])
        fp.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
        fp.SetOrientation(EDA_ANGLE(rot, DEGREES_T))
        if meta.get("dnp"):
            fp.SetDNP(True)
        tidy(fp)
        board.Add(fp)
        for pad in fp.Pads():
            n = pad.GetNumber()
            if n in pads:
                pad.SetNet(nets[pads[n]])
        return fp

    # Floorplan (70 x 50). J1 left / J2 right, wires outward, pin 1 = 12V at top.
    place("J1", 12.0, 14.0, 270, {"1": "12V_IN", "2": "GND", "3": "VIT_PANEL", "4": "GRON"})
    place("J2", 58.0, 29.24, 90, {"1": "12V_IN", "2": "GND", "3": "VIT_AGG", "4": "GRON"})
    # J3 top centre, wires upward; origin chosen so courtyard stays on-board.
    place("J3", 35.0, 11.0, 180, {"1": "12V_SAFE", "2": "GND"})

    place("J4", 24.0, 43.0, 180, {"1": "GND", "3": "TX_3V3"})
    place("J5", 46.0, 43.0, 180, {"1": "GND", "3": "RX_G_3V3", "4": "RX_W_3V3"})

    # Power island, well below J3 courtyard (~13.5)
    place("F1", 22.0, 17.5, 0, {"1": "12V_IN", "2": "12V_FUSED"})
    place("D1", 30.0, 17.5, 180, {"1": "12V_SAFE", "2": "12V_FUSED"})
    place("U1", 40.5, 17.5, 0, {"1": "GND", "2": "+5V", "3": "12V_SAFE"})
    place("D2", 30.0, 22.0, 180, {"1": "12V_SAFE", "2": "GND"})
    place("C1", 50.5, 22.2, 0, {"1": "12V_SAFE", "2": "GND"})
    place("C2", 46.0, 22.2, 0, {"1": "+5V", "2": "GND"})
    place("C3", 48.0, 13.5, 0, {"1": "+5V", "2": "GND"})
    place("C4", 22.0, 22.2, 0, {"1": "+5V", "2": "GND"})

    # TX buffer
    place("U2", 22.0, 27.5, 0, {"1": "GND", "2": "TX_3V3", "3": "GND", "4": "TX_5V", "5": "+5V"})
    place("R1", 27.0, 27.5, 90, {"1": "TX_5V", "2": "VIT_AGG"})
    place("R2", 29.4, 27.5, 90, {"1": "TX_3V3", "2": "VIT_AGG"})
    place("D5", 32.8, 27.5, 0, {"1": "GND", "2": "VIT_AGG"})

    # Dividers, rot 0, 3.4 mm pitch, one row — short pad-to-pad links, no shared bus.
    # White: D3 R3 R4 R5 R6     Green: D4 R7 R8 R9 R10
    ydiv = 33.8
    xs_w = [19.0, 23.0, 26.4, 29.8, 33.2]
    place("D3", xs_w[0], ydiv, 0, {"1": "GND", "2": "VIT_PANEL"})
    place("R3", xs_w[1], ydiv, 0, {"1": "VIT_PANEL", "2": "N_W_DIV"})
    place("R4", xs_w[2], ydiv, 0, {"1": "N_W_DIV", "2": "RX_W_3V3"})
    place("R5", xs_w[3], ydiv, 0, {"1": "RX_W_3V3", "2": "N_W_MID"})
    place("R6", xs_w[4], ydiv, 0, {"1": "N_W_MID", "2": "GND"})
    xs_g = [38.0, 42.0, 45.4, 48.8, 52.2]
    place("D4", xs_g[0], ydiv, 0, {"1": "GND", "2": "GRON"})
    place("R7", xs_g[1], ydiv, 0, {"1": "GRON", "2": "N_G_DIV"})
    place("R8", xs_g[2], ydiv, 0, {"1": "N_G_DIV", "2": "RX_G_3V3"})
    place("R9", xs_g[3], ydiv, 0, {"1": "RX_G_3V3", "2": "N_G_MID"})
    place("R10", xs_g[4], ydiv, 0, {"1": "N_G_MID", "2": "GND"})

    holes = ((18.0, 3.8), (52.0, 3.8), (3.8, 46.2), (66.2, 46.2))
    for i, (x, y) in enumerate(holes, 1):
        fp = load_fp(placed["H%d" % i]["fp"])
        fp.SetReference("H%d" % i)
        fp.SetValue("M2")
        fp.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
        tidy(fp)
        board.Add(fp)

    fids = ((8.0, 3.8), (62.0, 3.8), (35.0, 46.2))
    for i, (x, y) in enumerate(fids, 1):
        fp = pcbnew.FootprintLoad(str(FP_DIR / "Fiducial.pretty"), "Fiducial_1mm_Mask3mm")
        if not fp:
            print("WARN: no fiducial")
            break
        fp.SetReference("FID%d" % i)
        fp.SetValue("FID")
        fp.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
        tidy(fp)
        board.Add(fp)

    def edge(x1, y1, x2, y2):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(VECTOR2I(FromMM(x1), FromMM(y1)))
        s.SetEnd(VECTOR2I(FromMM(x2), FromMM(y2)))
        s.SetWidth(FromMM(0.1))
        board.Add(s)

    edge(0, 0, BOARD_W, 0)
    edge(BOARD_W, 0, BOARD_W, BOARD_H)
    edge(BOARD_W, BOARD_H, 0, BOARD_H)
    edge(0, BOARD_H, 0, 0)

    def pad_list(ref, pnum):
        for fp in board.Footprints():
            if fp.GetReference() == ref:
                found = []
                for pad in fp.Pads():
                    if pad.GetNumber() == str(pnum):
                        p = pad.GetPosition()
                        found.append((p.x / 1e6, p.y / 1e6))
                if not found:
                    raise SystemExit("no %s.%s" % (ref, pnum))
                return found
        raise SystemExit("no footprint %s" % ref)

    def pad_xy(ref, pnum, which=0):
        return pad_list(ref, pnum)[which]

    def track(x1, y1, x2, y2, netname, width=0.25, layer=None):
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
            return
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(VECTOR2I(FromMM(x1), FromMM(y1)))
        t.SetEnd(VECTOR2I(FromMM(x2), FromMM(y2)))
        t.SetWidth(FromMM(width))
        t.SetLayer(layer or pcbnew.F_Cu)
        t.SetNet(nets[netname])
        board.Add(t)

    def via(x, y, netname):
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
        v.SetDrill(FromMM(0.3))
        v.SetWidth(pcbnew.F_Cu, FromMM(0.6))
        v.SetWidth(pcbnew.B_Cu, FromMM(0.6))
        try:
            v.SetFrontWidth(FromMM(0.6))
        except Exception:
            pass
        v.SetNet(nets[netname])
        board.Add(v)

    def route(pts, netname, width=0.25, layer=None):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            track(x1, y1, x2, y2, netname, width, layer)

    def stitch(ref1, p1, ref2, p2, netname, width=0.25, layer=None, which1=0, which2=0):
        """Straight or single-corner route only when already aligned."""
        x1, y1 = pad_xy(ref1, p1, which1)
        x2, y2 = pad_xy(ref2, p2, which2)
        if abs(x1 - x2) < 0.05 or abs(y1 - y2) < 0.05:
            track(x1, y1, x2, y2, netname, width, layer)
        else:
            raise SystemExit("unstaggered stitch %s.%s-%s.%s (%.2f,%.2f)->(%.2f,%.2f)" % (
                ref1, p1, ref2, p2, x1, y1, x2, y2))

    F, B = pcbnew.F_Cu, pcbnew.B_Cu

    # F1 -- D1 are in a line at y=17.5
    stitch("F1", "2", "D1", "2", "12V_FUSED", 0.4, F)
    stitch("D1", "1", "D2", "1", "12V_SAFE", 0.4, F)

    # 12V_SAFE to U1.3 and C1: back channel at y=20.4 (between U1 body ~20.1? check after)
    # U1 at 17.5, courtyard ~14-21; use y=23.6 below C1/D2 instead.
    d1_safe = pad_xy("D1", "1")
    u1_3 = pad_xy("U1", "3")
    c1_1 = pad_xy("C1", "1")
    route([d1_safe, (d1_safe[0], 23.6)], "12V_SAFE", 0.4, F)
    via(d1_safe[0], 23.6, "12V_SAFE")
    via(c1_1[0], 23.6, "12V_SAFE")
    via(u1_3[0], 23.6, "12V_SAFE")
    route([(d1_safe[0], 23.6), (u1_3[0], 23.6), (c1_1[0], 23.6)], "12V_SAFE", 0.4, B)
    route([(c1_1[0], 23.6), c1_1], "12V_SAFE", 0.4, F)
    route([(u1_3[0], 23.6), u1_3], "12V_SAFE", 0.4, F)

    # J3 to 12V_SAFE: front stub, back along y=12.6 (under J3 body but above power)
    j3 = pad_xy("J3", "1")
    route([j3, (j3[0], 12.6)], "12V_SAFE", 0.4, F)
    via(j3[0], 12.6, "12V_SAFE")
    via(d1_safe[0], 12.6, "12V_SAFE")
    route([(j3[0], 12.6), (d1_safe[0], 12.6)], "12V_SAFE", 0.4, B)
    route([(d1_safe[0], 12.6), d1_safe], "12V_SAFE", 0.4, F)

    # +5V: tie SOT-223 pin 2 to the tab, then feed C2/C3 from the tab.
    u1_2a, u1_tab = pad_xy("U1", "2", 0), pad_xy("U1", "2", 1)
    c2_1, c3_1, c4_1 = pad_xy("C2", "1"), pad_xy("C3", "1"), pad_xy("C4", "1")
    u2_5 = pad_xy("U2", "5")
    track(u1_2a[0], u1_2a[1], u1_tab[0], u1_tab[1], "+5V", 0.4, F)
    route([u1_tab, (u1_tab[0], c2_1[1]), c2_1], "+5V", 0.4, F)
    route([u1_tab, (u1_tab[0], c3_1[1]), c3_1], "+5V", 0.4, F)
    via(c2_1[0], 24.4, "+5V")
    route([c2_1, (c2_1[0], 24.4)], "+5V", 0.4, F)
    via(c4_1[0], 24.4, "+5V")
    route([(c2_1[0], 24.4), (c4_1[0], 24.4)], "+5V", 0.4, B)
    route([(c4_1[0], 24.4), c4_1], "+5V", 0.4, F)
    # Approach U2 pin 5 from above (y=24.8) at pin-5 x so we do not hit U2 pin 1.
    route([c4_1, (c4_1[0], 24.8), (u2_5[0], 24.8), u2_5], "+5V", 0.3, F)

    # TX local
    # U2.4 to R1.1: may not be aligned; route explicitly
    u2_4, r1_1 = pad_xy("U2", "4"), pad_xy("R1", "1")
    route([u2_4, (r1_1[0], u2_4[1]), r1_1], "TX_5V", 0.25, F)
    r1_2, r2_2, d5_2 = pad_xy("R1", "2"), pad_xy("R2", "2"), pad_xy("D5", "2")
    # rot 90: pad2 is above (smaller y). Join them with a short bus ABOVE the row, unique net VIT_AGG only.
    y_tx = min(r1_2[1], r2_2[1], d5_2[1]) - 0.6
    route([r1_2, (r1_2[0], y_tx), (d5_2[0], y_tx), d5_2], "VIT_AGG", 0.25, F)
    route([r2_2, (r2_2[0], y_tx)], "VIT_AGG", 0.25, F)
    u2_2, r2_1 = pad_xy("U2", "2"), pad_xy("R2", "1")
    route([u2_2, (r2_1[0], u2_2[1]), r2_1], "TX_3V3", 0.25, F)

    # Divider series: rot 0, same y, short horizontal between facing pads
    stitch("D3", "2", "R3", "1", "VIT_PANEL", 0.25, F)
    stitch("R3", "2", "R4", "1", "N_W_DIV", 0.2, F)
    stitch("R4", "2", "R5", "1", "RX_W_3V3", 0.2, F)
    stitch("R5", "2", "R6", "1", "N_W_MID", 0.2, F)
    stitch("D4", "2", "R7", "1", "GRON", 0.25, F)
    stitch("R7", "2", "R8", "1", "N_G_DIV", 0.2, F)
    stitch("R8", "2", "R9", "1", "RX_G_3V3", 0.2, F)
    stitch("R9", "2", "R10", "1", "N_G_MID", 0.2, F)

    # 12V_IN: B trunk at y=8.0; F riser at x=55.0 so it does not cross the GRON F riser at 54.0
    j1_1, j2_1, f1_1 = pad_xy("J1", "1"), pad_xy("J2", "1"), pad_xy("F1", "1")
    route([j1_1, (f1_1[0], j1_1[1]), f1_1], "12V_IN", 0.5, F)
    via(16.2, j1_1[1], "12V_IN")
    route([j1_1, (16.2, j1_1[1])], "12V_IN", 0.5, F)
    route([(16.2, j1_1[1]), (16.2, 8.0), (53.2, 8.0)], "12V_IN", 0.5, B)
    # Right riser on B at x=55.5 (east of VIT_AGG 54.6, west of J2 pads ~56.2)
    route([(53.2, 8.0), (55.5, 8.0), (55.5, j2_1[1])], "12V_IN", 0.5, B)
    via(55.5, j2_1[1], "12V_IN")
    route([(55.5, j2_1[1]), j2_1], "12V_IN", 0.5, F)

    # VIT_PANEL on front, vertical x=16.0, bus y=36.0 to R3 from below
    j1_3, r3_1 = pad_xy("J1", "3"), pad_xy("R3", "1")
    route([j1_3, (16.0, j1_3[1]), (16.0, 36.0), (r3_1[0], 36.0), r3_1], "VIT_PANEL", 0.25, F)

    # VIT_AGG: via column 54.6, back bus y=25.2
    j2_3 = pad_xy("J2", "3")
    via(54.6, j2_3[1], "VIT_AGG")
    route([j2_3, (54.6, j2_3[1])], "VIT_AGG", 0.25, F)
    via(d5_2[0], 25.2, "VIT_AGG")
    route([(54.6, j2_3[1]), (54.6, 25.2), (d5_2[0], 25.2)], "VIT_AGG", 0.25, B)
    route([(d5_2[0], 25.2), d5_2], "VIT_AGG", 0.25, F)

    # GRON: B bus y=31.5; F riser at x=54.0 down to pin 4
    j1_4, j2_4, r7_1 = pad_xy("J1", "4"), pad_xy("J2", "4"), pad_xy("R7", "1")
    via(15.0, j1_4[1], "GRON")
    route([j1_4, (15.0, j1_4[1])], "GRON", 0.3, F)
    route([(15.0, j1_4[1]), (15.0, 31.5), (52.0, 31.5)], "GRON", 0.3, B)
    via(52.0, 31.5, "GRON")
    route([(52.0, 31.5), (53.0, 31.5), (53.0, j2_4[1]), j2_4], "GRON", 0.3, F)
    via(r7_1[0], 31.5, "GRON")
    route([(r7_1[0], 31.5), r7_1], "GRON", 0.25, F)

    # TX_3V3: via south of J4 signal pads (not through MP), B around the left end of GRON
    j4_3 = pad_xy("J4", "3")
    via(j4_3[0], 47.2, "TX_3V3")
    route([j4_3, (j4_3[0], 47.2)], "TX_3V3", 0.25, F)
    via(16.8, u2_2[1], "TX_3V3")
    route([
        (j4_3[0], 47.2), (16.8, 47.2), (16.8, 32.4),
        (14.2, 32.4), (14.2, 25.4), (16.8, 25.4), (16.8, u2_2[1])
    ], "TX_3V3", 0.25, B)
    route([(16.8, u2_2[1]), u2_2], "TX_3V3", 0.25, F)

    # RX_W / RX_G: back at y=38.5 (MP of J5 is around y=40; 38.5 may be close — drop to 47.2 too)
    j5_4, r4_2 = pad_xy("J5", "4"), pad_xy("R4", "2")
    via(j5_4[0], 47.2, "RX_W_3V3")
    route([j5_4, (j5_4[0], 47.2)], "RX_W_3V3", 0.25, F)
    via(r4_2[0], 36.0, "RX_W_3V3")
    route([(j5_4[0], 47.2), (r4_2[0], 47.2), (r4_2[0], 36.0)], "RX_W_3V3", 0.25, B)
    route([(r4_2[0], 36.0), r4_2], "RX_W_3V3", 0.25, F)

    j5_3, r8_2 = pad_xy("J5", "3"), pad_xy("R8", "2")
    via(j5_3[0], 47.2, "RX_G_3V3")
    route([j5_3, (j5_3[0], 47.2)], "RX_G_3V3", 0.25, F)
    via(r8_2[0], 36.0, "RX_G_3V3")
    route([(j5_3[0], 47.2), (r8_2[0], 47.2), (r8_2[0], 36.0)], "RX_G_3V3", 0.25, B)
    route([(r8_2[0], 36.0), r8_2], "RX_G_3V3", 0.25, F)

    def silk(txt, x, y, size=0.8, rot=0):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(txt)
        t.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
        t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
        t.SetTextThickness(FromMM(0.12))
        t.SetLayer(pcbnew.F_SilkS)
        if rot:
            t.SetTextAngle(EDA_ANGLE(rot, DEGREES_T))
        board.Add(t)

    silk("PANEL", 6.0, 21.0, 1.0, 90)
    silk("1=12V", 6.0, 15.0, 0.8, 90)
    silk("AGG", 64.0, 21.0, 1.0, 90)
    silk("DIAL 12V", 48.0, 6.0, 0.8)
    silk("PORT.A TX", 24.0, 37.2, 0.8)
    silk("PORT.B RX", 46.0, 37.2, 0.8)
    silk("R1=5V TX  R2=3V3 DNP", 40.0, 30.6, 0.8)

    # Copper-pour keepouts around holes and fiducials (pads themselves still allowed)
    def keepout_circle(x, y, r=1.8):
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowCopperPour(True)
        z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowVias(False)
        try:
            z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False)
        except Exception:
            pass
        z.SetLayerSet(pcbnew.LSET.AllCuMask())
        z.Outline().NewOutline()
        for i in range(20):
            a = 2 * math.pi * i / 20
            z.Outline().Append(FromMM(x + r * math.cos(a)), FromMM(y + r * math.sin(a)))
        board.Add(z)

    for x, y in list(holes) + list(fids):
        keepout_circle(x, y, 1.8)

    def add_zone(layer):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(nets["GND"])
        z.SetLocalClearance(FromMM(0.25))
        z.SetMinThickness(FromMM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(FromMM(0.25))
        z.SetThermalReliefSpokeWidth(FromMM(0.3))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetAssignedPriority(0)
        z.Outline().NewOutline()
        m = 0.5
        for x, y in ((m, m), (BOARD_W - m, m), (BOARD_W - m, BOARD_H - m), (m, BOARD_H - m)):
            z.Outline().Append(FromMM(x), FromMM(y))
        board.Add(z)

    # THT holes for DORABO DB128L: datasheet PWB hole 1.60 mm (MSTBA default was 1.40).
    for ref in ("J1", "J2", "J3"):
        fp = board.FindFootprintByReference(ref)
        for pad in fp.Pads():
            pad.SetDrillSize(VECTOR2I(FromMM(1.6), FromMM(1.6)))
            sx = pad.GetSize().x
            sy = pad.GetSize().y
            if sx < FromMM(2.6):
                pad.SetSize(VECTOR2I(FromMM(2.6), max(sy, FromMM(3.6))))

    add_zone(pcbnew.F_Cu)
    add_zone(pcbnew.B_Cu)
    # Solid zone connection on small GND caps so thermal spokes aren't starved
    for fp in board.Footprints():
        if fp.GetReference() in ("C1", "C2", "C3", "C4"):
            for pad in fp.Pads():
                if pad.GetNetname() == "GND":
                    pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())


    def set_model(ref, rel, rot=(0, 0, 0)):
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            return
        models = fp.Models()
        while len(models):
            models.pop()
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = "${KIPRJMOD}/3d/" + rel
        try:
            m.m_Offset = pcbnew.VECTOR3D(0, 0, 0)
            m.m_Scale = pcbnew.VECTOR3D(1, 1, 1)
            m.m_Rotation = pcbnew.VECTOR3D(*rot)
        except Exception:
            pass
        models.append(m)

    set_model("J1", "DB128L-5.08-4P.step")
    set_model("J2", "DB128L-5.08-4P.step")
    set_model("J3", "DB128L-5.08-2P.step")
    set_model("J4", "JST_PH_S4B-PH-SM4-TB.step")
    set_model("J5", "JST_PH_S4B-PH-SM4-TB.step")
    set_model("F1", "Fuse_1812_4532Metric.step")

    board.BuildConnectivity()
    board.Save(path)

    lines = []
    for fp in board.Footprints():
        cxs, cys = [], []
        for gi in fp.GraphicalItems():
            try:
                if gi.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                    b = gi.GetBoundingBox()
                    cxs += [b.GetLeft() / 1e6, b.GetRight() / 1e6]
                    cys += [b.GetTop() / 1e6, b.GetBottom() / 1e6]
            except Exception:
                pass
        line = "%s pos=%.2f,%.2f" % (fp.GetReference(), fp.GetPosition().x / 1e6, fp.GetPosition().y / 1e6)
        if cxs:
            line += " crtyd=(%.2f..%.2f, %.2f..%.2f)" % (min(cxs), max(cxs), min(cys), max(cys))
            if min(cxs) < 0.3 or min(cys) < 0.3 or max(cxs) > BOARD_W - 0.3 or max(cys) > BOARD_H - 0.3:
                line += " OFFBOARD"
        lines.append(line)
    Path("/tmp/pcb-place.txt").write_text("\n".join(sorted(lines)))
    return path
