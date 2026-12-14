#!/usr/bin/env python3
"""FDM/KiCad 3D models for the adapter: JST PH SM4-TB and DORABO DB128L."""
import os
import sys
from pathlib import Path

CQ_SITE = os.environ.get("CQ_SITE_PACKAGES")  # optional: site-packages of a CadQuery venv
if CQ_SITE:
    sys.path.insert(0, CQ_SITE)
import cadquery as cq

OUT = Path(__file__).resolve().parents[1] / "3d"
OUT.mkdir(parents=True, exist_ok=True)


def jst_ph_sm4():
    # Footprint origin is the centroid of the 4 signal pads.
    # Pads at x=±1,±3, y=-2.85. Housing: x=±5.95, y=-1.6..4.4, h=5.5 (JST / JLC).
    body = (
        cq.Workplane("XY")
        .center(0, 1.4)
        .box(11.9, 6.0, 5.5, centered=(True, True, False))
    )
    # Cable opening on the -Y face (solder tails / cable exit)
    opening = (
        cq.Workplane("XY")
        .workplane(offset=1.0)
        .center(0, -1.6)
        .box(8.6, 2.2, 3.6, centered=(True, True, False))
    )
    body = body.cut(opening)
    # Polarization rib on +Y (board side / latch)
    rib = (
        cq.Workplane("XY")
        .workplane(offset=5.0)
        .center(0, 4.0)
        .box(2.0, 1.2, 0.5, centered=(True, True, False))
    )
    body = body.union(rib)
    # Signal solder tails (visual only)
    pins = cq.Workplane("XY")
    for x in (-3, -1, 1, 3):
        pins = (
            cq.Workplane("XY")
            .center(x, -2.85)
            .box(0.5, 2.8, 0.4, centered=(True, True, False))
        )
        body = body.union(pins)
    # Mounting tabs
    for x in (-5.35, 5.35):
        tab = (
            cq.Workplane("XY")
            .center(x, 2.9)
            .box(1.4, 3.0, 0.4, centered=(True, True, False))
        )
        body = body.union(tab)
    return body


def dorabo(n_poles):
    # Origin = pad 1. Pads along +X, pitch 5.08.
    # Wire face at local +Y = +5.0, back at Y = -5.1, height 14.1, ends ±2.54.
    pitch = 5.08
    last = (n_poles - 1) * pitch
    length = n_poles * pitch  # 2.54 + (n-1)*5.08 + 2.54
    depth = 10.10
    height = 14.10
    # Body centered in X on the pin row: from -2.54 to last+2.54
    mid_x = last / 2.0
    mid_y = (5.0 - 5.10) / 2.0  # -0.05, almost 0
    body = (
        cq.Workplane("XY")
        .center(mid_x, mid_y)
        .box(length, depth, height, centered=(True, True, False))
    )
    # Chamfer/fillet not required. Wire openings on +Y face, one per pole.
    for i in range(n_poles):
        x = i * pitch
        # opening as a pocket from the +Y face
        pocket = (
            cq.Workplane("XY")
            .workplane(offset=3.0)
            .center(x, 4.2)
            .box(3.4, 2.6, 6.0, centered=(True, True, False))
        )
        body = body.cut(pocket)
        # screw well from the top
        well = (
            cq.Workplane("XY")
            .workplane(offset=10.5)
            .center(x, -1.5)
            .circle(1.4)
            .extrude(4.0)
        )
        body = body.cut(well)
        # pin below the board
        pin = (
            cq.Workplane("XY")
            .center(x, 0)
            .box(1.0, 0.8, 3.7, centered=(True, True, False))
            .translate((0, 0, -3.5))
        )
        body = body.union(pin)
    return body


def export(shape, name):
    step = OUT / f"{name}.step"
    stl = OUT / f"{name}.stl"
    cq.exporters.export(shape, str(step))
    cq.exporters.export(shape, str(stl))
    print("wrote", step, stl)


def main():
    export(jst_ph_sm4(), "JST_PH_S4B-PH-SM4-TB")
    export(dorabo(4), "DB128L-5.08-4P")
    export(dorabo(2), "DB128L-5.08-2P")


if __name__ == "__main__":
    main()
