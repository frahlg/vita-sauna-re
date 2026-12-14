#!/usr/bin/env python3
"""Manus-JSON -> meningar med röst (ElevenLabs) + textning.
Användning: voice.py FILM   (FILM = montering | reklam)
Läser media/scripts/FILM.json, skriver WORK/voice/FILM/*.mp3 och WORK/FILM.timeline.json.
Nyckeln läses ur env ELEVENLABS_API_KEY och skrivs aldrig ut.
"""
import json, os, re, sys, hashlib, subprocess, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
WORK = os.environ.get("SAUNA_WORK", os.path.join(os.path.normpath(os.path.join(HERE, "..", "..")), "media", "work"))
VOICE_ID = os.environ.get("SAUNA_VOICE_ID", "KXmhHmnK4pcBNOqRGoMc")  # "Fredrik", Professional Voice Clone
MODEL = "eleven_multilingual_v2"
LANG = os.environ.get("SAUNA_LANG", "sv")
STYLE = float(os.environ.get("SAUNA_STYLE", "0.15"))
STAB = float(os.environ.get("SAUNA_STAB", "0.5"))

# Textning: talad form -> skriven form
SUB = [
    (r"\bVita ett\b", "Vita 1"), (r"\bM fem Stack\b", "M5Stack"),
    (r"\bM två\b", "M2"), (r"\bJ ett\b", "J1"), (r"\bJ två\b", "J2"), (r"\bJ tre\b", "J3"),
    (r"\bJ fyra\b", "J4"), (r"\bJ fem\b", "J5"), (r"\bStift ett\b", "Stift 1"), (r"\bStift två\b", "Stift 2"),
    (r"\b([Ss])tift tre\b", r"\1tift 3"), (r"\b([Ss])tift fyra\b", r"\1tift 4"),
    (r"\btolv volt\b", "12 V"), (r"\bfem volt\b", "5 V"),
    (r"\bnoll komma två millimeters\b", "0,2 mm"),
    (r"\bbott\b", "bot"),
    (r"\bJ sex\b", "J6"), (r"\bJ nio\b", "J9"),
]
# Röst: skriven form -> uttal
VO = [
    (r"\bbot\b", "bott"),
    (r"\bM5Stack Dial\b", "M fem Stack Dajal"), (r"\bM5Stack\b", "M fem Stack"),
    (r"\bDialen\b", "Dajalen"), (r"\bDialens\b", "Dajalens"),
    (r"\bJLCPCB\b", "J L C P C B"), (r"\bjlcpcb-mappen\b", "J L C P C B-mappen"),
    (r"\bBOM-filen\b", "B O M-filen"), (r"\bCPL-filen\b", "C P L-filen"),
    (r"\bGND\b", "jord"), (r"\bPE\b", "P E"), (r"\bTX\b", "T X"), (r"\bRX\b", "R X"),
    (r"\bTX-linjen\b", "T X-linjen"),
    (r"\bESPHome\b", "E S P Home"), (r"\bWiFi\b", "wajfaj"),
    (r"\bfrahlg, vita-sauna-re\b", "frahlg, vita sauna R E"), (r"\bfrahlg\b", "fralg"),
    (r"ESP32-S3", "E S P trettiotvå S tre"), (r"\bI2C\b", "I två C"), (r"\bRGB\b", "R G B"), (r"\bIR\b", "I R"),
    (r"USB-C", "U S B C"), (r"\bUSB\b", "U S B"), (r"\bAirPlay\b", "Ärplej"), (r"\bsecrets\.example\.yaml\b", "secrets punkt example punkt yaml"),
    (r"\bsecrets\.yaml\b", "secrets punkt yaml"), (r"\bsauna-controller\.yaml\b", "sauna controller punkt yaml"), (r"\besphome\b", "E S P Home"),
    (r"\bGrove-kablarna\b", "Grouv-kablarna"), (r"\bGrove-kablar\b", "Grouv-kablar"),
]

if LANG == "en":
    SUB = [
        (r"\bfrahlg, vita-sauna-re\b", "frahlg/vita-sauna-re"),
        (r"\bbott\b", "bot"),
        (r"\btwelve volts\b", "12 V"),
    ]
    VO = [
        (r"\bbot\b", "bott"),
        (r"ESP32-S3", "E S P thirty-two S three"),
        (r"JLCPCB", "J L C P C B"),
        (r"jlcpcb", "J L C P C B"),
        (r"ESPHome", "E S P Home"),
        (r"esphome", "E S P Home"),
        (r"USB-C", "U S B C"),
        (r"\bUSB\b", "U S B"),
        (r"\bRGB\b", "R G B"),
        (r"\bIR\b", "I R"),
        (r"\bM2\b", "M two"),
        (r"\bJ1\b", "J one"),
        (r"\bJ2\b", "J two"),
        (r"\bJ6\b", "J six"),
        (r"\bJ9\b", "J nine"),
        (r"\bPE,", "P E,"),
        (r"\bPE\b", "P E"),
        (r"frahlg, vita-sauna-re", "fralg, vita sauna R E"),
        (r"secrets.example.yaml", "secrets dot example dot yaml"),
        (r"secrets.yaml", "secrets dot yaml"),
        (r"sauna-controller.yaml", "sauna controller dot yaml"),
        (r"M5Stack Dial", "M five Stack Dial"),
        (r"M5Stack", "M five Stack"),
        (r"Wi-Fi", "wifi"),
        (r"0.2 millimeter", "zero point two millimeter"),
    ]

assert "potentialen" not in open(os.path.join(SCRIPTS, sys.argv[1] + ".json")).read().lower()

def apply(rules, s):
    for a, b in rules: s = re.sub(a, b, s)
    return s

def sentences(text):
    return [p.strip() for p in re.split(r"(?<=[.!?])\s+", text.strip()) if p.strip()]

def tts(text, prev, nxt, out):
    body = json.dumps({"text": text, "model_id": MODEL, "previous_text": prev, "next_text": nxt,
                       "voice_settings": {"stability": STAB, "similarity_boost": 0.8, "style": STYLE, "use_speaker_boost": True}}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=mp3_44100_128",
                                 data=body, headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r: open(out, "wb").write(r.read())

def dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode().strip())

film = sys.argv[1]
scenes = json.load(open(os.path.join(SCRIPTS, film + ".json")))
vdir = os.path.join(WORK, "voice", film); os.makedirs(vdir, exist_ok=True)
flat = []
for sc in scenes:
    for s in sentences(sc["text"]): flat.append((sc["id"], s))
vo_all = [apply(VO, s) for _, s in flat]
timeline = []
for i, (sid, s) in enumerate(flat):
    vo = vo_all[i]
    h = hashlib.sha1((VOICE_ID + MODEL + vo).encode()).hexdigest()[:10]
    f = os.path.join(vdir, f"{i:03d}_{sid}_{h}.mp3")
    if not os.path.exists(f):
        tts(vo, " ".join(vo_all[max(0, i - 2):i]), " ".join(vo_all[i + 1:i + 2]), f)
    timeline.append({"scene": sid, "vo": vo, "sub": apply(SUB, s), "file": f, "dur": dur(f)})
    print(f"{i:3d} {timeline[-1]['dur']:5.2f}s {timeline[-1]['sub']}")
json.dump({"film": film, "voice_id": VOICE_ID, "model": MODEL, "scenes": scenes, "lines": timeline},
          open(os.path.join(WORK, film + ".timeline.json"), "w"), ensure_ascii=False, indent=1)
print("total", round(sum(t["dur"] for t in timeline), 1), "s")
