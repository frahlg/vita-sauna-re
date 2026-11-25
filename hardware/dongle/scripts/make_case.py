#!/usr/bin/env python3
"""FDM two-part enclosure for vita-sauna-dongle (48 x 34 mm board).
CadQuery, run with: /home/box/cqvenv/bin/python scripts/make_case.py

Design (all dimensions mm):
  * bottom: floor + 2 mm walls, open top. Board rests on 2 screw standoffs (H1, H2) + 5 support pins.
    The top 3 mm of the wall is a rabbet (outer 1 mm removed); the lid skirt slips over it, so the
    outside stays flush (no overhanging lid).
  * lid: 2 mm roof + 0.8 mm skirt. Two screw tubes go down to the board at H1/H2: one M2x8 screw per
    tube goes lid -> board -> standoff -> M2 nut in a hex pocket in the floor underside. Two screws
    clamp lid, board and bottom together.
  * openings: open-top wire slots at J1 (west) and J2 (east), USB-C window at J3 (east),
    LED light tube (D8, fits 1.75 mm clear filament as light pipe), BOOT/RST poke tubes (SW1/SW2).
  * a small cable-tie block with a tunnel under each wire slot (outside the wall).
  * antenna: the C3 module antenna (board north edge, x 15.4..32.6) has only plastic around it
    (2 mm wall, 2 mm roof); the nearest screw head (H2) is ~11 mm outside the antenna keepout.
Print without supports: bottom open side up; lid roof on the bed (the exported lid STL is already flipped).

Geometry is read from the PCB (pcbnew) and the board STEP; nothing guessed except the plug overmold
size of a typical USB-C cable (ANTAGET 12.4 x 6.5 mm).
"""
from __future__ import annotations
import json, subprocess, sys
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "case"
OUT.mkdir(exist_ok=True)
NAME = "vita-sauna-dongle-case"
PCB = ROOT / "vita-sauna-dongle.kicad_pcb"
STEP = ROOT / "3d" / "vita-sauna-dongle.step"


# ---------------------------------------------------------------- read the board (pcbnew, system python)
PCB_QUERY = r"""
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
e = b.GetBoardEdgesBoundingBox()
d = dict(edge=[mm(e.GetLeft()), mm(e.GetTop()), mm(e.GetRight()), mm(e.GetBottom())],
         thickness=mm(b.GetDesignSettings().GetBoardThickness()), fp={})
for f in b.GetFootprints():
    p = f.GetPosition(); bb = f.GetBoundingBox(False, False)
    d["fp"][f.GetReference()] = dict(pos=[mm(p.x), mm(p.y)],
        bbox=[mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())],
        pads=[[mm(q.GetPosition().x), mm(q.GetPosition().y), mm(q.GetSize().x), mm(q.GetSize().y),
               int(q.GetAttribute() != pcbnew.PAD_ATTRIB_SMD)] for q in f.Pads()])
d["keepout"] = [[mm(z.GetBoundingBox().GetLeft()), mm(z.GetBoundingBox().GetTop()),
                 mm(z.GetBoundingBox().GetRight()), mm(z.GetBoundingBox().GetBottom())]
                for z in b.Zones() if z.GetIsRuleArea()]
print(json.dumps(d))
"""
PCBD = json.loads(subprocess.run(["/usr/bin/python3", "-c", PCB_QUERY, str(PCB)],
                                 check=True, capture_output=True, text=True).stdout)
FP = PCBD["fp"]
EX0, EY0, EX1, EY1 = [round(v, 2) for v in PCBD["edge"]]       # includes half edge line width
BL, BW = round(EX1 - EX0 - 0.1, 2), round(EY1 - EY0 - 0.1, 2)  # 48.0 x 34.0
BT = PCBD["thickness"]


def step_extents():
    """Per-part extents from the board STEP (STEP: x right, y = -KiCad y, z=0 board bottom)."""
    a = cq.importers.importStep(str(STEP))
    allbb = a.val().BoundingBox()
    return a, allbb


BOARD, ABB = step_extents()
# physical extents in KiCad coordinates (x, y down), measured from the STEP:
PHYS_X0, PHYS_X1 = ABB.xmin, ABB.xmax          # J1 body -0.05, J3 receptacle 48.23 (sticks out 0.23)
PHYS_Y0, PHYS_Y1 = -ABB.ymax, -ABB.ymin        # 0 .. 34.30 (J2 body sticks out 0.30 at the south edge)
PINS_BELOW = -ABB.zmin                         # 1.905 (J1/J2 THT pins below the board)
TALLEST = ABB.zmax                             # 10.095 above board bottom (J1/J2 screw tops)

# ---------------------------------------------------------------- case parameters
WALL, FIT = 2.0, 0.2
FLOOR = 2.0
STANDOFF_H = 3.0                     # board bottom 3.0 above floor: pins (1.9) clear by 1.1
CLEAR_TOP = 1.0                      # roof above the tallest part
RAB_H, RAB_T = 3.0, 1.0              # rabbet height, outer wall part removed
SKIRT_T, SKIRT_GAP = RAB_T - FIT, 0.2  # 0.8 mm skirt, 0.2 mm fit (side) / 0.2 mm (vertical)

IX0, IX1 = PHYS_X0 - FIT, PHYS_X1 + FIT        # interior in KiCad x
IY0, IY1 = PHYS_Y0 - FIT, PHYS_Y1 + FIT        # interior in KiCad y
INNER_L, INNER_W = round(IX1 - IX0, 2), round(IY1 - IY0, 2)
OUTER_L, OUTER_W = INNER_L + 2 * WALL, INNER_W + 2 * WALL
OZ = FLOOR + STANDOFF_H                        # board bottom height in case
BTOP = OZ + BT
OH = round(OZ + TALLEST + CLEAR_TOP, 2)        # bottom part height = roof underside
TOTAL_H = OH + WALL


def X(x):            # KiCad x -> case X
    return WALL + (x - IX0)


def Y(y):            # KiCad y (down) -> case Y (up); board north edge (antenna) = case +Y
    return WALL + (IY1 - y)


def box(x0, y0, z0, x1, y1, z1):
    return (cq.Workplane("XY").box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), centered=False)
            .translate((min(x0, x1), min(y0, y1), min(z0, z1))))


def cyl(cx, cy, z0, z1, d):
    return cq.Workplane("XY").workplane(offset=z0).center(cx, cy).circle(d / 2).extrude(z1 - z0)


def pad_span(ref, axis):
    """min/max centre coordinate of the THT pads of a footprint along axis 0=x/1=y."""
    v = [p[axis] for p in FP[ref]["pads"] if p[4]]
    return min(v), max(v)


# ---------------------------------------------------------------- features (KiCad coordinates)
H1, H2 = FP["H1"]["pos"], FP["H2"]["pos"]
J1Y = pad_span("J1", 1)          # 21.7 .. 32.2
J2Y = pad_span("J2", 1)
PITCH = 3.5
WIRE_Z0 = OZ + 2.6               # slot bottom: wire entry is 3.1..4.8 above board bottom (side render)
SLOT_J1 = (J1Y[0] - PITCH / 2 - 0.2, J1Y[1] + PITCH / 2 - 0.1)    # y range
SLOT_J2 = (J2Y[0] - PITCH / 2 - 0.2, J2Y[1] + PITCH / 2 - 0.1)
J3 = FP["J3"]["pos"]                                             # (44.35, 10.70), receptacle on top
USB_ZC = OZ + (0.74 + 4.85) / 2                                  # receptacle z 0.74..4.85 (STEP)
USB_W, USB_H, USB_R = 12.8, 7.0, 1.5                             # ANTAGET plug overmold 12.4 x 6.5 + margin
LED = FP["D8"]["pos"]                                            # (24.0, 19.8), top 2.7 above board bottom
LED_TOP = OZ + 2.7
SW = {"RST (SW2)": FP["SW2"]["pos"], "BOOT (SW1)": FP["SW1"]["pos"]}
SW_TOP = OZ + 3.54
SUPPORT_PINS = [(2.5, 2.5), (2.5, 15.0), (12.0, 27.0), (24.0, 10.0), (46.2, 18.4)]   # bottom side is bare
STANDOFF_D, HOLE_D, NUT_AF, NUT_H = 5.0, 2.3, 4.0, 1.6
TUBE_OD, TUBE_BORE, BASE_OD, BASE_H, BASE_HOLE = 5.6, 4.2, 4.6, 1.5, 2.4
TIE_OUT, TIE_W, TIE_H = 5.0, 3.0, 1.6     # cable-tie block depth, tunnel size (2.5 mm ties)


def bottom():
    body = box(0, 0, 0, OUTER_L, OUTER_W, OH)
    body = body.cut(box(WALL, WALL, FLOOR, WALL + INNER_L, WALL + INNER_W, OH + 1))
    # rabbet: remove the outer RAB_T of the wall in the top RAB_H
    ring = box(-1, -1, OH - RAB_H, OUTER_L + 1, OUTER_W + 1, OH + 1).cut(
        box(RAB_T, RAB_T, OH - RAB_H - 1, OUTER_L - RAB_T, OUTER_W - RAB_T, OH + 2))
    body = body.cut(ring)
    top = OH + 1
    # wire slots (open top; the lid skirt closes the top 3 mm)
    body = body.cut(box(-1, Y(SLOT_J1[1]), WIRE_Z0, WALL + 0.5, Y(SLOT_J1[0]), top))
    body = body.cut(box(OUTER_L - WALL - 0.5, Y(SLOT_J2[1]), WIRE_Z0, OUTER_L + 1, Y(SLOT_J2[0]), top))
    # USB-C window, rounded rectangle in the east wall
    usb = (cq.Workplane("YZ").workplane(offset=OUTER_L - WALL - 0.5).center(Y(J3[1]), USB_ZC)
           .rect(USB_W, USB_H).extrude(WALL + 1).edges("|X").fillet(USB_R))
    body = body.cut(usb)
    # cable-tie blocks under the wire slots, tunnel along Y
    for (y0, y1), x_wall, sgn in ((SLOT_J1, 0.0, -1), (SLOT_J2, OUTER_L, 1)):
        blk = box(x_wall, Y(y1), 0, x_wall + sgn * TIE_OUT, Y(y0), WIRE_Z0)
        xc = x_wall + sgn * (TIE_OUT / 2 + 0.2)
        tun = box(xc - TIE_W / 2, Y(y1) - 1, WIRE_Z0 - 1.6 - TIE_H, xc + TIE_W / 2, Y(y0) + 1, WIRE_Z0 - 1.6)
        body = body.union(blk).cut(tun)
    # standoffs with M2 nut pocket from below
    for hx, hy in (H1, H2):
        cx, cy = X(hx), Y(hy)
        body = body.union(cyl(cx, cy, FLOOR - 0.01, OZ, STANDOFF_D))
        body = body.cut(cyl(cx, cy, -1, OZ + 1, HOLE_D))
        body = body.cut(cq.Workplane("XY").workplane(offset=-0.01).center(cx, cy)
                        .polygon(6, (NUT_AF + 0.3) * 2 / 3 ** 0.5).extrude(NUT_H + 0.2 + 0.01))
    for px, py in SUPPORT_PINS:
        body = body.union(cyl(X(px), Y(py), FLOOR - 0.01, OZ, 3.0))
    return body


def lid_in_place():
    """Lid in assembled position (case coordinates)."""
    roof = box(0, 0, OH, OUTER_L, OUTER_W, OH + WALL)
    skirt = box(0, 0, OH - RAB_H + SKIRT_GAP, OUTER_L, OUTER_W, OH + 0.01).cut(
        box(SKIRT_T, SKIRT_T, OH - RAB_H, OUTER_L - SKIRT_T, OUTER_W - SKIRT_T, OH + 1))
    lid = roof.union(skirt)
    interior = box(WALL + 0.01, WALL + 0.01, OZ, WALL + INNER_L - 0.01, WALL + INNER_W - 0.01, OH + 0.01)
    # screw tubes at H1/H2: base presses on the board top, head sits on the base
    for hx, hy in (H1, H2):
        cx, cy = X(hx), Y(hy)
        t = cyl(cx, cy, BTOP, BTOP + BASE_H + 0.01, BASE_OD).union(
            cyl(cx, cy, BTOP + BASE_H, OH + 0.01, TUBE_OD)).intersect(interior)
        lid = lid.union(t)
        lid = lid.cut(cyl(cx, cy, BTOP - 1, OH + WALL + 1, BASE_HOLE))
        lid = lid.cut(cyl(cx, cy, BTOP + BASE_H, OH + WALL + 1, TUBE_BORE))
    # LED light tube (1.75 mm clear filament fits as a light pipe), stops 1.7 mm above the LED
    lx, ly = X(LED[0]), Y(LED[1])
    lid = lid.union(cyl(lx, ly, LED_TOP + 1.7, OH + 0.01, 4.0)).cut(cyl(lx, ly, LED_TOP, OH + WALL + 1, 2.2))
    # BOOT/RST poke tubes (paper clip / SIM tool), stop 0.8 mm above the button
    for sx, sy in SW.values():
        cx, cy = X(sx), Y(sy)
        lid = lid.union(cyl(cx, cy, SW_TOP + 0.8, OH + 0.01, 3.6)).cut(cyl(cx, cy, SW_TOP, OH + WALL + 1, 1.6))
    return lid


def board_in_case():
    # STEP origin = board top-left, y negative (= -KiCad y), z=0 board bottom
    return BOARD.translate((X(0), Y(0), OZ))


def interference(a, b):
    try:
        return round(a.intersect(b).val().Volume(), 3)
    except Exception:
        return 0.0


def main():
    b = bottom()
    l = lid_in_place()
    pcb = board_in_case()
    # print orientation of the lid: flip around X, roof on the bed
    l_print = l.rotate((0, 0, 0), (1, 0, 0), 180)
    bb = l_print.val().BoundingBox()
    l_print = l_print.translate((-bb.xmin, -bb.ymin, -bb.zmin))

    for part, n in ((b, "bottom"), (l_print, "lid")):
        cq.exporters.export(part, str(OUT / f"{NAME}-{n}.step"))
        cq.exporters.export(part, str(OUT / f"{NAME}-{n}.stl"), tolerance=0.02, angularTolerance=0.15)
    asm = cq.Assembly(name=NAME)
    asm.add(b, name="bottom", color=cq.Color(0.22, 0.24, 0.27))
    asm.add(l, name="lid", color=cq.Color(0.85, 0.86, 0.88))
    asm.save(str(OUT / f"{NAME}-assembly.step"))
    cq.exporters.export(b.union(l), str(OUT / f"{NAME}-assembly.stl"), tolerance=0.02, angularTolerance=0.15)
    # render helpers (not part of the deliverable)
    tmp = Path("/tmp/dongle-case"); tmp.mkdir(exist_ok=True)
    cq.exporters.export(l, str(tmp / "lid-in-place.stl"), tolerance=0.02, angularTolerance=0.15)

    # collision check against the board STEP (all parts, incl. THT pins)
    sol = pcb.solids().vals()
    hits = {}
    bbx, lbx = b.val().BoundingBox(), l.val().BoundingBox()
    for i, s in enumerate(sol):
        sb = s.BoundingBox()
        for nm, part, pb in (("bottom", b, bbx), ("lid", l, lbx)):
            v = interference(part, cq.Workplane().add(s))
            if v > 0.001:
                hits.setdefault(nm, []).append(dict(solid=i, vol_mm3=v, bbox=[round(sb.xmin, 2), round(sb.ymin, 2),
                                                                                round(sb.zmin, 2), round(sb.xmax, 2),
                                                                                round(sb.ymax, 2), round(sb.zmax, 2)]))
    bbb = b.val().BoundingBox()
    dims = dict(
        source="scripts/make_case.py (CadQuery), board data from vita-sauna-dongle.kicad_pcb + 3d/vita-sauna-dongle.step",
        board_mm=[BL, BW, BT],
        board_physical_extent_kicad_mm=dict(x=[round(PHYS_X0, 2), round(PHYS_X1, 2)], y=[round(PHYS_Y0, 2), round(PHYS_Y1, 2)],
                                            pins_below=round(PINS_BELOW, 2), tallest_above_board_bottom=round(TALLEST, 2)),
        inner_mm=[INNER_L, INNER_W, round(OH - FLOOR, 2)],
        outer_box_mm=[OUTER_L, OUTER_W, TOTAL_H],
        outer_with_tie_blocks_mm=[round(bbb.xlen, 2), round(bbb.ylen, 2), TOTAL_H],
        bottom_height_mm=OH, lid_mm=[OUTER_L, OUTER_W, WALL + RAB_H - SKIRT_GAP],
        wall=WALL, floor=FLOOR, fit=FIT, rabbet=[RAB_H, RAB_T], lid_skirt=SKIRT_T,
        board_bottom_z=OZ, board_top_z=BTOP, board_origin_in_case_mm=[X(0), Y(0), OZ],
        screws="2 x M2x8 (DIN 912/ISO 7380) + 2 x M2 nut, lid tube -> board H1/H2 -> standoff -> nut pocket under the floor",
        openings=dict(
            west_J1_slot=dict(kicad_y=[round(v, 2) for v in SLOT_J1], z_from=WIRE_Z0, z_to_under_lid=OH - RAB_H + SKIRT_GAP),
            east_J2_slot=dict(kicad_y=[round(v, 2) for v in SLOT_J2], z_from=WIRE_Z0, z_to_under_lid=OH - RAB_H + SKIRT_GAP),
            east_usb_c=dict(center_kicad_y=J3[1], center_z=round(USB_ZC, 2), w=USB_W, h=USB_H, r=USB_R),
            led_light_tube=dict(kicad=LED, hole_d=2.2, tube_od=4.0, tube_bottom_z=round(LED_TOP + 1.7, 2)),
            poke_holes={k: dict(kicad=v, hole_d=1.6, tube_od=3.6, tube_bottom_z=round(SW_TOP + 0.8, 2)) for k, v in SW.items()},
            cable_tie_tunnels=dict(w=TIE_W, h=TIE_H, block_out=TIE_OUT, note="2.5 mm cable ties")),
        antenna="module antenna at board north edge (keepout x 15.4..32.6, y -0.5..5.65): only 2 mm PETG/PLA wall + 2 mm roof; nearest screw/nut H2 at x 45.4",
        collisions_with_board_step=hits,
    )
    (OUT / "dimensions.json").write_text(json.dumps(dims, indent=1, ensure_ascii=False))
    print("outer", dims["outer_box_mm"], "with tie blocks", dims["outer_with_tie_blocks_mm"])
    print("collisions", json.dumps(hits))


if __name__ == "__main__":
    main()
