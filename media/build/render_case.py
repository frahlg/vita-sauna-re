#!/usr/bin/env python3
"""Sprickvy av låda + kort (pyrender/EGL). Skriver PNG-sekvens.
Användning: render_case.py BOARD.glb OUTDIR [frames] [mode]
mode: explode (låda öppnas, kortet lyfts) | orbit (ihopmonterad, kameran snurrar)
"""
import os, sys, math
os.environ.setdefault("PYOPENGL_PLATFORM", "egl")
import numpy as np
np.infty = np.inf  # pyrender 0.1.45 + numpy 2
import trimesh, pyrender
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN = os.environ.get("DESIGN", "controller")
CASE = os.path.join(HERE, "..", "..", "hardware", DESIGN, "case")
PFX = "vita-sauna-controller" if DESIGN == "controller" else "vita-sauna-adapter"
glb, out = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 96
MODE = sys.argv[4] if len(sys.argv) > 4 else "explode"
W, H = 1920, 1080
os.makedirs(out, exist_ok=True)

def mat(rgba, metal=0.0, rough=0.6):
    return pyrender.MetallicRoughnessMaterial(baseColorFactor=rgba, metallicFactor=metal, roughnessFactor=rough)

bottom = trimesh.load(os.path.join(CASE, PFX + "-case-bottom.stl"))
lid = trimesh.load(os.path.join(CASE, PFX + "-case-lid.stl"))
# Locket skrivs som bricka; vänd det och lägg det överst (som i assembly-STL:en).
lid.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
lb = lid.bounds
LZ = 19.6 if DESIGN == 'controller' else 21.7
lid.apply_translation([-2.2 - lb[0][0], -2.2 - lb[0][1], LZ - lb[0][2]])

# Kortet: GLB i meter, Y upp -> mm, Z upp.
scene_b = trimesh.load(glb)
board_parts = []
M = np.array([[1000, 0, 0, 0], [0, 0, -1000, 0], [0, 1000, 0, 0], [0, 0, 0, 1]], float)
for name, geom in scene_b.geometry.items():
    for node in scene_b.graph.geometry_nodes.get(name, []):
        T, _ = scene_b.graph[node]
        g = geom.copy(); g.apply_transform(M @ T); board_parts.append(g)
allb = trimesh.util.concatenate([trimesh.Trimesh(g.vertices, g.faces) for g in board_parts])
bb = allb.bounds
# kortets underkant (kopparskiva) z=0 i GLB -> 7.0 mm i lådan
shift = np.array([2.2 - bb[0][0], 2.2 - bb[0][1], 7.0])
for g in board_parts: g.apply_translation(shift)
# Lådans CAD använder KiCad-y rakt av (spegelvänt mot verkligheten). Vi visar det fysiska kortet:
# vänt 180° så att J3 hamnar mot öronen, som i case/README.md.
R = trimesh.transformations.rotation_matrix(math.pi, [0, 0, 1], point=[37.2, 27.2, 0])
if DESIGN != 'controller':
    for g in board_parts: g.apply_transform(R)

center = np.array([45.2, 33.2, 12.0]) if DESIGN == 'controller' else np.array([37.2, 22.0, 14.0])

def look_at(eye, target, up=(0, 0, 1)):
    f = target - eye; f /= np.linalg.norm(f)
    s = np.cross(f, up); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4); m[:3, 0] = s; m[:3, 1] = u; m[:3, 2] = -f; m[:3, 3] = eye
    return m

r = pyrender.OffscreenRenderer(W, H)
ease = lambda t: 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, t)))
for i in range(N):
    t = i / max(1, N - 1)
    if MODE == "explode":
        e = ease(t * 1.25)
        lid_dz, board_dz = 60 * e, 28 * e
        az = math.radians(-60 + 25 * t); el = math.radians(28)
        dist = 190 if DESIGN == 'controller' else 175
    elif MODE == "seat":
        lid_dz, board_dz = 60, 30 * (1 - ease(t * 1.1))
        az = math.radians(-60 + 25 * t); el = math.radians(28)
        dist = 190 if DESIGN == 'controller' else 175
    else:
        lid_dz = board_dz = 0
        az = math.radians(-90 + 360 * t); el = math.radians(30); dist = 170 if DESIGN == 'controller' else 150
    sc = pyrender.Scene(bg_color=[0.13, 0.15, 0.18, 1.0], ambient_light=[0.35, 0.35, 0.38])
    sc.add(pyrender.Mesh.from_trimesh(bottom, smooth=False, material=mat([0.22, 0.24, 0.27, 1.0])))
    T = np.eye(4); T[2, 3] = lid_dz
    sc.add(pyrender.Mesh.from_trimesh(lid, smooth=False, material=mat([0.85, 0.86, 0.88, 1.0])), pose=T)
    Tb = np.eye(4); Tb[2, 3] = board_dz
    for g in board_parts:
        col = None
        try:
            mm = g.visual.material
            col = getattr(mm, "baseColorFactor", None)
            if col is not None: col = np.array(col, float) / (255.0 if np.max(col) > 1 else 1.0)
        except Exception: pass
        if col is None: col = [0.6, 0.6, 0.6, 1]
        sc.add(pyrender.Mesh.from_trimesh(trimesh.Trimesh(g.vertices, g.faces, process=False), smooth=False, material=mat(list(col))), pose=Tb)
    tgt = center + np.array([0, 0, (lid_dz + board_dz) * 0.35])
    eye = tgt + dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    cam = pyrender.PerspectiveCamera(yfov=math.radians(35), aspectRatio=W / H)
    cp = look_at(eye, tgt)
    sc.add(cam, pose=cp)
    sc.add(pyrender.DirectionalLight(color=np.ones(3), intensity=3.5), pose=cp)
    sc.add(pyrender.DirectionalLight(color=np.ones(3), intensity=2.0), pose=look_at(center + np.array([60, -80, 120]), center))
    col, _ = r.render(sc)
    Image.fromarray(col).save(os.path.join(out, f"f{i:04d}.png"))
print("ok", N)
