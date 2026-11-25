#!/usr/bin/env python3
"""Renders of the dongle case (+ board) with pyrender/EGL. Idea taken from media/build/render_case.py.
Run (system python, has trimesh + pyrender):
  kicad-cli pcb export glb --subst-models --include-pads \
      --include-silkscreen --include-soldermask -o /tmp/dongle-case/board.glb vita-sauna-dongle.kicad_pcb
  /home/box/cqvenv/bin/python scripts/make_case.py      # writes case/*.stl and /tmp/dongle-case/lid-in-place.stl
  python3 scripts/render_case.py [/tmp/dongle-case/board.glb] [outdir]
"""
import json, math, os, sys
os.environ.setdefault("PYOPENGL_PLATFORM", "egl")
import numpy as np
np.infty = np.inf  # pyrender 0.1.45 + numpy 2
import trimesh, pyrender
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASE = os.path.join(ROOT, "case")
NAME = "vita-sauna-dongle-case"
GLB = sys.argv[1] if len(sys.argv) > 1 else "/tmp/dongle-case/board.glb"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "renders")
EXTRA = "/tmp/dongle-case/check"            # extra views for review only
os.makedirs(OUT, exist_ok=True); os.makedirs(EXTRA, exist_ok=True)
W, H = 1600, 1100
D = json.load(open(os.path.join(CASE, "dimensions.json")))
OL, OW, TH = D["outer_box_mm"]
BX, BY, BZ = D["board_origin_in_case_mm"]

DARK = [0.22, 0.24, 0.27, 1.0]
LIGHT = [0.52, 0.55, 0.60, 1.0]


def mat(rgba, metal=0.0, rough=0.65):
    return pyrender.MetallicRoughnessMaterial(baseColorFactor=rgba, metallicFactor=metal, roughnessFactor=rough,
                                              alphaMode="BLEND" if rgba[3] < 1 else "OPAQUE")


bottom = trimesh.load(os.path.join(CASE, NAME + "-bottom.stl"))
lid_print = trimesh.load(os.path.join(CASE, NAME + "-lid.stl"))
lid = trimesh.load("/tmp/dongle-case/lid-in-place.stl")

# board: GLB in metres, Y up, z = KiCad y (down) -> case mm: X = BX + x, Y = BY - z, Z = BZ + y
M = np.array([[1000, 0, 0, BX], [0, 0, -1000, BY], [0, 1000, 0, BZ], [0, 0, 0, 1]], float)
scene_b = trimesh.load(GLB)
board = []
for name, geom in scene_b.geometry.items():
    for node in scene_b.graph.geometry_nodes.get(name, []):
        T, _ = scene_b.graph[node]
        g = geom.copy(); g.apply_transform(M @ T)
        col = [0.6, 0.6, 0.6, 1.0]
        try:
            c = getattr(g.visual.material, "baseColorFactor", None)
            if c is not None:
                c = np.array(c, float); col = list(c / (255.0 if c.max() > 1 else 1.0))
        except Exception:
            pass
        board.append((trimesh.Trimesh(g.vertices, g.faces, process=False), col))
allb = trimesh.util.concatenate([m for m, _ in board])
print("board bounds in case", np.round(allb.bounds, 2))

# (collision check is done in make_case.py with the board STEP: dimensions.json collisions_with_board_step)


def look_at(eye, target, up=(0, 0, 1)):
    f = np.asarray(target, float) - eye; f /= np.linalg.norm(f)
    s = np.cross(f, up); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4); m[:3, 0] = s; m[:3, 1] = u; m[:3, 2] = -f; m[:3, 3] = eye
    return m


R = pyrender.OffscreenRenderer(W, H)


def render(items, fname, az, el, dist, target=None, fov=30, dirs=(OUT,)):
    sc = pyrender.Scene(bg_color=[0.13, 0.15, 0.18, 1.0], ambient_light=[0.35, 0.35, 0.38])
    pts = []
    for mesh, col, T in items:
        sc.add(pyrender.Mesh.from_trimesh(mesh, smooth=False, material=mat(col)), pose=T)
        pts.append(trimesh.transform_points(mesh.bounds, T))
    pts = np.vstack(pts)
    tgt = np.asarray(target if target is not None else pts.mean(axis=0), float)
    az, el = math.radians(az), math.radians(el)
    eye = tgt + dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    cp = look_at(eye, tgt, up=(0, 1, 0) if abs(el) > math.radians(89) else (0, 0, 1))
    sc.add(pyrender.PerspectiveCamera(yfov=math.radians(fov), aspectRatio=W / H), pose=cp)
    sc.add(pyrender.DirectionalLight(color=np.ones(3), intensity=2.2), pose=cp)
    sc.add(pyrender.DirectionalLight(color=np.ones(3), intensity=2.0),
           pose=look_at(tgt + np.array([40, -60, 90]), tgt))
    sc.add(pyrender.DirectionalLight(color=np.ones(3), intensity=1.2),
           pose=look_at(tgt + np.array([-60, 50, 40]), tgt))
    col, _ = R.render(sc, flags=pyrender.RenderFlags.RGBA)
    for d in dirs:
        Image.fromarray(col[:, :, :3]).save(os.path.join(d, fname))
    print("wrote", fname)


I = np.eye(4)


def up(dz):
    T = np.eye(4); T[2, 3] = dz; return T


B = [(m, c, I) for m, c in board]
C = np.array([OL / 2, OW / 2, TH / 2])

# --- deliverables
render([(bottom, DARK, I), (lid, LIGHT, I)], "case-assembly.png", -58, 30, 150, C)
lp = lid_print.copy(); lp.apply_translation([OL + 22 - lp.bounds[0][0], -lp.bounds[0][1], 0])
render([(bottom, DARK, I), (lp, LIGHT, I)], "case-parts.png", -75, 58, 185, [OL + 10, OW / 2, 5])
render([(bottom, DARK, I)] + B, "case-with-board.png", -62, 42, 140, C)
render([(bottom, DARK, I), (lid, LIGHT, I)] + B, "case-with-board-lid.png", -25, 25, 150, C)

# steg 11: pigtail housings (VHR-4N dummy boxes from make_case.py) plugged in from outside
HSGC = [0.93, 0.92, 0.86, 1.0]
HS = [(trimesh.load("/tmp/dongle-case/housing-%s.stl" % r), HSGC, I) for r in ("J1", "J2")
      if os.path.exists("/tmp/dongle-case/housing-%s.stl" % r)]
if HS:
    render([(bottom, DARK, I), (lid, LIGHT, I)] + B + HS, "case-mated.png", -50, 28, 175, C)
render([(bottom, DARK, I)] + B, "case-connector.png", 200, 22, 95, [0, OW / 2, BZ + 4])

# --- review views (not delivered)
X = [EXTRA]
render([(bottom, DARK, I), (lid, LIGHT, I)] + B, "closed-east.png", 0, 12, 120, C, dirs=X)
render([(bottom, DARK, I), (lid, LIGHT, I)] + B, "closed-west.png", 180, 12, 120, C, dirs=X)
render([(bottom, DARK, I), (lid, LIGHT, I)], "closed-top.png", -90, 90, 120, C, dirs=X)
render([(bottom, DARK, I), (lid, [0.52, 0.55, 0.60, 0.35], I)] + B, "closed-xray-top.png", -90, 90, 120, C, dirs=X)
render([(bottom, DARK, I), (lid, LIGHT, up(25))] + B, "exploded.png", -60, 30, 170, C + [0, 0, 10], dirs=X)
render([(bottom, DARK, I)], "bottom-underside.png", -60, -45, 140, C, dirs=X)
render([(bottom, DARK, I)] + B, "with-board-south.png", -90, 8, 120, C, dirs=X)
render([(bottom, DARK, I)] + B, "with-board-north.png", 90, 8, 120, C, dirs=X)
