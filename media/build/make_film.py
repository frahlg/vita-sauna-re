#!/usr/bin/env python3
"""Klipper ihop en film av röstrader (WORK/FILM.timeline.json) och bildplan (media/scripts/FILM.shots.json).
Användning: make_film.py FILM OUT.mp4 [--music FILE] [--preview]
Varje mening får en "shot". shots.json: {"scene-id": [shot, shot, ...]} (en per mening; sista upprepas).
"""
import json, os, sys, math, subprocess, re, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
WORK = os.environ.get("SAUNA_WORK", os.path.join(os.path.normpath(os.path.join(HERE, "..", "..")), "media", "work"))
W, H, FPS = 1920, 1080, 25
film, OUT = sys.argv[1], sys.argv[2]
PREVIEW = "--preview" in sys.argv
MUSIC = sys.argv[sys.argv.index("--music") + 1] if "--music" in sys.argv else None
if PREVIEW: W, H = 960, 540
S = W / 1920.0

BG = (20, 23, 28); FG = (240, 242, 245); MUTED = (150, 158, 170); ACC = (255, 122, 47)
COL = {"vit": (240, 240, 240), "gron": (60, 200, 100), "brun": (150, 95, 50), "gul": (240, 195, 50),
       "rod": (225, 64, 64), "svart": (40, 40, 40), "acc": ACC, "bla": (70, 150, 255), "gra": (120, 128, 140)}
INTER = "/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf"
_fc = {}
def font(sz, w="Bold"):
    k = (sz, w)
    if k not in _fc:
        f = ImageFont.truetype(INTER, int(sz * S))
        try: f.set_variation_by_name(w)
        except Exception: pass
        _fc[k] = f
        if len(_fc) > 40:
            # keep recent only
            pass
    return _fc[k]
def col(c): return COL.get(c, c) if isinstance(c, str) else tuple(c)
def ease(t): t = max(0.0, min(1.0, t)); return 0.5 - 0.5 * math.cos(math.pi * t)

tl = json.load(open(os.path.join(WORK, film + ".timeline.json")))
shots = json.load(open(os.path.join(ROOT, "media", "scripts", film + ".shots.json")))
scene_title = {s["id"]: s.get("title", "") for s in tl["scenes"]}

# ---------- tidslinje ----------
LEAD, GAP, SCENE_GAP, TAIL = [float(os.environ.get(k, v)) for k,v in (("SAUNA_LEAD","1.0"),("SAUNA_GAP","0.15"),("SAUNA_SCENE_GAP","0.45"),("SAUNA_TAIL","2.0"))]
segs, t = [], LEAD
by_scene = {}
for ln in tl["lines"]: by_scene.setdefault(ln["scene"], []).append(ln)
order = [s["id"] for s in tl["scenes"] if s["id"] in by_scene]
for si, sid in enumerate(order):
    lines = by_scene[sid]; sh = shots.get(sid, [{"type": "title", "title": scene_title[sid]}])
    for li, ln in enumerate(lines):
        start = t
        t += ln["dur"]
        end_vis = t + (SCENE_GAP if li == len(lines) - 1 else GAP)
        segs.append({"scene": sid, "si": si, "li": li, "a0": start, "a1": t, "v0": start if segs else 0.0,
                     "v1": end_vis, "shot": sh[min(li, len(sh) - 1)], "line": ln})
        t = end_vis
total = t + TAIL
segs[-1]["v1"] = total
for i in range(1, len(segs)): segs[i]["v0"] = segs[i - 1]["v1"]
# Samma shot över flera meningar i rad (id lika) -> en sammanhängande rörelse
for i, s in enumerate(segs):
    key = (s["scene"], json.dumps(s["shot"], sort_keys=True))
    j = i
    while j > 0 and (segs[j - 1]["scene"], json.dumps(segs[j - 1]["shot"], sort_keys=True)) == key: j -= 1
    s["g0"] = segs[j]["v0"]
    k = i
    while k + 1 < len(segs) and (segs[k + 1]["scene"], json.dumps(segs[k + 1]["shot"], sort_keys=True)) == key: k += 1
    s["g1"] = segs[k]["v1"]

# ---------- ljud ----------
SR = 44100
def decode(f):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", f, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"])
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768
audio = np.zeros(int((total + 1) * SR), np.float32)
for s in segs:
    a = decode(s["line"]["file"]); i0 = int(s["a0"] * SR); audio[i0:i0 + len(a)] += a
if MUSIC:
    m = decode(MUSIC); n = len(audio)
    m = np.tile(m, int(n / len(m)) + 1)[:n] * float(os.environ.get("SAUNA_MUSIC_LVL","0.10"))
    env = np.ones(n, np.float32); fade = int(2 * SR); env[:fade] = np.linspace(0, 1, fade); env[-fade:] = np.linspace(1, 0, fade)
    # sänk musiken under tal
    talk = np.zeros(n, np.float32)
    for s in segs: talk[int(s["a0"] * SR):int(s["a1"] * SR)] = 1
    k = int(0.03 * SR)  # short fade; avoid O(n*k) np.convolve
    if k > 1:
        kern = np.ones(k, np.float32) / k
        # FFT-free box filter via cumsum
        c = np.cumsum(np.concatenate([[0], talk]))
        talk = (c[k:] - c[:-k]) / k
        talk = np.pad(talk, (k//2, n - len(talk) - k//2), mode="edge")[:n]
    audio += m * env * (1 - 0.6 * talk)
peak = np.max(np.abs(audio)) or 1
audio = np.clip(audio / peak * 0.89, -1, 1)
wav = os.path.join(WORK, film + ".mix.wav")
print("mix ok", round(total,1),"s", flush=True)
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((audio * 32767).astype(np.int16).tobytes())

# ---------- textning ----------
def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)) % 1000:03d}"
def wrap(text, n=46):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        if len(cur) + len(wd) + 1 > n and cur: lines.append(cur); cur = wd
        else: cur = (cur + " " + wd).strip()
    lines.append(cur)
    if len(lines) > 2:  # dela jämnare i två rader
        mid = len(text) // 2; sp = text.rfind(" ", 0, mid + 8); lines = [text[:sp], text[sp + 1:]]
    return "\n".join(lines)
srt = os.path.join(os.path.dirname(OUT) or ".", os.path.splitext(os.path.basename(OUT))[0] + ".srt")
with open(srt, "w") as f:
    for i, s in enumerate(segs):
        f.write(f"{i + 1}\n{ts(s['a0'])} --> {ts(s['a1'] + 0.25)}\n{wrap(s['line']['sub'])}\n\n")

# ---------- bild ----------
_img = {}
def load(path, size=None):
    p = path if os.path.isabs(path) else os.path.join(ROOT, path)
    k = (p, size)
    if k not in _img:
        im = Image.open(p).convert("RGB")
        if size: im = im.resize(size, Image.LANCZOS)
        _img[k] = im
    return _img[k]
def seq_frames(name):
    d = os.path.join(WORK, "seq", name)
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith(".png"))

def kenburns(im, p, z0=1.0, z1=1.12, cx=(0.5, 0.5), cx1=None):
    cx1 = cx1 or cx
    z = z0 + (z1 - z0) * p
    iw, ih = im.size
    # fyll ramen
    base = max(W / iw, H / ih)
    cw, ch = W / (base * z), H / (base * z)
    x = (cx[0] + (cx1[0] - cx[0]) * p) * iw - cw / 2; y = (cx[1] + (cx1[1] - cx[1]) * p) * ih - ch / 2
    x = max(0, min(iw - cw, x)); y = max(0, min(ih - ch, y))
    return im.resize((W, H), Image.BILINEAR, box=(x, y, x + cw, y + ch))

def fit(im, box, bg=None):
    x0, y0, x1, y1 = box; bw, bh = x1 - x0, y1 - y0
    r = min(bw / im.width, bh / im.height)
    return im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)

def text_c(d, xy, txt, f, fill=FG, anchor="mm"):
    d.text(xy, txt, font=f, fill=fill, anchor=anchor)

def chip(d, sid, p_in):
    title = scene_title.get(sid, "")
    if not title: return
    f = font(30, "SemiBold"); x, y = int(48 * S), int(40 * S)
    tw = d.textlength(title, font=f)
    a = int(255 * min(1, p_in * 3))
    d.rounded_rectangle((x, y, x + tw + 44 * S, y + 56 * S), radius=int(28 * S), fill=(0, 0, 0, int(a * 0.55)))
    d.ellipse((x + 16 * S, y + 22 * S, x + 28 * S, y + 34 * S), fill=ACC + (a,))
    d.text((x + 36 * S, y + 28 * S), title, font=f, fill=FG + (a,), anchor="lm")

def arrow(d, p0, p1, c, w=6, head=True):
    d.line([p0, p1], fill=c, width=int(w * S))
    if head:
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0]); L = 22 * S
        pts = [p1, (p1[0] - L * math.cos(ang - 0.45), p1[1] - L * math.sin(ang - 0.45)),
               (p1[0] - L * math.cos(ang + 0.45), p1[1] - L * math.sin(ang + 0.45))]
        d.polygon(pts, fill=c)

def polyline_point(pts, u):
    segL = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; L = sum(segL) or 1
    u = (u % 1.0) * L
    for i, l in enumerate(segL):
        if u <= l: f = u / (l or 1); return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)
        u -= l
    return pts[-1]

def P(xy): return (xy[0] * S, xy[1] * S)

def draw_diagram(img, sh, p, tt):
    d = ImageDraw.Draw(img, "RGBA")
    nodes = {n["id"]: n for n in sh.get("nodes", [])}
    def anchor(nid, side):
        n = nodes[nid]; x, y, w, h = n["x"], n["y"], n["w"], n["h"]
        return {"l": (x, y + h / 2), "r": (x + w, y + h / 2), "t": (x + w / 2, y), "b": (x + w / 2, y + h)}.get(side, (x + w / 2, y + h / 2))
    edges = sh.get("edges", [])
    for ei, e in enumerate(edges):
        reveal = ease(p * 5 - ei * 0.5) if sh.get("reveal", True) else 1
        if reveal <= 0: continue
        ep = lambda v: P(v) if isinstance(v, list) else P(anchor(*v.split(":")))
        pts = [ep(e["from"])] + [P(q) for q in e.get("via", [])] + [ep(e["to"])]
        c = col(e.get("color", "gra"))
        # rita gradvis
        segL = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; L = sum(segL); acc = 0; drawn = [pts[0]]
        for i, l in enumerate(segL):
            if acc + l <= L * reveal: drawn.append(pts[i + 1]); acc += l
            else: drawn.append(polyline_point(pts[i:i + 2], (L * reveal - acc) / (l or 1) * 0.9999)); break
        width = int(e.get("w", 8) * S)
        if e.get("dashed"):
            for i in range(len(drawn) - 1):
                a, b = drawn[i], drawn[i + 1]; l = math.dist(a, b); n = int(l / (24 * S))
                for k in range(0, n, 2):
                    d.line([polyline_point([a, b], k / max(n, 1)), polyline_point([a, b], min(1, (k + 1) / max(n, 1)))], fill=c, width=width)
        else:
            d.line(drawn, fill=(0, 0, 0, 120), width=width + int(6 * S), joint="curve")
            d.line(drawn, fill=c, width=width, joint="curve")
        if reveal >= 1 and e.get("flow"):
            for k in range(3):
                q = polyline_point(pts, (tt * e.get("speed", 0.35) + k / 3) * (1 if e.get("flow") != "rev" else -1))
                r = 9 * S; d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=ACC if c[:3] != ACC else FG)
        if reveal >= 1 and e.get("arrow"):
            arrow(d, pts[-2], pts[-1], c, w=e.get("w", 8))
        if reveal >= 1 and e.get("cross"):
            m = polyline_point(pts, e.get("cross_at", 0.5)); r = 26 * S
            d.line([(m[0] - r, m[1] - r), (m[0] + r, m[1] + r)], fill=COL["rod"], width=int(9 * S))
            d.line([(m[0] - r, m[1] + r), (m[0] + r, m[1] - r)], fill=COL["rod"], width=int(9 * S))
        if reveal >= 1 and e.get("label"):
            m = polyline_point(pts, e.get("label_at", 0.5)); f = font(32, "SemiBold")
            tw = d.textlength(e["label"], font=f)
            d.rounded_rectangle((m[0] - tw / 2 - 12 * S, m[1] - 44 * S, m[0] + tw / 2 + 12 * S, m[1] - 8 * S), radius=int(8 * S), fill=(0, 0, 0, 170))
            d.text((m[0], m[1] - 26 * S), e["label"], font=f, fill=c if sum(c[:3]) > 200 else FG, anchor="mm")
    for ni, n in enumerate(sh.get("nodes", [])):
        a = ease(p * 6 - ni * 0.5) if sh.get("reveal", True) else 1
        if a <= 0: continue
        x, y, w, h = n["x"] * S, n["y"] * S, n["w"] * S, n["h"] * S
        c = col(n.get("color", (44, 50, 60)))
        if n.get("shape") == "circle":
            d.ellipse((x, y, x + w, y + h), fill=(30, 33, 38), outline=c, width=int(10 * S))
            d.ellipse((x + w * 0.16, y + h * 0.16, x + w * 0.84, y + h * 0.84), fill=(8, 8, 10))
        elif n.get("img"):
            im = fit(load(n["img"]), (0, 0, int(w), int(h))); img.paste(im, (int(x + (w - im.width) / 2), int(y + (h - im.height) / 2)))
        else:
            d.rounded_rectangle((x, y, x + w, y + h), radius=int(18 * S), fill=c + (int(235 * a),) if len(c) == 3 else c,
                                outline=col(n.get("outline", (90, 98, 110))), width=int(3 * S))
        if n.get("label"):
            text_c(d, (x + w / 2, y + h / 2 - (16 * S if n.get("sub") else 0)), n["label"], font(n.get("size", 38)), fill=col(n.get("fg", FG)))
        if n.get("sub"):
            text_c(d, (x + w / 2, y + h / 2 + 26 * S), n["sub"], font(24, "Medium"), fill=MUTED)
    if sh.get("note"):
        f = font(34, "SemiBold"); text_c(d, (W / 2, 150 * S), sh["note"], f, fill=ACC)

def draw_cards(img, sh, p):
    d = ImageDraw.Draw(img, "RGBA")
    items = sh["items"]; n = len(items); cols = sh.get("cols", min(n, 4)); rows = math.ceil(n / cols)
    cw, ch, gap = sh.get("card_w", 500 if cols <= 3 else 420), sh.get("card_h", 230), 28
    tw = cols * cw + (cols - 1) * gap; x0 = (1920 - tw) / 2; y0 = sh.get("y0", (980 - rows * ch - (rows - 1) * gap) / 2 + 40)
    for i, it in enumerate(items):
        a = ease(p * (n + 2) * 0.9 - i * 0.8)
        if a <= 0: continue
        r, c = divmod(i, cols); x = x0 + c * (cw + gap); y = y0 + r * (ch + gap) + (1 - a) * 30
        d.rounded_rectangle(P((x, y)) + P((x + cw, y + ch)), radius=int(20 * S), fill=(36, 41, 50, int(240 * a)), outline=(70, 78, 92), width=int(2 * S))
        if isinstance(it, dict) and it.get("img"):
            im = fit(load(it["img"]), (0, 0, int((cw - 30) * S), int((ch - 80) * S)))
            img.paste(im, (int((x + cw / 2) * S - im.width / 2), int((y + 14) * S)))
            text_c(d, P((x + cw / 2, y + ch - 36)), it["label"], font(30), fill=FG)
        else:
            lab = it["label"] if isinstance(it, dict) else it
            sub = it.get("sub") if isinstance(it, dict) else None
            text_c(d, P((x + cw / 2, y + ch / 2 - (18 if sub else 0))), lab, font(30 if len(lab) > 16 else 36), fill=FG)
            if sub: text_c(d, P((x + cw / 2, y + ch / 2 + 30)), sub, font(24, "Medium"), fill=MUTED)
    if sh.get("note"):
        text_c(d, (W / 2, 150 * S), sh["note"], font(34, "SemiBold"), fill=ACC)

def draw_dial(img, sh, p, tt):
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy, R = W / 2 + sh.get("dx", 0) * S, H * 0.38, 290 * S
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(55, 60, 68), outline=(90, 96, 106), width=int(6 * S))
    rot = sh.get("from", 50) + (sh.get("to", 60) - sh.get("from", 50)) * ease(p * 1.3)
    for k in range(48):  # räfflor som roterar
        ang = math.radians(k * 7.5 + rot * 12)
        d.line([(cx + R * 0.88 * math.cos(ang), cy + R * 0.88 * math.sin(ang)), (cx + R * 0.97 * math.cos(ang), cy + R * 0.97 * math.sin(ang))], fill=(110, 116, 126), width=int(4 * S))
    r2 = R * 0.78; d.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), fill=(8, 9, 11))
    # båge för börvärde
    frac = (rot - 25) / 40
    d.arc((cx - r2 * 0.86, cy - r2 * 0.86, cx + r2 * 0.86, cy + r2 * 0.86), 135, 135 + 270 * frac, fill=ACC, width=int(16 * S))
    text_c(d, (cx, cy - 10 * S), f"{int(round(rot))}°", font(140), fill=FG)
    text_c(d, (cx, cy + 95 * S), sh.get("caption", "börvärde"), font(32, "Medium"), fill=MUTED)
    if sh.get("label"): text_c(d, (cx, cy + R + 50 * S), sh["label"], font(40, "SemiBold"), fill=ACC)


def draw_punch(img, sh, p, tt):
    d = ImageDraw.Draw(img, "RGBA")
    word = sh.get("word", "")
    a = ease(min(1, p * 5))
    d.rectangle((0, int(H * 0.30), W, int(H * 0.66)), fill=(0, 0, 0, int(150 * a)))
    f = font(sh.get("size", 140))
    y = H * sh.get("y", 0.46)
    text_c(d, (W / 2, y), word, f, fill=FG + (int(255 * a),))
    if sh.get("sub"):
        text_c(d, (W / 2, y + 110 * S), sh["sub"], font(40, "Medium"), fill=ACC + (int(255 * a),))

def render_shot(sh, p, tt, sid):
    typ = sh.get("type", "title")
    img = Image.new("RGB", (W, H), BG)
    if typ in ("seq", "title", "punch") and sh.get("seq", sh.get("name")):
        fr = seq_frames(sh.get("seq", sh.get("name")))
        if sh.get("reverse"): fr = fr[::-1]
        q = p * sh.get("span", 1.0) + sh.get("start", 0.0)
        idx = q * (len(fr) - 1)
        i0 = int(min(len(fr) - 1, max(0, round(idx))))
        img = load(fr[i0], (W, H)).copy()
        if len(_img) > 80: _img.clear()
        z0, z1 = sh.get("zoom", [1.0, 1.04]); img = kenburns(img, p, z0, z1)
    elif typ == "still":
        img = kenburns(load(sh["path"]), p, *sh.get("zoom", [1.0, 1.12]), cx=tuple(sh.get("center", [0.5, 0.5])),
                       cx1=tuple(sh["center1"]) if sh.get("center1") else None)
    elif typ == "split":  # bild till vänster/höger + punktlista
        im = fit(load(sh["path"]), (0, 0, int(1000 * S), int(760 * S)))
        z = 1 + 0.05 * p; im = im.resize((int(im.width * z), int(im.height * z)), Image.BILINEAR)
        img.paste(im, (int(80 * S), int(H / 2 - im.height / 2 - 30 * S)))
        d = ImageDraw.Draw(img, "RGBA")
        for i, b in enumerate(sh.get("bullets", [])):
            a = ease(p * 5 - i * 0.7)
            if a <= 0: continue
            y = (300 + i * 95) * S
            d.ellipse(P((1150, 300 + i * 95 - 10)) + P((1170, 300 + i * 95 + 10)), fill=ACC)
            d.text(P((1195, 300 + i * 95)), b, font=font(38, "SemiBold"), fill=FG + (int(255 * a),), anchor="lm")
    if typ == "diagram": draw_diagram(img, sh, p, tt)
    elif typ == "cards": draw_cards(img, sh, p)
    elif typ == "dial": draw_dial(img, sh, p, tt)
    elif typ == "punch":
        if sh.get("seq"):
            pass
        draw_punch(img, sh, p, tt)
    if typ == "title":
        d = ImageDraw.Draw(img, "RGBA")
        if sh.get("seq") or sh.get("name"):
            d.rectangle((0, 0, W, H), fill=(0, 0, 0, 110))
        a = ease(p * 4)
        title = sh.get("title", "")
        lines = title.split("\n")
        f = font(sh.get("size", 92))
        y0 = H * (0.38 if len(lines) > 1 else 0.42) + (1 - a) * 20 * S
        for li, line in enumerate(lines):
            text_c(d, (W / 2, y0 + li * (sh.get("size", 92) + 12) * S), line, f, fill=FG + (int(255 * a),))
        if sh.get("subtitle"):
            text_c(d, (W / 2, y0 + len(lines) * (sh.get("size", 92) + 16) * S), sh["subtitle"], font(40, "Medium"), fill=ACC + (int(255 * a),))
    if typ == "seq" and sh.get("caption"):
        d = ImageDraw.Draw(img, "RGBA"); f = font(40, "SemiBold"); tw = d.textlength(sh["caption"], font=f)
        d.rounded_rectangle((W / 2 - tw / 2 - 24 * S, 120 * S, W / 2 + tw / 2 + 24 * S, 190 * S), radius=int(14 * S), fill=(0, 0, 0, 150))
        text_c(d, (W / 2, 155 * S), sh["caption"], f, fill=FG)
    return img

# ---------- rendera ----------
nframes = int(total * FPS)
vf = f"subtitles={srt}:force_style='FontName=Inter,FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H90000000,BorderStyle=4,Outline=1,Shadow=0,MarginV=22,Bold=1'"
cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-i", wav, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast" if PREVIEW else "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart", OUT]
print("ffmpeg", " ".join(cmd[-6:]), flush=True)
ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
XF = 0.4  # crossfade mellan olika shots
si = 0; prev_img = None
for fi in range(nframes):
    tt = fi / FPS
    while si + 1 < len(segs) and tt >= segs[si]["v1"]: si += 1
    s = segs[si]
    p = (tt - s["g0"]) / max(0.01, s["g1"] - s["g0"])
    img = render_shot(s["shot"], p, tt, s["scene"])
    # mjuk övertoning in i ny shot
    if tt - s["g0"] < XF and si > 0 and s["g0"] == s["v0"]:
        ps = segs[si - 1]; pp = (tt - ps["g0"]) / max(0.01, ps["g1"] - ps["g0"])
        img = Image.blend(render_shot(ps["shot"], min(pp, 1.05), tt, ps["scene"]), img, (tt - s["g0"]) / XF)
    d = ImageDraw.Draw(img, "RGBA")
    if s["shot"].get("type") != "title": chip(d, s["scene"], (tt - s["g0"]) / 1.0)
    if fi < FPS * 0.6: img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, fi / (FPS * 0.6))
    if fi > nframes - FPS * 0.8: img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, max(0, (nframes - fi) / (FPS * 0.8)))
    ff.stdin.write(img.tobytes())
    if fi % (FPS * 20) == 0: print(f"{tt:6.1f}/{total:.1f}s", flush=True)
ff.stdin.close(); ff.wait()
print("klar", OUT, round(total, 1), "s", srt)
