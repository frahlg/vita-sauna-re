#!/usr/bin/env python3
"""ngspice 44 simulations for vita-sauna-dongle (steg 3, updated steg 7: RX 22k/39k, R1 470R,
GPIO5/GPIO6 internal pull-up off as the main case, 24 V steady/100 A surge = documented limitation).

Run from hardware/dongle:   python3 sim/run_sim.py
Writes: sim/out/*.cir|.dat|.log, sim/plots/*.png (+ copies /workspace/sauna/sim/dongle-*.png),
        sim/results.json, sim/SIM.md.

Every component value used in a netlist is read from scripts/design.py AND compared with a
hard-coded copy here (check "design.py"), so the two cannot drift apart silently.
Every limit has a source; everything without a datasheet source is in ASSUMED and marked ANTAGET.
Methods reused from ../controller/sim/run_sim.py (UART PWL, bit-centre decoder, 10-90 % edge).
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import brentq, fsolve

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "out"; OUT.mkdir(exist_ok=True)
PLOTS = HERE / "plots"; PLOTS.mkdir(exist_ok=True)
EXT_PLOTS = Path("/workspace/sauna/sim")
BAUD = 9600
TBIT = 1.0 / BAUD

# ------------------------------------------------------------------ plot style (dataviz reference palette)
SER = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6"]
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK2,
    "axes.prop_cycle": matplotlib.cycler(color=SER), "lines.linewidth": 1.4, "legend.frameon": False,
    "legend.fontsize": 8, "axes.titlesize": 10, "axes.spines.top": False, "axes.spines.right": False,
})


def limline(ax, y, text):
    ax.axhline(y, ls="--", c=INK2, lw=0.8)
    ax.annotate(text, (1.0, y), xycoords=("axes fraction", "data"), ha="right", va="bottom", fontsize=7, color=INK2)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(PLOTS / name, dpi=110)
    plt.close(fig)
    PLOT_LIST.append(name)


PLOT_LIST: list[str] = []

# ------------------------------------------------------------------ design.py: read values, compare with sim copy
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("dongle_design", ROOT / "scripts" / "design.py")
DESIGN = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(DESIGN)
PARTS = DESIGN.PARTS


def parse_val(s: str) -> float:
    s = s.split()[0]
    m = re.match(r"^([0-9.]+)\s*([pnumkKMR]?)([FHR]?)", s.replace("µ", "u"))
    if not m:
        raise ValueError(s)
    mult = dict(p=1e-12, n=1e-9, u=1e-6, m=1e-3, k=1e3, K=1e3, M=1e6, R=1.0, **{"": 1.0})[m.group(2)]
    return float(m.group(1)) * mult


# (value, net pair) as this simulation assumes them. Checked against design.py below.
SIM_COPY = {
    "R1": (470, {"TX_5V", "TX_DRV"}), "R2": (10e3, {"VIT_PANEL", "+5V"}),
    "R3": (22e3, {"VIT_PANEL", "RX_W_3V3"}), "R4": (39e3, {"RX_W_3V3", "GND"}),
    "R5": (22e3, {"GRON", "RX_G_3V3"}), "R6": (39e3, {"RX_G_3V3", "GND"}),
    "R7": (10e3, {"TX_3V3", "+3V3"}), "R8": (4.7e3, {"TX_OE_N", "+5V"}),
    "R9": (10e3, {"TX_OE_N", "RELAY_FB"}), "R10": (22e3, {"RELAY_FB", "GND"}),
    "R11": (47e3, {"VIT_AGG", "+5V"}), "R12": (1e3, {"RELAY_EN", "RELAY_G"}),
    "R13": (100e3, {"RELAY_G", "GND"}), "R16": (10e3, {"+3V3", "EN"}),
    "C1": (10e-6, {"VIN", "GND"}), "C2": (100e-9, {"VIN", "GND"}), "C12": (47e-6, {"VIN", "GND"}),
    "C4": (22e-6, {"+5V", "GND"}), "C5": (22e-6, {"+5V", "GND"}), "C6": (10e-6, {"+5V", "GND"}),
    "C7": (22e-6, {"+3V3", "GND"}), "C8": (10e-6, {"+3V3", "GND"}), "C9": (100e-9, {"+3V3", "GND"}),
    "C11": (100e-9, {"+5V", "GND"}), "L1": (4.7e-6, {"SW", "+5V"}),
}
SIM_MPN = {
    "F1": ("1812L110/33MR", {"12V_IN", "12V_FUSED"}), "D1": ("SS34", {"12V_FUSED", "VIN"}),
    "D2": ("SMAJ15A", {"VIN", "GND"}), "D3": ("PESD5V0S1BA,115", {"VIT_PANEL", "GND"}),
    "D4": ("PESD5V0S1BA,115", {"GRON", "GND"}), "D5": ("PESD5V0S1BA,115", {"VIT_AGG", "GND"}),
    "D7": ("1N4148W", {"+5V", "RELAY_COIL"}), "Q1": ("AO3400A", {"RELAY_G", "GND", "RELAY_COIL"}),
    "U1": ("AP63205WU-7", {"+5V", "VIN", "GND", "SW", "BST"}), "U4": ("AP2114H-3.3TRG1", {"GND", "+3V3", "+5V"}),
    "U2": ("SN74AHCT1G125DBVR", {"TX_OE_N", "TX_3V3", "GND", "TX_5V", "+5V"}),
    "K1": ("G6K-2F-Y-5V", {"+5V", "RELAY_COIL", "VIT_AGG", "VIT_PANEL", "TX_DRV", "GND", "TX_OE_N"}),
    "U3": ("ESP32-C3-MINI-1-N4", None),
}
# relay pin roles (G6K top view, design.py comment): 3 COM_A, 4 NC_A, 2 NO_A, 6 COM_B, 7 NO_B
SIM_RELAY_PINS = {"3": "VIT_AGG", "4": "VIT_PANEL", "2": "TX_DRV", "6": "GND", "7": "TX_OE_N", "1": "+5V", "8": "RELAY_COIL"}

V = {ref: parse_val(PARTS[ref]["value"]) for ref in SIM_COPY}  # values actually used in netlists


def fr(v):
    """Resistor value for labels: 22k, 470 Ω."""
    return ("%gk" % (v / 1e3)) if v >= 1e3 else ("%g Ω" % v)


DIV = "%s/%s" % (fr(V["R3"]), fr(V["R4"]))
ESP_WPU = 45e3   # ESP32-C3 internal weak pull-up, typ (datasheet); used only in the 'pull-up on' variants

# ------------------------------------------------------------------ limits (all with source)
VDD_NOM = 3.3
LIMITS = {
    "esp_vih": (0.75 * VDD_NOM, "ESP32-C3 datablad v2.5 tabell 5-4: VIH min 0,75 x VDD (VDD 3,3 V)"),
    "esp_vil": (0.25 * VDD_NOM, "ESP32-C3 datablad v2.5 tabell 5-4: VIL max 0,25 x VDD"),
    "esp_vmax": (VDD_NOM + 0.3, "ESP32-C3 datablad v2.5 tabell 5-4: VIH max VDD + 0,3 V"),
    "esp_vdd_max": (3.6, "ESP32-C3 datablad v2.5 tabell 5-1/5-2: matning max 3,6 V"),
    "esp_vdd_min": (3.0, "ESP32-C3 datablad v2.5 tabell 5-2: matning min 3,0 V"),
    "ldo_tol": (0.015, "AP2114-3.3 datablad: VOUT +-1,5 %"),
    "agg_vih": (3.5, "ANTAGET: aggregatets ingång 5 V CMOS, VIH 0,7 x 5 V"),
    "agg_vil": (1.5, "ANTAGET: VIL 0,3 x 5 V"),
    "edge_frac": (0.05, "Projektkrav (som controllern): 10-90 % flank < 5 % av bittiden 104 us"),
    "v5_min": (4.75, "Projektgräns +5 V -5 % (AP63205 FB 4,95-5,05 V; 74AHCT VCC 4,5-5,5 V; G6K must-operate 4,0 V)"),
    "v5_max": (5.25, "Projektgräns +5 V +5 % (AP2114 VIN max 6,0 V)"),
    "vin_rec": (32.0, "AP63205 datablad: VIN 3,8-32 V (rekommenderat)"),
    "vin_abs400": (40.0, "AP63205 datablad abs max: 40 V (400 ms), 35 V DC"),
    "smaj_vrwm": (15.0, "SMAJ15A VRWM 15 V (JLC-attribut)"),
    "relay_vop": (4.0, "G6K-2F-Y 5 VDC: must operate 80 % av 5 V (Omron G6K-datablad)"),
    "relay_vrel": (0.5, "G6K-2F-Y 5 VDC: must release 10 % av 5 V min (Omron)"),
    "relay_top": (3e-3, "G6K: operate time 3 ms max (Omron)"),
    "drain_max": (30.0, "AO3400A VDS max 30 V (JLC-attribut)"),
    "vgs_rds": (2.5, "AO3400A Rds(on) 48 mOhm specificerad vid VGS 2,5 V (JLC-attribut)"),
    "ahct_io": (25e-3, "SN74AHCT1G125 (TI SCLS378P) abs max IO +-25 mA kontinuerlig"),
    "ahct_iok": (20e-3, "SN74AHCT1G125 abs max IOK +-20 mA (utgångsklämdiod)"),
    "pesd_vcl1": (10.0, "PESD5V0S1BA: VCL max 10 V @ IPP 1 A (8/20 us)"),
    "pesd_vcl12": (14.0, "PESD5V0S1BA: VCL max 14 V @ IPP 12 A (8/20 us)"),
}

# ------------------------------------------------------------------ ASSUMPTIONS (ANTAGET), with reasons, for SIM.md
ASSUMED = [
    ("Panelens/aggregatets UART-drivning", "5 V push-pull, 220 Ω utgångsimpedans", "Ej uppmätt. 220 Ω är typiskt för en 5 V MCU-pinne med serieresistor (uppdragets värde)."),
    ("Open-collector-variant", "Transistor till GND med 50 Ω på-resistans, 10 kΩ upp-pull i panel/aggregat", "Kontrollerar fallet om utgången inte är push-pull (granskningen)."),
    ("Kabel 2 m", "200 pF + 1 µH + 0,1 Ω som π-länk, 2 m på BÅDA sidor om dongeln", "Placeringen i skarven är okänd: värsta fall är lång kabel åt båda håll."),
    ("ESP-ingång", "8 pF + ESD-dioder till +3V3/GND (Is 1e-14)", "Datablad: CIN 2 pF; resten är modulens ledning/pad. Diodmodellen är generisk."),
    ("ESP GPIO-drivning", "17 Ω", "Från datablad IOH 40 mA vid VOH ≥ 2,64 V: (3,3−2,64)/40 mA."),
    ("Aggregatets ingång", "5 V CMOS, 10 kΩ upp-pull, 10 pF, VIH 3,5 V / VIL 1,5 V; upp-pull svept 10k/4,7k/2,2k/1k i TX-svepet", "Ej uppmätt (samma som controllern). Kabelns 200 pF ligger i kabelmodellen. Med R1 470 Ω beror låg nivå vid aggregatet på upp-pullen."),
    ("ESP:s interna pull-up", "AV i alla RX-kontroller (firmware gpio_pullup_dis); 45 kΩ i varianterna 'pull-up på'", "45 kΩ är typvärde för ESP32-C3:s svaga pull-up; min/max är inte omlästa. GPIO6 har den påslagen efter reset."),
    ("74AHCT1G125 utgång", "50 Ω typ, 87 Ω värsta (VOH 3,8 V @ −8 mA, VCC 4,5 V)", "Beteendemodell, inte TI:s IBIS."),
    ("Relä, kontaktförlopp", "NO sluter vid 3,0 ms (operate max), NC öppnar 0,3 ms före; studs 0,5 ms (två avbrott); släpp 0,5 ms efter att spolströmmen passerat 10 %", "Omron anger operate/release ≤ 3 ms och studs bara som fördelningsgraf. Studs 0,5 ms och överföringstid 0,3 ms är ANTAGET."),
    ("Relä, spolinduktans", "Svep 20/50/100 mH", "Inte i databladet. Typiskt för små signalreläer; varierar med ankarläget."),
    ("Panelens uppstart", "Driver låg 0–5 ms efter tillslag", "Värsta fall för bypassen: lång låg nivå ska följa rakt igenom."),
    ("Matningskabel", "2 µH + 0,3 Ω; källa 1 Ω eller 0,3 Ω", "Okänd 12 V-källa i aggregatet; 2 µH ≈ 1 µH/m tur och retur."),
    ("C12 elektrolyt", "ESR svep 0,5/1/2 Ω, ESL 5 nH", "ESR finns inte i JLC-data (DESIGN.md: 0,5–2 Ω)."),
    ("MLCC DC-bias", "C1 (50 V) 50 % vid 12 V; C4/C5 70 %; C6/C7/C8 (0805) 60 %", "Tillverkarens kurvor är inte lästa. Typiska X5R-värden."),
    ("AP63205 modell", "Medelvärde: transkonduktans 50 A/V mot ref min(5 V·ss, VIN−0,3 V); strömgräns 2,8 A; η 85 %; soft-start 4 ms; UVLO 3,50/3,06 V", "Ingen switchning, ingen reglerloop. Soft-start, UVLO och strömgräns är databladsvärden; η och 0,3 V fall är ANTAGET."),
    ("AP2114H-3.3 modell", "Medelvärde: dropout 0,375 V vid 0,5 A (linjärt från 750 mV max @ 1 A), strömgräns 50 mA vid 0 V stigande linjärt till 1,2 A vid 3,3 V (foldback), Iq 65 µA", "50 mA kortslutningsström och 65 µA är databladsvärden; formen på foldback-kurvan är ANTAGET."),
    ("Kroppsdioder", "AP2114 VOUT→VIN och AP63205 SW→VIN som dioder", "Ger värsta fall för baklängesmatning."),
    ("ESP-last", "80 mA vid ≥ 2,8 V, resistiv under; Wi-Fi-toppar 500 mA 2 ms/10 ms", "JLC-attribut anger 350 mA sändning; 500 mA är uppdragets marginal."),
    ("Strömlös ESP", "Last på +3V3 svept 35 Ω–1 MΩ", "Strömförbrukning hos en ESP32-C3 utan ordentlig matning är okänd."),
    ("Relä-, 5 V-last", "21,1 mA spole (datablad) + 4,7k/32k OE#-kedja", "Från design.py och G6K-datablad."),
    ("ESD-källa", "Dubbelexponentiell ström 30 A topp, 1 ns 10–90 %, 50 % vid 60 ns, parallellt 330 Ω", "Förenklad IEC 61000-4-2 8 kV kontakt (uppdraget). Ingen ledningsinduktans på kortet."),
    ("Surge", "8/20 µs 100 A rakt in i VIN", "Uppdragets puls. SMAJ15A:s 8/20-tålighet saknas i underlaget."),
    ("PESD-modell", "Två antiseriella dioder, anpassade till VCL max 10 V @ 1 A och 14 V @ 12 A", "Ger databladets värsta klämspänning, inte typvärdet."),
    ("SMAJ15A-modell", "BV 17,6 V (mitt i 16,7–18,5 V), RS anpassad till VC 24,4 V @ 16,4 A", "VC gäller 10/1000 µs; linjär extrapolering till 100 A är osäker."),
    ("Matning 12 V tolerans", "10,8–13,2 V (±10 %)", "Aggregatets 12 V är bara uppmätt som nominellt 12 V."),
]

RESULTS: dict = {"checks": [], "info": {}}


LIMITATION = "DOKUMENTERAD BEGRÄNSNING"


def check(module, name, ok, value, limit, note="", status=None, limitation=False):
    """limitation=True: a failure against the limit is a known, documented restriction of the
    design (README/DESIGN), shown separately, not hidden and not counted as FALLERAD."""
    st = status or ("GODKÄND" if ok else (LIMITATION if limitation else "FALLERAD"))
    RESULTS["checks"].append(dict(module=module, name=name, ok=bool(ok), status=st, value=value, limit=limit, note=note))
    print("%-9s [%s] %-62s %s (gräns %s) %s" % (st, module, name, value, limit, note))


def info(module, name, value, note=""):
    check(module, name, True, value, "–", note, status="INFO")


# ------------------------------------------------------------------ ngspice helpers
PARAMS = dict(PESD_BV=8.7, PESD_RS=0.18, SMAJ_BV=17.6, SMAJ_RS=0.4)


def header(title):
    ps = "\n".join(".param %s=%g" % kv for kv in PARAMS.items())
    return "* %s\n%s\n.include %s\n" % (title, ps, HERE / "models.lib")


def run_ng(name, netlist, ctrl):
    cir = OUT / ("%s.cir" % name)
    cir.write_text(netlist + "\n.control\nset filetype=ascii\nset wr_singlescale\nset wr_vecnames\n" + ctrl + "\n.endc\n.end\n")
    r = subprocess.run(["ngspice", "-b", str(cir)], capture_output=True, text=True, cwd=OUT)
    (OUT / ("%s.log" % name)).write_text(r.stdout + r.stderr)
    return r.stdout + r.stderr


def tran(name, netlist, vectors, tstep, tstop, tmax=None):
    dat = OUT / ("%s.dat" % name)
    if dat.exists():
        dat.unlink()
    tm = tmax if tmax else tstep
    # An aborted transient ("timestep too small") still writes a .dat up to the abort time, so the
    # run is only accepted if it reached tstop. Retry once with Gear integration, else stop.
    for opts in ("", ".options method=gear\n"):
        if dat.exists():
            dat.unlink()
        log = run_ng(name, netlist + opts, "tran %g %g 0 %g\nwrdata %s %s" % (tstep, tstop, tm, dat, " ".join(vectors)))
        if not dat.exists():
            continue
        raw = np.loadtxt(dat, skiprows=1)
        if raw[-1, 0] >= tstop * (1 - 1e-6) and "aborted" not in log:
            if opts:
                RETRIED.append(name)
            break
    else:
        raise SystemExit("ngspice failed / aborted for %s, see sim/out/%s.log" % (name, name))
    names = dat.read_text().splitlines()[0].split()
    return {n: raw[:, i] for i, n in enumerate(names)}


RETRIED: list[str] = []   # transients that needed method=gear (listed in SIM.md)


def dc(name, netlist, src, start, stop, step, vectors):
    dat = OUT / ("%s.dat" % name)
    if dat.exists():
        dat.unlink()
    run_ng(name, netlist, "dc %s %g %g %g\nwrdata %s %s" % (src, start, stop, step, dat, " ".join(vectors)))
    if not dat.exists():
        raise SystemExit("ngspice dc failed for %s" % name)
    names = dat.read_text().splitlines()[0].split()
    raw = np.loadtxt(dat, skiprows=1)
    return {n: raw[:, i] for i, n in enumerate(names)}


def op(name, netlist, vectors):
    txt = run_ng(name, netlist, "op\n" + "\n".join("print %s" % v for v in vectors))
    res = {}
    for v in vectors:
        m = re.search(r"^%s\s*=\s*([-+0-9.eE]+)" % re.escape(v), txt, re.M | re.I)
        if not m:
            raise SystemExit("op %s: %s not found, see sim/out/%s.log" % (name, v, name))
        res[v] = float(m.group(1))
    return res


def uart_pwl(frames, v_hi, v_lo, t0, tr=20e-9, start=None):
    pts = [(0.0, v_hi)] if start is None else list(start)
    t = t0
    for byte in frames:
        for b in [0] + [(byte >> i) & 1 for i in range(8)] + [1]:
            v = v_hi if b else v_lo
            pts.append((t, pts[-1][1])); pts.append((t + tr, v))
            t += TBIT
    pts.append((t, pts[-1][1])); pts.append((t + tr, v_hi))
    return pts, t


def pwl_str(pts):
    out, last = [], -1.0
    for t, v in pts:
        if t <= last:
            t = last + 1e-12
        out.append("%.12g %.6g" % (t, v)); last = t
    return "PWL(" + " ".join(out) + ")"


def decode_uart(t, v, vih, vil, t0, nbytes, t1=None):
    """Bit-exact 8N1 decoder: start bit = first crossing below VIL after t0; sample at bit centres.
    A sample between VIL and VIH is undefined -> byte None."""
    got = []
    i = np.searchsorted(t, t0)
    iend = len(t) if t1 is None else np.searchsorted(t, t1)
    for _ in range(nbytes):
        seg = v[i:iend]
        idx = np.where((seg[:-1] >= vil) & (seg[1:] < vil))[0]
        if not len(idx):
            break
        k = i + idx[0]
        ts = t[k] + (t[k + 1] - t[k]) * (v[k] - vil) / (v[k] - v[k + 1] + 1e-30)
        bits = []
        for n in range(10):
            vs = np.interp(ts + (n + 0.5) * TBIT, t, v)
            bits.append(1 if vs >= vih else 0 if vs <= vil else None)
        if None in bits or bits[0] != 0 or bits[9] != 1:
            got.append(None)
        else:
            got.append(sum(b << n for n, b in enumerate(bits[1:9])))
        i = np.searchsorted(t, ts + 9.5 * TBIT)
    return got


def hexs(bs):
    if not bs:
        return "ingen startbit hittad"
    return " ".join("%02X" % b if b is not None else "??" for b in bs)


def edge_time(t, v, lo, hi):
    """Worst 10-90 % (rise or fall) transition time."""
    a, b = lo + 0.1 * (hi - lo), lo + 0.9 * (hi - lo)
    st = np.where(v < a, 0, np.where(v > b, 2, 1))
    worst, last_ext, last_t = 0.0, None, None
    for k in np.where(np.diff(st) != 0)[0]:
        s0, s1 = st[k], st[k + 1]
        if s0 in (0, 2) and s1 == 1:
            last_ext, last_t = s0, t[k]
        elif s0 == 1 and s1 in (0, 2) and last_ext is not None and s1 != last_ext:
            worst = max(worst, t[k + 1] - last_t); last_ext = None
        elif s0 in (0, 2) and s1 in (0, 2) and s0 != s1:
            worst = max(worst, t[k + 1] - t[k])
    return worst


def cable(n, a, b, pf=200, uh=1.0, r=0.1):
    return ("C%sa %s 0 %gp\nL%s %s %s_m %gu\nR%s %s_m %s %g\nC%sb %s 0 %gp\n"
            % (n, a, pf / 2, n, a, n, uh, n, n, b, r, n, b, pf / 2))


def esp_pin(n, node, rail="p3", pullup=False):
    """ESP input: 8 pF + clamp diodes. Main case: internal pull-up OFF (firmware disables it);
    pullup=True adds the 45k weak pull-up (reset default on GPIO6)."""
    return ("Cesp%s %s 0 8p\nDesph%s %s %s DESP\nDespl%s 0 %s DESP\n" % (n, node, n, node, rail, n, node)
            + ("Rwpu%s %s %s %g\n" % (n, node, rail, ESP_WPU) if pullup else ""))


# ------------------------------------------------------------------ 0. design.py consistency + model fits
def check_design():
    errs = []
    for ref, (val, nets) in SIM_COPY.items():
        p = PARTS.get(ref)
        if p is None:
            errs.append("%s saknas" % ref); continue
        dv = parse_val(p["value"])
        if abs(dv - val) > 1e-9 * max(1, abs(val)):
            errs.append("%s: design %s, sim %g" % (ref, p["value"], val))
        if set(p["pins"].values()) != nets:
            errs.append("%s: nät %s != %s" % (ref, sorted(set(p["pins"].values())), sorted(nets)))
    for ref, (mpn, nets) in SIM_MPN.items():
        p = PARTS[ref]
        if p["lcsc"][1] != mpn:
            errs.append("%s: MPN %s != %s" % (ref, p["lcsc"][1], mpn))
        if nets is not None and set(n for n in p["pins"].values() if n) != nets:
            errs.append("%s: nät %s" % (ref, sorted(set(p["pins"].values()))))
    for pin, net in SIM_RELAY_PINS.items():
        if PARTS["K1"]["pins"][pin] != net:
            errs.append("K1.%s = %s, sim antar %s" % (pin, PARTS["K1"]["pins"][pin], net))
    if not PARTS["R2"]["dnp"]:
        errs.append("R2 inte DNP")
    if PARTS["U3"]["pins"]["6"] != "RELAY_EN" or PARTS["U3"]["pins"]["19"] != "RX_W_3V3" or PARTS["U3"]["pins"]["20"] != "RX_G_3V3":
        errs.append("ESP-pinnar ändrade")
    n = len(SIM_COPY) + len(SIM_MPN) + len(SIM_RELAY_PINS)
    check("0 design", "Simuleringens värden/nät/MPN = scripts/design.py", not errs,
          "%d poster, %d avvikelser" % (n, len(errs)), "0 avvikelser", "; ".join(errs))


def fit_pesd():
    """Fit the anti-series PESD model to the datasheet max clamping points."""
    vbr, rs = 8.7, 0.18
    for _ in range(6):
        PARAMS.update(PESD_BV=vbr, PESD_RS=rs)
        net = header("PESD fit") + "Itest 0 a DC 0\nX1 a 0 PESD\n"
        d = dc("pesd_fit", net, "Itest", 1e-3, 12.0, 1e-3, ["v(a)"])
        i, va = d["v-sweep"] if "v-sweep" in d else d[list(d)[0]], d["v(a)"]
        v1, v12 = np.interp(1.0, i, va), np.interp(12.0, i, va)
        e1, e12 = v1 - 10.0, v12 - 14.0
        rs -= (e12 - e1) / 11 / 2
        vbr -= e1
        if abs(e1) < 5e-3 and abs(e12) < 5e-3:
            break
    vbr1ma = float(np.interp(1e-3, i, va))
    RESULTS["info"]["pesd_model"] = dict(BV=vbr, RS=rs, VCL_1A=float(v1), VCL_12A=float(v12), VBR_1mA=vbr1ma)
    check("6 ESD", "PESD-modell: VCL @ 1 A / 12 A", abs(v1 - 10) < 0.1 and abs(v12 - 14) < 0.1,
          "%.2f / %.2f V" % (v1, v12), "10 / 14 V (datablad max)")
    check("6 ESD", "PESD-modell: VBR @ 1 mA inom datablad", 5.5 <= vbr1ma <= 9.5, "%.2f V" % vbr1ma, "5,5–9,5 V")


def fit_smaj():
    bv, rs = 17.6, 0.4
    for _ in range(5):
        PARAMS.update(SMAJ_BV=bv, SMAJ_RS=rs)
        net = header("SMAJ fit") + "Itest 0 a DC 0\nD1 0 a DSMAJ15A\n"
        d = dc("smaj_fit", net, "Itest", 1e-3, 20.0, 1e-3, ["v(a)"])
        i, va = d[list(d)[0]], d["v(a)"]
        e = np.interp(16.4, i, va) - 24.4
        rs -= e / 16.4
        if abs(e) < 5e-3:
            break
    vbr1 = float(np.interp(1e-3, i, va))
    RESULTS["info"]["smaj_model"] = dict(BV=bv, RS=rs, VC_16A4=float(np.interp(16.4, i, va)), VBR_1mA=vbr1)
    check("5 Kraft", "SMAJ15A-modell: VC @ 16,4 A / VBR @ 1 mA", abs(np.interp(16.4, i, va) - 24.4) < 0.05 and 16.7 <= vbr1 <= 18.5,
          "%.2f V / %.2f V" % (np.interp(16.4, i, va), vbr1), "24,4 V max / 16,7–18,5 V")


def fit_dexp(rise_1090, t_half, front_def=False):
    """Double exponential i = k(exp(-t/t2) - exp(-t/t1)) normalised to peak 1.
    rise_1090: 10-90 % time (front_def: T1 = 1.25*(t90-t10) as for 8/20)."""
    def shape(t1, t2):
        tt = np.linspace(0, 20 * t2, 400001)
        w = np.exp(-tt / t2) - np.exp(-tt / t1)
        w /= w.max()
        k = np.argmax(w)
        t10 = np.interp(0.1, w[:k + 1], tt[:k + 1]); t90 = np.interp(0.9, w[:k + 1], tt[:k + 1])
        t50 = np.interp(0.5, w[k:][::-1], tt[k:][::-1])
        if front_def:
            T1 = 1.25 * (t90 - t10); o1 = t10 - 0.1 * T1
            return T1, t50 - o1
        return t90 - t10, t50
    def f(x):
        a, b = shape(math.exp(x[0]), math.exp(x[1]))
        return [math.log(a / rise_1090), math.log(b / t_half)]
    x = fsolve(f, [math.log(rise_1090 / 3), math.log(t_half * 1.4)])
    t1, t2 = math.exp(x[0]), math.exp(x[1])
    tt = np.linspace(0, 20 * t2, 400001)
    k = 1.0 / np.max(np.exp(-tt / t2) - np.exp(-tt / t1))
    return t1, t2, k, shape(t1, t2)


# ------------------------------------------------------------------ 1. RX
WHITE = [0x41, 0x0F, 0x00, 0x08, 0x00, 0x58]
GREEN = [0x00, 0x00, 0x1D, 0x00, 0x55, 0x72]


def driver(n, src_node, out, kind, pwl):
    if kind == "pp":
        return "V%s %s 0 %s\nR%s %s %s 220\n" % (n, src_node, pwl, n, src_node, out)
    # open collector: switch to GND (50 Ohm) while the data is low
    return ("V%s %s 0 %s\nB%sinv %s_i 0 V=5-v(%s)\nS%s %s 0 %s_i 0 SOC\n"
            ".model SOC SW (VT=2.5 VH=0.1 RON=50 ROFF=1e9)\n" % (n, src_node, pwl, n, n, src_node, n, out, n))


def sim_rx():
    pw, tend = uart_pwl(WHITE, 5.0, 0.0, 200e-6)
    pg, _ = uart_pwl(GREEN, 5.0, 0.0, 200e-6)
    tstop = tend + 300e-6
    cases = [
        # key, line, driver, panel/agg pull-up at the far end, R2 fitted, relay state, label, informative
        # Divider = design.py (22k/39k). ESP internal pull-up OFF in all checks (firmware); G1p/V5p show it ON.
        ("V1", "vit", "pp", False, False, "esp", "vit push-pull, ESP-läge, ingen upp-pull", False),
        ("V2", "vit", "pp", True, False, "bypass", "vit push-pull, bypass: + R11, D5, kabel, aggregat 10k upp", False),
        ("V3", "vit", "pp", True, False, "esp", "vit push-pull, ESP-läge, 10k upp-pull i panelen", False),
        ("V4", "vit", "oc", False, True, "esp", "vit open-collector, R2 10k monterad, ESP-läge", False),
        ("V5", "vit", "oc", True, False, "esp", "vit open-collector, 10k upp i panelen, R2 ej monterad", False),
        ("V6", "vit", "oc", False, False, "bypass", "vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11)", False),
        ("G1", "gron", "pp", True, False, "-", "grön push-pull, 10k upp i panelingången", False),
        ("G2", "gron", "pp", False, False, "-", "grön push-pull, panelingång utan upp-pull", False),
        ("G3", "gron", "oc", True, False, "-", "grön open-collector, 10k upp i panelingången", False),
        ("G1p", "gron", "pp", True, False, "-", "grön push-pull, GPIO6 intern pull-up 45k PÅ (inte huvudfall)", True),
        ("V5p", "vit", "oc", True, False, "esp", "vit open-collector, 10k upp i panelen, GPIO5 intern pull-up 45k PÅ (inte huvudfall)", True),
    ]
    figs = []
    for key, line, kind, pu, r2, relay, label, prop in cases:
        net = header("RX %s: %s" % (key, label)) + "Vp5 p5 0 5\nVp3 p3 0 3.3\nVext vext 0 5\n"
        if line == "vit":
            net += driver("pan", "src", "p0", kind, pwl_str(pw))
            net += cable("cp", "p0", "vit_panel")
            if pu:
                net += "Rpu p0 vext 10k\n"
            net += "XD3 vit_panel 0 PESD\nR3 vit_panel rx %g\nR4 rx 0 %g\n" % (V["R3"], V["R4"]) + esp_pin("w", "rx", pullup=prop)
            if r2:
                net += "R2 vit_panel p5 %g\n" % V["R2"]
            if relay == "bypass":
                net += ("Snc vit_panel vit_agg one 0 SWC\nVone one 0 1\nR11 vit_agg p5 %g\nXD5 vit_agg 0 PESD\n" % V["R11"]
                        + cable("ca", "vit_agg", "agg_in") + "Ragg agg_in vext 10k\nCagg agg_in 0 10p\n")
            probe, sent, ldriv = "v(vit_panel)", WHITE, "VIT_PANEL"
        else:
            net += driver("agg", "src", "g0", kind, pwl_str(pg))
            net += cable("cg", "g0", "gron") + cable("cp", "gron", "pan_in") + "Cpan pan_in 0 10p\n"
            if pu:
                net += "Rpu pan_in vext 10k\n"
            net += "XD4 gron 0 PESD\nR5 gron rx %g\nR6 rx 0 %g\n" % (V["R5"], V["R6"]) + esp_pin("g", "rx", pullup=prop)
            probe, sent, ldriv = "v(gron)", GREEN, "GRON"
        d = tran("rx_%s" % key, net, [probe, "v(rx)"], 0.1e-6, tstop)
        t, v = d["time"], d["v(rx)"]
        m = t > 150e-6
        vhi = float(np.max(v[m])); vlo = float(np.min(v[m]))
        # steady high level = median of samples near the end (idle)
        vidle = float(np.median(v[(t > tend + 100e-6)]))
        mod = "1 RX" if not prop else "1 RX pull-up på"
        tag = "%s %s" % (key, label)
        okh = LIMITS["esp_vih"][0] <= vidle and vhi <= LIMITS["esp_vmax"][0]
        if prop:
            et = edge_time(t[m], v[m], vlo, vidle)
            got = decode_uart(t, v, LIMITS["esp_vih"][0], LIMITS["esp_vil"][0], 150e-6, len(sent))
            info(mod, tag + ": hög/låg/flank/byte", "%.3f / %.3f V, %.2f µs, %s" % (vidle, vlo, et * 1e6, hexs(got)),
                 "jämför VIH 2,475 V, VIL 0,825 V, 5,2 µs; firmware stänger av pull-upen (gpio_pullup_dis)")
        else:
            check(mod, tag + ": hög nivå vid ESP", okh, "%.3f V (topp %.3f)" % (vidle, vhi),
                  "≥ %.3f och ≤ %.2f V" % (LIMITS["esp_vih"][0], LIMITS["esp_vmax"][0]))
            check(mod, tag + ": låg nivå vid ESP", vlo <= LIMITS["esp_vil"][0], "%.3f V" % vlo, "≤ %.3f V" % LIMITS["esp_vil"][0])
            et = edge_time(t[m], v[m], vlo, vidle)
            check(mod, tag + ": flanktid 10–90 %", et < LIMITS["edge_frac"][0] * TBIT, "%.2f µs" % (et * 1e6),
                  "< %.1f µs" % (LIMITS["edge_frac"][0] * TBIT * 1e6))
            got = decode_uart(t, v, LIMITS["esp_vih"][0], LIMITS["esp_vil"][0], 150e-6, len(sent))
            check(mod, tag + ": avkodade byte", got == sent, hexs(got), hexs(sent))
        figs.append((key, label, t, d[probe], v, ldriv))
    for grp, keys in (("vit", ("V1", "V2", "V4", "V5", "V6")), ("gron", ("G1", "G2", "G3", "G1p"))):
        sel = [f for f in figs if f[0] in keys]
        fig, ax = plt.subplots(len(sel), 1, figsize=(11, 2.3 * len(sel)), sharex=True)
        for a, (key, label, t, vl, vr, ldriv) in zip(ax, sel):
            a.plot(t * 1e3, vl, label=ldriv + " (5 V)", color=SER[0])
            a.plot(t * 1e3, vr, label="ESP-pinne", color=SER[1])
            limline(a, LIMITS["esp_vih"][0], "VIH 2,475 V"); limline(a, LIMITS["esp_vil"][0], "VIL 0,825 V")
            a.set_title("%s: %s (delare %s)" % (key, label, DIV), loc="left"); a.set_ylabel("V"); a.set_ylim(-0.3, 5.6)
        ax[0].legend(loc="upper right", ncol=2); ax[-1].set_xlabel("ms")
        save(fig, "rx_%s.png" % grp)
    # zoom on one bit edge for V4 (open-collector + R2: slowest edge)
    key, label, t, vl, vr, _ = [f for f in figs if f[0] == "V4"][0]
    fig, ax = plt.subplots(figsize=(9, 3.3))
    z = (t > 200e-6 + TBIT - 2e-6) & (t < 200e-6 + TBIT + 12e-6)
    ax.plot((t[z] - 200e-6 - TBIT) * 1e6, vl[z], label="VIT_PANEL"); ax.plot((t[z] - 200e-6 - TBIT) * 1e6, vr[z], label="RX_W_3V3")
    limline(ax, LIMITS["esp_vih"][0], "VIH"); limline(ax, LIMITS["esp_vil"][0], "VIL")
    ax.set_xlabel("µs efter bitgräns"); ax.set_ylabel("V"); ax.legend(loc="lower right")
    ax.set_title("V4 open-collector + R2: stigande flank (långsammast)", loc="left")
    save(fig, "rx_edge_oc_r2.png")


# ------------------------------------------------------------------ 2. TX
def tx_net(frame_pwl, vcc, rout, r1=None, rpu=10e3):
    r1 = V["R1"] if r1 is None else r1
    return (header("TX") + "Vcc vcc 0 %g\nVp3 p3 0 3.3\nVext vext 0 5\n" % vcc
            + "Vtx gp 0 %s\nRgpio gp tx3 17\nR7 tx3 p3 %g\nCin tx3 0 4p\n" % (frame_pwl, V["R7"])
            + "Voen oen 0 0\nX2 tx3 oen tx5 vcc 0 AHCT125 ROUT=%g\n" % rout
            + "Vit tx5 tx5b 0\nR1 tx5b txdrv %g\nSno txdrv vit_agg one 0 SWC\nVone one 0 1\n" % r1
            + "XD5 vit_agg 0 PESD\nR11 vit_agg vcc %g\n" % V["R11"]
            + cable("ca", "vit_agg", "agg_in") + "Ragg agg_in vext %g\nCagg agg_in 0 10p\n" % rpu)


def sim_tx():
    frame = [0x41, 0x0F, 0x80, 0x08, 0x00, 0xD8]
    p, tend = uart_pwl(frame, 3.3, 0.0, 200e-6, tr=5e-9)
    res = {}
    r1lab = "R1 %s" % fr(V["R1"])
    for key, vcc, rout, r1, lab, prop in (("T1", 5.0, 50, None, "VCC 5,0 V, Rut 50 Ω (typ)", False),
                                         ("T2", 4.75, 87, None, "VCC 4,75 V, Rut 87 Ω (värsta VOH)", False),
                                         ("T3", 5.25, 25, None, "VCC 5,25 V, Rut 25 Ω (stark, toppström)", False),
                                         ("T3old", 5.25, 25, 100, "JÄMFÖRELSE tidigare R1 = 100 Ω, VCC 5,25 V, Rut 25 Ω", True)):
        d = tran("tx_%s" % key, tx_net(pwl_str(p), vcc, rout, r1), ["v(tx3)", "v(tx5)", "v(agg_in)", "i(Vit)"],
                 0.02e-6, tend + 300e-6, 0.02e-6)
        t, v = d["time"], d["v(agg_in)"]
        m = t > 150e-6
        vhi = float(np.median(v[t > tend + 100e-6])); vlo = float(np.min(v[m]))
        ipk = float(np.max(np.abs(d["i(Vit)"])))
        mod = "2 TX" if not prop else "2 TX jämförelse"
        if prop:
            got = decode_uart(t, v, LIMITS["agg_vih"][0], LIMITS["agg_vil"][0], 150e-6, len(frame))
            et = edge_time(t[m], v[m], vlo, vhi)
            info(mod, "%s: nivåer/flank/ram/toppström" % lab, "%.2f/%.2f V, %.2f µs, %s, %.1f mA" % (vhi, vlo, et * 1e6, hexs(got), ipk * 1e3))
        else:
            lab2 = "%s, %s, aggregatets upp-pull 10k (ANTAGET)" % (lab, r1lab)
            check(mod, "%s %s: hög nivå vid aggregatet" % (key, lab2), vhi >= LIMITS["agg_vih"][0], "%.3f V" % vhi, "≥ 3,5 V (ANTAGET)")
            check(mod, "%s %s: låg nivå vid aggregatet" % (key, lab2), vlo <= LIMITS["agg_vil"][0], "%.3f V" % vlo, "≤ 1,5 V (ANTAGET)")
            et = edge_time(t[m], v[m], vlo, vhi)
            check(mod, "%s %s: flanktid 10–90 %%" % (key, lab2), et < LIMITS["edge_frac"][0] * TBIT, "%.2f µs" % (et * 1e6), "< 5,2 µs")
            got = decode_uart(t, v, LIMITS["agg_vih"][0], LIMITS["agg_vil"][0], 150e-6, len(frame))
            check(mod, "%s %s: avkodad ram vid aggregatet" % (key, lab2), got == frame, hexs(got), hexs(frame))
            # pulse width of the current above IO 25 mA
            over = np.diff(t)[np.abs(d["i(Vit)"][:-1]) > LIMITS["ahct_io"][0]]
            info(mod, "%s %s: toppström 74AHCT-utgång" % (key, lab2), "%.1f mA (> 25 mA i %.0f ns per flank)" % (ipk * 1e3, over.sum() / (2 * 6 * 4) * 1e9 if len(over) else 0),
                 "IO ±25 mA är kontinuerlig abs max (TI); laddning av 200 pF kabel. Medelström ≪ 25 mA.")
        res[key] = (t, d)
    # sensitivity: the aggregate's pull-up is not measured. Low level vs pull-up, worst VOL (Rut 87 Ω).
    rows = []
    for rpu in (10e3, 4.7e3, 2.2e3, 1e3):
        d = tran("tx_pu_%g" % rpu, tx_net(pwl_str(p), 4.75, 87, None, rpu), ["v(agg_in)"], 0.05e-6, tend + 300e-6, 0.05e-6)
        t, v = d["time"], d["v(agg_in)"]
        vlo = float(np.min(v[t > 150e-6]))
        got = decode_uart(t, v, LIMITS["agg_vih"][0], LIMITS["agg_vil"][0], 150e-6, len(frame))
        rows.append(dict(rpu=rpu, vlo=vlo, ok=got == frame))
        info("2 TX svep", "Aggregatets upp-pull %s (ANTAGET okänd), %s, Rut 87 Ω: låg nivå / ram" % (fr(rpu), r1lab),
             "%.3f V / %s" % (vlo, hexs(got)), "jämför VIL 1,5 V (ANTAGET)")
    RESULTS["info"]["tx_pullup_sweep"] = rows
    fig, ax = plt.subplots(2, 1, figsize=(11, 5.5), sharex=False)
    t, d = res["T2"]
    ax[0].plot(t * 1e3, d["v(tx3)"], label="GPIO4 TX_3V3"); ax[0].plot(t * 1e3, d["v(agg_in)"], label="aggregatingång (efter 2 m)")
    limline(ax[0], 3.5, "VIH agg 3,5 V (ANTAGET)"); limline(ax[0], 1.5, "VIL agg 1,5 V")
    ax[0].set_title("TX T2 (VCC 4,75 V, Rut 87 Ω, R1 %s, aggregat 10k upp ANTAGET): ram 41 0F 80 08 00 D8" % fr(V["R1"]), loc="left"); ax[0].legend(loc="lower right"); ax[0].set_xlabel("ms"); ax[0].set_ylabel("V")
    for key, c in (("T3", SER[2]), ("T3old", SER[3])):
        t, d = res[key]
        z = (t > 200e-6 - 0.2e-6) & (t < 200e-6 + 1.0e-6)
        ax[1].plot((t[z] - 200e-6) * 1e9, -d["i(Vit)"][z] * 1e3, color=c, label=("T3 R1 %s" % fr(V["R1"])) if key == "T3" else "tidigare R1 100 Ω")
    limline(ax[1], -25, "−25 mA (IO abs max, kontinuerlig)")
    ax[1].set_xlabel("ns efter startbitens flank"); ax[1].set_ylabel("mA ut ur 74AHCT"); ax[1].legend(loc="lower right")
    ax[1].set_title("Utgångsström vid fallande flank in i 2 m kabel", loc="left")
    save(fig, "tx_9600.png")


# ------------------------------------------------------------------ power-chain building blocks (used in 3, 5)
C_DERATE = dict(C1=0.5, C4=0.7, C5=0.7, C6=0.6, C7=0.6, C8=0.6)


def power_block(esr=1.0, c12=True, tvs="DSMAJ15A", ptc=0.2):
    s = ("Rptc a12 f12 %g\nD1 f12 vin DSS34\nVd2 vin vd2 0\nD2 0 vd2 %s\n" % (ptc, tvs)
         + "C1 vin 0 %g\nC2 vin 0 %g\n" % (V["C1"] * C_DERATE["C1"], V["C2"]))
    if c12:
        s += "C12 vin c12a %g\nR12esr c12a c12b %g\nL12esl c12b 0 5n\n" % (V["C12"], esr)
    s += """* --- AP63205 averaged model (ANTAGET, see SIM.md) ---
Vone1 one1 0 1
Suv one1 en vin 0 SWUV
Ren en 0 1Meg
Css ss 0 1u
Rss ss 0 1G
Bss 0 ss I = v(en)*0.25e-3*min(1, max(0, (1.0-v(ss))*50)) - (1-v(en))*1e-3*v(ss)
Bref ref5 0 V = min(5*v(ss), v(vin)-0.3)
Bbk 0 p5 I = v(en)*max(0, min(2.8, 50*(v(ref5)-v(p5))))
Bin vin 0 I = v(en)*max(0, min(2.8, 50*(v(ref5)-v(p5))))*v(p5)/(0.85*max(v(vin),3))
Dbk p5 vin DBODY
"""
    s += "C4 p5 0 %g\nC5 p5 0 %g\nC6 p5 0 %g\nC11 p5 0 %g\n" % (
        V["C4"] * C_DERATE["C4"], V["C5"] * C_DERATE["C5"], V["C6"] * C_DERATE["C6"], V["C11"])
    s += """* --- AP2114H-3.3 averaged model (ANTAGET foldback shape) ---
Bref3 ref3 0 V = min(3.3, v(p5)-0.375)
Blo 0 p3 I = max(0, min(0.05+0.35*v(p3), 50*(v(ref3)-v(p3))))
Bli p5 0 I = max(0, min(0.05+0.35*v(p3), 50*(v(ref3)-v(p3)))) + 65u*min(1, v(p5)/2)
Dldo p3 p5 DBODY
"""
    s += "C7 p3 0 %g\nC8 p3 0 %g\nC9 p3 0 %g\n" % (V["C7"] * C_DERATE["C7"], V["C8"] * C_DERATE["C8"], V["C9"])
    s += "Besp p3 0 I = min(1, max(v(p3),0)/2.8)*v(iesp)\n"
    s += "R8 p5 oe_chain %g\nR9 oe_chain fb_chain %g\nR10 fb_chain 0 %g\n" % (V["R8"], V["R9"], V["R10"])
    return s


# ------------------------------------------------------------------ 3. idle / bypass / changeover / power loss
def contact_pwl(t_make, t_release, bounce=True):
    """Return (nc, no) PWL point lists. Operate: NC opens t_make-0.3 ms, NO first make t_make,
    then two opens of 50 us within 0.5 ms (ANTAGET). Release: NO opens t_release, NC makes +0.3 ms,
    then two opens of 50 us within 0.5 ms."""
    e = 1e-6
    nc = [(0, 1), (t_make - 0.3e-3, 1), (t_make - 0.3e-3 + e, 0), (t_release + 0.3e-3, 0), (t_release + 0.3e-3 + e, 1)]
    no = [(0, 0), (t_make, 0), (t_make + e, 1)]
    if bounce:
        for a, b in ((0.10e-3, 0.15e-3), (0.30e-3, 0.35e-3)):
            no += [(t_make + a, 1), (t_make + a + e, 0), (t_make + b, 0), (t_make + b + e, 1)]
    no += [(t_release, 1), (t_release + e, 0)]
    if bounce:
        nc2 = nc[:-1] + [nc[-1]]
        for a, b in ((0.10e-3, 0.15e-3), (0.30e-3, 0.35e-3)):
            nc2 += [(t_release + 0.3e-3 + a, 1), (t_release + 0.3e-3 + a + e, 0), (t_release + 0.3e-3 + b, 0), (t_release + 0.3e-3 + b + e, 1)]
        nc = nc2
    return nc, no


def sim_idle():
    tstop = 0.20
    T_ALIVE, T_EN, T_TX, T_CUT = 50e-3, 55e-3, 100e-3, 140e-3
    t_make = T_EN + LIMITS["relay_top"][0]
    frames_t = [10e-3 + 20e-3 * k for k in range(10)]

    def build(t_release, frames):
        pts = [(0.0, 0.0), (5e-3, 0.0), (5e-3 + 20e-9, 5.0)]  # panel drives low 0-5 ms at start-up
        for tf in frames:
            pp, _ = uart_pwl(WHITE, 5.0, 0.0, tf, start=[pts[-1]])
            pts += pp[1:]
        tx, _ = uart_pwl([0x41, 0x0F, 0x80, 0x08, 0x00, 0xD8], 1.0, 0.0, T_TX)
        nc, no = contact_pwl(t_make, t_release)
        net = header("Idle / bypass / changeover / 12 V loss") + f"""
* 12 V feed, disconnected (Hi-Z) at {T_CUT*1e3:.0f} ms
V12 s12 0 12
Vcut cut 0 PWL(0 1 {T_CUT} 1 {T_CUT+1e-6} 0)
Scut s12 a12c cut 0 SWC
Rcab a12c a12 0.3
Viesp iesp 0 0.08
""" + power_block() + f"""
* ---- ESP pins: driven while alive (50 ms ->). ESP 'hangs' at {T_CUT*1e3:.0f} ms with GPIO3 high:
*      it keeps following +3V3 until the rail collapses (worst case for the bypass)
Valive alive 0 PWL(0 0 {T_ALIVE} 0 {T_ALIVE+1e-6} 1)
Ven3 en3 0 PWL(0 0 {T_EN} 0 {T_EN+1e-6} 1)
Bg3 g3s 0 V = v(p3)*v(en3)
Sg3 g3s relay_en alive 0 SWE
Vtxp txp 0 {pwl_str(tx)}
Btx txs 0 V = v(p3)*v(txp)
Stx txs tx3 alive 0 SWE
R7 tx3 p3 {V['R7']}
* ---- relay coil and driver ----
R12 relay_en relay_g {V['R12']}
R13 relay_g 0 {V['R13']}
M1 coil relay_g 0 0 AO3400A
Lk p5 cl 100m
Rk cl coil_i 237
Vik coil_i coil 0
D7 coil p5 D1N4148
* ---- contacts (timing ANTAGET, see contact_pwl) ----
Vnc nc_ctl 0 {pwl_str(nc)}
Vno no_ctl 0 {pwl_str(no)}
SNCA vit_panel vit_agg nc_ctl 0 SWC
SNOA tx_drv vit_agg no_ctl 0 SWC
SNOB tx_oe_n 0 no_ctl 0 SWC
R8b tx_oe_n p5 {V['R8']}
R9b tx_oe_n relay_fb {V['R9']}
R10b relay_fb 0 {V['R10']}
X2 tx3 tx_oe_n tx5 p5 0 AHCT125 ROUT=50
R1 tx5 tx_drv {V['R1']}
* ---- panel (white) ----
Vpan srcp 0 {pwl_str(pts)}
Rsp srcp p0 220
{cable('cp', 'p0', 'vit_panel')}
XD3 vit_panel 0 PESD
R3 vit_panel rx_w {V['R3']}
R4 rx_w 0 {V['R4']}
{esp_pin('w', 'rx_w')}
* ---- aggregate side (white) ----
R11 vit_agg p5 {V['R11']}
XD5 vit_agg 0 PESD
{cable('ca', 'vit_agg', 'agg_in')}
Ragg agg_in vext 10k
Cagg agg_in 0 10p
Vext vext 0 5
* ---- green: aggregate idle high, straight through ----
Vgr gsrc 0 5
Rgs gsrc g0 220
{cable('cg', 'g0', 'gron')}
{cable('cq', 'gron', 'pan_g')}
Rpg pan_g vext 10k
XD4 gron 0 PESD
R5 gron rx_g {V['R5']}
R6 rx_g 0 {V['R6']}
{esp_pin('g', 'rx_g')}
"""
        return net
    vec = ["v(vit_panel)", "v(vit_agg)", "v(agg_in)", "v(tx3)", "v(tx_oe_n)", "v(relay_fb)", "v(nc_ctl)", "v(no_ctl)",
           "i(Vik)", "v(p5)", "v(p3)", "v(vin)", "v(relay_g)", "v(rx_w)", "v(rx_g)", "v(coil)"]
    # pass 1: find when the coil current falls below the release level after the 12 V cut
    d1 = tran("idle_pass1", build(0.19, frames_t), vec, 2e-6, tstop, 2e-6)
    t, ic = d1["time"], d1["i(Vik)"]
    irel = LIMITS["relay_vrel"][0] / 237
    k = np.where((t > T_CUT) & (ic < irel))[0]
    t_cross = float(t[k[0]])
    t_release = t_cross + 0.5e-3
    win_rel = (t_release - 0.2e-3, t_release + 1.3e-3)
    frames2 = [tf for tf in frames_t if not (tf < win_rel[1] + 1e-3 and tf + 6 * 10 * TBIT > win_rel[0] - 1e-3)]
    d = tran("idle_failsafe", build(t_release, frames2), vec, 2e-6, tstop, 2e-6)
    t, ic = d["time"], d["i(Vik)"]
    k2 = np.where((t > T_CUT) & (ic < irel))[0]
    t_cross2 = float(t[k2[0]])
    RESULTS["info"]["idle_timing"] = dict(t_make_ms=t_make * 1e3, t_coil_below_release_ms=t_cross2 * 1e3, t_release_ms=t_release * 1e3,
                                          frames_ms=[round(f * 1e3, 2) for f in frames2])
    check("3 Vila", "Tvåpass-konsistens: spolström < 10 % efter 12 V-bortfall", abs(t_cross2 - t_cross) < 50e-6,
          "%.3f / %.3f ms" % (t_cross * 1e3, t_cross2 * 1e3), "skillnad < 50 µs")
    vp, va, vai = d["v(vit_panel)"], d["v(vit_agg)"], d["v(agg_in)"]
    nc, no, oe = d["v(nc_ctl)"], d["v(no_ctl)"], d["v(tx_oe_n)"]
    p5, p3 = d["v(p5)"], d["v(p3)"]
    VIH, VIL = LIMITS["agg_vih"][0], LIMITS["agg_vil"][0]
    # (a)
    m = (t > 0.2e-3) & (t < t_make - 0.3e-3)
    err = float(np.max(np.abs(va[m] - vp[m])))
    check("3a Vila", "Reset/relä släppt: VIT_AGG följer VIT_PANEL 0–%.1f ms" % ((t_make - 0.3e-3) * 1e3), err < 0.1, "max %.4f V" % err, "< 0,1 V")
    m0 = (t > 0.3e-3) & (t < 4.9e-3)
    check("3a Vila", "Paneluppstart (panel driver låg 0–5 ms) syns låg vid aggregatet", float(np.max(vai[m0])) <= VIL,
          "max %.3f V" % float(np.max(vai[m0])), "≤ 1,5 V")
    nfa = sum(1 for tf in frames2 if tf + 6.5e-3 < t_make - 0.3e-3)
    got = decode_uart(t, vai, VIH, VIL, 6e-3, 6 * nfa, t_make - 0.3e-3)
    check("3a Vila", "Panelramar avkodade vid aggregatingången i bypass (%d ramar)" % nfa, got == WHITE * nfa, hexs(got[:6]) + " ×%d" % nfa, hexs(WHITE))
    # (b)
    m2 = (t > t_make + 1e-3) & (t < T_TX - 0.05e-3)
    check("3b Vila", "ESP-läge utan sändning: VIT_AGG hög", float(np.min(va[m2])) > VIH, "min %.3f V" % float(np.min(va[m2])), "> 3,5 V")
    got = decode_uart(t, vai, VIH, VIL, T_TX - 0.05e-3, 6, T_CUT)
    check("3b Vila", "ESP-ram 41 0F 80 08 00 D8 når aggregatet i ESP-läge", got == [0x41, 0x0F, 0x80, 0x08, 0x00, 0xD8], hexs(got), "41 0F 80 08 00 D8")
    got = decode_uart(t, d["v(rx_w)"], LIMITS["esp_vih"][0], LIMITS["esp_vil"][0], t_make + 1e-3, 6, t_make + 1e-3 + 20e-3)
    check("3b Vila", "ESP tar emot panelramen i ESP-läge", got == WHITE, hexs(got), hexs(WHITE))
    # (c)
    both = bool(np.any((nc > 0.5) & (no > 0.5)))
    check("3c Omslag", "NC_A och NO_A aldrig slutna samtidigt (även med studs)", not both, "överlapp %s" % ("ja" if both else "0"), "0")
    pw = p5 > 4.5
    bad = (nc > 0.5) & (oe < 2.0) & pw
    check("3c Omslag", "74AHCT av (OE# ≥ 2,0 V) när NC_A är sluten och +5V finns", not np.any(bad),
          "min OE# %.2f V" % float(np.min(oe[(nc > 0.5) & pw])), "≥ 2,0 V (VIH 74AHCT)")
    w1 = (t > t_make - 0.5e-3) & (t < t_make + 1.0e-3)
    check("3c Omslag", "Relädrag (%.1f–%.1f ms, studs 0,5 ms): ingen falsk startbit" % ((t_make - 0.5e-3) * 1e3, (t_make + 1e-3) * 1e3),
          float(np.min(vai[w1])) > VIH, "min %.3f V" % float(np.min(vai[w1])), "> 3,5 V")
    w2 = (t > win_rel[0]) & (t < win_rel[1])
    check("3c Omslag", "12 V-bortfall i ESP-läge: VIT_AGG hög från bortfall till NC_A sluten (%.0f–%.2f ms)" % (T_CUT * 1e3, win_rel[1] * 1e3),
          float(np.min(vai[(t > T_CUT) & (t < win_rel[1])])) > VIH, "min %.3f V" % float(np.min(vai[(t > T_CUT) & (t < win_rel[1])])), "> 3,5 V",
          "74AHCT följer +5V nedåt innan reläet släpper")
    p5_at_rel = float(np.interp(t_release, t, p5))
    mlow = (t > T_CUT) & (t < win_rel[1]) & (vai < VIH)
    if np.any(mlow):
        tl0, tl1 = float(t[mlow][0]), float(t[mlow][-1])
        k5 = np.where((t > T_CUT) & (p5 < VIH))[0]
        info("3c Omslag", "Låg nivå vid aggregatet efter 12 V-bortfall i ESP-läge", "%.2f–%.2f ms (%.2f ms lång); +5V < 3,5 V från %.2f ms" % (tl0 * 1e3, tl1 * 1e3, (tl1 - tl0) * 1e3, t[k5[0]] * 1e3),
             "74AHCT:s höga nivå = VCC = +5V som sjunker medan reläet fortfarande håller (NO_A sluten)")
        RESULTS["info"]["powerloss_low_ms"] = [tl0 * 1e3, tl1 * 1e3]
    info("3c Omslag", "+5V när NO_A öppnar vid strömbortfall", "%.2f V" % p5_at_rel,
         "R11 47k håller ingen nivå om +5V är borta; aggregatets egen upp-pull (ANTAGET 10k) gör det")
    # (d)
    m3 = (t > win_rel[1]) & (t < tstop)
    err3 = float(np.max(np.abs(va[m3] - vp[m3])))
    check("3d Bortfall", "12 V bort, ESP hänger med GPIO3 hög: VIT_AGG följer VIT_PANEL igen", err3 < 0.1, "max %.4f V" % err3, "< 0,1 V",
          "släpp %.2f ms efter bortfallet" % ((t_release - T_CUT) * 1e3))
    nf3 = sum(1 for tf in frames2 if tf > win_rel[1])
    got = decode_uart(t, vai, VIH, VIL, win_rel[1], 6 * nf3)
    check("3d Bortfall", "Panelramar efter släpp avkodade vid aggregatet (%d ramar)" % nf3, got == WHITE * nf3, hexs(got[:6]) + " ×%d" % nf3, hexs(WHITE))
    check("3d Bortfall", "Relä släpper inom 100 ms efter 12 V-bortfall", t_release - T_CUT < 0.1, "%.2f ms" % ((t_release - T_CUT) * 1e3), "< 100 ms (ANTAGET krav)")
    fb_open = float(np.median(d["v(relay_fb)"][(t > 20e-3) & (t < 50e-3)]))
    fb_closed = float(np.median(d["v(relay_fb)"][(t > 70e-3) & (t < 95e-3)]))
    check("3 Vila", "RELAY_FB med kontakt B öppen (hög)", LIMITS["esp_vih"][0] <= fb_open <= LIMITS["esp_vmax"][0], "%.2f V" % fb_open, "2,475–3,6 V")
    check("3 Vila", "RELAY_FB med kontakt B sluten (låg)", fb_closed <= LIMITS["esp_vil"][0], "%.3f V" % fb_closed, "≤ 0,825 V")
    m4 = t > win_rel[1] + 20e-3
    info("3d Bortfall", "Spökspänning +3V3 / +5V efter bortfall (ESP som resistiv last)",
         "%.2f / %.2f V" % (float(np.max(p3[m4])), float(np.max(p5[m4]))), "se DC-svepet för andra laster")

    fig, ax = plt.subplots(5, 1, figsize=(11, 11), sharex=True)
    ax[0].plot(t * 1e3, vp, lw=0.7, label="VIT_PANEL"); ax[0].set_ylabel("V"); ax[0].legend(loc="lower right")
    ax[0].set_title("Panel låg 0–5 ms; ESP reset till 50 ms; GPIO3 hög 55 ms; NO sluter 58 ms; ESP sänder 100 ms; 12 V bort 140 ms (ESP hänger)", loc="left")
    ax[1].plot(t * 1e3, vai, lw=0.7, color=SER[1], label="aggregatingång"); limline(ax[1], VIH, "VIH 3,5 V"); limline(ax[1], VIL, "VIL 1,5 V")
    ax[1].set_ylabel("V"); ax[1].legend(loc="lower right")
    ax[2].plot(t * 1e3, d["i(Vik)"] * 1e3, color=SER[2], label="spolström (mA)"); ax[2].plot(t * 1e3, nc * 5, color=SER[3], label="NC_A sluten (×5)")
    ax[2].plot(t * 1e3, no * 10, color=SER[4], label="NO_A sluten (×10)"); ax[2].legend(loc="center right"); ax[2].set_ylabel("mA")
    ax[3].plot(t * 1e3, d["v(vin)"], color=SER[0], label="VIN"); ax[3].plot(t * 1e3, p5, color=SER[1], label="+5V"); ax[3].plot(t * 1e3, p3, color=SER[2], label="+3V3")
    ax[3].legend(loc="upper right"); ax[3].set_ylabel("V")
    ax[4].plot(t * 1e3, oe, color=SER[0], label="TX_OE_N"); ax[4].plot(t * 1e3, d["v(relay_fb)"], color=SER[1], label="RELAY_FB (GPIO10)")
    ax[4].plot(t * 1e3, d["v(tx3)"], lw=0.6, color=SER[2], label="TX_3V3 (GPIO4)"); ax[4].legend(loc="center right"); ax[4].set_xlabel("ms"); ax[4].set_ylabel("V")
    save(fig, "idle_failsafe.png")
    fig, ax = plt.subplots(1, 2, figsize=(12, 3.8))
    for a, (lo, hi, ttl) in zip(ax, ((t_make - 0.6e-3, t_make + 1.0e-3, "Drag: break-before-make + studs 0,5 ms"),
                                    (win_rel[0] - 0.5e-3, win_rel[1] + 0.5e-3, "Släpp efter 12 V-bortfall + studs"))):
        z = (t > lo) & (t < hi)
        a.plot(t[z] * 1e3, vai[z], label="aggregatingång"); a.plot(t[z] * 1e3, nc[z] * 4.8, label="NC_A (skalad)")
        a.plot(t[z] * 1e3, no[z] * 4.6, label="NO_A (skalad)"); a.plot(t[z] * 1e3, oe[z], label="TX_OE_N"); a.plot(t[z] * 1e3, p5[z], label="+5V")
        limline(a, VIH, "VIH 3,5 V"); a.set_title(ttl, loc="left"); a.set_xlabel("ms")
    ax[0].legend(loc="lower left", fontsize=7)
    save(fig, "relay_changeover_zoom.png")


def sim_ghost():
    """DC: 12 V absent, panel white and green idle high (5 V), relay released. How far can the
    board be powered backwards through R3/R5 (ESP pin diodes) and R11?"""
    rows = []
    for gp3 in ("low", "high"):
        for resp in (35, 1e3, 10e3, 100e3, 1e6):
            net = header("ghost") + f"""
Vext vext 0 5
Vpan ps 0 5
Rsp ps vit_panel 220
Rcp vit_panel x 0.1
Snc x vit_agg one 0 SWC
Vone one 0 1
Ragg vit_agg vext 10k
R11 vit_agg p5 {V['R11']}
R3 vit_panel rx_w {V['R3']}
R4 rx_w 0 {V['R4']}
Desph1 rx_w p3 DESP
Vgr gs 0 5
Rgs gs gron 220
Rpg gron vext 10k
R5 gron rx_g {V['R5']}
R6 rx_g 0 {V['R6']}
Desph2 rx_g p3 DESP
Dldo p3 p5 DBODY
Dbk p5 vin DBODY
Rvin vin 0 1Meg
R8 p5 oe {V['R8']}
R9 oe fb {V['R9']}
R10 fb 0 {V['R10']}
Bli p5 0 I = 65u*min(1, v(p5)/2)
Resp p3 0 {resp}
Rg3 g3 relay_g {V['R12']}
R13 relay_g 0 {V['R13']}
Bg3 g3 0 V = {'v(p3)' if gp3 == 'high' else '0'}
M1 coil relay_g 0 0 AO3400A
Rk p5 coil_i 237
Vik coil_i coil 0
D7 coil p5 D1N4148
"""
            r = op("ghost_%s_%g" % (gp3, resp), net, ["v(p3)", "v(p5)", "v(vit_agg)", "i(Vik)", "i(Vpan)", "i(Vgr)"])
            rows.append(dict(gpio3=gp3, r_esp=resp, v3v3=r["v(p3)"], v5=r["v(p5)"], vit_agg=r["v(vit_agg)"],
                             i_coil=r["i(Vik)"], i_panel=-r["i(Vpan)"], i_green=-r["i(Vgr)"],
                             v_coil=r["i(Vik)"] * 237))
    RESULTS["info"]["ghost"] = rows
    vmax3 = max(r["v3v3"] for r in rows); vmax5 = max(r["v5"] for r in rows)
    vcoil = max(r["v_coil"] for r in rows)
    vagg = min(r["vit_agg"] for r in rows)
    ipan = max(r["i_panel"] for r in rows)
    check("3d Spök", "Strömlös: reläspänning kan inte nå must-release (relä kan inte dra)", vcoil < LIMITS["relay_vrel"][0],
          "max %.3f V över spolen" % vcoil, "< 0,5 V (10 %, säkert släppt)")
    check("3d Spök", "Strömlös: VIT_AGG hög trots baklängesmatning", vagg > LIMITS["agg_vih"][0], "min %.3f V" % vagg, "> 3,5 V")
    info("3d Spök", "Strömlös: extra ström ur panelens vita utgång", "max %.3f mA" % (ipan * 1e3), "via R3 + R11 + aggregatets 10k")
    r1m = [r for r in rows if r["r_esp"] >= 1e6]
    r35 = [r for r in rows if r["r_esp"] <= 35]
    check("3d Spök", "Strömlös: +3V3 ≤ 3,6 V även om ESP drar ~0 (1 MΩ)", max(r["v3v3"] for r in r1m) <= LIMITS["esp_vdd_max"][0],
          "%.2f V (35 Ω-last: %.2f V)" % (max(r["v3v3"] for r in r1m), max(r["v3v3"] for r in r35)), "≤ 3,6 V",
          "spökmatningen ger högst ~%.2f mA" % (max(r["v3v3"] / r["r_esp"] for r in rows) * 1e3))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for gp3, c in (("low", SER[0]), ("high", SER[1])):
        rr = [r for r in rows if r["gpio3"] == gp3]
        ax.semilogx([r["r_esp"] for r in rr], [r["v3v3"] for r in rr], "o-", color=c, ms=5, label="+3V3, GPIO3 %s" % ("låg" if gp3 == "low" else "= +3V3"))
        ax.semilogx([r["r_esp"] for r in rr], [r["v5"] for r in rr], "s--", color=c, ms=5, label="+5V, GPIO3 %s" % ("låg" if gp3 == "low" else "= +3V3"))
    limline(ax, 3.6, "ESP max 3,6 V"); limline(ax, 3.0, "ESP min 3,0 V")
    ax.set_xlabel("ANTAGEN last för strömlös ESP på +3V3 (Ω)"); ax.set_ylabel("V"); ax.legend(loc="upper left", fontsize=7)
    ax.set_title("Baklängesmatning utan 12 V (panel vit + grön hög)", loc="left")
    save(fig, "ghost_backfeed.png")


# ------------------------------------------------------------------ 4. relay drive
def sim_relay():
    rows, curves = [], {}
    for L in (20e-3, 50e-3, 100e-3):
        for vs, rc, vg in ((5.0, 237, 3.3), (4.75, 261, 0.8 * 3.3), (5.25, 213, 3.3)):
            net = header("relay drive") + f"""
Vs v5 0 {vs}
Vg gpio 0 PWL(0 0 1m 0 1.00001m {vg} 21m {vg} 21.00001m 0)
R12 gpio g {V['R12']}
R13 g 0 {V['R13']}
M1 coil g 0 0 AO3400A
Lk v5 cl {L}
Rk cl ci {rc}
Vik ci coil 0
D7 coil v5 D1N4148
"""
            d = tran("relay_%g_%g" % (L * 1e3, vs), net, ["v(coil)", "v(g)", "i(Vik)"], 0.5e-6, 30e-3, 0.5e-6)
            t, ic, vd = d["time"], d["i(Vik)"], d["v(coil)"]
            i_on = float(np.median(ic[(t > 18e-3) & (t < 20.9e-3)]))
            vcoil = vs - float(np.median(vd[(t > 18e-3) & (t < 20.9e-3)]))
            iop = LIMITS["relay_vop"][0] / rc
            k = np.where((t > 1e-3) & (ic >= iop))[0]
            t_op = float(t[k[0]] - 1e-3) if len(k) else float("inf")
            irel = LIMITS["relay_vrel"][0] / rc
            k = np.where((t > 21e-3) & (ic <= irel))[0]
            t_rel = float(t[k[0]] - 21e-3) if len(k) else float("inf")
            vpk = float(np.max(vd)); vgs = float(np.median(d["v(g)"][(t > 5e-3) & (t < 20e-3)]))
            rows.append(dict(L_mH=L * 1e3, Vs=vs, Rcoil=rc, Vgpio=vg, I_on_mA=i_on * 1e3, Vcoil=vcoil, t_to_must_operate_ms=t_op * 1e3,
                             t_to_10pct_ms=t_rel * 1e3, drain_peak=vpk, vgs=vgs))
            curves[(L, vs)] = (t, d)
    RESULTS["info"]["relay"] = rows
    worst = [r for r in rows if r["Vs"] == 4.75]
    check("4 Relä", "Spolspänning i drag vid 4,75 V, 261 Ω, GPIO 2,64 V", min(r["Vcoil"] for r in worst) >= LIMITS["relay_vop"][0],
          "%.3f V (%.1f mA)" % (min(r["Vcoil"] for r in worst), min(r["I_on_mA"] for r in worst)), "≥ 4,0 V (80 % must-operate)")
    check("4 Relä", "Spolström når must-operate före 3 ms (20–100 mH)", max(r["t_to_must_operate_ms"] for r in rows) < 3.0,
          "max %.2f ms" % max(r["t_to_must_operate_ms"] for r in rows), "< 3 ms (operate max, inkl. mekanik)",
          "elektrisk del; mekaniken ligger ovanpå (ANTAGET ryms i 3 ms)")
    check("4 Relä", "Drainspik vid frånslag (1N4148W frihjul)", max(r["drain_peak"] for r in rows) < LIMITS["drain_max"][0],
          "%.2f V" % max(r["drain_peak"] for r in rows), "< 30 V")
    check("4 Relä", "VGS i drag med GPIO VOH min (0,8 × 3,3 = 2,64 V)", min(r["vgs"] for r in worst) >= LIMITS["vgs_rds"][0],
          "%.2f V" % min(r["vgs"] for r in worst), "≥ 2,5 V")
    info("4 Relä", "Spolström vid 4,75 V (237 Ω / 261 Ω)", "%.1f / %.1f mA" % (4.75 / 237 * 1e3, min(r["I_on_mA"] for r in worst)), "Omron: 21,1 mA vid 5 V, ±10 %")
    info("4 Relä", "Tid tills spolströmmen < 10 % efter frånslag (20/50/100 mH)",
         " / ".join("%.2f" % r["t_to_10pct_ms"] for r in rows if r["Vs"] == 5.0) + " ms",
         "frihjulsdioden förlänger släppet; ingår inte i Omrons 3 ms (mätt utan diod, ej verifierat)")
    fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    for i, L in enumerate((20e-3, 50e-3, 100e-3)):
        t, d = curves[(L, 5.0)]
        ax[0].plot(t * 1e3, d["i(Vik)"] * 1e3, color=SER[i], label="%d mH" % (L * 1e3))
        ax[1].plot(t * 1e3, d["v(coil)"], color=SER[i], label="%d mH" % (L * 1e3))
    t, d = curves[(100e-3, 4.75)]
    ax[0].plot(t * 1e3, d["i(Vik)"] * 1e3, color=SER[3], ls="--", label="100 mH, 4,75 V, 261 Ω")
    limline(ax[0], 4.0 / 237 * 1e3, "must-operate 16,9 mA (237 Ω)")
    ax[0].set_ylabel("spolström mA"); ax[0].legend(loc="center right"); ax[0].set_title("G6K-2F-Y 5 V via AO3400A, 1k/100k grind, 1N4148W", loc="left")
    ax[1].set_ylabel("drain V"); limline(ax[1], 5.0, "5 V")
    ax[2].plot(t * 1e3, d["v(g)"], color=SER[0], label="VGS (GPIO 2,64 V)"); limline(ax[2], 2.5, "2,5 V"); ax[2].legend(loc="upper right")
    ax[2].set_xlabel("ms"); ax[2].set_ylabel("V")
    save(fig, "relay_drive.png")


# ------------------------------------------------------------------ 5. power chain
def power_net(src, rs=0.3, lcab=2e-6, esr=1.0, c12=True, tvs="DSMAJ15A", ptc=0.06, iesp="0.08"):
    return (header("power") + "Vs src 0 %s\nRsrc src s1 %g\nLcab s1 a12 %g\n" % (src, rs, lcab)
            + "Viesp iesp 0 %s\n" % iesp + power_block(esr, c12, tvs, ptc)
            + "Rrel p5 0 237\n")


PV = ["v(src)", "v(vin)", "v(p5)", "v(p3)", "i(Vs)", "i(Vd2)", "v(a12)"]


def sim_power():
    # (a) hot plug 12 V
    hp = {}
    for esr in (0.5, 1.0, 2.0, None):
        d = tran("pwr_hotplug_%s" % esr, power_net("PWL(0 0 0.1m 0 0.100001m 12)", esr=esr or 1.0, c12=esr is not None),
                 PV, 0.05e-6, 12e-3, 0.05e-6)
        hp[esr] = d
        t = d["time"]; vin = float(np.max(d["v(vin)"]))
        if esr is None:
            info("5a Kraft", "Hot-plug 12 V UTAN C12 (bara MLCC): VIN max", "%.2f V" % vin, "visar vad elektrolyten tillför")
        else:
            check("5a Kraft", "Hot-plug 12 V, C12 ESR %.1f Ω: VIN max" % esr, vin < LIMITS["vin_rec"][0], "%.2f V (överslag %.0f %%)" % (vin, (vin / 12 - 1) * 100), "< 32 V")
    dlo = tran("pwr_hotplug_lowR", power_net("PWL(0 0 0.1m 0 0.100001m 12)", rs=0.05, esr=2.0), PV, 0.05e-6, 2e-3, 0.05e-6)
    check("5a Kraft", "Hot-plug 12 V, källa+kabel bara 0,05 Ω (ANTAGET värsta), C12 ESR 2 Ω: VIN max", float(np.max(dlo["v(vin)"])) < LIMITS["vin_rec"][0],
          "%.2f V" % float(np.max(dlo["v(vin)"])), "< 32 V")
    d = hp[1.0]; t = d["time"]
    p5, p3 = d["v(p5)"], d["v(p3)"]
    check("5a Kraft", "Uppstart: +5V maxvärde", float(np.max(p5)) <= LIMITS["v5_max"][0], "%.3f V" % float(np.max(p5)), "≤ 5,25 V")
    check("5a Kraft", "Uppstart: +3V3 maxvärde", float(np.max(p3)) <= LIMITS["esp_vdd_max"][0], "%.3f V" % float(np.max(p3)), "≤ 3,6 V")
    k5 = np.where(p5 > 4.75)[0]; k3 = np.where(p3 > 3.0)[0]
    t5 = float(t[k5[0]] - 0.1e-3) if len(k5) else float("inf"); t3 = float(t[k3[0]] - 0.1e-3) if len(k3) else float("inf")
    check("5a Kraft", "Uppstart: tid till +5V ≥ 4,75 V / +3V3 ≥ 3,0 V", t5 < 10e-3 and t3 < 10e-3, "%.2f / %.2f ms" % (t5 * 1e3, t3 * 1e3), "< 10 ms (soft-start 4 ms)")
    mono = bool(np.all(np.diff(p3[(t > 0.1e-3) & (p3 < 3.0)]) > -1e-3))
    check("5a Kraft", "Uppstart: +3V3 stiger monotont (ingen foldback-låsning)", mono, "monoton" if mono else "dipp", "monoton")
    info("5a Kraft", "Hot-plug: toppström från källan", "%.2f A" % float(np.max(-d["i(Vs)"])), "laddar C1/C12 genom 2 µH + 0,3 Ω + PTC")
    fig, ax = plt.subplots(2, 1, figsize=(10, 6))
    for i, esr in enumerate((0.5, 1.0, 2.0, None)):
        dd = hp[esr]; z = dd["time"] < 0.4e-3
        ax[0].plot(dd["time"][z] * 1e3, dd["v(vin)"][z], color=SER[i], label="C12 ESR %.1f Ω" % esr if esr else "utan C12")
    ax[0].set_title("Hot-plug 12 V via 2 µH + 0,3 Ω: VIN", loc="left"); ax[0].legend(loc="lower right"); ax[0].set_ylabel("V")
    ax[1].plot(t * 1e3, d["v(vin)"], label="VIN"); ax[1].plot(t * 1e3, p5, label="+5V"); ax[1].plot(t * 1e3, p3, label="+3V3")
    ax[1].set_title("Uppstart (C12 ESR 1 Ω)", loc="left"); ax[1].legend(loc="center right"); ax[1].set_xlabel("ms"); ax[1].set_ylabel("V")
    save(fig, "power_hotplug.png")

    # (b) 24 V transient 1 ms and 12->24 V step, from 1 Ohm and 0.3 Ohm
    tr = {}
    for rs in (1.0, 0.3):
        for kind in ("puls", "steg"):
            src = ("PWL(0 0 0.1m 0 0.10001m 12 15m 12 15.01m 24 16m 24 16.01m 12)" if kind == "puls"
                   else "PWL(0 0 0.1m 0 0.10001m 12 15m 12 15.01m 24)")
            d = tran("pwr_24v_%s_%g" % (kind, rs), power_net(src, rs=rs, ptc=0.2), PV, 0.2e-6, 40e-3, 0.5e-6)
            tr[(kind, rs)] = d
            t = d["time"]; vin = d["v(vin)"]; itv = d["i(Vd2)"]
            m = t > 14e-3
            e = float(np.trapezoid(itv[m] * vin[m], t[m]))
            after = t > 30e-3
            ok5 = LIMITS["v5_min"][0] <= np.min(d["v(p5)"][t > 10e-3]) and np.max(d["v(p5)"][t > 10e-3]) <= LIMITS["v5_max"][0]
            ok3 = 3.0 <= np.min(d["v(p3)"][t > 10e-3]) and np.max(d["v(p3)"][t > 10e-3]) <= 3.6
            tag = "24 V %s, källa %.1f Ω" % ("1 ms" if kind == "puls" else "steg (varaktigt)", rs)
            check("5b Kraft", tag + ": VIN max", float(np.max(vin)) < LIMITS["vin_rec"][0], "%.2f V" % float(np.max(vin)), "< 32 V")
            check("5b Kraft", tag + ": +5V/+3V3 inom gräns under och efter", ok5 and ok3,
                  "%.3f–%.3f / %.3f–%.3f V" % (np.min(d["v(p5)"][t > 10e-3]), np.max(d["v(p5)"][t > 10e-3]), np.min(d["v(p3)"][t > 10e-3]), np.max(d["v(p3)"][t > 10e-3])),
                  "4,75–5,25 / 3,0–3,6 V")
            if kind == "puls":
                info("5b Kraft", tag + ": TVS toppström / energi", "%.2f A / %.0f mJ" % (float(np.max(itv)), e * 1e3),
                     "SMAJ15A 400 W @ 10/1000 µs ≈ 0,58 J (400 W × 1,44 ms, ANTAGET ekvivalens)")
            else:
                iss = float(np.median(itv[after])); pss = float(np.median((itv * vin)[after])); iin = float(np.median(-d["i(Vs)"][after]))
                check("5b Kraft", tag + ": SMAJ15A leder inte varaktigt", iss < 1e-3, "%.2f A, %.1f W i TVS; ingång %.2f A" % (iss, pss, iin),
                      "≈ 0 (24 V > VRWM 15 V)", "Varaktigt > ~16 V är inte tillåtet (README/DESIGN): PTC 1812L110 löser vid 1,95 A (tid okänd); TVS:en tål inte %.0f W i sekunder" % pss,
                      limitation=True)
    # D2 stays SMAJ15A (steg 7 decision). Hot-plug straight onto 24 V, for information only.
    dh15 = tran("pwr_hotplug24_smaj15a", power_net("PWL(0 0 0.1m 0 0.100001m 24)", rs=0.3), PV, 0.05e-6, 8e-3, 0.05e-6)
    info("5b Kraft", "Hot-plug direkt på 24 V, 0,3 Ω: VIN max (SMAJ15A)", "%.2f V" % float(np.max(dh15["v(vin)"])),
         "AP63205 abs max 35 V DC / 40 V 400 ms; varaktigt 24 V är ändå inte tillåtet")
    fig, ax = plt.subplots(2, 2, figsize=(12, 6.5), sharex=True)
    for j, kind in enumerate(("puls", "steg")):
        for i, rs in enumerate((1.0, 0.3)):
            dd = tr[(kind, rs)]; t = dd["time"]
            ax[0, j].plot(t * 1e3, dd["v(vin)"], color=SER[i], label="VIN, källa %.1f Ω" % rs)
            ax[1, j].plot(t * 1e3, dd["i(Vd2)"], color=SER[i], label="TVS-ström, %.1f Ω" % rs)
        ax[0, j].plot(t * 1e3, dd["v(p5)"], color=SER[2], lw=1, label="+5V (0,3 Ω)")
        ax[0, j].set_title("24 V %s" % ("1 ms (godkänd)" if kind == "puls" else "steg 15 ms → (inte tillåtet, dokumenterad begränsning)"), loc="left"); ax[0, j].legend(loc="center left", fontsize=7)
        ax[1, j].legend(loc="upper left", fontsize=7); ax[1, j].set_xlabel("ms")
    ax[0, 0].set_ylabel("V"); ax[1, 0].set_ylabel("A")
    save(fig, "power_24v.png")

    # (c) load sweep Wi-Fi 500 mA bursts, 12 V and 10.8 V, PTC hot-side 0.2 Ohm
    ld = {}
    for vs in (12.0, 10.8, 13.2):
        d = tran("pwr_load_%g" % vs, power_net("PWL(0 0 0.1m 0 0.10001m %g)" % vs, rs=0.3, ptc=0.2, iesp="PULSE(0.08 0.5 10m 1u 1u 2m 10m)"),
                 PV + ["v(f12)"], 0.5e-6, 40e-3, 0.5e-6)
        ld[vs] = d
        t = d["time"]; m = t > 9e-3
        check("5c Kraft", "Wi-Fi 80→500 mA, %.1f V: +3V3" % vs, 3.0 <= np.min(d["v(p3)"][m]) and np.max(d["v(p3)"][m]) <= 3.6,
              "%.3f–%.3f V" % (np.min(d["v(p3)"][m]), np.max(d["v(p3)"][m])), "3,0–3,6 V", "medelvärdesmodell: ingen loop/rippel")
        check("5c Kraft", "Wi-Fi 80→500 mA, %.1f V: +5V" % vs, LIMITS["v5_min"][0] <= np.min(d["v(p5)"][m]) and np.max(d["v(p5)"][m]) <= LIMITS["v5_max"][0],
              "%.3f–%.3f V" % (np.min(d["v(p5)"][m]), np.max(d["v(p5)"][m])), "4,75–5,25 V")
        if vs == 12.0:
            mp = (t > 10.5e-3) & (t < 11.9e-3)
            iin = float(np.median(-d["i(Vs)"][mp]))
            vptc = float(np.median((d["v(a12)"] - d["v(f12)"])[mp]))
            vdrop = float(np.median((d["v(a12)"] - d["v(vin)"])[mp]))
            # (d)
            info("5d Kraft", "PTC-spänningsfall vid 500 mA-topp (R1max 0,2 Ω)", "%.0f mV vid %.3f A in" % (vptc * 1e3, iin), "PTC 1812L110/33MR: Rmin 60 mΩ, R1max 200 mΩ (JLC)")
            check("5d Kraft", "PTC + SS34 fall vid topplast, 12 V", vdrop < 1.0, "%.0f mV" % (vdrop * 1e3), "< 1 V (ANTAGET marginal)")
            check("5d Kraft", "Ingångsström vid topplast < PTC hållström", iin < 1.1, "%.3f A" % iin, "< 1,1 A (hold, JLC)")
            RESULTS["info"]["input_current_peak_A"] = iin
            i5 = 0.5 + 0.0211 + 65e-6  # +5V load during burst (LDO in = out) + relay
    m = t > 9e-3
    vin_min = float(np.min(ld[10.8]["v(vin)"][ld[10.8]["time"] > 9e-3]))
    check("5d Kraft", "VIN vid 10,8 V källa och topplast", vin_min > 5.0 + 0.5, "%.2f V" % vin_min, "> 5,5 V (ANTAGET för 5 V ut)")
    fig, ax = plt.subplots(2, 1, figsize=(10, 5.5), sharex=True)
    for i, vs in enumerate((10.8, 12.0, 13.2)):
        dd = ld[vs]
        ax[0].plot(dd["time"] * 1e3, dd["v(p3)"], color=SER[i], label="+3V3, %.1f V in" % vs)
        ax[1].plot(dd["time"] * 1e3, -dd["i(Vs)"], color=SER[i], label="ingångsström, %.1f V" % vs)
    ax[0].set_ylim(3.2, 3.35); ax[0].legend(loc="lower right"); ax[0].set_ylabel("V")
    ax[0].set_title("Wi-Fi-toppar 500 mA (2 ms / 10 ms) på +3V3", loc="left")
    ax[1].set_ylim(0, 0.6); ax[1].legend(loc="upper right"); ax[1].set_xlabel("ms"); ax[1].set_ylabel("A")
    save(fig, "power_load.png")

    # hand calculation: buck input ripple and ESR split (C1 vs C12), 1.1 MHz
    fsw, eta = 1.1e6, 0.85
    rows = []
    for vin in (10.8, 12.0, 13.2):
        io = 0.5 + 0.0211 + 0.002  # +5V load at Wi-Fi peak
        dty = 5.0 / (vin * eta) if 5.0 / (vin * eta) < 1 else 1
        dty = min(dty, 0.95)
        irms = io * math.sqrt(dty * (1 - dty))
        c1 = V["C1"] * C_DERATE["C1"]
        dv_c = io * dty * (1 - dty) / (fsw * c1)
        zc1 = 1 / (2 * math.pi * fsw * c1) + 0.005
        for esr in (0.5, 2.0):
            share = zc1 / math.hypot(esr, 2 * math.pi * fsw * 5e-9 - 1 / (2 * math.pi * fsw * V["C12"]))
            rows.append(dict(vin=vin, duty=round(dty, 3), i_cin_rms=round(irms, 3), dv_ripple_mV=round(dv_c * 1e3, 1),
                             esr=esr, i_c12_rms_mA=round(irms * min(share, 1) * 1e3, 1)))
    RESULTS["info"]["ripple_hand"] = rows
    worst = max(r["i_c12_rms_mA"] for r in rows)
    check("5 Handräkning", "Rippelström i C12 vid 1,1 MHz (handräkning)", worst < 50, "%.1f mA rms" % worst, "< 50 mA (JLC: 50 mA @ 120 Hz, lägsta frekvensen = strängast)")
    info("5 Handräkning", "Ingångsrippel på VIN (C1 5 µF eff., handräkning)", "%.1f mV p-p" % max(r["dv_ripple_mV"] for r in rows),
         "ΔV ≈ Io·D(1−D)/(f·C); ESR i C1 ≈ 5 mΩ ANTAGET ger < 3 mV till")


# ------------------------------------------------------------------ 6. ESD + surge
def sim_esd():
    t1, t2, k, (r, h) = fit_dexp(1e-9, 60e-9)
    RESULTS["info"]["esd_pulse"] = dict(tau1_ns=t1 * 1e9, tau2_ns=t2 * 1e9, rise_ns=r * 1e9, t50_ns=h * 1e9)
    expr = "30*%g*(exp(-time/%g)-exp(-time/%g))" % (k, t2, t1)
    runs = {}
    for key, node, lab in (("vit", "vit_panel", "VIT_PANEL (D3, R3 %s → GPIO5), ESP-läge" % fr(V["R3"])),
                           ("gron", "gron", "GRON (D4, R5 %s → GPIO6), kabel båda sidor" % fr(V["R5"])),
                           ("agg", "vit_agg", "VIT_AGG (D5, R11, NO_A → R1 %s → 74AHCT), ESP-läge" % fr(V["R1"])),
                           ("agg100", "vit_agg", "JÄMFÖRELSE tidigare R1 = 100 Ω: VIT_AGG"),
                           ("agg1k", "vit_agg", "JÄMFÖRELSE R1 = 1 kΩ: VIT_AGG")):
        net = header("ESD %s" % key) + "Vp3 p3s 0 3.3\nRp3 p3s p3 0.05\nCp3 p3 0 10u\nVp5 p5s 0 5\nRp5 p5s p5 0.05\nCp5 p5 0 10u\n"
        net += "Besd 0 %s I = time > 0 ? %s : 0\nRgun %s 0 330\n" % (node, expr, node)
        if key == "vit":
            net += "Vtv vit_panel tvn 0\nXD3 tvn 0 PESD\nR3 vit_panel rx %g\nR4 rx 0 %g\nCesp rx 0 8p\nVie rx rxd 0\nDesph rxd p3 DESP\nDespl 0 rxd DESP\n" % (V["R3"], V["R4"])
            net += cable("cp", "vit_panel", "pfar") + "Rpan pfar 0 220\n"
        elif key == "gron":
            net += "Vtv gron tvn 0\nXD4 tvn 0 PESD\nR5 gron rx %g\nR6 rx 0 %g\nCesp rx 0 8p\nVie rx rxd 0\nDesph rxd p3 DESP\nDespl 0 rxd DESP\n" % (V["R5"], V["R6"])
            net += cable("cg", "gron", "gfar") + "Ragg gfar 0 220\n" + cable("cq", "gron", "qfar") + "Rpq qfar p5 10k\n"
        else:
            r1 = 100 if key == "agg100" else 1000 if key == "agg1k" else V["R1"]
            net += "Vtv vit_agg tvn 0\nXD5 tvn 0 PESD\nR11 vit_agg p5 %g\nSno vit_agg txdrv one 0 SWC\nVone one 0 1\nR1 txdrv tx5i %g\nVie tx5i tx5 0\n" % (V["R11"], r1)
            net += "Vtx tx3 0 3.3\nVoen oen 0 0\nX2 tx3 oen tx5 p5 0 AHCT125 ROUT=50\n" + cable("ca", "vit_agg", "afar") + "Ragg afar p5 10k\n"
        d = tran("esd_%s" % key, net, ["v(%s)" % node, "i(Vtv)", "i(Vie)"] + (["v(rx)"] if key in ("vit", "gron") else ["v(tx5)"]), 0.02e-9, 400e-9, 0.02e-9)
        runs[key] = (lab, d, node)
        t = d["time"]; vn = d["v(%s)" % node]
        vpk = float(np.max(vn)); itv = float(np.max(d["i(Vtv)"]))
        ie = float(np.max(np.abs(d["i(Vie)"])))
        q = float(np.trapezoid(np.abs(d["i(Vie)"]), t))
        if key in ("vit", "gron"):
            vr = float(np.max(d["v(rx)"]))
            check("6 ESD", "8 kV kontakt på %s: klämspänning vid plinten" % lab, vpk < 30, "%.1f V (TVS %.1f A)" % (vpk, itv), "< 30 V (ANTAGET, se not)",
                  "30 A > datablad 12 A @ 8/20 µs; IEC-tålighet ej omläst")
            check("6 ESD", "8 kV på %s: ström in i ESP-pinnens diod" % lab, ie < 5e-3, "%.2f mA topp, %.2f nC, pinne %.2f V" % (ie * 1e3, q * 1e9, vr),
                  "< 5 mA (ANTAGET, ingen injektionsgräns i ESP-datablad)")
        elif key == "agg":
            check("6 ESD", "8 kV på %s: klämspänning" % lab, vpk < 30, "%.1f V (TVS %.1f A)" % (vpk, itv), "< 30 V (ANTAGET)")
            over = float(np.sum(np.diff(t)[np.abs(d["i(Vie)"][:-1]) > LIMITS["ahct_iok"][0]]))
            check("6 ESD", "8 kV på VIT_AGG i ESP-läge: ström in i 74AHCT-utgången", ie < LIMITS["ahct_iok"][0],
                  "%.0f mA topp (> 20 mA i %.0f ns), %.2f nC" % (ie * 1e3, over * 1e9, q * 1e9), "≤ 20 mA (IOK abs max, TI)",
                  "IOK har ingen pulsgräns i databladet (gäller som DC-gräns); R1 %s är en kompromiss mot låg nivå vid aggregatet" % fr(V["R1"]))
            RESULTS["info"]["esd_ahct"] = dict(peak_mA=ie * 1e3, over20_ns=over * 1e9, charge_nC=q * 1e9)
        else:
            over = float(np.sum(np.diff(t)[np.abs(d["i(Vie)"][:-1]) > LIMITS["ahct_iok"][0]]))
            info("6 ESD jämförelse", "8 kV på VIT_AGG med %s: ström in i 74AHCT" % lab.split(":")[0].replace("JÄMFÖRELSE ", ""),
                 "%.1f mA topp (> 20 mA i %.0f ns), %.2f nC" % (ie * 1e3, over * 1e9, q * 1e9), "jämför IOK 20 mA")
    fig, ax = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    for i, key in enumerate(("vit", "gron", "agg", "agg100", "agg1k")):
        lab, d, node = runs[key]
        ax[0].plot(d["time"] * 1e9, d["v(%s)" % node], color=SER[i], label=lab.split(" (")[0])
        ax[1].plot(d["time"] * 1e9, np.abs(d["i(Vie)"]) * 1e3, color=SER[i], label=lab.split(" (")[0])
    ax[0].set_ylabel("V vid plint/TVS"); ax[0].legend(loc="upper right"); ax[0].set_title("IEC 61000-4-2-liknande 8 kV kontakt (30 A, 1 ns, 60 ns)", loc="left")
    limline(ax[1], 20, "IOK 20 mA (74AHCT)"); ax[1].set_yscale("log"); ax[1].set_ylim(1e-2, 500)
    ax[1].set_ylabel("mA in i ESP-diod / 74AHCT"); ax[1].set_xlabel("ns"); ax[1].legend(loc="upper right")
    save(fig, "esd_signal.png")

    # surge 8/20 100 A into VIN
    # IEEE C62.45 / IEC 61000-4-5 approximation of 8/20 us: i = I*(t/tau)^3*exp(3 - t/tau)/27*27, tau = 3.911 us
    tau = 3.911e-6
    tt = np.linspace(0, 200e-6, 200001); w = (tt / tau) ** 3 * np.exp(3 - tt / tau) / 27
    kp = np.argmax(w); t10 = np.interp(0.1, w[:kp + 1], tt[:kp + 1]); t90 = np.interp(0.9, w[:kp + 1], tt[:kp + 1])
    T1 = 1.25 * (t90 - t10); o1 = t10 - 0.1 * T1; T2 = np.interp(0.5, w[kp:][::-1], tt[kp:][::-1]) - o1
    RESULTS["info"]["surge_pulse"] = dict(tau_us=tau * 1e6, T1_us=T1 * 1e6, T2_us=T2 * 1e6, peak=float(w.max()))
    sexpr = "100*((time-10m)/%g)**3*exp(3-(time-10m)/%g)/27" % (tau, tau)
    res = {}
    for tvs, lab in (("DSMAJ15A", "SMAJ15A"),):
        net = power_net("PWL(0 0 0.1m 0 0.10001m 12)", rs=0.3, ptc=0.2) + "Bsurge 0 vin I = time > 10m ? %s : 0\n" % sexpr
        d = tran("surge_vin", net, PV, 0.05e-6, 10.2e-3, 0.05e-6)
        t = d["time"]; m = t > 9.99e-3
        vpk = float(np.max(d["v(vin)"][m])); ipk = float(np.max(d["i(Vd2)"][m]))
        e = float(np.trapezoid((d["i(Vd2)"] * d["v(vin)"])[m], t[m]))
        check("6 Surge", "8/20 µs 100 A in i VIN: VIN max", vpk <= LIMITS["vin_abs400"][0], "%.1f V (TVS %.0f A, %.0f mJ)" % (vpk, ipk, e * 1e3),
              "≤ 40 V (AP63205 abs max 400 ms)", "SMAJ15A:s 8/20-tålighet saknas i underlaget; modellens RS är anpassad vid 16 A. 100 A-surge ligger utanför vad dongeln är byggd för (README/DESIGN)",
              limitation=True)
        p5 = d["v(p5)"][m]
        info("6 Surge", "8/20 µs 100 A: +5V / +3V3 under pulsen", "%.3f–%.3f / %.3f–%.3f V" % (p5.min(), p5.max(), d["v(p3)"][m].min(), d["v(p3)"][m].max()),
             "medelvärdesmodellen följer inte 20 µs-dynamiken i regulatorn")
        res[lab] = d
    fig, ax = plt.subplots(figsize=(9, 3.8))
    d = res["SMAJ15A"]; t = d["time"]; z = (t > 9.995e-3) & (t < 10.08e-3)
    ax.plot((t[z] - 10e-3) * 1e6, d["v(vin)"][z], label="VIN"); ax.plot((t[z] - 10e-3) * 1e6, d["i(Vd2)"][z], label="TVS-ström (A)"); ax.plot((t[z] - 10e-3) * 1e6, d["v(p5)"][z], label="+5V")
    limline(ax, 40, "AP63205 abs max 40 V"); ax.set_xlabel("µs"); ax.legend(loc="upper right")
    ax.set_title("8/20 µs 100 A in i VIN (SMAJ15A + C1/C12)", loc="left")
    save(fig, "surge_vin.png")


# ------------------------------------------------------------------ 7. sensitivity (RX divider, tolerances)
def sim_sens():
    tol = 0.01
    vdd_hi, vdd_lo = VDD_NOM * (1 + LIMITS["ldo_tol"][0]), VDD_NOM * (1 - LIMITS["ldo_tol"][0])
    ra, rb = V["R3"], V["R4"]
    corners = []
    for vsrc in (4.75, 5.25):
        for s3 in (-1, 1):
            for s4 in (-1, 1):
                corners.append((vsrc, ra * (1 + s3 * tol), rb * (1 + s4 * tol)))
    net = header("RX divider corners (DC)") + "Vp3 p3 0 3.3\n"
    for i, (vs, r3, r4) in enumerate(corners):
        net += "Vs%d s%d 0 %g\nRs%d s%d a%d 220\nR3_%d a%d b%d %g\nR4_%d b%d 0 %g\nDh%d b%d p3 DESP\n" % (i, i, vs, i, i, i, i, i, i, r3, i, i, r4, i, i)
    # green low level, panel VOL = 0 via 220 Ohm, R5 -1 %, R6 +1 %:
    #   'lo'  = main case, GPIO6 internal pull-up OFF (firmware gpio_pullup_dis)
    #   'lop' = pull-up 45k ON (reset default of GPIO6 / firmware not running), at VDD +1.5 %
    net += "Vlo slo 0 0\nRslo slo alo 220\nR5lo alo blo %g\nR6lo blo 0 %g\n" % (ra * 0.99, rb * 1.01)
    net += "Vp3h p3h 0 %g\nVlp slp 0 0\nRslp slp alp 220\nR5lp alp blp %g\nR6lp blp 0 %g\nRwpu blp p3h %g\n" % (vdd_hi, ra * 0.99, rb * 1.01, ESP_WPU)
    # OC + R2 fitted: high level from +5V (AP63205 FB 4.95..5.05) through R2, divider
    for j, (v5, sgn) in enumerate(((4.95, -1), (5.05, 1))):
        net += "Vq%d q%d 0 %g\nR2_%d q%d c%d %g\nR3q%d c%d d%d %g\nR4q%d d%d 0 %g\n" % (
            j, j, v5, j, j, j, V["R2"] * (1 - sgn * tol), j, j, j, ra * (1 - sgn * tol), j, j, rb * (1 + sgn * tol))
    vec = ["v(b%d)" % i for i in range(len(corners))] + ["v(blo)", "v(blp)", "v(d0)", "v(d1)"]
    r = op("sens_rx", net, vec)
    vhi = [r["v(b%d)" % i] for i in range(len(corners))]
    lo_hi = min(v for (vs, _, _), v in zip(corners, vhi) if vs == 4.75)
    hi_hi = max(v for (vs, _, _), v in zip(corners, vhi) if vs == 5.25)
    rows = [
        ("RX hög nivå, källa 4,75 V, R ±1 % värsta, VDD +1,5 %", lo_hi >= 0.75 * vdd_hi, "%.3f V" % lo_hi, "≥ %.3f V (0,75 × %.3f)" % (0.75 * vdd_hi, vdd_hi)),
        ("RX hög nivå, källa 5,25 V, R ±1 % värsta, VDD −1,5 %", hi_hi <= vdd_lo + 0.3, "%.3f V" % hi_hi, "≤ %.3f V (VDD + 0,3)" % (vdd_lo + 0.3)),
        ("Grön låg nivå, GPIO6 intern pull-up AV (firmware, huvudfall)", r["v(blo)"] <= 0.25 * vdd_lo, "%.3f V" % r["v(blo)"], "≤ %.3f V" % (0.25 * vdd_lo)),
        ("OC + R2: hög nivå vid +5V 4,95 V och R ±1 % värsta", r["v(d0)"] >= 0.75 * vdd_hi, "%.3f V" % r["v(d0)"], "≥ %.3f V" % (0.75 * vdd_hi)),
        ("OC + R2: hög nivå vid +5V 5,05 V och R ±1 % värsta", r["v(d1)"] <= vdd_lo + 0.3, "%.3f V" % r["v(d1)"], "≤ %.3f V" % (vdd_lo + 0.3)),
    ]
    for name, ok, val, lim in rows:
        check("7 Tolerans", name, ok, val, lim)
    vlp = r["v(blp)"]
    info("7 Tolerans pull-up på", "Grön låg nivå med GPIO6 intern pull-up 45k PÅ (reset-läge, eller om firmware inte stänger av den), VDD +1,5 %",
         "%.3f V (marginal %.0f mV)" % (vlp, (0.25 * vdd_lo - vlp) * 1e3), "jämför VIL %.3f V; 45k är typvärde, min-värdet är inte omläst" % (0.25 * vdd_lo))
    RESULTS["info"]["sens_corners"] = [dict(vsrc=c[0], r3=c[1], r4=c[2], v=v) for c, v in zip(corners, vhi)]
    # Monte Carlo (analytic, same equations) for the distribution plot
    rng = np.random.default_rng(1)
    n = 20000
    r3 = V["R3"] * (1 + rng.uniform(-tol, tol, n)); r4 = V["R4"] * (1 + rng.uniform(-tol, tol, n))
    out = {}
    for vs in (4.75, 5.0, 5.25):
        out[vs] = vs * r4 / (r3 + r4 + 220)
    info("7 Tolerans", "Monte Carlo 20 000 (R ±1 % likformig): min/max vid 4,75 / 5,25 V",
         "%.3f / %.3f V" % (out[4.75].min(), out[5.25].max()), "analytiskt, samma ekvation som ngspice-hörnen")
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for i, vs in enumerate((4.75, 5.0, 5.25)):
        ax.hist(out[vs], bins=80, color=SER[i], alpha=0.85, label="källa %.2f V" % vs)
    ax.axvline(0.75 * vdd_hi, ls="--", c=INK2, lw=0.8); ax.axvline(vdd_lo + 0.3, ls="--", c=INK2, lw=0.8)
    ax.annotate("VIH värsta %.3f V" % (0.75 * vdd_hi), (0.75 * vdd_hi, 0), xytext=(3, 10), textcoords="offset points", fontsize=7, color=INK2, rotation=90)
    ax.annotate("VDD−1,5 % + 0,3 V", (vdd_lo + 0.3, 0), xytext=(-10, 10), textcoords="offset points", fontsize=7, color=INK2, rotation=90)
    ax.set_xlabel("V vid ESP-pinne (hög nivå)"); ax.set_ylabel("antal"); ax.legend(loc="upper center")
    ax.set_title("RX-delare %s, R ±1 %%, 220 Ω källa" % DIV, loc="left")
    save(fig, "sens_rx.png")


# ------------------------------------------------------------------ SIM.md
def write_simmd():
    ch = RESULTS["checks"]
    n_chk = sum(1 for c in ch if c["status"] != "INFO")
    n_fail = sum(1 for c in ch if c["status"] == "FALLERAD")
    n_lim = sum(1 for c in ch if c["status"] == LIMITATION)
    L = []
    L.append("# SIM – vita-sauna-dongle, steg 7 (ngspice 44)\n")
    L.append("Genererad av `python3 sim/run_sim.py` (kör från `hardware/dongle/`). Rådata: `sim/out/`, resultat: `sim/results.json`, plottar: `sim/plots/` "
             "(kopior: `/workspace/sauna/sim/dongle-*.png`). **Ingenting är provat på hårdvara.** Allt som inte är ett databladsvärde är märkt ANTAGET.\n")
    L.append("## Sammanfattning\n")
    L.append("- Kontroller med gräns: **%d**: %d godkända, **%d FALLERADE**, **%d %s** (skulle vara fallerade mot gränsen, men är en känd och dokumenterad begränsning). "
             "Dessutom %d INFO-rader (värden utan gräns, jämförelser, pull-up på)." % (n_chk, n_chk - n_fail - n_lim, n_fail, n_lim, LIMITATION, len(ch) - n_chk))
    L.append("- Komponentvärden läses ur `scripts/design.py` och jämförs med en hårdkodad kopia i skriptet (kontroll 0). Steg 7: RX 22k/39k, R1 470 Ω, ESP:s interna pull-up på RX-pinnarna AV (huvudfall).")
    fails = [c for c in ch if c["status"] == "FALLERAD"]
    if fails:
        L.append("- Fallerade:")
        for c in fails:
            L.append("  - [%s] %s: %s (gräns %s)" % (c["module"], c["name"], c["value"], c["limit"]))
    lims = [c for c in ch if c["status"] == LIMITATION]
    if lims:
        L.append("- %s:" % LIMITATION.capitalize())
        for c in lims:
            L.append("  - [%s] %s: %s (gräns %s)" % (c["module"], c["name"], c["value"], c["limit"]))
    L.append("\n%s\n" % FAIL_ANALYSIS)
    L.append("## Resultat\n")
    L.append("| Modul | Kontroll | Värde | Gräns | Status | Not |")
    L.append("|---|---|---|---|---|---|")
    for c in ch:
        L.append("| %s | %s | %s | %s | %s | %s |" % (c["module"], c["name"], c["value"], c["limit"], c["status"], c["note"].replace("|", "/")))
    L.append("\n## Gränser och källor\n")
    L.append("| Nyckel | Värde | Källa |\n|---|---|---|")
    for k, (v, s) in LIMITS.items():
        L.append("| `%s` | %g | %s |" % (k, v, s))
    L.append("\nDatablad som lästes i den här sessionen: ESP32-C3 Series Datasheet v2.5 (tabell 5-1, 5-2, 5-4), Omron G6K (Ratings/Characteristics), "
             "Diodes AP63200/1/3/5 och AP2114, TI SN74AHCT1G125 SCLS378P, Nexperia PESD5V0S1BA (via sökresultat ur databladet: VBR 5,5–9,5 V @ 1 mA, "
             "VCL 10 V @ 1 A och 14 V @ 12 A, Cd 35/45 pF). SMAJ15A, SS34, AO3400A, PTC och elektrolyten: JLC-attribut i `sim/jlc_live.json`.\n")
    L.append("## Plottar\n")
    desc = {
        "rx_vit.png": "RX vit (22k/39k): push-pull ESP-läge, bypass med aggregatlast, open-collector + R2, open-collector med panelens 10k, open-collector utan R2 i bypass",
        "rx_gron.png": "RX grön (22k/39k): push-pull med/utan panelens upp-pull, open-collector, och G1p med ESP:s interna pull-up PÅ (visar varför den stängs av)",
        "rx_edge_oc_r2.png": "Långsammaste RX-flanken (open-collector + R2)",
        "tx_9600.png": "TX genom 74AHCT1G125 + R1 470 Ω + NO_A + 2 m kabel (aggregat 10k upp ANTAGET); utgångsström vid flank (470 Ω och tidigare 100 Ω)",
        "idle_failsafe.png": "Hela förloppet: panel låg vid start, reset, relädrag, ESP sänder, 12 V bort med ESP hängd",
        "relay_changeover_zoom.png": "Zoom på drag och släpp med studs",
        "ghost_backfeed.png": "Baklängesmatning utan 12 V som funktion av den strömlösa ESP:ns last",
        "relay_drive.png": "Spolström, drainspänning och VGS, 20/50/100 mH",
        "power_hotplug.png": "Hot-plug 12 V (ESR-svep och utan C12), uppstart +5V/+3V3",
        "power_24v.png": "24 V 1 ms-puls (godkänd) och varaktigt 24 V-steg (dokumenterad begränsning) från 1 Ω och 0,3 Ω",
        "power_load.png": "Wi-Fi-toppar 500 mA vid 10,8/12/13,2 V",
        "esd_signal.png": "ESD 8 kV kontakt på VIT_PANEL, GRON, VIT_AGG med R1 470 Ω (jämförelse 100 Ω och 1 kΩ)",
        "surge_vin.png": "8/20 µs 100 A in i VIN (dokumenterad begränsning)",
        "sens_rx.png": "Toleransfördelning för RX-delaren",
    }
    L.append("| Fil | Innehåll |\n|---|---|")
    for p in PLOT_LIST:
        L.append("| `plots/%s` | %s |" % (p, desc.get(p, "")))
    L.append("\n## Modeller\n")
    pm = RESULTS["info"]["pesd_model"]; sm = RESULTS["info"]["smaj_model"]
    ep = RESULTS["info"]["esd_pulse"]; sp = RESULTS["info"]["surge_pulse"]
    L.append("- `sim/models.lib` (utgår från controllerns). PESD5V0S1BA: två antiseriella dioder, anpassade: BV %.2f V, RS %.3f Ω per diod → VCL %.2f V @ 1 A, %.2f V @ 12 A, VBR %.2f V @ 1 mA." % (pm["BV"], pm["RS"], pm["VCL_1A"], pm["VCL_12A"], pm["VBR_1mA"]))
    L.append("- SMAJ15A: BV %.1f V, RS %.3f Ω → VC %.2f V @ 16,4 A." % (sm["BV"], sm["RS"], sm["VC_16A4"]))
    L.append("- ESD-puls: i = k(e^(−t/τ2) − e^(−t/τ1)), τ1 = %.3f ns, τ2 = %.1f ns → 10–90 %% %.2f ns, 50 %% vid %.1f ns, topp 30 A." % (ep["tau1_ns"], ep["tau2_ns"], ep["rise_ns"], ep["t50_ns"]))
    L.append("- Surge: 8/20 µs enligt IEEE C62.45-approximationen i = I·(t/τ)³·e^(3−t/τ)/27, τ = %.3f µs → T1 = %.2f µs, T2 = %.2f µs, topp 100 A (dubbelexponential gav ingen lösning för 8/20)." % (sp["tau_us"], sp["T1_us"], sp["T2_us"]))
    L.append("- Reläets kontakter styrs av PWL från skriptet (tvåpass: pass 1 ger tiden då spolströmmen faller under 10 %, pass 2 använder den). Spolen är 237 Ω + L + 1N4148W.")
    L.append("- AP63205 och AP2114H-3.3 är **medelvärdesmodeller** (ingen switchning, ingen reglerloop). Se ANTAGET nedan.\n")
    it = RESULTS["info"]["idle_timing"]
    L.append("Tidslinjen i modul 3: NO_A sluter %.1f ms, 12 V bort 140 ms, spolström < 10 %% vid %.2f ms, NO_A öppnar %.2f ms. "
             "Panelramar startar vid %s ms (ramar som skulle krocka med släppfönstret är borttagna).\n" % (it["t_make_ms"], it["t_coil_below_release_ms"], it["t_release_ms"], ", ".join("%g" % f for f in it["frames_ms"])))
    L.append("### Baklängesmatning (12 V borta, panelens vit och grön höga)\n")
    L.append("| GPIO3 | ANTAGEN ESP-last | +3V3 | +5V | spolspänning | ström ur panelens vita |\n|---|---|---|---|---|---|")
    for r in RESULTS["info"]["ghost"]:
        L.append("| %s | %g Ω | %.2f V | %.2f V | %.3f V | %.3f mA |" % ("låg" if r["gpio3"] == "low" else "= +3V3", r["r_esp"], r["v3v3"], r["v5"], r["v_coil"], r["i_panel"] * 1e3))
    L.append("\n### Relädrivning (svep)\n")
    L.append("| L | matning | spole | GPIO | ström | spolspänning | till must-operate | till < 10 % efter frånslag | drain topp |\n|---|---|---|---|---|---|---|---|---|")
    for r in RESULTS["info"]["relay"]:
        L.append("| %g mH | %.2f V | %d Ω | %.2f V | %.1f mA | %.3f V | %.2f ms | %.2f ms | %.2f V |" % (r["L_mH"], r["Vs"], r["Rcoil"], r["Vgpio"], r["I_on_mA"], r["Vcoil"], r["t_to_must_operate_ms"], r["t_to_10pct_ms"], r["drain_peak"]))
    L.append("\n### Handräkning: ingångsrippel och elektrolytens ESR\n")
    L.append("Buckens ingångsström är pulsad. Rms-ström i ingångskondensatorerna: I_rms = Io·√(D(1−D)), D = 5 V/(η·VIN), η = 0,85 (ANTAGET), Io = 0,523 A (Wi-Fi-topp). "
             "C1 (10 µF, 5 µF effektivt) har |Z| ≈ 1/(2π·1,1 MHz·5 µF) + 5 mΩ ≈ 34 mΩ. C12 har ESR 0,5–2 Ω (ANTAGET), så den tar bara andelen 34 mΩ/ESR av rippelströmmen.\n")
    L.append("| VIN | D | I_rms (Cin) | ΔV (C1) | ESR C12 | I_rms i C12 |\n|---|---|---|---|---|---|")
    for r in RESULTS["info"]["ripple_hand"]:
        L.append("| %.1f V | %.3f | %.3f A | %.1f mV | %.1f Ω | %.1f mA |" % (r["vin"], r["duty"], r["i_cin_rms"], r["dv_ripple_mV"], r["esr"], r["i_c12_rms_mA"]))
    L.append("\nSlutsats: C1 bär rippelströmmen; C12 är bara dämpning för hot-plug och värms inte märkbart. Elektrolytens ripple-märkning 50 mA gäller 120 Hz; vid 100 kHz+ är den normalt högre (ej kontrollerat).\n")
    L.append("## ANTAGET (med motivering)\n")
    L.append("| Vad | Värde | Motivering |\n|---|---|---|")
    for a in ASSUMED:
        L.append("| %s | %s | %s |" % a)
    L.append("\n## Vad som INTE är simulerat\n")
    L.append("- Reglerloopar och stabilitet (AP63205, AP2114H); switchrippel och EMI från bucken. Medelvärdesmodellerna visar bara nivåer och energiflöden.")
    L.append("- EMC (utstrålning, immunitet), kabelns verkliga utbredning (bara en π-länk per 2 m), layoutens induktans i ESD-vägen.")
    L.append("- Temperatur (reläet −40…+70 °C, PTC-tripptid, elektrolytens ESR i kyla), åldring.")
    L.append("- Verkligt relä: kontaktstuds, överföringstid och spolinduktans är ANTAGET; mekanisk livslängd.")
    L.append("- Verklig panel och verkligt aggregat: drivsteg, ingångssteg, tröskelnivåer och kabelns längd är inte uppmätta.")
    L.append("- ESP32-C3 internt: strömlös förbrukning, uppstart vid låg matning (brownout), pinnarnas injektionsgräns.")
    L.append("- USB-C-matningen (D6 B5819W) och samtidig USB + 12 V.")
    L.append("- PTC:ns tripptid och temperaturförlopp vid varaktig överström.")
    (HERE / "SIM.md").write_text("\n".join(L) + "\n")


FAIL_ANALYSIS = ""


def _val(prefix):
    for c in RESULTS["checks"]:
        if c["name"].startswith(prefix):
            return c["value"]
    return "?"


def _find(pred):
    for c in RESULTS["checks"]:
        if pred(c):
            return c
    return None


def analyse_fails():
    global FAIL_ANALYSIS
    F = [c for c in RESULTS["checks"] if c["status"] == "FALLERAD"]
    D = [c for c in RESULTS["checks"] if c["status"] == LIMITATION]
    names = [c["name"] for c in F]
    parts = []
    # what steg 7 changed, with the numbers of this run
    v4 = [c for c in RESULTS["checks"] if c["name"].startswith("V4") and c["module"] == "1 RX"]
    g3 = [c for c in RESULTS["checks"] if c["name"].startswith("G3") and c["module"] == "1 RX"]
    g1p = _find(lambda c: c["name"].startswith("G1p"))
    lp = _find(lambda c: c["name"].startswith("Grön låg nivå med GPIO6 intern pull-up 45k PÅ"))
    esd = RESULTS["info"].get("esd_ahct", {})
    sw = RESULTS["info"].get("tx_pullup_sweep", [])
    parts.append(
        "### Steg 7: ändringar sedan steg 3 (då 115 kontroller, 14 fallerade)\n\n"
        "1. **RX-delare R3/R5 10k → 22k, R4/R6 18k → 39k** (kvot 0,639 i stället för 0,643). Open-collector med 10 kΩ upp-pull (R2 monterad, eller panelens egen) "
        "når nu VIH: V4 %s; G3 %s. Toleranshörnen (R ±1 %%, källa 4,75/5,25 V, VDD ±1,5 %%) och OC + R2-hörnen är godkända. Ström in i ESP-pinnen vid ESD: %s "
        "(steg 3: 1,16 mA); extra ström ur panelens vita utgång vid baklängesmatning: %s (steg 3: 0,490 mA).\n"
        "2. **GPIO5/GPIO6 intern pull-up AV** är huvudfallet i alla RX-kontroller. Firmware stänger av den (`gpio_pullup_dis()` i `on_boot`, plus `pullup: false` på rx_pin; "
        "ESPHome 2026.11.1 rör inte pinnen när `pullup: false`, så den uttryckliga avstängningen behövs för GPIO6 som har WPU efter reset). "
        "Med pull-upen PÅ: grön push-pull med panelens 10k (G1p) %s, dvs. ramen går förlorad; i DC-hörnet %s. Pull-upen är på under reset/boot (innan firmware kör), "
        "och då lyssnar ESP:n ändå inte.\n"
        "3. **R1 100 Ω → 470 Ω.** ESD 8 kV på VIT_AGG i ESP-läge: ström in i 74AHCT:s klämdiod %.0f mA topp, över 20 mA i %.0f ns, %.2f nC "
        "(tidigare 100 Ω: %s; 1 kΩ: %s). Nivå vid aggregatet med ANTAGEN 10k upp-pull: se T1–T3 (låg nivå ≈ 0,3 V, flank < 0,5 µs). "
        "Svep över aggregatets okända upp-pull (Rut 87 Ω, VCC 4,75 V): %s. Gränsen VIL 1,5 V är ANTAGEN; en upp-pull svagare än ≈ 1,5 kΩ krävs.\n"
        "4. **D2 SMAJ15A behålls.** Varaktig spänning över ≈ 16 V på 12 V-ingången är inte tillåten (TVS:en leder, PTC:n löser ut). Kontrollerna för varaktig 24 V och "
        "100 A-surge redovisas som **%s** i stället för FALLERAD. 24 V i 1 ms och hot-plug är fortsatt godkända."
        % ("; ".join("%s %s" % (c["name"].split(": ")[-1], c["value"]) for c in v4 if "hög" in c["name"] or "avkod" in c["name"]),
           "; ".join("%s %s" % (c["name"].split(": ")[-1], c["value"]) for c in g3 if "hög" in c["name"] or "avkod" in c["name"]),
           _val("8 kV på VIT_PANEL (D3").split(",")[0], _val("Strömlös: extra ström"),
           g1p["value"] if g1p else "?", lp["value"] if lp else "?",
           esd.get("peak_mA", float("nan")), esd.get("over20_ns", float("nan")), esd.get("charge_nC", float("nan")),
           _val("8 kV på VIT_AGG med tidigare R1 = 100"), _val("8 kV på VIT_AGG med R1 = 1 k"),
           ", ".join("%s → %.2f V" % (fr(r["rpu"]), r["vlo"]) for r in sw), LIMITATION.lower()))
    if any("flanktid" in n and n.startswith(("V6", "G3")) for n in names):
        fl = [c for c in F if "flanktid" in c["name"]]
        parts.append(
            "### Kvar: flanktid med open-collector + 10 kΩ + 2×2 m kabel (inte en dongelbrist)\n\n"
            "%s överskrider projektgränsen 5 %% av bittiden (5,2 µs). Orsaken är den ANTAGNA externa kretsen: 10 kΩ upp-pull som laddar 200–400 pF kabel "
            "(τ ≈ 2–4 µs). Den högre delaren (22k/39k) ger något långsammare flank vid ESP-pinnen (8 pF ingång). Gränsen är en tumregel: UART:en samplar mitt i biten "
            "(52 µs), och avkodningen lyckas (V6 och G3: rätt byte). Ingen ändring. Om panelen visar sig vara open-collector: montera R2 (snabbare upp-pull)."
            % "; ".join("%s: %s" % (c["name"].split(":")[0], c["value"]) for c in fl))
    if any(n.startswith("12 V-bortfall i ESP-läge") for n in names):
        pl = RESULTS["info"].get("powerloss_low_ms", [0, 0])
        parts.append(
            "### Kvar: 12 V försvinner medan reläet är draget: aggregatet ser låg nivå i ~%.1f ms (känd risk, dokumenterad)\n\n"
            "Orsak: 74AHCT1G125 driver VIT_AGG med sin VCC = +5V. När 12 V försvinner sjunker +5V under 3,5 V innan spolströmmen har fallit under "
            "släppnivån, så aggregatet ser en låg nivå (UART-break) %.2f–%.2f ms. Därefter sluter NC_A och panelen når aggregatet igen (kontroll 3d godkänd). "
            "Panelen matas från samma 12 V rakt igenom J1–J2 (inte via F1), så om aggregatet stänger av sin 12 V är alla strömlösa och glappet saknar betydelse. "
            "Det syns bara om dongelns egen matning bryts (F1 löser, fel på kortet) medan aggregat och panel är igång. Om aggregatet förkastar en break utan giltig "
            "ram är inte verifierat. Ingen enkel komponentändring löser det (reläet håller ned till 10 %% spolspänning). Möjlig förbättring: spänningsvakt på VIN som "
            "drar RELAY_G låg vid VIN < ~9 V (inte simulerad). Dokumenteras i README." % (pl[1] - pl[0], pl[0], pl[1]))
    if any("74AHCT-utgången" in n for n in names):
        parts.append(
            "### Kvar: ESD på VIT_AGG i ESP-läge: ström in i 74AHCT:s klämdiod (kompromiss)\n\n"
            "%s. R1 470 Ω är ett medvetet val: 1 kΩ skulle ge %s, men höjer låg nivå vid aggregatet och kräver att aggregatets upp-pull är svagare än ≈ 3 kΩ. "
            "TI anger IOK ±20 mA som abs max utan pulslängd. Pulsen är %.0f ns över gränsen och laddningen är %.1f gånger mindre än med 100 Ω. Det är en risk, inte ett säkert fel, "
            "och den gäller bara när reläet är draget (i bypass går ESD-pulsen inte till 74AHCT)." % (
                [c["value"] for c in F if "74AHCT-utgången" in c["name"]][0], _val("8 kV på VIT_AGG med R1 = 1 k"),
                RESULTS["info"]["esd_ahct"]["over20_ns"], float(_val("8 kV på VIT_AGG med tidigare R1 = 100").split(", ")[1].split()[0]) / RESULTS["info"]["esd_ahct"]["charge_nC"]))
    if D:
        parts.append(
            "### Dokumenterade begränsningar (inte dolda, räknas separat)\n\n"
            + "\n".join("- [%s] %s: %s (gräns %s)" % (c["module"], c["name"], c["value"], c["limit"]) for c in D) + "\n\n"
            "Varaktig 24 V: SMAJ15A har VRWM 15 V och VBR 16,7–18,5 V. Vid varaktigt > ≈ 16 V leder den ampere och PTC:n (1,95 A trip, tid okänd) måste lösa ut "
            "innan TVS:en förstörs; TVS:er går typiskt sönder som kortslutning. Därför: **dongeln får bara matas med 12 V-systemet (10,8–13,2 V ANTAGET)**; "
            "varaktigt över ≈ 16 V är inte tillåtet. Korta transienter (24 V i 1 ms, hot-plug) är godkända. "
            "100 A 8/20 µs: en IEC 61000-4-5-nivå för långa ledningar. Dongeln sitter på en intern 2 m-kabel; nivån ingår inte i vad den är byggd för. "
            "Krävs högre tålighet: D2 → SMCJ15A (1500 W, ej simulerad, större kapsel).")
    other = [c for c in F if not any(k in c["name"] for k in ("flanktid", "12 V-bortfall i ESP-läge", "74AHCT-utgången"))]
    for c in other:
        parts.append("### Övrigt: %s\n\n%s (gräns %s). Ej analyserat automatiskt." % (c["name"], c["value"], c["limit"]))
    if RETRIED:
        parts.append("### Numerik\n\nFöljande transienter avbröts av ngspice (\"timestep too small\") och kördes om med `.options method=gear`: %s. "
                     "Skriptet godtar bara körningar som når sluttiden." % ", ".join(RETRIED))
    FAIL_ANALYSIS = "## Analys\n\n" + "\n\n".join(parts)


# ------------------------------------------------------------------ main
if __name__ == "__main__":
    check_design()
    fit_pesd(); fit_smaj()
    sim_rx(); sim_tx(); sim_idle(); sim_ghost(); sim_relay(); sim_power(); sim_esd(); sim_sens()
    analyse_fails()
    ch = RESULTS["checks"]
    RESULTS["n_checks"] = sum(1 for c in ch if c["status"] != "INFO")
    RESULTS["n_fail"] = sum(1 for c in ch if c["status"] == "FALLERAD")
    RESULTS["n_info"] = sum(1 for c in ch if c["status"] == "INFO")
    RESULTS["n_limitation"] = sum(1 for c in ch if c["status"] == LIMITATION)
    RESULTS["gear_retried"] = RETRIED
    RESULTS["all_pass"] = RESULTS["n_fail"] == 0
    RESULTS["limits"] = {k: dict(value=v[0], source=v[1]) for k, v in LIMITS.items()}
    RESULTS["assumed"] = [dict(what=a, value=b, why=c) for a, b, c in ASSUMED]
    RESULTS["plots"] = PLOT_LIST
    (HERE / "results.json").write_text(json.dumps(RESULTS, indent=1, ensure_ascii=False, default=float))
    write_simmd()
    if EXT_PLOTS.is_dir():
        for p in PLOT_LIST:
            shutil.copy(PLOTS / p, EXT_PLOTS / ("dongle-" + p))
    print("\n%d kontroller, %d FALLERADE, %d DOKUMENTERAD BEGRÄNSNING, %d INFO" % (RESULTS["n_checks"], RESULTS["n_fail"], RESULTS["n_limitation"], RESULTS["n_info"]))
    sys.exit(0)
