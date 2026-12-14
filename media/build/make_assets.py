#!/usr/bin/env python3
"""Renderar bildsekvenser till filmerna: kortet runt (kicad-cli), närbilder, låda i sprickvy (pyrender).
Användning: make_assets.py [--fast]
"""
import os, sys, subprocess, math, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ADP = os.path.normpath(os.path.join(HERE, "..", "..", "hardware", "controller"))
PCB = os.path.join(ADP, "vita-sauna-controller.kicad_pcb")
WORK = os.environ.get("SAUNA_WORK", os.path.join(os.path.normpath(os.path.join(HERE, "..", "..")), "media", "work"))
FAST = "--fast" in sys.argv
env = dict(os.environ, KICAD9_3DMODEL_DIR="/usr/share/kicad/3dmodels")

def kr(out, rot, zoom=1.0, pan=None, floor=not FAST, w=1920, h=1080):
    cmd = ["kicad-cli", "pcb", "render", f"--output={out}", f"--width={w}", f"--height={h}",
           "--background=opaque", "--perspective", "--zoom", str(zoom), "--rotate", " " + rot]
    if pan: cmd += ["--pan", " " + pan]
    if floor: cmd += ["--floor"]
    subprocess.run(cmd + [PCB], env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def seq(name, n, fn):
    d = os.path.join(WORK, "seq", name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(lambda i: fn(os.path.join(d, f"f{i:04d}.png"), i / max(1, n - 1)), range(n)))
    print("seq", name, n, flush=True)

N = 24 if FAST else 90
# 1) helt varv runt kortet
seq("spin", N, lambda o, t: kr(o, f"-55,0,{-30 + 360 * t:.2f}", 0.9))
# 2) långsam inzoomning snett ovanifrån
seq("zoom", N // 2, lambda o, t: kr(o, f"-48,0,{15 + 20 * t:.2f}", 0.8 + 0.6 * t))
seq("flyover", N // 2, lambda o, t: kr(o, f"{-30 - 25 * t:.2f},0,{-60 + 40 * t:.2f}", 1.05 + 0.25 * t, pan=f"{-3 + 6 * t:.2f},0,0"))
# 3) närbild plintar J1/J2 (sidovy) och Grove (framkant)
# 4) ovanifrån (för beställning)
# 5) låda: GLB av kortet, sprickvy + varv
glb = os.path.join(WORK, "ctrl.glb")
subprocess.run(["kicad-cli", "pcb", "export", "glb", "-f", "--no-dnp", "--include-silkscreen", "--include-soldermask",
                "-o", glb, PCB], env=env, check=True, stdout=subprocess.DEVNULL)
env2 = dict(os.environ, DESIGN="controller")
for mode in ("explode", "orbit"):
    d = os.path.join(WORK, "seq", "case_" + mode); shutil.rmtree(d, ignore_errors=True)
    subprocess.run([sys.executable, os.path.join(HERE, "render_case.py"), glb, d, str(N), mode], check=True, env=env2)
    print("seq case_" + mode, flush=True)
