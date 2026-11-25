#!/usr/bin/env python3
"""Generate the KiCad 9 schematic for the Vita sauna controller from design.py."""
from __future__ import annotations
import uuid as uuidlib
from pathlib import Path
from gen_lib import SYM_DIR, extract_symbol, pin_coords
from design import PARTS, PROJ

ROOT = Path(__file__).resolve().parents[1]
GRID = 1.27


def uid():
    return str(uuidlib.uuid4())


def snap(v):
    return round(round(v / GRID) * GRID, 4)


def rot_pt(dx, dy, rot):
    return {0: (dx, dy), 90: (-dy, dx), 180: (-dx, -dy), 270: (dy, -dx)}[rot % 360]


def eff(size=1.27, hide=False):
    return "(effects (font (size %s %s))%s)" % (size, size, " (hide yes)" if hide else "")


# --------------------------------------------------------------- custom symbols
# name -> (body width, [left pins], [right pins]); pin = (number, name)
CUSTOM = {
    "ESP32S3": (22.86, [("2", "3V3"), ("3", "EN"), ("27", "IO0/BOOT"), ("4", "IO4"), ("5", "IO5"), ("6", "IO6"),
                        ("7", "IO7"), ("12", "IO8"), ("17", "IO9"), ("18", "IO10"), ("19", "IO11"), ("20", "IO12"),
                        ("21", "IO13"), ("22", "IO14"), ("8", "IO15"), ("9", "IO16"), ("10", "IO17"), ("11", "IO18"),
                        ("13", "IO19/USB_D-"), ("14", "IO20/USB_D+"), ("1", "GND")],
                [("39", "IO1"), ("38", "IO2"), ("15", "IO3"), ("23", "IO21"), ("28", "IO35"), ("29", "IO36"),
                 ("30", "IO37"), ("31", "IO38"), ("32", "IO39"), ("33", "IO40"), ("34", "IO41"), ("35", "IO42"),
                 ("37", "TXD0/IO43"), ("36", "RXD0/IO44"), ("26", "IO45"), ("16", "IO46"), ("24", "IO47"),
                 ("25", "IO48"), ("40", "GND"), ("41", "GND/EP")]),
    "MAX98357": (17.78, [("7", "VDD"), ("8", "VDD"), ("16", "BCLK"), ("14", "LRCLK"), ("1", "DIN"),
                         ("4", "~{SD_MODE}"), ("2", "GAIN_SLOT")],
                 [("9", "OUTP"), ("10", "OUTN"), ("5", "NC"), ("6", "NC"), ("12", "NC"), ("13", "NC"),
                  ("3", "GND"), ("11", "GND"), ("15", "GND"), ("17", "EP")]),
    "AP63205": (12.7, [("3", "VIN"), ("2", "EN"), ("4", "GND")], [("6", "BST"), ("5", "SW"), ("1", "FB")]),
    "AMS1117": (10.16, [("3", "VI"), ("1", "GND")], [("2", "VO")]),
    "AHCT125": (12.7, [("2", "A"), ("1", "~{OE}"), ("3", "GND")], [("4", "Y"), ("5", "VCC")]),
    "RELAY": (15.24, [("1", "COIL+"), ("8", "COIL-"), ("3", "COM_A"), ("4", "NC_A"), ("2", "NO_A")],
              [("6", "COM_B"), ("5", "NC_B"), ("7", "NO_B")]),
    "NMOS": (7.62, [("1", "G")], [("3", "D"), ("2", "S")]),
    "IRM": (10.16, [("4", "VCC"), ("1", "GND"), ("2", "GND")], [("3", "OUT")]),
    "USBC": (15.24, [("A4", "VBUS"), ("A9", "VBUS"), ("B4", "VBUS"), ("B9", "VBUS"), ("A5", "CC1"), ("B5", "CC2"),
                     ("A8", "SBU1"), ("B8", "SBU2")],
             [("A6", "D+"), ("B6", "D+"), ("A7", "D-"), ("B7", "D-"), ("A1", "GND"), ("A12", "GND"),
              ("B1", "GND"), ("B12", "GND"), ("S1", "SHIELD")]),
    "USBLC6": (12.7, [("1", "IO1"), ("3", "IO2"), ("2", "GND")], [("6", "IO1"), ("4", "IO2"), ("5", "VBUS")]),
    "BTN": (7.62, [("1", "A"), ("2", "B")], [("3", "C"), ("4", "D")]),
    "GROVE": (10.16, [("1", "SCL"), ("2", "SDA"), ("3", "VCC"), ("4", "GND")], [("5", "MP"), ("6", "MP")]),
}
STD = {
    "R": ("Device", "R"), "C": ("Device", "C"), "L": ("Device", "L"), "LED": ("Device", "LED"),
    "D": ("Device", "D"), "D_Schottky": ("Device", "D_Schottky"), "D_TVS": ("Device", "D_TVS"),
    "Polyfuse": ("Device", "Polyfuse"), "TB4": ("Connector_Generic", "Conn_01x04"),
    "TB2": ("Connector_Generic", "Conn_01x02"), "TB2S": ("Connector_Generic", "Conn_01x02"),
    "TB4S": ("Connector_Generic", "Conn_01x04"),
    "MH": ("Mechanical", "MountingHole"),
}


def custom_symbol(name):
    w, left, right = CUSTOM[name]
    n = max(len(left), len(right))
    h = (n + 1) * 2.54
    top = round(h / 2, 2)
    pins, coords = [], {}
    for side, plist in (("L", left), ("R", right)):
        for i, (num, pname) in enumerate(plist):
            y = round(top - 2.54 * (i + 1), 2)
            x = -(w / 2 + 2.54) if side == "L" else (w / 2 + 2.54)
            ang = 0 if side == "L" else 180
            coords[num] = (x, y, ang)
            pins.append('(pin passive line (at %.2f %.2f %d) (length 2.54) (name "%s" %s) (number "%s" %s))'
                        % (x, y, ang, pname, eff(1.0), num, eff(1.0)))
    blk = ('(symbol "ctrl:%s" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
           '(property "Reference" "U" (at 0 %.2f 0) %s)\n(property "Value" "%s" (at 0 %.2f 0) %s)\n'
           '(property "Footprint" "" (at 0 0 0) %s)\n(property "Datasheet" "" (at 0 0 0) %s)\n'
           '(symbol "%s_0_1" (rectangle (start %.2f %.2f) (end %.2f %.2f) (stroke (width 0.254) (type default)) (fill (type background))))\n'
           '(symbol "%s_1_1" %s))'
           % (name, top + 1.27, eff(), name, -top - 1.27, eff(), eff(hide=True), eff(hide=True),
              name, -w / 2, top, w / 2, -top, name, "\n".join(pins)))
    return blk, coords, h


def sym_instance(lib_id, ref, value, fp, x, y, fields, pins, dnp=False, ref_at=(0, -3), val_at=(0, 3), in_bom=True):
    props = [("Reference", ref, ref_at, False), ("Value", value, val_at, False), ("Footprint", fp, (0, 0), True),
             ("Datasheet", "", (0, 0), True)] + [(k, v, (0, 0), True) for k, v in fields.items()]
    ptxt = "\n".join('\t\t(property "%s" "%s" (at %s %s 0) %s)' % (k, v, x + dx, y + dy, eff(hide=h))
                     for k, v, (dx, dy), h in props)
    pintxt = "\n".join('\t\t(pin "%s" (uuid "%s"))' % (p, uid()) for p in pins)
    return ('\t(symbol (lib_id "%s") (at %s %s 0) (unit 1) (exclude_from_sim no) (in_bom %s) (on_board yes) (dnp %s)\n'
            '\t\t(uuid "%s")\n%s\n%s\n'
            '\t\t(instances (project "%s" (path "/%s" (reference "%s") (unit 1))))\n\t)'
            % (lib_id, x, y, "no" if not in_bom else "yes", "yes" if dnp else "no", uid(), ptxt, pintxt, PROJ, ROOT_UUID, ref))


def label(name, x, y, rot=0):
    # global labels: net names in the PCB are then plain ("VIT_AGG", not "/VIT_AGG")
    just = "right" if rot == 180 else "left"
    return ('\t(global_label "%s" (shape passive) (at %s %s %d) (fields_autoplaced yes) '
            '(effects (font (size 1.0 1.0)) (justify %s)) (uuid "%s"))' % (name, x, y, rot, just, uid()))


def no_connect(x, y):
    return '\t(no_connect (at %s %s) (uuid "%s"))' % (x, y, uid())


def text(s, x, y, size=1.27):
    return '\t(text "%s" (exclude_from_sim no) (at %s %s 0) (effects (font (size %s %s)) (justify left bottom)) (uuid "%s"))' % (
        s, x, y, size, size, uid())


ROOT_UUID = uid()

GROUP_ORIGIN = {  # top-left of each functional block on an A2 sheet (mm)
    "io": (20, 30), "power": (95, 30), "usb": (235, 30), "mcu": (330, 30),
    "uart": (20, 170), "relay": (150, 170), "ir": (250, 170), "audio": (360, 170), "mech": (20, 380),
    "rgb": (150, 255),
}
GROUP_TITLE = {
    "io": "Plintar: J1 panel, J2 aggregat, J3 12 V aux, J9 RGB-list", "power": "12 V -> PTC -> SS34 -> SMAJ15A -> AP63205 (5 V) -> AMS1117 (3,3 V)",
    "usb": "USB-C (native USB), ESD, VBUS -> B5819W -> +5V", "mcu": "ESP32-S3-WROOM-1-N8R2, BOOT/RESET, status-LED, Grove I2C",
    "uart": "Bastu-UART: RX-delare 10k/18k, TX 74AHCT1G125 (OE via relakontakt B)",
    "relay": "F5 bypassrela: vila = panel->aggregat direkt", "ir": "IR: IRM-H638T 38 kHz; IR-sandare (Q2/R14-R16/R20/J7) DNP-option",
    "audio": "MAX98357A I2S klass D, gain via R19/R28", "mech": "Mekanik",
    "rgb": "RGB-list (alternativ till IR): 3 x AO3400A low side, + via F2 3 A PTC",
}


def write_schematic():
    libs = []
    coords = {}
    for kind, (lib, name) in STD.items():
        coords[kind] = pin_coords(SYM_DIR / ("%s.kicad_sym" % lib), name)
    seen = set()
    for kind, (lib, name) in STD.items():
        if (lib, name) not in seen:
            seen.add((lib, name))
            libs.append(extract_symbol(SYM_DIR / ("%s.kicad_sym" % lib), name))
    heights = {}
    for name in CUSTOM:
        blk, co, h = custom_symbol(name)
        libs.append(blk)
        coords[name] = co
        heights[name] = h
    for lib, name in (("power", "GND"), ("power", "PWR_FLAG")):
        libs.append(extract_symbol(SYM_DIR / ("%s.kicad_sym" % lib), name))
    coords["GND"] = pin_coords(SYM_DIR / "power.kicad_sym", "GND")
    coords["PWR_FLAG"] = pin_coords(SYM_DIR / "power.kicad_sym", "PWR_FLAG")

    body = []
    cursor = {g: [x, y, 0.0] for g, (x, y) in GROUP_ORIGIN.items()}  # x, y, row height
    for g, (x, y) in GROUP_ORIGIN.items():
        body.append(text(GROUP_TITLE[g], x, y - 8, 1.8))

    def lib_id(kind):
        return "ctrl:%s" % kind if kind in CUSTOM else "%s:%s" % STD[kind]

    for ref, p in PARTS.items():
        kind = p["sym"]
        g = p["group"]
        gx0 = GROUP_ORIGIN[g][0]
        big = kind in CUSTOM
        w = (CUSTOM[kind][0] + 40) if big else 22
        h = heights.get(kind, 12) + 8
        cx, cy, rowh = cursor[g]
        limit = 200 if g == "rgb" else (120 if g in ("mcu", "audio", "uart") else 100)
        if cx + w > gx0 + limit:
            cx, cy, rowh = gx0, cy + rowh, 0.0
        x = snap(cx + w / 2)
        y = snap(cy + h / 2)
        cursor[g] = [cx + w, cy, max(rowh, h)]
        fields = {}
        if p["lcsc"]:
            fields["LCSC"] = p["lcsc"][0]
            fields["MPN"] = p["lcsc"][1]
        pmap = coords[kind]
        pins = list(p["pins"].keys()) if p["pins"] else ["1"]
        ref_at = (0, -(heights.get(kind, 8) / 2 + 2)) if big else (3, -1)
        val_at = (0, heights.get(kind, 8) / 2 + 2) if big else (3, 1.5)
        body.append(sym_instance(lib_id(kind), ref, p["value"], p["fp"], x, y, fields,
                                 [q for q in pins if q in pmap], dnp=p["dnp"], ref_at=ref_at, val_at=val_at,
                                 in_bom=(kind != "MH")))
        for pad, net in p["pins"].items():
            if pad not in pmap:
                raise SystemExit("%s pad %s missing on symbol %s" % (ref, pad, kind))
            dx, dy, ang = pmap[pad]
            px, py = round(x + dx, 4), round(y - dy, 4)
            if net is None:
                body.append(no_connect(px, py))
            else:
                rot = {0: 180, 180: 0, 90: 90, 270: 270}[ang]
                body.append(label(net, px, py, rot))

    # power flags
    flags = ["GND", "+5V", "+3V3", "VIN", "12V_IN", "VBUS"]
    for i, n in enumerate(flags):
        fx, fy = snap(330 + i * 15), snap(395)
        body.append(sym_instance("power:PWR_FLAG", "#FLG%02d" % (i + 1), "PWR_FLAG", "", fx, fy, {}, ["1"]))
        dx, dy, _ = coords["PWR_FLAG"]["1"]
        body.append(label(n, fx + dx, fy - dy, 0))
    gx, gy = snap(330), snap(410)
    body.append(sym_instance("power:GND", "#PWR01", "GND", "", gx, gy, {}, ["1"]))
    dx, dy, _ = coords["GND"]["1"]
    body.append(label("GND", gx + dx, gy - dy, 0))

    notes = [
        "Vita 1 bastustyrning: ESP32-S3 mellan panel (J1) och aggregat (J2). frahlg/vita-sauna-re. Bestall ingenting automatiskt.",
        "F5: K1 i vila (ingen ström, ESP i reset/oprogrammerad) kopplar VIT_PANEL -> VIT_AGG via NC_A. Drar K1: VIT_AGG -> NO_A -> R1 -> 74AHCT1G125.",
        "Vaxlingskontakt = break-before-make: panelen och TX-drivaren kan aldrig vara kopplade till VIT_AGG samtidigt.",
        "F4: OE# halls hog (R8 4,7k till 5 V) = TX-utgang hogimpediv. Bara kontakt B (NO_B -> GND) aktiverar drivaren, dvs bara nar K1 faktiskt dragit.",
        "F4: R7 haller TX-ingangen hog (UART idle) nar GPIO17 flyter; R11 47k haller VIT_AGG hog under kontaktomslaget.",
        "RELAY_FB (GPIO7): 3,0 V = kontakt B oppen, 0 V = sluten. Firmware jamfor med RELAY_EN.",
        "Gron linje passerar J1.4 <-> J2.4 rakt; ESP lyssnar via R5/R6.",
        "RGB: J9.1 = +12 V via F2 (3 A hold, total for the strip), J9.2/3/4 = R/G/B low side via AO3400A (5,7 A, 3,3 V gate), GPIO38/39/40 LEDC-PWM.",
        "MAX98357A gain: R19=0R -> 12 dB (standard), R19=100k -> 15 dB, R19+R28 tomma -> 9 dB, R28=0R -> 6 dB, R28=100k -> 3 dB.",
    ]
    for i, s in enumerate(notes):
        body.append(text(s, 20, 330 + i * 5, 1.5))

    indented = "\n".join("\t\t" + l for blk in libs for l in blk.splitlines())
    sch = ('(kicad_sch\n\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")\n'
           '\t(uuid "%s")\n\t(paper "A2")\n'
           '\t(title_block (title "Vita 1 bastustyrning (ESP32-S3)") (date "2026-11-25") (rev "2") '
           '(company "frahlg/vita-sauna-re") (comment 1 "Privat. Bestall ingenting automatiskt."))\n'
           '\t(lib_symbols\n%s\n\t)\n%s\n'
           '\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n') % (ROOT_UUID, indented, "\n".join(body))
    (ROOT / ("%s.kicad_sch" % PROJ)).write_text(sch)
    lib = "(kicad_symbol_lib\n\t(version 20241209)\n\t(generator \"gen_sch\")\n%s\n)\n" % "\n".join(
        custom_symbol(n)[0].replace('(symbol "ctrl:%s"' % n, '(symbol "%s"' % n, 1) for n in CUSTOM)
    (ROOT / "lib" / "ctrl.kicad_sym").write_text(lib)
    (ROOT / "sym-lib-table").write_text('(sym_lib_table\n  (version 7)\n  (lib (name "ctrl")(type "KiCad")(uri "${KIPRJMOD}/lib/ctrl.kicad_sym")(options "")(descr "Vita controller symbols"))\n)\n')
    return PARTS


if __name__ == "__main__":
    write_schematic()
    print("ok")
