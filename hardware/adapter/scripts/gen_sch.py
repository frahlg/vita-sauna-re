from __future__ import annotations
import uuid as uuidlib
from pathlib import Path
from gen_lib import SYM_DIR, extract_symbol, pin_coords

ROOT = Path(__file__).resolve().parents[1]
PROJ = "vita-sauna-adapter"


def uid():
    return str(uuidlib.uuid4())

GRID = 1.27

def snap(v):
    return round(round(v / GRID) * GRID, 4)


def rot_pt(dx, dy, rot):
    rot = rot % 360
    if rot == 0:
        return dx, dy
    if rot == 90:
        return -dy, dx
    if rot == 180:
        return -dx, -dy
    if rot == 270:
        return dy, -dx
    raise ValueError(rot)


def pin_abs(sx, sy, srot, pinmap, pnum):
    # Library/symbol coords are Cartesian (Y up). Schematic file coords are Y-down.
    dx, dy, _ = pinmap[str(pnum)]
    rx, ry = rot_pt(dx, dy, srot)
    return round(sx + rx, 4), round(sy - ry, 4)


def prop(name, value, at="0 0 0", hide=False):
    hid = "\n\t\t\t\t(hide yes)" if hide else ""
    return (
        "\t\t(property \"%s\" \"%s\"\n\t\t\t(at %s)\n\t\t\t(effects\n"
        "\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)%s\n\t\t\t)\n\t\t)"
        % (name, value, at, hid)
    )


def symbol_instance(lib_id, ref, value, footprint, x, y, rot, fields, pin_names, dnp=False):
    extra = "".join("\n" + prop(k, v, hide=True) for k, v in fields.items())
    pins = "\n".join(
        "\t\t(pin \"%s\"\n\t\t\t(uuid \"%s\")\n\t\t)" % (p, uid()) for p in pin_names
    )
    return (
        "\t(symbol\n"
        "\t\t(lib_id \"%s\")\n"
        "\t\t(at %s %s %s)\n"
        "\t\t(unit 1)\n"
        "\t\t(exclude_from_sim no)\n"
        "\t\t(in_bom %s)\n"
        "\t\t(on_board yes)\n"
        "\t\t(dnp %s)\n"
        "\t\t(uuid \"%s\")\n"
        "%s\n%s\n%s\n%s\n%s\n%s\n"
        "\t)"
        % (
            lib_id, x, y, rot,
            "no" if dnp else "yes",
            "yes" if dnp else "no",
            uid(),
            prop("Reference", ref, at="0 5.08 0"),
            prop("Value", value, at="0 -5.08 0"),
            prop("Footprint", footprint, hide=True),
            prop("Datasheet", "", hide=True),
            extra,
            pins,
        )
    )


def label(name, x, y, rot=0):
    return (
        "\t(label \"%s\"\n\t\t(at %s %s %s)\n\t\t(effects\n\t\t\t(font\n"
        "\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n"
        "\t\t(uuid \"%s\")\n\t)" % (name, x, y, rot, uid())
    )


def no_connect(x, y):
    return "\t(no_connect\n\t\t(at %s %s)\n\t\t(uuid \"%s\")\n\t)" % (x, y, uid())


def text(s, x, y, size=1.27):
    return (
        "\t(text \"%s\"\n\t\t(exclude_from_sim no)\n\t\t(at %s %s 0)\n"
        "\t\t(effects\n\t\t\t(font\n\t\t\t\t(size %s %s)\n\t\t\t)\n"
        "\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid \"%s\")\n\t)"
        % (s, x, y, size, size, uid())
    )


def write_schematic():
    libs = [
        (SYM_DIR / "Device.kicad_sym", "R"),
        (SYM_DIR / "Device.kicad_sym", "C"),
        (SYM_DIR / "Device.kicad_sym", "D_Schottky"),
        (SYM_DIR / "Device.kicad_sym", "D_TVS"),
        (SYM_DIR / "Device.kicad_sym", "D"),
        (SYM_DIR / "Device.kicad_sym", "Polyfuse"),
        (SYM_DIR / "Connector_Generic.kicad_sym", "Conn_01x04"),
        (SYM_DIR / "Connector_Generic.kicad_sym", "Conn_01x02"),
        (SYM_DIR / "74xGxx.kicad_sym", "74LVC1G125"),
        (SYM_DIR / "Regulator_Linear.kicad_sym", "AP1117-15"),
        (SYM_DIR / "power.kicad_sym", "GND"),
        (SYM_DIR / "power.kicad_sym", "+5V"),
        (SYM_DIR / "power.kicad_sym", "PWR_FLAG"),
        (SYM_DIR / "Mechanical.kicad_sym", "MountingHole"),
    ]
    lib_body = "\n".join(extract_symbol(p, n) for p, n in libs)

    FP_R = "Resistor_SMD:R_0603_1608Metric"
    FP_C0603 = "Capacitor_SMD:C_0603_1608Metric"
    FP_C0805 = "Capacitor_SMD:C_0805_2012Metric"
    FP_SMA = "Diode_SMD:D_SMA"
    FP_SOD = "Diode_SMD:D_SOD-323"
    FP_PTC = "Fuse:Fuse_1812_4532Metric"
    FP_LDO = "Package_TO_SOT_SMD:SOT-223-3_TabPin2"
    FP_BUF = "Package_TO_SOT_SMD:SOT-23-5"
    FP_TB4 = "Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_4-G-5,08_1x04_P5.08mm_Horizontal"
    FP_TB2 = "Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_2-G-5,08_1x02_P5.08mm_Horizontal"
    FP_GRV = "Connector_JST:JST_PH_S4B-PH-SM4-TB_1x04-1MP_P2.00mm_Horizontal"
    FP_MH = "MountingHole:MountingHole_2.2mm_M2"

    def lc(n, klass, extra=None):
        d = {"LCSC": n, "Class": klass}
        if extra:
            d.update(extra)
        return d

    conn4 = pin_coords(SYM_DIR / "Connector_Generic.kicad_sym", "Conn_01x04")
    conn2 = pin_coords(SYM_DIR / "Connector_Generic.kicad_sym", "Conn_01x02")
    rmap = pin_coords(SYM_DIR / "Device.kicad_sym", "R")
    cmap = pin_coords(SYM_DIR / "Device.kicad_sym", "C")
    dmap = pin_coords(SYM_DIR / "Device.kicad_sym", "D_Schottky")
    tmap = pin_coords(SYM_DIR / "Device.kicad_sym", "D_TVS")
    duni = pin_coords(SYM_DIR / "Device.kicad_sym", "D")
    fmap = pin_coords(SYM_DIR / "Device.kicad_sym", "Polyfuse")
    lmap = pin_coords(SYM_DIR / "Regulator_Linear.kicad_sym", "AP1117-15")
    bmap = pin_coords(SYM_DIR / "74xGxx.kicad_sym", "74LVC1G125")
    gmap = pin_coords(SYM_DIR / "power.kicad_sym", "GND")
    vmap = pin_coords(SYM_DIR / "power.kicad_sym", "+5V")
    pmap = pin_coords(SYM_DIR / "power.kicad_sym", "PWR_FLAG")

    body = []
    placed = {}

    def add(lib_id, ref, value, fp, x, y, rot, fields, pinmap, pnames, dnp=False):
        x, y = snap(x), snap(y)
        body.append(symbol_instance(lib_id, ref, value, fp, x, y, rot, fields, pnames, dnp=dnp))
        placed[ref] = dict(fp=fp, value=value, fields=fields, dnp=dnp)
        return {p: pin_abs(x, y, rot, pinmap, p) for p in pnames}

    def attach(net, xy, rot=0):
        body.append(label(net, xy[0], xy[1], rot))

    LC_10K = lc("C25804", "Basic")
    LC_100R = lc("C22775", "Basic")
    LC_100N = lc("C14663", "Basic")
    LC_10U = lc("C15850", "Basic")
    LC_22U = lc("C45783", "Basic")
    LC_SS34 = lc("C8678", "Basic", {"MPN": "SS34"})
    LC_SMAJ = lc("C113958", "Extended", {"MPN": "SMAJ15A"})
    LC_PESD = lc("C19224", "Extended", {"MPN": "PESD5V0S1BA,115"})
    LC_PTC = lc("C151168", "Extended", {"MPN": "1812L050/30PR"})
    LC_LDO = lc("C6187", "Basic", {"MPN": "AMS1117-5.0"})
    LC_BUF = lc("C7484", "Extended", {"MPN": "SN74AHCT1G125DBVR"})
    LC_TB4 = lc("C2827883", "Extended", {"MPN": "DB128L-5.08-4P-GN-S"})
    LC_TB2 = lc("C395868", "Extended", {"MPN": "DB128L-5.08-2P-GN-S"})
    LC_GRV = lc("C46533591", "Extended", {"MPN": "ZX-PH2.0-4PWT"})

    P_JP = add("Connector_Generic:Conn_01x04", "J1", "PANEL 5.08", FP_TB4, 35, 170, 0, LC_TB4, conn4, list("1234"))
    P_JA = add("Connector_Generic:Conn_01x04", "J2", "AGG 5.08", FP_TB4, 300, 170, 0, LC_TB4, conn4, list("1234"))
    P_JD = add("Connector_Generic:Conn_01x02", "J3", "DIAL 12V", FP_TB2, 300, 110, 0, LC_TB2, conn2, list("12"))
    P_PA = add("Connector_Generic:Conn_01x04", "J4", "GROVE PORT.A", FP_GRV, 300, 60, 0, LC_GRV, conn4, list("1234"))
    P_PB = add("Connector_Generic:Conn_01x04", "J5", "GROVE PORT.B", FP_GRV, 300, 10, 0, LC_GRV, conn4, list("1234"))

    P_F1 = add("Device:Polyfuse", "F1", "PTC 0.5A 30V 1812", FP_PTC, 90, 220, 90, LC_PTC, fmap, list("12"))
    P_D1 = add("Device:D_Schottky", "D1", "SS34", FP_SMA, 120, 220, 0, LC_SS34, dmap, list("12"))
    P_D2 = add("Device:D", "D2", "SMAJ15A", FP_SMA, 150, 200, 0, LC_SMAJ, duni, list("12"))
    P_U1 = add("Regulator_Linear:AP1117-15", "U1", "AMS1117-5.0", FP_LDO, 190, 220, 0, LC_LDO, lmap, list("123"))
    P_C1 = add("Device:C", "C1", "10uF 25V", FP_C0805, 165, 245, 0, LC_10U, cmap, list("12"))
    P_C2 = add("Device:C", "C2", "22uF 16V", FP_C0805, 215, 245, 0, LC_22U, cmap, list("12"))
    P_C3 = add("Device:C", "C3", "100nF", FP_C0603, 215, 195, 0, LC_100N, cmap, list("12"))
    P_C4 = add("Device:C", "C4", "100nF", FP_C0603, 90, 80, 0, LC_100N, cmap, list("12"))

    P_U2 = add("74xGxx:74LVC1G125", "U2", "74AHCT1G125", FP_BUF, 130, 80, 0, LC_BUF, bmap, list("12345"))
    P_R1 = add("Device:R", "R1", "100R TX-5V", FP_R, 175, 80, 90, LC_100R, rmap, list("12"))
    P_R2 = add("Device:R", "R2", "100R TX-3V3 DNP", FP_R, 175, 45, 90,
               {**LC_100R, "Note": "Montera bara om R1 tas bort"}, rmap, list("12"), dnp=True)

    P_R3 = add("Device:R", "R3", "100R", FP_R, 80, 140, 90, LC_100R, rmap, list("12"))
    P_R4 = add("Device:R", "R4", "10k", FP_R, 105, 140, 90, LC_10K, rmap, list("12"))
    P_R5 = add("Device:R", "R5", "10k", FP_R, 130, 140, 90, LC_10K, rmap, list("12"))
    P_R6 = add("Device:R", "R6", "10k", FP_R, 155, 140, 90, LC_10K, rmap, list("12"))
    P_D3 = add("Device:D_TVS", "D3", "PESD5V0S1BA", FP_SOD, 55, 125, 0, LC_PESD, tmap, list("12"))

    P_R7 = add("Device:R", "R7", "100R", FP_R, 80, 20, 90, LC_100R, rmap, list("12"))
    P_R8 = add("Device:R", "R8", "10k", FP_R, 105, 20, 90, LC_10K, rmap, list("12"))
    P_R9 = add("Device:R", "R9", "10k", FP_R, 130, 20, 90, LC_10K, rmap, list("12"))
    P_R10 = add("Device:R", "R10", "10k", FP_R, 155, 20, 90, LC_10K, rmap, list("12"))
    P_D4 = add("Device:D_TVS", "D4", "PESD5V0S1BA", FP_SOD, 55, 5, 0, LC_PESD, tmap, list("12"))
    P_D5 = add("Device:D_TVS", "D5", "PESD5V0S1BA", FP_SOD, 205, 65, 0, LC_PESD, tmap, list("12"))

    for i, (x, y) in enumerate(((20, 15), (20, 260), (400, 15), (400, 260)), 1):
        add("Mechanical:MountingHole", "H%d" % i, "M2", FP_MH, x, y, 0, {}, {"1": (0, 0, 0)}, ["1"])

    attach("12V_IN", P_JP["1"]); attach("GND", P_JP["2"]); attach("VIT_PANEL", P_JP["3"]); attach("GRON", P_JP["4"])
    attach("12V_IN", P_JA["1"]); attach("GND", P_JA["2"]); attach("VIT_AGG", P_JA["3"]); attach("GRON", P_JA["4"])
    attach("12V_SAFE", P_JD["1"]); attach("GND", P_JD["2"])
    attach("GND", P_PA["1"]); attach("TX_3V3", P_PA["3"]); body.append(no_connect(*P_PA["2"])); body.append(no_connect(*P_PA["4"]))
    attach("GND", P_PB["1"]); attach("RX_G_3V3", P_PB["3"]); attach("RX_W_3V3", P_PB["4"]); body.append(no_connect(*P_PB["2"]))

    attach("12V_IN", P_F1["1"]); attach("12V_FUSED", P_F1["2"])
    attach("12V_SAFE", P_D1["1"]); attach("12V_FUSED", P_D1["2"])
    attach("12V_SAFE", P_D2["1"]); attach("GND", P_D2["2"])
    attach("GND", P_U1["1"]); attach("+5V", P_U1["2"]); attach("12V_SAFE", P_U1["3"])
    attach("12V_SAFE", P_C1["1"]); attach("GND", P_C1["2"])
    attach("+5V", P_C2["1"]); attach("GND", P_C2["2"])
    attach("+5V", P_C3["1"]); attach("GND", P_C3["2"])
    attach("+5V", P_C4["1"]); attach("GND", P_C4["2"])

    attach("GND", P_U2["1"]); attach("TX_3V3", P_U2["2"]); attach("GND", P_U2["3"]); attach("TX_5V", P_U2["4"]); attach("+5V", P_U2["5"])
    attach("TX_5V", P_R1["1"]); attach("VIT_AGG", P_R1["2"])
    attach("TX_3V3", P_R2["1"]); attach("VIT_AGG", P_R2["2"])

    attach("VIT_PANEL", P_R3["1"]); attach("N_W_DIV", P_R3["2"])
    attach("N_W_DIV", P_R4["1"]); attach("RX_W_3V3", P_R4["2"])
    attach("RX_W_3V3", P_R5["1"]); attach("N_W_MID", P_R5["2"])
    attach("N_W_MID", P_R6["1"]); attach("GND", P_R6["2"])
    attach("GND", P_D3["1"]); attach("VIT_PANEL", P_D3["2"])

    attach("GRON", P_R7["1"]); attach("N_G_DIV", P_R7["2"])
    attach("N_G_DIV", P_R8["1"]); attach("RX_G_3V3", P_R8["2"])
    attach("RX_G_3V3", P_R9["1"]); attach("N_G_MID", P_R9["2"])
    attach("N_G_MID", P_R10["1"]); attach("GND", P_R10["2"])
    attach("GND", P_D4["1"]); attach("GRON", P_D4["2"])
    attach("GND", P_D5["1"]); attach("VIT_AGG", P_D5["2"])

    P_5V = add("power:+5V", "#PWR01", "+5V", "", 240, 245, 0, {}, vmap, ["1"])
    attach("+5V", P_5V["1"])
    P_FL12 = add("power:PWR_FLAG", "#FLG02", "PWR_FLAG", "", 170, 260, 0, {}, pmap, ["1"])
    attach("12V_SAFE", P_FL12["1"])
    P_FLIN = add("power:PWR_FLAG", "#FLG03", "PWR_FLAG", "", 50, 220, 0, {}, pmap, ["1"])
    attach("12V_IN", P_FLIN["1"])
    P_G = add("power:GND", "#PWR02", "GND", "", 50, 90, 0, {}, gmap, ["1"])
    attach("GND", P_G["1"])
    P_FLG = add("power:PWR_FLAG", "#FLG01", "PWR_FLAG", "", 65, 90, 0, {}, pmap, ["1"])
    attach("GND", P_FLG["1"])

    body.append(text("Vita 1 IR / M5Stack Dial UART-adapter  (frahlg/vita-sauna-re)", 25, 285, 2.54))
    body.append(text("Vit linje bryts (panel -> aggregat via Dial). Gron linje passerar; Dial lyssnar bara.", 25, 278))
    body.append(text("R2 DNP: montera bara om R1 tas bort (TX direkt 3,3 V via 100R).", 25, 272))
    body.append(text("Grove rod (5 V) ansluts INTE. Dial matas fran J3 (DC 6-36 V, officiell v1.1-spec).", 25, 266))
    body.append(text("J1/J2 stift: 1=12V  2=GND  3=VIT (PANEL resp. AGG)  4=GRON", 25, 260))
    body.append(text("J4 PORT.A: 1=GND 2=NC 3=TX (G13, gul) 4=NC   J5 PORT.B: 1=GND 2=NC 3=RX gron (G2, gul) 4=RX vit (G1, vit)", 25, 254))

    indented_libs = "\n".join("\t\t" + line for line in lib_body.splitlines())
    sch = (
        "(kicad_sch\n"
        "\t(version 20250114)\n"
        "\t(generator \"eeschema\")\n"
        "\t(generator_version \"9.0\")\n"
        "\t(uuid \"%s\")\n"
        "\t(paper \"A3\")\n"
        "\t(title_block\n"
        "\t\t(title \"Vita 1 / M5Stack Dial UART-adapter\")\n"
        "\t\t(date \"2026-11-25\")\n"
        "\t\t(rev \"1\")\n"
        "\t\t(company \"frahlg/vita-sauna-re\")\n"
        "\t\t(comment 1 \"Privat. Bestall ingenting automatiskt.\")\n"
        "\t)\n"
        "\t(lib_symbols\n%s\n\t)\n"
        "%s\n"
        "\t(sheet_instances\n\t\t(path \"/\"\n\t\t\t(page \"1\")\n\t\t)\n\t)\n"
        "\t(embedded_fonts no)\n)\n"
    ) % (uid(), indented_libs, "\n".join(body))
    path = ROOT / ("%s.kicad_sch" % PROJ)
    path.write_text(sch)
    return placed
