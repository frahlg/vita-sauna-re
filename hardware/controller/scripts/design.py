"""Single source of truth for the Vita sauna controller board.

Every part: ref -> dict(sym, value, fp, lcsc, pins{pad: net}).
gen_sch.py draws it, gen_pcb.py places it, check_netlist.py checks the KiCad
netlist exported from the schematic against sim/expected_connections.csv,
which is written by hand and does NOT import this file.
"""
from __future__ import annotations

PROJ = "vita-sauna-controller"

FP = dict(
    R0603="Resistor_SMD:R_0603_1608Metric",
    C0603="Capacitor_SMD:C_0603_1608Metric",
    C0805="Capacitor_SMD:C_0805_2012Metric",
    C1206="Capacitor_SMD:C_1206_3216Metric",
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
    ESP="RF_Module:ESP32-S3-WROOM-1",
    USBC="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    IND="lcsc:IND-SMD_L4.0-W4.0",
    RELAY="lcsc:RELAY-SMD_G6K-2F-Y",
    IRM="lcsc:SENSOR-SMD_IRM-H638T-TR2-TL",
    QFN16="lcsc:TQFN-16_L3.0-W3.0-P0.50-BL-EP1.5",
    BTN="lcsc:SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5",
    TB4="lcsc:CONN-TH_4P_DB128L-5.08-4P-GN-S",
    TB2="lcsc:CONN-TH_2P-P5.08_DB128L-5.08-2P",
    TB2S="lcsc:CONN-TH_2P-P3.50_L7.4-W7.0",
    TB4S="lcsc:CONN-TH_DB125-3.5-4P-GN",
    F2920="lcsc:F2920",
    GROVE="lcsc:CONN-SMD_ZX-PH2.0-4PWT",
    MH="MountingHole:MountingHole_2.2mm_M2",
)

# LCSC part, JLC class, MPN.  Prices/stock are fetched live by make_bom.py.
L = dict(
    R10K=("C25804", "0603WAF1002T5E"), R100=("C22775", "0603WAF1000T5E"),
    R18K=("C25810", "0603WAF1802T5E"), R4K7=("C23162", "0603WAF4701T5E"),
    R22K=("C31850", "0603WAF2202T5E"), R47K=("C25819", "0603WAF4702T5E"),
    R100K=("C25803", "0603WAF1003T5E"), R1K=("C21190", "0603WAF1001T5E"),
    R680K=("C25822", "0603WAF6803T5E"), R5K1=("C23186", "0603WAF5101T5E"),
    R0=("C21189", "0603WAF0000T5E"),
    C100N=("C14663", "CC0603KRX7R9BB104"), C10U=("C15850", "CL21A106KAYNNNE"),
    C22U=("C45783", "CL21A226MAQNNNE"), C1U=("C15849", "CL10A105KB8NNNC"),
    C4U7=("C19666", "CL10A475KO8NNNC"), C10U50=("C13585", "CL31A106KBHNNNE"),
    C22U25=("C12891", "CL31A226KAHNNNE"),
    LED=("C2286", "KT-0603R"), D5819WS=("C191023", "1N5819WS"), SS34=("C8678", "SS34"), SMAJ15A=("C113958", "SMAJ15A"),
    PESD=("C19224", "PESD5V0S1BA,115"), D4148=("C81598", "1N4148W"), B5819=("C8598", "B5819W SL"),
    AO3400=("C20917", "AO3400A"), AHCT=("C7484", "SN74AHCT1G125DBVR"), LDO=("C6186", "AMS1117-3.3"),
    BUCK=("C2071056", "AP63205WU-7"), AMP=("C910544", "MAX98357AETE+T"),
    ESP=("C2913204", "ESP32-S3-WROOM-1-N8R2"), RELAY=("C2982926", "G6K-2F-Y-5V"),
    IRM=("C91447", "IRM-H638T/TR2"), USBC=("C165948", "TYPE-C-31-M-12"), USBLC=("C7519", "USBLC6-2SC6"),
    BTN=("C318884", "TS-1187A-B-A-B"), TB4=("C2827883", "DB128L-5.08-4P-GN-S"),
    TB2=("C395868", "DB128L-5.08-2P-GN-S"), TB2S=("C466970", "DB125-3.5-2P-GN-S"),
    GROVE=("C46533591", "ZX-PH2.0-4PWT"), TB4S=("C2757925", "DB125-3.5-4P-GN-S"),
    PTC3A=("C7190311", "BSMD2920-300-30V"), IND=("C57269", "SWPA4030S4R7MT"), PTC=("C142747", "1812L110/33MR"),
)

PARTS: dict[str, dict] = {}


def part(ref, sym, value, fp, lc, pins, dnp=False, group=""):
    PARTS[ref] = dict(sym=sym, value=value, fp=FP[fp], lcsc=(L[lc] if lc else None),
                      pins=pins, dnp=dnp, group=group)


def r(ref, val, lc, a, b, fp="R0603", dnp=False, group=""):
    part(ref, "R", val, fp, lc, {"1": a, "2": b}, dnp=dnp, group=group)


def c(ref, val, lc, a, b="GND", fp="C0603", group=""):
    part(ref, "C", val, fp, lc, {"1": a, "2": b}, group=group)


# ---------------------------------------------------------------- power
G = "power"
part("J1", "TB4", "PANEL", "TB4", "TB4", {"1": "12V_IN", "2": "GND", "3": "VIT_PANEL", "4": "GRON"}, group="io")
part("J2", "TB4", "AGGREGAT", "TB4", "TB4", {"1": "12V_IN", "2": "GND", "3": "VIT_AGG", "4": "GRON"}, group="io")
part("J3", "TB2", "12V AUX", "TB2", "TB2", {"1": "VIN", "2": "GND"}, group="io")
part("F1", "Polyfuse", "1.1A/33V PTC", "F1812", "PTC", {"1": "12V_IN", "2": "12V_FUSED"}, group=G)
part("D1", "D_Schottky", "SS34", "SMA", "SS34", {"1": "VIN", "2": "12V_FUSED"}, group=G)      # 1=K
part("D2", "D_TVS", "SMAJ15A", "SMA", "SMAJ15A", {"1": "VIN", "2": "GND"}, group=G)          # 1=K
c("C1", "10uF 50V", "C10U50", "VIN", fp="C1206", group=G)
c("C2", "100nF", "C100N", "VIN", group=G)
part("U1", "AP63205", "AP63205WU-7", "TSOT236", "BUCK",
     {"1": "+5V", "2": "VIN", "3": "VIN", "4": "GND", "5": "SW", "6": "BST"}, group=G)
c("C3", "100nF", "C100N", "BST", "SW", group=G)
part("L1", "L", "4.7uH 2A", "IND", "IND", {"1": "SW", "2": "+5V"}, group=G)
c("C4", "22uF 25V", "C22U25", "+5V", fp="C1206", group=G)
c("C5", "22uF 25V", "C22U25", "+5V", fp="C1206", group=G)
part("U4", "AMS1117", "AMS1117-3.3", "SOT223", "LDO", {"1": "GND", "2": "+3V3", "3": "+5V"}, group=G)
c("C6", "10uF", "C10U", "+5V", fp="C0805", group=G)
c("C7", "22uF", "C22U", "+3V3", fp="C0805", group=G)

# ---------------------------------------------------------------- USB
G = "usb"
part("J4", "USBC", "USB-C", "USBC", "USBC",
     {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "S1": "GND",
      "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
      "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
      "A8": None, "B8": None}, group=G)
r("R21", "5.1k", "R5K1", "CC1", "GND", group=G)
r("R22", "5.1k", "R5K1", "CC2", "GND", group=G)
part("U5", "USBLC6", "USBLC6-2SC6", "SOT236", "USBLC",
     {"1": "USB_DP", "2": "GND", "3": "USB_DN", "4": "USB_DN", "5": "VBUS", "6": "USB_DP"}, group=G)
part("D6", "D_Schottky", "B5819W", "SOD123", "B5819", {"1": "+5V", "2": "VBUS"}, group=G)

# ---------------------------------------------------------------- MCU
G = "mcu"
esp = {str(n): None for n in range(1, 42)}
esp.update({"1": "GND", "40": "GND", "41": "GND", "2": "+3V3", "3": "EN",
            "4": "RELAY_EN", "5": "IR_RX", "6": "IR_TX", "7": "RELAY_FB",
            "8": "I2S_BCLK", "9": "I2S_LRCLK", "10": "TX_3V3", "11": "RX_W_3V3",
            "12": "RX_G_3V3", "13": "USB_DN", "14": "USB_DP", "17": "I2S_DOUT",
            "18": "AMP_SD", "23": "STATUS_LED", "31": "RGB_R", "32": "RGB_G", "33": "RGB_B", "27": "BOOT", "38": "I2C_SCL", "39": "I2C_SDA"})
part("U3", "ESP32S3", "ESP32-S3-WROOM-1-N8R2", "ESP", "ESP", esp, group=G)
c("C8", "10uF", "C10U", "+3V3", fp="C0805", group=G)
c("C9", "100nF", "C100N", "+3V3", group=G)
r("R23", "10k", "R10K", "+3V3", "EN", group=G)
c("C10", "1uF", "C1U", "EN", group=G)
part("SW1", "BTN", "BOOT", "BTN", "BTN", {"1": "BOOT", "2": "BOOT", "3": "GND", "4": "GND"}, group=G)
part("SW2", "BTN", "RESET", "BTN", "BTN", {"1": "EN", "2": "EN", "3": "GND", "4": "GND"}, group=G)
r("R24", "10k", "R10K", "+3V3", "BOOT", group=G)
r("R25", "1k", "R1K", "STATUS_LED", "LED_A", group=G)
part("D8", "LED", "LED rod", "LED0603", "LED", {"1": "GND", "2": "LED_A"}, group=G)  # 1=K
r("R26", "4.7k", "R4K7", "I2C_SDA", "+3V3", group=G)
r("R27", "4.7k", "R4K7", "I2C_SCL", "+3V3", group=G)
part("J8", "GROVE", "GROVE I2C", "GROVE", "GROVE",
     {"1": "I2C_SCL", "2": "I2C_SDA", "3": "+3V3", "4": "GND", "5": "GND", "6": "GND"}, group=G)

# ---------------------------------------------------------------- sauna UART
G = "uart"
# RX white (panel -> box): 10k/18k divider, ESD at the terminal
r("R3", "10k", "R10K", "VIT_PANEL", "RX_W_3V3", group=G)
r("R4", "18k", "R18K", "RX_W_3V3", "GND", group=G)
part("D3", "D_TVS", "PESD5V0S1BA", "SOD323", "PESD", {"1": "VIT_PANEL", "2": "GND"}, group=G)
# RX green (box -> panel, passes straight through J1.4-J2.4)
r("R5", "10k", "R10K", "GRON", "RX_G_3V3", group=G)
r("R6", "18k", "R18K", "RX_G_3V3", "GND", group=G)
part("D4", "D_TVS", "PESD5V0S1BA", "SOD323", "PESD", {"1": "GRON", "2": "GND"}, group=G)
part("D5", "D_TVS", "PESD5V0S1BA", "SOD323", "PESD", {"1": "VIT_AGG", "2": "GND"}, group=G)
# TX: 3V3 -> 74AHCT1G125 -> 100R -> relay NO contact
part("U2", "AHCT125", "74AHCT1G125", "SOT235", "AHCT",
     {"1": "TX_OE_N", "2": "TX_3V3", "3": "GND", "4": "TX_5V", "5": "+5V"}, group=G)
c("C11", "100nF", "C100N", "+5V", group=G)
r("R1", "100R", "R100", "TX_5V", "TX_DRV", group=G)
r("R7", "10k", "R10K", "TX_3V3", "+3V3", group=G)       # F4: input idles high
r("R8", "4.7k", "R4K7", "TX_OE_N", "+5V", group=G)      # F4: buffer off unless relay contact closed
r("R9", "10k", "R10K", "TX_OE_N", "RELAY_FB", group=G)
r("R10", "22k", "R22K", "RELAY_FB", "GND", group=G)
r("R11", "47k", "R47K", "VIT_AGG", "+5V", group=G)      # F4: aggregate side idles high during transfer

# ---------------------------------------------------------------- bypass relay (F5)
G = "relay"
# G6K-2F-Y top view: 1 coil+, 8 coil-, pole A: 3 COM, 4 NC, 2 NO; pole B: 6 COM, 5 NC, 7 NO
part("K1", "RELAY", "G6K-2F-Y 5V", "RELAY", "RELAY",
     {"1": "+5V", "8": "RELAY_COIL", "3": "VIT_AGG", "4": "VIT_PANEL", "2": "TX_DRV",
      "6": "GND", "5": None, "7": "TX_OE_N"}, group=G)
part("Q1", "NMOS", "AO3400A", "SOT23", "AO3400", {"1": "RELAY_G", "2": "GND", "3": "RELAY_COIL"}, group=G)
r("R12", "1k", "R1K", "RELAY_EN", "RELAY_G", group=G)
r("R13", "100k", "R100K", "RELAY_G", "GND", group=G)
part("D7", "D", "1N4148W", "SOD123", "D4148", {"1": "+5V", "2": "RELAY_COIL"}, group=G)  # 1=K

# ---------------------------------------------------------------- IR
G = "ir"
part("U7", "IRM", "IRM-H638T", "IRM", "IRM", {"1": "GND", "2": "GND", "3": "IR_RX", "4": "IR_VCC"}, group=G)
r("R17", "100R", "R100", "+3V3", "IR_VCC", group=G)
c("C12", "4.7uF", "C4U7", "IR_VCC", group=G)
part("Q2", "NMOS", "AO3400A", "SOT23", "AO3400", {"1": "IR_G", "2": "GND", "3": "IR_LED_K"}, dnp=True, group=G)
# IR transmitter is a DNP option (footprints kept): fit Q2, R14, R15, R16, R20, J7 if the light needs IR
r("R14", "100R", "R100", "IR_TX", "IR_G", dnp=True, group=G)
r("R15", "100k", "R100K", "IR_G", "GND", dnp=True, group=G)
r("R16", "100R", "R100", "+5V", "IR_LED_A", dnp=True, group=G)    # R16 || R20 = 50R -> ~75 mA
r("R20", "100R", "R100", "+5V", "IR_LED_A", dnp=True, group=G)
part("J7", "TB2S", "IR-LED DNP", "TB2S", "TB2S", {"1": "IR_LED_A", "2": "IR_LED_K"}, dnp=True, group=G)

# ---------------------------------------------------------------- RGB LED strip (alternative to IR)
G = "rgb"
# common anode strip: J9.1 = +12 V via F2 (3 A hold), J9.2-4 = R/G/B low-side channels
# pin 1 (+12 V) is the pin nearest F2/J2 on the board; silk shows the order
part("J9", "TB4S", "RGB LED", "TB4S", "TB4S", {"1": "LED_12V", "2": "LED_R", "3": "LED_G", "4": "LED_B"}, group="io")
part("F2", "Polyfuse", "3A/30V PTC", "F2920", "PTC3A", {"1": "12V_IN", "2": "LED_12V"}, group=G)
for i, (ch, ref_q, rg, rp, rd) in enumerate((("R", "Q3", "R29", "R32", "D9"), ("G", "Q4", "R30", "R33", "D10"),
                                              ("B", "Q5", "R31", "R34", "D11"))):
    # freewheel diode: strip cable inductance would otherwise avalanche the FET at turn-off (see sim)
    part(rd, "D_Schottky", "1N5819WS", "SOD323", "D5819WS", {"1": "LED_12V", "2": "LED_%s" % ch}, group=G)  # 1=K
    part(ref_q, "NMOS", "AO3400A", "SOT23", "AO3400", {"1": "RGB_%s_GATE" % ch, "2": "GND", "3": "LED_%s" % ch}, group=G)
    r(rg, "100R", "R100", "RGB_%s" % ch, "RGB_%s_GATE" % ch, group=G)
    r(rp, "100k", "R100K", "RGB_%s_GATE" % ch, "GND", group=G)

# ---------------------------------------------------------------- audio
G = "audio"
part("U6", "MAX98357", "MAX98357AETE+T", "QFN16", "AMP",
     {"1": "I2S_DOUT", "2": "AMP_GAIN", "3": "GND", "4": "AMP_SDM", "5": None, "6": None,
      "7": "+5V", "8": "+5V", "9": "SPK_P", "10": "SPK_N", "11": "GND", "12": None, "13": None,
      "14": "I2S_LRCLK", "15": "GND", "16": "I2S_BCLK", "17": "GND"}, group=G)
r("R18", "680k", "R680K", "AMP_SD", "AMP_SDM", group=G)  # GPIO 3.3 V -> 0.42 V -> (L+R)/2 (datasheet RLARGE=633k); low -> shutdown
r("R19", "0R", "R0", "AMP_GAIN", "GND", group=G)         # 12 dB (see README gain table)
r("R28", "100k DNP", "R100K", "AMP_GAIN", "+5V", dnp=True, group=G)
c("C13", "10uF", "C10U", "+5V", fp="C0805", group=G)
c("C14", "100nF", "C100N", "+5V", group=G)
# J6.1 = OUTN, J6.2 = OUTP: matches the rotated U6 pin order (no crossing); silk says "SPK- SPK+"
part("J6", "TB2S", "HOGTALARE", "TB2S", "TB2S", {"1": "SPK_N", "2": "SPK_P"}, group=G)

for i in range(1, 5):
    part("H%d" % i, "MH", "M2", "MH", None, {}, group="mech")

GPIO = [  # (GPIO, module pin, net, function)
    ("GPIO17", 10, "TX_3V3", "UART1 TX -> 74AHCT1G125 -> relay NO -> aggregat vit"),
    ("GPIO18", 11, "RX_W_3V3", "UART1 RX <- panel vit (10k/18k)"),
    ("GPIO8", 12, "RX_G_3V3", "UART2 RX <- gron (box -> panel), bara lyssna"),
    ("GPIO4", 4, "RELAY_EN", "Bypassrela (hog = Dial-/ESP-lage, lag/flytande = panel direkt)"),
    ("GPIO7", 7, "RELAY_FB", "Relakontakt-aterkoppling (lag = kontakt B sluten, TX aktiv)"),
    ("GPIO5", 5, "IR_RX", "IR-mottagare IRM-H638T (38 kHz), aktiv lag"),
    ("GPIO6", 6, "IR_TX", "IR-LED-drivning via AO3400A (RMT, 38 kHz) - DNP-option"),
    ("GPIO38", 31, "RGB_R", "RGB-list rod, LEDC-PWM -> AO3400A Q3 (low side)"),
    ("GPIO39", 32, "RGB_G", "RGB-list gron, LEDC-PWM -> AO3400A Q4 (MTCK, fri med USB-JTAG)"),
    ("GPIO40", 33, "RGB_B", "RGB-list bla, LEDC-PWM -> AO3400A Q5 (MTDO, fri med USB-JTAG)"),
    ("GPIO15", 8, "I2S_BCLK", "I2S BCLK -> MAX98357A"),
    ("GPIO16", 9, "I2S_LRCLK", "I2S LRCLK/WS -> MAX98357A"),
    ("GPIO9", 17, "I2S_DOUT", "I2S data -> MAX98357A DIN"),
    ("GPIO10", 18, "AMP_SD", "MAX98357A SD_MODE via 680k (lag = av)"),
    ("GPIO21", 23, "STATUS_LED", "Status-LED (aktiv hog)"),
    ("GPIO1", 39, "I2C_SDA", "Grove I2C SDA (reserv)"),
    ("GPIO2", 38, "I2C_SCL", "Grove I2C SCL (reserv)"),
    ("GPIO19", 13, "USB_DN", "USB D- (native USB, programmering/logg)"),
    ("GPIO20", 14, "USB_DP", "USB D+"),
    ("GPIO0", 27, "BOOT", "BOOT-knapp (strapping)"),
    ("EN", 3, "EN", "RESET-knapp, 10k/1uF"),
]
