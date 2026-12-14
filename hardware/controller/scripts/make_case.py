#!/usr/bin/env python3
"""FDM two-part enclosure for the Vita sauna controller (CadQuery 2.8, needs CadQuery).

Print (no supports): PETG/PLA, 0.4 mm nozzle, 0.2 mm layers, ~2 mm walls, 0.2 mm fit clearance.
  bottom: open side up (standoffs up), wall ears flat on the bed
  lid:    roof on the bed, sleeve up
Every cable opening is an open-top slot in the bottom wall; the lid sleeve closes the top 4 mm.
The antenna and IR windows are plastic: the wall/roof is thinned to 1.0 mm from the inside
(antenna) or opened (IR receiver: 10 mm roof hole over the top-view dome plus a side window), never metal.
"""
from __future__ import annotations
import json, os, sys
from pathlib import Path

CQ_SITE = os.environ.get("CQ_SITE_PACKAGES")  # optional: site-packages of a CadQuery venv
if CQ_SITE:
    sys.path.insert(0, CQ_SITE)
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "case"
OUT.mkdir(exist_ok=True)
NAME = "vita-sauna-controller-case"

# Board (KiCad coordinates: x right, y down, origin top-left; y=0 is the antenna edge)
BL, BW, BT = 86.0, 62.0, 1.6
HOLES = [(3.5, 3.5), (82.5, 3.5), (3.5, 58.5), (82.5, 58.5)]
TALLEST = 14.0          # DB128L above the board top (measured from the board STEP)
PINS_BELOW = 3.5        # THT pins below the board bottom

WALL, FIT = 2.0, 0.2
STANDOFF_H, STANDOFF_D = 5.0, 7.0
HOLE_D, NUT_AF, NUT_H = 2.4, 4.0, 1.6
CLEAR_ABOVE = TALLEST + 1.0
INNER_L, INNER_W = BL + 2 * FIT, BW + 2 * FIT
INNER_H = STANDOFF_H + BT + CLEAR_ABOVE
OUTER_L, OUTER_W, OUTER_H = INNER_L + 2 * WALL, INNER_W + 2 * WALL, INNER_H + WALL
OX, OY, OZ = WALL + FIT, WALL + FIT, WALL + STANDOFF_H   # board bottom-left corner in case coords
BTOP = OZ + BT                                           # board top surface height
THIN = 1.0              # antenna window thickness
LID_LIP, LID_CLEAR = 4.0, 0.2


def X(x):               # board x -> case X
    return OX + x


def Y(y):               # board y (down) -> case Y (up); antenna edge is case north
    return OY + (BW - y)


def box(x0, y0, z0, x1, y1, z1):
    return (cq.Workplane("XY").box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), centered=False)
            .translate((min(x0, x1), min(y0, y1), min(z0, z1))))


# Openings, in board coordinates (x range or y range), measured from footprint courtyards
SLOTS_SOUTH = {          # board y = 62 edge (case south): J3, USB-C, J6+J7, J8
    "J3 12V AUX": (10.2, 22.2, BTOP + 1.0),
    "J4 USB-C": (25.5, 38.5, BTOP - 2.0),     # plug overmold ~12.4 x 6.5 mm, centred 1.6 mm above board
    "J6 SPK + J7 IR-LED": (43.4, 62.1, BTOP + 1.0),
    "J8 Grove": (64.9, 79.1, BTOP + 1.0),
}
SLOT_WEST = ("J1 PANEL", 28.2, 51.3, BTOP + 1.0)    # board y range
SLOT_EAST = ("J9 RGB + J2 AGGREGAT", 13.0, 51.8, BTOP + 1.0)   # one slot: J9 y 13.5..28.1, J2 y 29.7..50.9
IR_WIN = (7.5, 14.5, BTOP - 0.5)                    # side window in the north wall next to U7
IR_ROOF = (11.6, 4.6, 10.0)                         # U7 is a top-view receiver: dome centre, roof hole dia
ANT_WIN_X = (30.0, 56.0)                            # module antenna x 34..52 + 4 mm
LED = (79.0, 9.0)
BUTTONS = {"RESET": (61.5, 15.5), "BOOT": (61.5, 22.5)}


def bottom():
    body = box(0, 0, 0, OUTER_L, OUTER_W, OUTER_H)
    body = body.cut(box(WALL, WALL, WALL, WALL + INNER_L, WALL + INNER_W, OUTER_H + 1))
    top = OUTER_H + 0.5
    for x0, x1, z0 in SLOTS_SOUTH.values():
        body = body.cut(box(X(x0), -0.5, z0, X(x1), WALL + 0.5, top))
    _, y0, y1, z0 = SLOT_WEST
    body = body.cut(box(-0.5, Y(y1), z0, WALL + 0.5, Y(y0), top))
    _, y0, y1, z0 = SLOT_EAST
    body = body.cut(box(OUTER_L - WALL - 0.5, Y(y1), z0, OUTER_L + 0.5, Y(y0), top))
    x0, x1, z0 = IR_WIN
    body = body.cut(box(X(x0), OUTER_W - WALL - 0.5, z0, X(x1), OUTER_W + 0.5, top))
    # antenna: north wall thinned to THIN from the inside (vertical cut, prints without support)
    body = body.cut(box(X(ANT_WIN_X[0]), OUTER_W - WALL - 0.01, BTOP - 1.0, X(ANT_WIN_X[1]), OUTER_W - THIN, top))
    for hx, hy in HOLES:
        cx, cy = X(hx), Y(hy)
        body = body.union(cq.Workplane("XY").workplane(offset=WALL - 0.01).center(cx, cy)
                          .circle(STANDOFF_D / 2).extrude(STANDOFF_H + 0.01))
        body = body.cut(cq.Workplane("XY").center(cx, cy).circle(HOLE_D / 2).extrude(OZ + 0.5))
        body = body.cut(cq.Workplane("XY").workplane(offset=OZ - NUT_H).center(cx, cy)
                        .polygon(6, (NUT_AF + 0.3) * 2 / 3 ** 0.5).extrude(NUT_H + 0.5))
    # wall ears on the west and east sides, flat on the bed, 4.5 mm holes
    for x, sgn in ((0.0, -1), (OUTER_L, 1)):
        for yc in (10.0, OUTER_W - 10.0):
            ear = box(x, yc - 7, 0, x + sgn * 11, yc + 7, WALL)
            hole = cq.Workplane("XY").center(x + sgn * 6, yc).circle(2.25).extrude(WALL + 1)
            body = body.union(ear).cut(hole)
    return body


def lid():
    """Cap: roof on the bed, sleeve LID_LIP high over the bottom's rim. Built roof-down (z=0 roof)."""
    il, iw = OUTER_L + 2 * LID_CLEAR, OUTER_W + 2 * LID_CLEAR
    ol, ow = il + 2 * WALL, iw + 2 * WALL
    body = box(0, 0, 0, ol, ow, WALL + LID_LIP)
    body = body.cut(box(WALL, WALL, WALL, WALL + il, WALL + iw, WALL + LID_LIP + 1))
    # mapping: lid printed roof-down, so it is the case top mirrored in X when flipped on.
    # Lid coordinates of a case point (X, Y): (ol - (WALL + LID_CLEAR + X), WALL + LID_CLEAR + Y)
    def L(xc, yc):
        return ol - (WALL + LID_CLEAR + xc), WALL + LID_CLEAR + yc
    # antenna window: roof thinned to THIN from the inside over board y 0..9
    ax0, ay0 = L(X(ANT_WIN_X[0]), Y(9.0))
    ax1, ay1 = L(X(ANT_WIN_X[1]), OUTER_W)
    body = body.cut(box(ax0, ay0, THIN, ax1, ay1 - 0.01, WALL + 0.01))
    # status LED light hole and BOOT/RESET poke holes
    for (bx, by), d in [((IR_ROOF[0], IR_ROOF[1]), IR_ROOF[2]), (LED, 3.0)] + [(p, 2.6) for p in BUTTONS.values()]:
        lx, ly = L(X(bx), Y(by))
        body = body.cut(cq.Workplane("XY").center(lx, ly).circle(d / 2).extrude(WALL + 0.5).translate((0, 0, -0.2)))
    # labels engraved 0.4 mm into the outer (bed) face would need mirrored text; skipped on purpose
    return body, ol, ow


def main():
    b = bottom()
    l, ol, ow = lid()
    # assembled: flip lid onto the bottom
    lid_on = (l.rotate((0, 0, 0), (0, 1, 0), 180)
              .translate((ol - WALL - LID_CLEAR, -(WALL + LID_CLEAR), OUTER_H + WALL)))
    for part, n in ((b, "bottom"), (l, "lid")):
        cq.exporters.export(part, str(OUT / ("%s-%s.step" % (NAME, n))))
        cq.exporters.export(part, str(OUT / ("%s-%s.stl" % (NAME, n))), tolerance=0.05, angularTolerance=0.2)
    asm = b.union(lid_on)
    cq.exporters.export(asm, str(OUT / ("%s-assembly.step" % NAME)))
    cq.exporters.export(asm, str(OUT / ("%s-assembly.stl" % NAME)), tolerance=0.05, angularTolerance=0.2)
    lid_on_stl = Path("/tmp/%s-lid-in-place.stl" % NAME)
    cq.exporters.export(lid_on, str(lid_on_stl), tolerance=0.05, angularTolerance=0.2)
    # board placed in the case (board STEP has origin at board top-left, y negative, z=0 board bottom)
    brd = ROOT / "3d" / "vita-sauna-controller.step"
    if brd.exists():
        pcb = cq.importers.importStep(str(brd)).translate((OX, OY + BW, OZ))
        # render-only (45 MB with all part models), kept out of git
        cq.exporters.export(pcb, "/tmp/board-in-case.stl", tolerance=0.1, angularTolerance=0.3)
    bb = b.val().BoundingBox()
    dims = dict(outer_bottom_mm=[OUTER_L, OUTER_W, OUTER_H], with_ears_mm=[round(bb.xlen, 1), round(bb.ylen, 1)],
                lid_outer_mm=[ol, ow, WALL + LID_LIP], assembled_height_mm=OUTER_H + WALL,
                wall=WALL, fit=FIT, standoff=STANDOFF_H, board_origin_in_case_mm=[OX, OY, OZ],
                board_top_z=BTOP, antenna_window_thickness=THIN,
                slots=dict(south=SLOTS_SOUTH, west=SLOT_WEST, east=SLOT_EAST, ir=IR_WIN))
    (OUT / "dimensions.json").write_text(json.dumps(dims, indent=1, ensure_ascii=False))
    print(json.dumps(dims["outer_bottom_mm"]), dims["with_ears_mm"], dims["assembled_height_mm"])


if __name__ == "__main__":
    main()
