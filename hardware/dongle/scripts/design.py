"""Single source of truth for the vita-sauna-dongle board.

Every part: ref -> dict(sym, value, fp, lcsc, pins{pad: net}).
gen_sch.py draws it, gen_pcb.py places it, check_netlist.py checks the KiCad
netlist exported from the schematic against sim/expected_connections.csv,
which is written by hand and does NOT import this file.

The dongle sits in the existing 4-wire panel cable splice:
  J1 PANEL  <-> J2 AGGREGAT, signal order on both: 1 gul +12V, 2 brun GND, 3 vit, 4 gron.
  J1/J2 are two identical board-mounted pin headers (steg 11; were screw terminals until steg 10),
  chosen from CONNECTORS below with the environment variable CONN (default VH396 = JST S4P-VH).
  Two short pigtails (CONNECTORS.md) adapt the headers to the sauna's existing cable splice.
  12 V, GND and green pass straight through; white goes through the NC bypass relay K1.
The circuit blocks are reused from ../controller (simulated there, not built). Changes:
  ESP32-S3-WROOM-1 -> ESP32-C3-MINI-1-N4, 5.1 mm buttons -> TS-1088 (3.9 x 3 mm),
  terminals -> pin headers (steg 11), + C12 47 uF electrolytic (hot-plug damping),
  + R2 DNP pull-up on VIT_PANEL, + strapping pull-ups (GPIO2, GPIO8).
Steg 7 (after the ngspice run): RX dividers 10k/18k -> 22k/39k, R1 100R -> 470R.
Steg 9b/10 (review): D2 SMAJ15A -> SMAJ18A; ESD diodes D3-D5 moved next to the connector pads (gen_pcb.py);
  K1 NC/NO fixed to the Omron datasheet (was swapped until steg 9).
  No audio, RGB, IR, Grove, 12 V aux.
"""
from __future__ import annotations
import os

PROJ = "vita-sauna-dongle"

FP = dict(
    R0603="Resistor_SMD:R_0603_1608Metric",
    C0603="Capacitor_SMD:C_0603_1608Metric",
    C0805="Capacitor_SMD:C_0805_2012Metric",
    C1206="Capacitor_SMD:C_1206_3216Metric",
    CPEL="Capacitor_SMD:CP_Elec_6.3x5.4",
    LED0603="LED_SMD:LED_0603_1608Metric",
    SMA="Diode_SMD:D_SMA",
    SOD123="Diode_SMD:D_SOD-123",
    SOD323="Diode_SMD:D_SOD-323",
    F1812="Fuse:Fuse_1812_4532Metric",
    SOT23="Package_TO_SOT_SMD:SOT-23",
    SOT235="Package_TO_SOT_SMD:SOT-23-5",
    SOT236="Package_TO_SOT_SMD:SOT-23-6",
    TSOT236="Package_TO_SOT_SMD:TSOT-23-6",
    SOT223="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
    ESP="lcsc:WIFIM-SMD_ESP32-C3-MINI-1",
    USBC="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    IND="lcsc:IND-SMD_L4.0-W4.0",
    RELAY="lcsc:RELAY-SMD_G6K-2F-Y",
    BTN="lcsc:SW-SMD_L3.9-W3.0-P4.45",
    MH="MountingHole:MountingHole_2.2mm_M2",
)

# LCSC part, MPN.  Verified live against JLC 2026-11-25 (scripts/verify_parts.py -> sim/jlc_live.json).
# Prices/stock are fetched live again by make_bom.py.
L = dict(
    R10K=("C25804", "0603WAF1002T5E"), R470=("C23179", "0603WAF4700T5E"),
    R39K=("C23153", "0603WAF3902T5E"), R4K7=("C23162", "0603WAF4701T5E"),
    R22K=("C31850", "0603WAF2202T5E"), R47K=("C25819", "0603WAF4702T5E"),
    R100K=("C25803", "0603WAF1003T5E"), R1K=("C21190", "0603WAF1001T5E"),
    R5K1=("C23186", "0603WAF5101T5E"),
    C100N=("C14663", "CC0603KRX7R9BB104"), C10U=("C15850", "CL21A106KAYNNNE"),
    C22U=("C45783", "CL21A226MAQNNNE"), C1U=("C15849", "CL10A105KB8NNNC"),
    C10U50=("C13585", "CL31A106KBHNNNE"), C22U25=("C12891", "CL31A226KAHNNNE"),
    C47U35=("C2836440", "RVT47UF35V67RV0039"),
    LED=("C2286", "KT-0603R"), SS34=("C8678", "SS34"), SMAJ18A=("C173513", "SMAJ18A"),
    PESD=("C19224", "PESD5V0S1BA,115"), D4148=("C81598", "1N4148W"), B5819=("C8598", "B5819W SL"),
    AO3400=("C20917", "AO3400A"), AHCT=("C7484", "SN74AHCT1G125DBVR"), LDO=("C150716", "AP2114H-3.3TRG1"),
    BUCK=("C2071056", "AP63205WU-7"),
    ESP=("C2838502", "ESP32-C3-MINI-1-N4"), RELAY=("C2982926", "G6K-2F-Y-5V"),
    USBC=("C165948", "TYPE-C-31-M-12"), USBLC=("C7519", "USBLC6-2SC6"),
    BTN=("C720477", "TS-1088-AR02016"),
    IND=("C57269", "SWPA4030S4R7MT"), PTC=("C142747", "1812L110/33MR"),
)

# ---------------------------------------------------------------- J1/J2 connector variants (steg 11)
# Select with CONN=<key> (default VH396) for gen_sch.py, gen_pcb.py, export_jlcpcb.py, make_bom.py,
# make_case.py (build.sh passes it through). Only VH396 is placed, routed and DRC-checked; the
# others are table entries whose footprint exists and whose schematic passes ERC.
#   pads:     footprint pad -> signal number (1 gul +12V, 2 brun GND, 3 vit, 4 gron)
#   lcsc:     (LCSC, MPN) checked live 2026-11-25 with scripts/jlc_parts.py, or None
#   jlc:      True = JLC lists it as an assemblable THT part (assemblyProcess THT) AND has stock;
#             False -> not in the JLC BOM/CPL, hand-soldered (listed in ORDER.md)
#   model:    3D model (path, offset x/y/z mm in KiCad 3D-offset convention)
#   setback:  pin row -> board edge, mm (connector maker's PCB layout); body_out: pin row -> front
#   mate:     what the pigtail must carry on its board end
CONNECTORS = {
    "VH396": dict(
        name="JST VH 3,96 mm, S4P-VH (vinklad, med stopp)", pitch=3.96, rows=1, sym="CONN1x4",
        fp="Connector_JST:JST_VH_S4P-VH_1x04_P3.96mm_Horizontal",
        pads={"1": 1, "2": 2, "3": 3, "4": 4},
        lcsc=("C160356", "S4P-VH(LF)(SN)"), jlc=True,
        # easyeda2kicad C160356; its origin is the pin-row centre, KiCad's footprint origin is pad 1
        model=("${KIPRJMOD}/lib/lcsc.3dshapes/CONN-TH_S4P-VH-LF-SN.step", (5.94, 0, 0)),
        # JST eVH.pdf p.4 "Side entry type with stopper": PCB edge >= 5.7 mm from the hole row,
        # holes 1.65 +0.1/0 (KiCad footprint: 1.7). Body/pins reach 13.4 mm out (footprint, STEP).
        setback=6.0, body_out=13.4, body_back=2.5, width=15.78, height=8.5, pin_z=4.8,
        housing=dict(w=15.78, h=10.5, depth=13.3, front=4.5),     # VHR-4N (eVH.pdf p.2), front = from pin row
        mate="VHR-4N + SVH-21T-P1.1 (AWG 22-18) / SVH-41T-P1.1 (AWG 20-16)"),
    "KK396": dict(
        name="Molex KK 396, 41792-0004 (26-60-5040, vinklad)", pitch=3.96, rows=1, sym="CONN1x4",
        fp="Connector_Molex:Molex_KK-396_A-41792-0004_1x04_P3.96mm_Horizontal",
        pads={"1": 1, "2": 2, "3": 3, "4": 4},
        lcsc=("C587094", "26605040"), jlc=False,   # live: 0 in stock
        model=None, setback=None,
        mate="Molex KK 396 hus 09-50-8043 / 09-50-3041 + 08-50-0106 (ej kontrollerat)"),
    "MINIFIT42": dict(
        name="Molex Mini-Fit Jr 5569-04A2 (39-30-1040, vinklad 2x2)", pitch=4.2, rows=2, sym="CONN2x2",
        fp="Connector_Molex:Molex_Mini-Fit_Jr_5569-04A2_2x02_P4.20mm_Horizontal",
        # 2x2: pads 1,2 = one row, 3,4 = the other (KiCad/Molex numbering); signal n on pad n.
        # The pigtail is crimped to match, so the dongle-side order is free.
        pads={"1": 1, "2": 2, "3": 3, "4": 4},
        lcsc=("C293510", "39301040"), jlc=True, model=None, setback=None,
        mate="Mini-Fit Jr 5557-04R (39-01-2040) + 5556-kontakter"),
    "MICROFIT30": dict(
        name="Molex Micro-Fit 3.0 43045-0400 (vinklad 2x2)", pitch=3.0, rows=2, sym="CONN2x2",
        fp="Connector_Molex:Molex_Micro-Fit_3.0_43045-0400_2x02_P3.00mm_Horizontal",
        pads={"1": 1, "2": 2, "3": 3, "4": 4},
        lcsc=("C122413", "430450400"), jlc=True, model=None, setback=None,
        mate="Micro-Fit 43025-0400 + 43030-kontakter"),
    "XH25": dict(
        name="JST XH 2,5 mm S4B-XH-A (vinklad)", pitch=2.5, rows=1, sym="CONN1x4",
        fp="Connector_JST:JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal",
        pads={"1": 1, "2": 2, "3": 3, "4": 4},
        lcsc=("C157925", "S4B-XH-A(LF)(SN)"), jlc=True,
        model=("${KICAD9_3DMODEL_DIR}/Connector_JST.3dshapes/JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal.step", (0, 0, 0)),
        setback=None, mate="XHP-4 + SXH-001T-P0.6 (AWG 28-22). JST SM (2,5 mm) har ingen kortlista: "
                         "SM-skarv -> XH-lista + pigtail XHP-4 <-> SM-halva"),
}
CONN = os.environ.get("CONN", "VH396")
if CONN not in CONNECTORS:
    raise SystemExit("CONN=%s unknown, choose one of %s" % (CONN, ", ".join(CONNECTORS)))
CONNECTOR = CONNECTORS[CONN]
FP["CONN"] = CONNECTOR["fp"]
if CONNECTOR["lcsc"]:
    L["CONN"] = CONNECTOR["lcsc"]
SIGNALS = {1: "12V_IN", 2: "GND", 3: "VIT", 4: "GRON"}

PARTS: dict[str, dict] = {}


def part(ref, sym, value, fp, lc, pins, dnp=False, group="", jlc=True):
    PARTS[ref] = dict(sym=sym, value=value, fp=FP[fp], lcsc=(L[lc] if lc else None),
                      pins=pins, dnp=dnp, group=group, jlc=jlc)


def r(ref, val, lc, a, b, fp="R0603", dnp=False, group=""):
    part(ref, "R", val, fp, lc, {"1": a, "2": b}, dnp=dnp, group=group)


def c(ref, val, lc, a, b="GND", fp="C0603", group=""):
    part(ref, "C", val, fp, lc, {"1": a, "2": b}, group=group)


# ---------------------------------------------------------------- connectors J1/J2 (identical headers)
G = "io"
# same signal order on both sides so the pigtails are identical apart from their far end
for _ref, _val, _vit in (("J1", "PANEL", "VIT_PANEL"), ("J2", "AGGREGAT", "VIT_AGG")):
    _sig = {**SIGNALS, 3: _vit}
    part(_ref, CONNECTOR["sym"], _val, "CONN", "CONN" if CONNECTOR["lcsc"] else None,
         {pad: _sig[s] for pad, s in CONNECTOR["pads"].items()}, group=G, jlc=CONNECTOR["jlc"])

# ---------------------------------------------------------------- power
G = "power"
part("F1", "Polyfuse", "1.1A/33V PTC", "F1812", "PTC", {"1": "12V_IN", "2": "12V_FUSED"}, group=G)
part("D1", "D_Schottky", "SS34", "SMA", "SS34", {"1": "VIN", "2": "12V_FUSED"}, group=G)      # 1=K
# steg 9b (review point 8): SMAJ15A -> SMAJ18A (MDD, same maker/package). VRWM 18 V, VBR 20.0-22.1 V,
# VC 29.2 V @ 13.7 A (MDD SMAJ datasheet, read 2026-11-25). Tolerates an unregulated 12 V up to 18 V.
part("D2", "D_TVS", "SMAJ18A", "SMA", "SMAJ18A", {"1": "VIN", "2": "GND"}, group=G)          # 1=K
c("C1", "10uF 50V", "C10U50", "VIN", fp="C1206", group=G)
c("C2", "100nF", "C100N", "VIN", group=G)
# hot-plug damping: electrolytic ESR across the long cable's L and C1 (value checked in sim, step 2)
part("C12", "CP", "47uF 35V", "CPEL", "C47U35", {"1": "VIN", "2": "GND"}, group=G)           # 1=+
part("U1", "AP63205", "AP63205WU-7", "TSOT236", "BUCK",
     {"1": "+5V", "2": "VIN", "3": "VIN", "4": "GND", "5": "SW", "6": "BST"}, group=G)
c("C3", "100nF", "C100N", "BST", "SW", group=G)
part("L1", "L", "4.7uH 2A", "IND", "IND", {"1": "SW", "2": "+5V"}, group=G)
c("C4", "22uF 25V", "C22U25", "+5V", fp="C1206", group=G)
c("C5", "22uF 25V", "C22U25", "+5V", fp="C1206", group=G)
part("U4", "AP2114", "AP2114H-3.3", "SOT223", "LDO", {"1": "GND", "2": "+3V3", "3": "+5V"}, group=G)
c("C6", "10uF", "C10U", "+5V", fp="C0805", group=G)
c("C7", "22uF", "C22U", "+3V3", fp="C0805", group=G)

# ---------------------------------------------------------------- USB
G = "usb"
part("J3", "USBC", "USB-C", "USBC", "USBC",
     {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "S1": "GND",
      "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
      "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
      "A8": None, "B8": None}, group=G)
r("R14", "5.1k", "R5K1", "CC1", "GND", group=G)
r("R15", "5.1k", "R5K1", "CC2", "GND", group=G)
part("U5", "USBLC6", "USBLC6-2SC6", "SOT236", "USBLC",
     {"1": "USB_DP", "2": "GND", "3": "USB_DN", "4": "USB_DN", "5": "VBUS", "6": "USB_DP"}, group=G)
part("D6", "D_Schottky", "B5819W", "SOD123", "B5819", {"1": "+5V", "2": "VBUS"}, group=G)   # 1=K

# ---------------------------------------------------------------- MCU (ESP32-C3-MINI-1)
G = "mcu"
# module pads (Espressif datasheet / LCSC footprint): 1,2,11,14,36-53 GND; 3 3V3; 8 EN;
# 5 IO2, 6 IO3, 12 IO0, 13 IO1, 16 IO10, 18 IO4, 19 IO5, 20 IO6, 21 IO7, 22 IO8, 23 IO9,
# 26 IO18 (USB D-), 27 IO19 (USB D+), 30 RXD0 (IO20), 31 TXD0 (IO21); 4,7,9,10,15,17,24,25,28,29,32-35 NC
esp = {str(n): None for n in range(1, 54)}
for n in (1, 2, 11, 14) + tuple(range(36, 54)):
    esp[str(n)] = "GND"
esp.update({"3": "+3V3", "8": "EN",
            "5": "STRAP_IO2",     # GPIO2 strapping: pulled up (datasheet recommends 1)
            "6": "RELAY_EN",      # GPIO3: no pull at reset -> R13 keeps the relay off
            "13": "STATUS_LED",   # GPIO1
            "16": "RELAY_FB",     # GPIO10
            "18": "TX_3V3",       # GPIO4
            "19": "RX_W_3V3",     # GPIO5
            "20": "RX_G_3V3",     # GPIO6
            "22": "STRAP_IO8",    # GPIO8 strapping: must be 1 for download boot
            "23": "BOOT",         # GPIO9 strapping: 0 = download boot
            "26": "USB_DN", "27": "USB_DP"})
part("U3", "ESP32C3", "ESP32-C3-MINI-1-N4", "ESP", "ESP", esp, group=G)
c("C8", "10uF", "C10U", "+3V3", fp="C0805", group=G)
c("C9", "100nF", "C100N", "+3V3", group=G)
r("R16", "10k", "R10K", "+3V3", "EN", group=G)
c("C10", "1uF", "C1U", "EN", group=G)
part("SW1", "BTN", "BOOT", "BTN", "BTN", {"1": "BOOT", "2": "GND"}, group=G)
part("SW2", "BTN", "RESET", "BTN", "BTN", {"1": "EN", "2": "GND"}, group=G)
r("R17", "10k", "R10K", "+3V3", "BOOT", group=G)
r("R18", "10k", "R10K", "+3V3", "STRAP_IO8", group=G)
r("R19", "10k", "R10K", "+3V3", "STRAP_IO2", group=G)
r("R20", "1k", "R1K", "STATUS_LED", "LED_A", group=G)
part("D8", "LED", "LED rod", "LED0603", "LED", {"1": "GND", "2": "LED_A"}, group=G)  # 1=K

# ---------------------------------------------------------------- sauna UART
G = "uart"
# RX white (panel -> box): 22k/39k divider (steg 7: was 10k/18k; an open-collector line with a
# 10k pull-up, R2 or the panel's own, must still reach VIH 2.475 V), ESD at the connector
r("R3", "22k", "R22K", "VIT_PANEL", "RX_W_3V3", group=G)
r("R4", "39k", "R39K", "RX_W_3V3", "GND", group=G)
part("D3", "D_TVS", "PESD5V0S1BA", "SOD323", "PESD", {"1": "VIT_PANEL", "2": "GND"}, group=G)
# option if the panel output turns out to be open-collector (BRIEF / review): fit 10k to +5V
r("R2", "10k", "R10K", "VIT_PANEL", "+5V", dnp=True, group=G)
# RX green (box -> panel, passes straight through J1.4-J2.4)
r("R5", "22k", "R22K", "GRON", "RX_G_3V3", group=G)
r("R6", "39k", "R39K", "RX_G_3V3", "GND", group=G)
part("D4", "D_TVS", "PESD5V0S1BA", "SOD323", "PESD", {"1": "GRON", "2": "GND"}, group=G)
part("D5", "D_TVS", "PESD5V0S1BA", "SOD323", "PESD", {"1": "VIT_AGG", "2": "GND"}, group=G)
# TX: 3V3 -> 74AHCT1G125 -> 470R -> relay NO contact (steg 7: was 100R; limits ESD current
# from VIT_AGG into the 74AHCT output clamp diode, low level at the aggregate rises to ~0.26 V)
part("U2", "AHCT125", "74AHCT1G125", "SOT235", "AHCT",
     {"1": "TX_OE_N", "2": "TX_3V3", "3": "GND", "4": "TX_5V", "5": "+5V"}, group=G)
c("C11", "100nF", "C100N", "+5V", group=G)
r("R1", "470R", "R470", "TX_5V", "TX_DRV", group=G)
r("R7", "10k", "R10K", "TX_3V3", "+3V3", group=G)       # F4: input idles high
r("R8", "4.7k", "R4K7", "TX_OE_N", "+5V", group=G)      # F4: buffer off unless relay contact closed
r("R9", "10k", "R10K", "TX_OE_N", "RELAY_FB", group=G)
r("R10", "22k", "R22K", "RELAY_FB", "GND", group=G)
r("R11", "47k", "R47K", "VIT_AGG", "+5V", group=G)      # F4: aggregate side idles high during transfer

# ---------------------------------------------------------------- bypass relay (F5)
G = "relay"
# G6K-2F-Y, Omron datasheet K106-E1-11 page 6, "Terminal Arrangement/Internal Connections (TOP VIEW)":
#   1 coil+, 8 coil-, pole A: 3 COM, 2 NC, 4 NO; pole B: 6 COM, 7 NC, 5 NO.
# Steg 10: until steg 9 NC and NO were swapped here (4/5 as NC) -> bypass inverted. Fixed; the
# datasheet facts live separately in sim/datasheet_relay_pins.json and are checked by
# check_netlist.py and run_sim.py (reviews/k1-verify.md).
part("K1", "RELAY", "G6K-2F-Y 5V", "RELAY", "RELAY",
     {"1": "+5V", "8": "RELAY_COIL", "3": "VIT_AGG", "2": "VIT_PANEL", "4": "TX_DRV",
      "6": "GND", "7": None, "5": "TX_OE_N"}, group=G)
part("Q1", "NMOS", "AO3400A", "SOT23", "AO3400", {"1": "RELAY_G", "2": "GND", "3": "RELAY_COIL"}, group=G)
r("R12", "1k", "R1K", "RELAY_EN", "RELAY_G", group=G)
r("R13", "100k", "R100K", "RELAY_G", "GND", group=G)
part("D7", "D", "1N4148W", "SOD123", "D4148", {"1": "+5V", "2": "RELAY_COIL"}, group=G)  # 1=K

for i in range(1, 3):
    part("H%d" % i, "MH", "M2", "MH", None, {}, group="mech")

# GPIO table (ESP32-C3-MINI-1-N4). Reset states from the ESP32-C3 datasheet v2.5, table 2-1.
GPIO = [  # (GPIO, module pad, net, function, reset state)
    ("GPIO4", 18, "TX_3V3", "UART1 TX -> 74AHCT1G125 -> 470R -> K1 NO_A -> aggregat vit", "flytande (R7 haller hog)"),
    ("GPIO5", 19, "RX_W_3V3", "UART1 RX <- panel vit (22k/39k), intern pull-up av i firmware", "flytande"),
    ("GPIO6", 20, "RX_G_3V3", "UART0 RX <- gron (aggregat -> panel, 22k/39k), bara lyssna; intern pull-up av i firmware", "IE, WPU (tills firmware stanger av den)"),
    ("GPIO3", 6, "RELAY_EN", "Bypassrela K1 (hog = ESP-lage, lag/flytande = panel direkt)", "IE, ingen pull -> R13 drar lag"),
    ("GPIO10", 16, "RELAY_FB", "Relakontakt B-aterkoppling (lag = NO_B sluten = TX aktiv)", "IE"),
    ("GPIO1", 13, "STATUS_LED", "Status-LED (aktiv hog)", "flytande -> LED slackt"),
    ("GPIO18", 26, "USB_DN", "USB D- (native USB Serial/JTAG)", "USB"),
    ("GPIO19", 27, "USB_DP", "USB D+", "USB_PU"),
    ("GPIO9", 23, "BOOT", "BOOT-knapp SW1, strapping (0 = nedladdning), R17 10k", "IE, WPU"),
    ("GPIO8", 22, "STRAP_IO8", "Strapping, maste vara 1 vid nedladdning: R18 10k till 3V3", "IE"),
    ("GPIO2", 5, "STRAP_IO2", "Strapping, rekommenderas 1: R19 10k till 3V3", "IE"),
    ("EN", 8, "EN", "RESET-knapp SW2, 10k/1uF", "-"),
    ("GPIO0, GPIO7, GPIO20, GPIO21", "12, 21, 30, 31", "NC", "Lediga (GPIO20/21 = UART0 standardpinnar, oanvanda)", "-"),
]
