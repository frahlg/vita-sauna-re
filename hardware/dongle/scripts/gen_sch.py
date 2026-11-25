#!/usr/bin/env python3
"""Generate the KiCad 9 schematic for the vita-sauna-dongle from design.py."""
from __future__ import annotations
import uuid as uuidlib
from pathlib import Path
from gen_lib import SYM_DIR, extract_symbol, pin_coords
from design import PARTS, PROJ, CONN, CONNECTOR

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
_C3_NC = ("4", "7", "9", "10", "15", "17", "24", "25", "28", "29", "32", "33", "34", "35")
CUSTOM = {
    "ESP32C3": (22.86, [("3", "3V3"), ("8", "EN"), ("23", "IO9/BOOT"), ("22", "IO8"), ("5", "IO2"), ("12", "IO0"),
                        ("13", "IO1"), ("6", "IO3"), ("18", "IO4"), ("19", "IO5"), ("20", "IO6"), ("21", "IO7"),
                        ("16", "IO10"), ("26", "IO18/USB_D-"), ("27", "IO19/USB_D+"), ("30", "RXD0/IO20"),
                        ("31", "TXD0/IO21")] + [(n, "NC") for n in _C3_NC[:9]],
                [(n, "NC") for n in _C3_NC[9:]]
                + [(str(n), "GND") for n in (1, 2, 11, 14) + tuple(range(36, 49))]
                + [("49", "GND/EP")] + [(str(n), "GND") for n in range(50, 54)]),
    "AP63205": (12.7, [("3", "VIN"), ("2", "EN"), ("4", "GND")], [("6", "BST"), ("5", "SW"), ("1", "FB")]),
    "AP2114": (10.16, [("3", "VIN"), ("1", "GND")], [("2", "VOUT")]),
    "AHCT125": (12.7, [("2", "A"), ("1", "~{OE}"), ("3", "GND")], [("4", "Y"), ("5", "VCC")]),
    # pin names from Omron G6K datasheet p.6 (G6K-2F-Y top view): 2 = NC_A, 4 = NO_A, 7 = NC_B, 5 = NO_B
    "RELAY": (15.24, [("1", "COIL+"), ("8", "COIL-"), ("3", "COM_A"), ("2", "NC_A"), ("4", "NO_A")],
              [("6", "COM_B"), ("7", "NC_B"), ("5", "NO_B")]),
    "NMOS": (7.62, [("1", "G")], [("3", "D"), ("2", "S")]),
    "USBC": (15.24, [("A4", "VBUS"), ("A9", "VBUS"), ("B4", "VBUS"), ("B9", "VBUS"), ("A5", "CC1"), ("B5", "CC2"),
                     ("A8", "SBU1"), ("B8", "SBU2")],
             [("A6", "D+"), ("B6", "D+"), ("A7", "D-"), ("B7", "D-"), ("A1", "GND"), ("A12", "GND"),
              ("B1", "GND"), ("B12", "GND"), ("S1", "SHIELD")]),
    "USBLC6": (12.7, [("1", "IO1"), ("3", "IO2"), ("2", "GND")], [("6", "IO1"), ("4", "IO2"), ("5", "VBUS")]),
}
STD = {
    "R": ("Device", "R"), "C": ("Device", "C"), "L": ("Device", "L"), "LED": ("Device", "LED"),
    "D": ("Device", "D"), "D_Schottky": ("Device", "D_Schottky"), "D_TVS": ("Device", "D_TVS"),
    "Polyfuse": ("Device", "Polyfuse"), "CP": ("Device", "C_Polarized"),
    "CONN1x4": ("Connector_Generic", "Conn_01x04"), "CONN2x2": ("Connector_Generic", "Conn_02x02_Odd_Even"),
    "BTN": ("Switch", "SW_Push"),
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

GROUP_ORIGIN = {  # top-left of each functional block on an A3 sheet (mm)
    "io": (20, 30), "power": (75, 30), "usb": (215, 30), "mcu": (300, 30),
    "uart": (20, 150), "relay": (150, 150), "mech": (250, 150),
}
GROUP_TITLE = {
    "io": "Kontakter J1 PANEL, J2 AGGREGAT (CONN=%s): 1 gul 12V, 2 brun GND, 3 vit, 4 gron" % CONN,
    "power": "12 V -> PTC -> SS34 -> SMAJ18A + 47uF elyt -> AP63205 (5 V) -> AP2114H-3.3 (3,3 V)",
    "usb": "USB-C (native USB, programmering), ESD, VBUS -> B5819W -> +5V",
    "mcu": "ESP32-C3-MINI-1-N4, BOOT/RESET, strapping, status-LED",
    "uart": "Bastu-UART: RX-delare 22k/39k, TX 74AHCT1G125 + 470R (OE via relakontakt B), R2 DNP",
    "relay": "F5 bypassrela K1: vila = panel -> aggregat direkt", "mech": "Mekanik",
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
        body.append(text(GROUP_TITLE[g], x, y - (14 if g in ("io", "usb") else 8), 1.5))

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
        limit = {"mcu": 110, "uart": 120, "power": 130, "io": 50, "usb": 80}.get(g, 90)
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
        fx, fy = snap(290 + i * 15), snap(170)
        body.append(sym_instance("power:PWR_FLAG", "#FLG%02d" % (i + 1), "PWR_FLAG", "", fx, fy, {}, ["1"]))
        dx, dy, _ = coords["PWR_FLAG"]["1"]
        body.append(label(n, fx + dx, fy - dy, 0))
    gx, gy = snap(290), snap(190)
    body.append(sym_instance("power:GND", "#PWR01", "GND", "", gx, gy, {}, ["1"]))
    dx, dy, _ = coords["GND"]["1"]
    body.append(label("GND", gx + dx, gy - dy, 0))

    notes = [
        "Vita 1 bastu-dongel: ESP32-C3 i panelkabelns skarv, J1 PANEL <-> J2 AGGREGAT. frahlg/vita-sauna-re. Bestall ingenting automatiskt.",
        "12 V (1), GND (2) och gron (4) gar rakt igenom J1 <-> J2. ESP lyssnar pa gron via R5/R6 (GPIO6).",
        "F5: K1 i vila (stromlost, ESP i reset/oprogrammerad/kraschad) kopplar VIT_PANEL -> VIT_AGG via NC_A (K1.2). Drar K1: VIT_AGG -> NO_A (K1.4) -> R1 -> 74AHCT1G125.",
        "K1-stiftning enligt Omron G6K-datablad s. 6 (G6K-2F-Y TOP VIEW): 1 spole+, 8 spole-, A: 3 COM/2 NC/4 NO, B: 6 COM/7 NC/5 NO. Rattad steg 10 (NC/NO var omkastade).",
        "Vaxlingskontakt = break-before-make: panelen och TX-drivaren kan aldrig vara kopplade till VIT_AGG samtidigt.",
        "F4: OE# halls hog (R8 4,7k till 5 V) = TX-utgang hogimpediv. Bara kontakt B (NO_B = K1.5 -> GND) aktiverar drivaren, dvs bara nar K1 faktiskt dragit.",
        "F4: R7 haller TX-ingangen hog (UART idle) nar GPIO4 flyter; R11 47k haller VIT_AGG hog under kontaktomslaget; R13 haller Q1 av i reset (GPIO3 har ingen pull vid reset).",
        "RELAY_FB (GPIO10): 3,0 V = kontakt B oppen, 0 V = sluten. Laser bara kontakt B, inte A. Ingen hardvaruwatchdog.",
        "R2 (10k VIT_PANEL -> +5V) ar DNP: monteras bara om panelens vita utgang visar sig vara open-collector.",
        "J1/J2: tva identiska stiftlister, %s (%s). Pigtails mot bastuns skarv: se CONNECTORS.md." % (CONNECTOR["name"], CONN),
        "C12 47uF elyt: dampar hot-plug-ringning (kabelns L mot keramiska C1). Strapping: GPIO2/GPIO8 10k upp, GPIO9 = BOOT.",
    ]
    for i, s in enumerate(notes):
        body.append(text(s, 20, 225 + i * 5, 1.5))

    indented = "\n".join("\t\t" + l for blk in libs for l in blk.splitlines())
    sch = ('(kicad_sch\n\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")\n'
           '\t(uuid "%s")\n\t(paper "A3")\n'
           '\t(title_block (title "Vita 1 bastu-dongel (ESP32-C3)") (date "2026-11-25") (rev "1") '
           '(company "frahlg/vita-sauna-re") (comment 1 "Privat. Bestall ingenting automatiskt."))\n'
           '\t(lib_symbols\n%s\n\t)\n%s\n'
           '\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n') % (ROOT_UUID, indented, "\n".join(body))
    (ROOT / ("%s.kicad_sch" % PROJ)).write_text(sch)
    lib = "(kicad_symbol_lib\n\t(version 20241209)\n\t(generator \"gen_sch\")\n%s\n)\n" % "\n".join(
        custom_symbol(n)[0].replace('(symbol "ctrl:%s"' % n, '(symbol "%s"' % n, 1) for n in CUSTOM)
    (ROOT / "lib" / "ctrl.kicad_sym").write_text(lib)
    (ROOT / "sym-lib-table").write_text('(sym_lib_table\n  (version 7)\n  (lib (name "ctrl")(type "KiCad")(uri "${KIPRJMOD}/lib/ctrl.kicad_sym")(options "")(descr "Vita dongle symbols"))\n)\n')
    return PARTS


if __name__ == "__main__":
    write_schematic()
    print("ok")
