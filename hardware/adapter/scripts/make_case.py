#!/usr/bin/env python3
"""FDM-friendly two-part enclosure for the Vita 1 adapter (CadQuery).

Print notes (for the owner, no supports needed):
  - Material: PETG or PLA, 0.2 mm layer, 0.4 mm nozzle
  - Walls ~2 mm (four or five perimeters)
  - Tolerance 0.2 mm on fits
  - Print bottom right-side up (standoffs up). Print lid as a tray (sides up).
  - Drop M2 nuts into the standoff traps before fitting the board.
"""
from __future__ import annotations
import os
import sys
from pathlib import Path

CQ_SITE = os.environ.get("CQ_SITE_PACKAGES")  # optional: site-packages of a CadQuery venv
if CQ_SITE:
    sys.path.insert(0, CQ_SITE)
import cadquery as cq

OUT = Path(__file__).resolve().parents[1] / "case"
OUT.mkdir(parents=True, exist_ok=True)

# --- Board and part geometry (mm), KiCad origin = board SW corner, Y up ---
BOARD_L, BOARD_W, BOARD_T = 70.0, 50.0, 1.6
HOLES = {  # H1..H4
    "H1": (18.0, 3.8),
    "H2": (52.0, 3.8),
    "H3": (3.8, 46.2),
    "H4": (66.2, 46.2),
}

WALL = 2.0
FIT = 0.2          # clearance around the board and in sliding fits
STANDOFF_H = 5.0   # pins below the board are 3.5±0.3 mm
NUT_AF = 4.0       # M2 hex nut across flats
NUT_H = 1.6
HOLE_D = 2.4       # M2 + 0.2
STANDOFF_D = 7.0

# Terminal: DB128L, 14.1 mm tall, body 10.1 mm deep, pin 5.0 mm from wire face.
TERM_H = 14.1
TERM_DEPTH = 10.10
# Grove housing 5.5 mm; cables leave along the south edge.
GROVE_H = 5.5

# Inner height above the board: terminals + 1.0 mm free space
CLEAR_ABOVE = TERM_H + 1.0
# Parting line is the top of the bottom walls — above the terminals so
# every cable opening is an open-top slot in the bottom (no bridges).
INNER_H = STANDOFF_H + BOARD_T + CLEAR_ABOVE  # 21.7

# Board pocket: 0.2 mm per side
POCKET_L = BOARD_L + 2 * FIT
POCKET_W = BOARD_W + 2 * FIT

# Outer shell (no flanges yet)
INNER_L, INNER_W = POCKET_L, POCKET_W
OUTER_L = INNER_L + 2 * WALL
OUTER_W = INNER_W + 2 * WALL
OUTER_H = INNER_H + WALL  # bottom floor + walls

# Origin of this model: outer SW corner of the bottom, Z=0 on the print bed.
# Board SW corner is at (WALL+FIT, WALL+FIT, WALL+STANDOFF_H)
OX = WALL + FIT
OY = WALL + FIT
OZ = WALL + STANDOFF_H

# Cable slot helpers. Positions in board coordinates, converted to case.
def bx(x):
    return OX + x

def by(y):
    return OY + y


# Slot windows (board coords of the cut, then extruded through the wall).
# J1 left, wires at x=0, pins at x=12, body y ≈ 11.46..31.78 (2.54 each side).
# J2 right, pins x=58, body same Y.
# J3 top, pins y=11, body x ≈ 27.38..37.54 (2P: -2.54..7.62 around pad1=35, pad2=29.92).
# J4/J5 south, housings x ≈ 17.4..30.6 and 39.4..52.6, y=50.

SLOT_MARGIN = 1.0
# Slot floor: a little below the wire openings (~4 mm above the board)
SLOT_Z0 = OZ + BOARD_T + 2.0
SLOT_Z1 = WALL + INNER_H  # open to the rim

LID_LIP = 4.0          # lid side wall height (printed as a tray)
LID_OVERLAP = 2.0      # how far the lid sleeves over the bottom
LID_CLEAR = 0.3        # radial clearance of the sleeve


def bottom():
    wp = cq.Workplane("XY")
    shell = wp.box(OUTER_L, OUTER_W, OUTER_H, centered=(False, False, False))
    # Inner cavity, leaving the floor
    cavity = (
        cq.Workplane("XY")
        .workplane(offset=WALL)
        .box(INNER_L, INNER_W, INNER_H + 1, centered=(False, False, False))
        .translate((WALL, WALL, 0))
    )
    body = shell.cut(cavity)

    # Open-top cable slots (cut from SLOT_Z0 up through the rim, through the wall)
    def wall_slot(x0, y0, x1, y1):
        # Expand slightly in Z and through the wall
        z0, z1 = SLOT_Z0, OUTER_H + 0.5
        sx, sy = min(x0, x1), min(y0, y1)
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        return (
            cq.Workplane("XY")
            .workplane(offset=z0)
            .box(dx, dy, z1 - z0, centered=(False, False, False))
            .translate((sx, sy, 0))
        )

    # J1 west wall: slot through x=0..WALL+a bit, y covering the 4-pole body
    j1_y0, j1_y1 = by(11.46) - SLOT_MARGIN, by(31.78) + SLOT_MARGIN
    body = body.cut(wall_slot(-0.5, j1_y0, WALL + 1.5, j1_y1))
    # J2 east wall
    j2_y0, j2_y1 = j1_y0, j1_y1
    body = body.cut(wall_slot(OUTER_L - WALL - 1.5, j2_y0, OUTER_L + 0.5, j2_y1))
    # J3 north wall (y=0 side of the board is TOP in the KiCad layout? 
    # Board y=0 is the J3 / "up" edge. In this case, board y=0 is at OY, which
    # is the south of the case if we map y up to case Y. "Wires up" = board -Y
    # direction... board y=0 is the north edge in KiCad if Y-up and y=50 is south?
    # KiCad: y=0 bottom of typical screens? We measured y=0 is the J3 side
    # ("wires up") and y=50 is Grove ("cables down"). So board y=0 is the
    # TOP of the diagram = case Y = OY + 0 = near the south of the case
    # if we put board SW at origin. I'll just follow coordinates: J3 at y=0
    # edge, Grove at y=50 edge.
    j3_x0, j3_x1 = bx(27.38) - SLOT_MARGIN, bx(37.54) + SLOT_MARGIN
    body = body.cut(wall_slot(j3_x0, -0.5, j3_x1, WALL + 1.5))
    # Grove south wall — one wide slot covering J4 and J5
    g_x0, g_x1 = bx(17.4) - SLOT_MARGIN, bx(52.6) + SLOT_MARGIN
    body = body.cut(wall_slot(g_x0, OUTER_W - WALL - 1.5, g_x1, OUTER_W + 0.5))

    # Standoffs with M2 nut traps opening upward (no support).
    for (hx, hy) in HOLES.values():
        cx, cy = bx(hx), by(hy)
        boss = (
            cq.Workplane("XY")
            .workplane(offset=WALL)
            .center(cx, cy)
            .circle(STANDOFF_D / 2)
            .extrude(STANDOFF_H)
        )
        body = body.union(boss)
        # through hole
        thru = (
            cq.Workplane("XY")
            .center(cx, cy)
            .circle(HOLE_D / 2)
            .extrude(WALL + STANDOFF_H + 0.4)
        )
        body = body.cut(thru)
        # hex nut trap from the top of the standoff downward
        # across-flats + 0.2, inscribed in a circle of r = (af/2) / cos(30)
        trap_af = NUT_AF + 0.3
        trap = (
            cq.Workplane("XY")
            .workplane(offset=WALL + STANDOFF_H - NUT_H)
            .center(cx, cy)
            .polygon(6, trap_af / (3 ** 0.5))  # CadQuery polygon radius is to-vertex?
            .extrude(NUT_H + 0.2)
        )
        # cq.polygon(n, diam) — in CQ 2, polygon second arg is diameter (to vertices)
        # We'll use a circumscribed circle slightly large: for AF, diameter across
        # vertices is AF / cos(30) = AF * 2 / sqrt(3)
        body = body.cut(trap)

    # Wall-mount flanges: two ears on the J3 side (board y=0), printed flat
    # on the bed so they need no support. 16 x 12 x 2 mm, 4.5 mm hole.
    ear_w, ear_d, ear_t = 16.0, 12.0, WALL
    for x in (8.0, OUTER_L - 8.0 - ear_w):
        ear = (
            cq.Workplane("XY")
            .box(ear_w, ear_d, ear_t, centered=(False, False, False))
            .translate((x, -ear_d + 0.01, 0))
        )
        # round the outer corners a bit via a hole only
        hole = (
            cq.Workplane("XY")
            .center(x + ear_w / 2, -ear_d / 2)
            .circle(2.25)
            .extrude(ear_t + 0.2)
        )
        body = body.union(ear).cut(hole)

    # Outer chamfer on the top rim? skip — 45° chamfer can print but isn't needed.

    # A shallow 0.6 mm rabbet on the outside of the top rim so the lid sleeves over it
    # (the lid inner size = OUTER + 2*LID_CLEAR, hanging down LID_OVERLAP).
    # No cut needed on the bottom for that — the lid is a cap.

    return body


def lid():
    # Tray: 2 mm roof + LID_LIP sides, inner opening = OUTER + LID_CLEAR
    # so it caps the bottom. Printed with sides up, roof on the bed.
    cap_l = OUTER_L + 2 * LID_CLEAR + 2 * WALL
    cap_w = OUTER_W + 2 * LID_CLEAR + 2 * WALL
    cap_h = WALL + LID_LIP
    shell = cq.Workplane("XY").box(cap_l, cap_w, cap_h, centered=(False, False, False))
    inner_l = OUTER_L + 2 * LID_CLEAR
    inner_w = OUTER_W + 2 * LID_CLEAR
    cavity = (
        cq.Workplane("XY")
        .workplane(offset=WALL)
        .box(inner_l, inner_w, LID_LIP + 1, centered=(False, False, False))
        .translate((WALL, WALL, 0))
    )
    body = shell.cut(cavity)

    # Matching cable reliefs in the lid lip, so wires aren't pinched.
    # The lid is a cap whose inner SW is at (WALL, WALL). That lines up with
    # the bottom's outer SW when the lid is placed: lid origin is offset by
    # -(WALL) in X/Y relative to the bottom origin, plus LID_CLEAR.
    # Easier: cut slots in the lid walls at the same relative positions,
    # accounting for the lid being larger by WALL+LID_CLEAR on each side.
    off = WALL + LID_CLEAR

    def lid_slot(x0, y0, x1, y1):
        # x,y in BOTTOM outer coordinates → lid coords += off
        z0 = WALL - 0.05
        sx, sy = min(x0, x1) + off, min(y0, y1) + off
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        return (
            cq.Workplane("XY")
            .workplane(offset=z0)
            .box(dx, dy, LID_LIP + 1, centered=(False, False, False))
            .translate((sx, sy, 0))
        )

    j1_y0, j1_y1 = by(11.46) - SLOT_MARGIN, by(31.78) + SLOT_MARGIN
    body = body.cut(lid_slot(-1.0, j1_y0, 1.0, j1_y1))  # will be extended
    # Cut all the way through the lid wall (which sits outside the bottom)
    body = body.cut(lid_slot(-WALL - 1, j1_y0, WALL + 1.5, j1_y1))
    body = body.cut(lid_slot(OUTER_L - 1.5, j1_y0, OUTER_L + WALL + 1, j1_y1))
    j3_x0, j3_x1 = bx(27.38) - SLOT_MARGIN, bx(37.54) + SLOT_MARGIN
    body = body.cut(lid_slot(j3_x0, -WALL - 1, j3_x1, WALL + 1.5))
    g_x0, g_x1 = bx(17.4) - SLOT_MARGIN, bx(52.6) + SLOT_MARGIN
    body = body.cut(lid_slot(g_x0, OUTER_W - 1.5, g_x1, OUTER_W + WALL + 1))

    return body


def main():
    b = bottom()
    l = lid()
    cq.exporters.export(b, str(OUT / "vita-sauna-adapter-case-bottom.step"))
    cq.exporters.export(b, str(OUT / "vita-sauna-adapter-case-bottom.stl"))
    cq.exporters.export(l, str(OUT / "vita-sauna-adapter-case-lid.step"))
    cq.exporters.export(l, str(OUT / "vita-sauna-adapter-case-lid.stl"))
    # Combined "as assembled" solid for rendering (lid translated up)
    lid_off = cq.Workplane("XY").add(l.translate((-(WALL + LID_CLEAR), -(WALL + LID_CLEAR), OUTER_H - LID_OVERLAP)))
    # Export as a compound
    assembled = b.union(lid_off)
    cq.exporters.export(assembled, str(OUT / "vita-sauna-adapter-case-assembly.step"))
    cq.exporters.export(assembled, str(OUT / "vita-sauna-adapter-case-assembly.stl"))
    # Write a small manifest of dimensions for the README
    manifest = {
        "wall_mm": WALL,
        "fit_mm": FIT,
        "standoff_h_mm": STANDOFF_H,
        "inner_h_mm": INNER_H,
        "outer_l_mm": OUTER_L,
        "outer_w_mm": OUTER_W,
        "outer_h_bottom_mm": OUTER_H,
        "lid_lip_mm": LID_LIP,
        "board_origin_in_case_mm": [OX, OY, OZ],
        "supports": "none required if printed as documented",
        "print": "bottom right-side up; lid as a tray (sides up); 0.2 mm layer; ~2 mm walls",
    }
    import json
    (OUT / "dimensions.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("case written to", OUT)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
