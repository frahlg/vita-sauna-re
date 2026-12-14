#!/usr/bin/env python3
"""Run all ngspice simulations for the controller, evaluate pass/fail and plot.

Writes: sim/out/*.dat (raw), sim/plots/*.png, sim/results.json.
Every limit used for pass/fail is in LIMITS with its source.
"""
from __future__ import annotations
import json, math, subprocess, sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"; OUT.mkdir(exist_ok=True)
PLOTS = HERE / "plots"; PLOTS.mkdir(exist_ok=True)
BAUD = 9600
TBIT = 1.0 / BAUD

LIMITS = {
    "esp_vih": (2.475, "ESP32-S3 VIH = 0.75 x VDD (datasheet, VDD 3.3 V)"),
    "esp_vil": (0.825, "ESP32-S3 VIL = 0.25 x VDD"),
    "esp_vmax": (3.6, "ESP32-S3 abs. max pin voltage VDD + 0.3 V"),
    "agg_vih": (3.5, "ASSUMPTION: aggregatet har 5 V CMOS-ingang, VIH = 0.7 x 5 V"),
    "agg_vil": (1.5, "ASSUMPTION: VIL = 0.3 x 5 V"),
    "edge_frac": (0.05, "10-90 % flank < 5 % av bittiden"),
    "v5_min": (4.75, "+5 V -5 % (74AHCT VCC min 4.5 V, MAX98357A 2.5-5.5 V)"),
    "v5_max": (5.25, "+5 V +5 %"),
    "v33_min": (3.0, "ESP32-S3-WROOM-1 VDD min 3.0 V"),
    "v33_max": (3.6, "ESP32-S3-WROOM-1 VDD max 3.6 V"),
    "vin_max": (32.0, "AP63205 VIN max 32 V"),
    "relay_on_ma": (15.8, "G6K-2F-Y 5 V: must-operate 75 % av 5 V -> 15.8 mA genom 237 Ohm"),
    "drain_max": (30.0, "AO3400A VDS max 30 V"),
    "rgb_i_min": (2.0, "krav: minst 2 A per RGB-kanal"),
    "rgb_p_max": (0.5, "AO3400A SOT-23: RthJA 125 C/W (steady state, datablad) -> 0,5 W ger Tj = 50 C + 63 C < 150 C"),
}


def uart_pwl(frames, v_hi, v_lo, t0, tr=20e-9):
    """Return PWL points for 8N1 frames (LSB first), idle high."""
    pts = [(0.0, v_hi)]
    t = t0
    bits_all = []
    for byte in frames:
        bits = [0] + [(byte >> i) & 1 for i in range(8)] + [1]
        for b in bits:
            v = v_hi if b else v_lo
            pts.append((t, pts[-1][1]))
            pts.append((t + tr, v))
            t += TBIT
        bits_all.append(bits)
    pts.append((t, pts[-1][1]))
    pts.append((t + tr, v_hi))
    return pts, t


def pwl_str(pts):
    out, last = [], -1.0
    for t, v in pts:
        if t <= last:
            t = last + 1e-12
        out.append("%.9g %.6g" % (t, v))
        last = t
    return "PWL(" + " ".join(out) + ")"


def ngspice(name, netlist, vectors, tstep, tstop):
    cir = HERE / ("%s.cir" % name)
    dat = OUT / ("%s.dat" % name)
    ctrl = ("\n.control\nset filetype=ascii\nset wr_singlescale\nset wr_vecnames\n"
            "tran %g %g\nwrdata %s %s\n.endc\n.end\n") % (tstep, tstop, "out/" + dat.name, " ".join(vectors))
    cir.write_text(netlist + ctrl)
    r = subprocess.run(["ngspice", "-b", cir.name], capture_output=True, text=True, cwd=HERE)
    (OUT / ("%s.log" % name)).write_text(r.stdout + r.stderr)
    if not dat.exists():
        raise SystemExit("ngspice failed for %s, see out/%s.log" % (name, name))
    raw = np.loadtxt(dat, skiprows=1)
    names = dat.read_text().splitlines()[0].split()
    return {n: raw[:, i] for i, n in enumerate(names)}


def decode_uart(t, v, thr, t0, nbytes):
    """Sample at bit centres starting from the first falling edge after t0."""
    got = []
    i = np.searchsorted(t, t0)
    for _ in range(nbytes):
        idx = np.where((v[i:-1] > thr) & (v[i + 1:] <= thr))[0]
        if not len(idx):
            break
        ts = t[i + idx[0]]
        bits = []
        for k in range(10):
            tc = ts + (k + 0.5) * TBIT
            bits.append(1 if np.interp(tc, t, v) > thr else 0)
        if bits[0] != 0 or bits[9] != 1:
            got.append(None)
        else:
            got.append(sum(b << n for n, b in enumerate(bits[1:9])))
        i = np.searchsorted(t, ts + 9.6 * TBIT)
    return got


def edge_time(t, v, lo, hi):
    """Worst 10-90 % transition time over the waveform."""
    a = lo + 0.1 * (hi - lo); b = lo + 0.9 * (hi - lo)
    worst = 0.0
    above_b = v > b; below_a = v < a
    i = 0
    n = len(v)
    while i < n - 1:
        if below_a[i]:
            j = i
            while j < n - 1 and v[j] < a:
                j += 1
            k = j
            while k < n - 1 and v[k] < b and v[k] >= a - 1e-9:
                k += 1
            if k < n - 1 and v[k] >= b:
                worst = max(worst, t[k] - t[j])
            i = k + 1
        else:
            i += 1
    return worst


RESULTS = {}


def check(name, ok, value, limit, note=""):
    RESULTS.setdefault("checks", []).append(dict(name=name, ok=bool(ok), value=value, limit=limit, note=note))
    print("%-4s %-55s %s (grans %s) %s" % ("PASS" if ok else "FAIL", name, value, limit, note))


# ------------------------------------------------------------------ 1. RX paths
def sim_rx():
    white = [0x41, 0x0F, 0x00, 0x08, 0x00, 0x58]
    green = [0x00, 0x00, 0x1D, 0x00, 0x55, 0x72]
    pw, tend = uart_pwl(white, 5.0, 0.0, 200e-6)
    pg, _ = uart_pwl(green, 5.0, 0.0, 200e-6)
    net = f"""* RX white + green at 9600 Bd
.include models.lib
* panel driver: 5 V push-pull, ASSUMPTION 220 Ohm source, 2 m cable 200 pF
Vpw srcw 0 {pwl_str(pw)}
Rsw srcw vit_panel 220
Ccw vit_panel 0 200p
Cd3 vit_panel 0 35p
R3 vit_panel rx_w 10k
R4 rx_w 0 18k
Cesp_w rx_w 0 8p
* box driver on green line, same assumptions
Vpg srcg 0 {pwl_str(pg)}
Rsg srcg gron 220
Ccg gron 0 200p
Cd4 gron 0 35p
R5 gron rx_g 10k
R6 rx_g 0 18k
Cesp_g rx_g 0 8p
* panel input on the green line: ASSUMPTION 10k pull-up to 5 V
Rpanel_in gron vpp 10k
Vpp vpp 0 5
"""
    d = ngspice("rx_9600", net, ["v(vit_panel)", "v(rx_w)", "v(gron)", "v(rx_g)"], 0.2e-6, tend + 300e-6)
    t = d["time"]
    for key, src, sent, lab in (("v(rx_w)", "v(vit_panel)", white, "vit"), ("v(rx_g)", "v(gron)", green, "gron")):
        v = d[key]
        vhi = float(np.max(v)); vlo = float(np.min(v))
        check("RX %s: hognivå vid ESP" % lab, vhi >= LIMITS["esp_vih"][0] and vhi <= LIMITS["esp_vmax"][0],
              "%.3f V" % vhi, ">= %.3f och <= %.2f V" % (LIMITS["esp_vih"][0], LIMITS["esp_vmax"][0]))
        check("RX %s: lågnivå vid ESP" % lab, vlo <= LIMITS["esp_vil"][0], "%.3f V" % vlo, "<= %.3f V" % LIMITS["esp_vil"][0])
        et = edge_time(t, v, vlo, vhi)
        check("RX %s: flanktid 10-90 %%" % lab, et < LIMITS["edge_frac"][0] * TBIT, "%.2f us" % (et * 1e6),
              "< %.1f us" % (LIMITS["edge_frac"][0] * TBIT * 1e6))
        got = decode_uart(t, v, 1.65, 150e-6, len(sent))
        check("RX %s: avkodade byte" % lab, got == sent, " ".join("%02X" % g if g is not None else "??" for g in got),
              " ".join("%02X" % s for s in sent))
    # 5.25 V worst case (supply +5 %): static divider
    vmax = 5.25 * 18 / 28
    check("RX: delare vid 5,25 V (statisk)", vmax <= LIMITS["esp_vmax"][0], "%.3f V" % vmax, "<= 3.6 V")
    fig, ax = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    ax[0].plot(t * 1e3, d["v(vit_panel)"], label="VIT_PANEL (5 V)")
    ax[0].plot(t * 1e3, d["v(rx_w)"], label="RX_W_3V3 -> GPIO18")
    ax[0].axhline(LIMITS["esp_vih"][0], ls="--", c="g", lw=0.8); ax[0].axhline(LIMITS["esp_vil"][0], ls="--", c="r", lw=0.8)
    ax[0].set_title("RX vit, ram 41 0F 00 08 00 58 @ 9600 Bd"); ax[0].legend(loc="lower right"); ax[0].set_ylabel("V")
    ax[1].plot(t * 1e3, d["v(gron)"], label="GRON (5 V)")
    ax[1].plot(t * 1e3, d["v(rx_g)"], label="RX_G_3V3 -> GPIO8")
    ax[1].axhline(LIMITS["esp_vih"][0], ls="--", c="g", lw=0.8); ax[1].axhline(LIMITS["esp_vil"][0], ls="--", c="r", lw=0.8)
    ax[1].set_title("RX gron, ram 00 00 1D 00 55 72"); ax[1].legend(loc="lower right"); ax[1].set_xlabel("ms"); ax[1].set_ylabel("V")
    fig.tight_layout(); fig.savefig(PLOTS / "rx_9600.png", dpi=110); plt.close(fig)


# ------------------------------------------------------------------ 2. TX path
def sim_tx():
    frame = [0x41, 0x0F, 0x80, 0x08, 0x00, 0xD8]
    p, tend = uart_pwl(frame, 3.3, 0.0, 200e-6, tr=10e-9)
    net = f"""* TX 3V3 -> 74AHCT1G125 -> 100R -> relay NO_A (closed) -> VIT_AGG
.include models.lib
Vcc5 v5 0 5
Vtx gp 0 {pwl_str(p)}
Rgpio gp tx3 30
R7 tx3 v33 10k
V33 v33 0 3.3
Cin tx3 0 4p
* relay energized -> OE# pulled low by contact B
Voen oen 0 0
X2 tx3 oen tx5 v5 0 AHCT125
R1 tx5 txdrv 100
Rk txdrv vit_agg 0.1
Cd5 vit_agg 0 35p
R11 vit_agg v5 47k
* 2 m cable + aggregate input: ASSUMPTION 200 pF, 10k pull-up to 5 V, 20 pF
Ccab vit_agg 0 200p
Ragg vit_agg v5 10k
Cagg vit_agg 0 20p
"""
    d = ngspice("tx_9600", net, ["v(tx3)", "v(tx5)", "v(vit_agg)"], 0.2e-6, tend + 300e-6)
    t = d["time"]; v = d["v(vit_agg)"]
    vhi, vlo = float(np.max(v)), float(np.min(v))
    check("TX: hognivå vid aggregatet", vhi >= LIMITS["agg_vih"][0], "%.3f V" % vhi, ">= %.1f V" % LIMITS["agg_vih"][0], "(ASSUMPTION last)")
    check("TX: lågnivå vid aggregatet", vlo <= LIMITS["agg_vil"][0], "%.3f V" % vlo, "<= %.1f V" % LIMITS["agg_vil"][0])
    et = edge_time(t, v, vlo, vhi)
    check("TX: flanktid 10-90 %", et < LIMITS["edge_frac"][0] * TBIT, "%.2f us" % (et * 1e6), "< %.1f us" % (LIMITS["edge_frac"][0] * TBIT * 1e6))
    got = decode_uart(t, v, 2.5, 150e-6, len(frame))
    check("TX: avkodade byte vid aggregatet", got == frame, " ".join("%02X" % g if g is not None else "??" for g in got), " ".join("%02X" % s for s in frame))
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(t * 1e3, d["v(tx3)"], label="GPIO17 TX_3V3")
    ax.plot(t * 1e3, v, label="VIT_AGG (efter 74AHCT1G125 + 100R + rela NO_A)")
    ax.axhline(LIMITS["agg_vih"][0], ls="--", c="g", lw=0.8); ax.axhline(LIMITS["agg_vil"][0], ls="--", c="r", lw=0.8)
    ax.set_title("TX, ram 41 0F 80 08 00 D8 @ 9600 Bd"); ax.set_xlabel("ms"); ax.set_ylabel("V"); ax.legend(loc="lower right")
    fig.tight_layout(); fig.savefig(PLOTS / "tx_9600.png", dpi=110); plt.close(fig)


# ------------------------------------------------------------------ 3. idle level, relay changeover, fail-safe
def sim_idle():
    # panel sends its idle frame every 20 ms; ESP: reset 0-60 ms, relay on at 60 ms,
    # ESP TX frame at 100 ms, ESP "crash" (all pins Hi-Z) at 140 ms.
    tstop = 0.2
    pts = [(0.0, 5.0)]
    t = 5e-3
    while t < tstop - 8e-3:
        pp, t_end = uart_pwl([0x41, 0x0F, 0x00, 0x08, 0x00, 0x58], 5.0, 0.0, t)
        pts += pp[1:]
        t += 20e-3
    esp_tx, _ = uart_pwl([0x41, 0x0F, 0x80, 0x08, 0x00, 0xD8], 3.3, 0.0, 100e-3)
    # GPIO17 is Hi-Z until 55 ms (reset/unprogrammed) -> modelled as switch to a 3.3 V/0 V source
    net = f"""* F4/F5: idle level and fail-safe changeover
.include models.lib
Vcc5 v5 0 5
V33 v33 0 3.3
* ---- panel (5 V, 220 Ohm, cable) ----
Vpan srcp 0 {pwl_str(pts)}
Rsp srcp vit_panel 220
Ccp vit_panel 0 200p
R3 vit_panel rx_w 10k
R4 rx_w 0 18k
* ---- ESP pins: driven only while 'alive' ----
Valive alive 0 PWL(0 0 55m 0 55.001m 1 140m 1 140.001m 0)
Vtxsrc txs 0 {pwl_str(esp_tx)}
Stx txs tx3 alive 0 SWEN
Ven ens 0 PWL(0 0 60m 0 60.001m 3.3 200m 3.3)
Sen ens relay_en alive 0 SWEN
.model SWEN SW (VT=0.5 VH=0.05 RON=30 ROFF=1e9)
R7 tx3 v33 10k
* ---- relay driver ----
R12 relay_en relay_g 1k
R13 relay_g 0 100k
M1 coil relay_g 0 0 AO3400A
* coil: 237 Ohm (datasheet), inductance ASSUMPTION 100 mH
Lk v5 cl 100m
Rk cl coil 237
D7 coil v5 D1N4148
* armature: operates when coil current > 15.8 mA (must-operate 75 %), releases < 2.1 mA (10 %),
* operate/release time ASSUMPTION 1.5 ms (datasheet max 3 ms) via RC; transfer time 0.3 ms between poles
Bcur icoil 0 V = (v(v5)-v(coil))/237
Barm2 a1 0 V = (v(icoil) > 15.8m) ? 1 : 0
Rarm a1 arm 1.5k
Carm arm 0 1u
* NC closes when arm < 0.4, NO closes when arm > 0.6 -> break-before-make by construction of the changeover contact
Bnc nc_ctl 0 V = (v(arm) < 0.4) ? 1 : 0
Bno no_ctl 0 V = (v(arm) > 0.6) ? 1 : 0
* pole A: COM=vit_agg, NC=vit_panel, NO=txdrv
SNCA vit_panel vit_agg nc_ctl 0 SWC
SNOA txdrv vit_agg no_ctl 0 SWC
* pole B: COM=GND, NO=tx_oe_n
SNOB tx_oe_n 0 no_ctl 0 SWC
R8 tx_oe_n v5 4.7k
R9 tx_oe_n relay_fb 10k
R10 relay_fb 0 22k
* ---- TX buffer ----
X2 tx3 tx_oe_n tx5 v5 0 AHCT125
R1 tx5 txdrv 100
* ---- aggregate side ----
R11 vit_agg v5 47k
Cd5 vit_agg 0 35p
Ccab vit_agg 0 200p
Ragg vit_agg v5 10k
"""
    d = ngspice("idle_failsafe", net, ["v(vit_panel)", "v(vit_agg)", "v(tx3)", "v(tx5)", "v(tx_oe_n)", "v(relay_fb)",
                                         "v(nc_ctl)", "v(no_ctl)", "v(icoil)", "v(relay_en)"], 2e-6, tstop)
    t = d["time"]
    nc, no = d["v(nc_ctl)"], d["v(no_ctl)"]
    both = np.any((nc > 0.5) & (no > 0.5))
    check("F5: NC_A och NO_A aldrig slutna samtidigt", not both, "max overlapp 0", "0")
    oe = d["v(tx_oe_n)"]
    # buffer must be disabled whenever NC is closed (panel connected)
    bad = np.any((nc > 0.5) & (oe < 2.0))
    check("F4: 74AHCT-utgång av (OE# hög) när panelen är kopplad", not bad, "min OE# %.2f V när NC sluten" % float(np.min(oe[nc > 0.5])), ">= 2.0 V (VIH)")
    vagg = d["v(vit_agg)"]; vp = d["v(vit_panel)"]
    m = (t > 1e-3) & (t < 55e-3)
    err = float(np.max(np.abs(vagg[m] - vp[m])))
    check("F5: reset/oprogrammerad -> VIT_AGG följer panelen", err < 0.1, "max avvikelse %.3f V" % err, "< 0.1 V")
    # idle level while relay energized and ESP not transmitting: 70..99 ms
    m2 = (t > 70e-3) & (t < 99.9e-3)
    check("F4: vilonivå VIT_AGG, ESP-läge utan sändning", float(np.min(vagg[m2])) > LIMITS["agg_vih"][0],
          "min %.3f V" % float(np.min(vagg[m2])), "> %.1f V" % LIMITS["agg_vih"][0])
    # transfer window: VIT_AGG must not dip below VIH unless the panel itself is low at that instant
    tw = (t > 60e-3) & (t < 70e-3)
    check("F4: ingen falsk startbit under omslaget 60-70 ms", float(np.min(vagg[tw])) > LIMITS["agg_vih"][0],
          "min %.3f V" % float(np.min(vagg[tw])), "> %.1f V" % LIMITS["agg_vih"][0])
    got = decode_uart(t, vagg, 2.5, 99e-3, 6)
    check("ESP-ram når aggregatet i ESP-läge", got == [0x41, 0x0F, 0x80, 0x08, 0x00, 0xD8],
          " ".join("%02X" % g if g is not None else "??" for g in got), "41 0F 80 08 00 D8")
    # after crash at 140 ms the relay must release and panel frames reach the aggregate again
    m3 = (t > 150e-3) & (t < 195e-3)
    err3 = float(np.max(np.abs(vagg[m3] - vp[m3])))
    check("F5: ESP hänger/reset (140 ms) -> tillbaka till panel", err3 < 0.1, "max avvikelse %.3f V" % err3, "< 0.1 V")
    fb = d["v(relay_fb)"]
    fb_open = float(np.median(fb[(t > 10e-3) & (t < 50e-3)])); fb_closed = float(np.median(fb[(t > 80e-3) & (t < 95e-3)]))
    check("RELAY_FB: kontakt öppen -> hög", LIMITS["esp_vih"][0] <= fb_open <= LIMITS["esp_vmax"][0], "%.2f V" % fb_open, "2.475..3.6 V")
    check("RELAY_FB: kontakt sluten -> låg", fb_closed <= LIMITS["esp_vil"][0], "%.2f V" % fb_closed, "<= 0.825 V")
    fig, ax = plt.subplots(4, 1, figsize=(11, 9), sharex=True)
    ax[0].plot(t * 1e3, vp, lw=0.7, label="VIT_PANEL"); ax[0].legend(loc="lower right"); ax[0].set_ylabel("V")
    ax[0].set_title("F4/F5: 0-55 ms ESP i reset, 60 ms relä drar, 100 ms ESP sänder, 140 ms ESP hänger (Hi-Z)")
    ax[1].plot(t * 1e3, vagg, lw=0.7, c="C1", label="VIT_AGG"); ax[1].axhline(3.5, ls="--", c="g", lw=0.8); ax[1].legend(loc="lower right"); ax[1].set_ylabel("V")
    ax[2].plot(t * 1e3, d["v(icoil)"] * 1e3, label="spolström mA"); ax[2].plot(t * 1e3, nc * 10, label="NC_A sluten (x10)")
    ax[2].plot(t * 1e3, no * 12, label="NO_A sluten (x12)"); ax[2].legend(loc="center right")
    ax[3].plot(t * 1e3, oe, label="TX_OE_N"); ax[3].plot(t * 1e3, fb, label="RELAY_FB -> GPIO7"); ax[3].plot(t * 1e3, d["v(tx3)"], lw=0.6, label="TX_3V3")
    ax[3].legend(loc="center right"); ax[3].set_xlabel("ms"); ax[3].set_ylabel("V")
    fig.tight_layout(); fig.savefig(PLOTS / "idle_failsafe.png", dpi=110); plt.close(fig)
    # zoom on changeover
    fig, ax = plt.subplots(figsize=(10, 4))
    z = (t > 59e-3) & (t < 66e-3)
    ax.plot(t[z] * 1e3, vagg[z], label="VIT_AGG"); ax.plot(t[z] * 1e3, nc[z] * 4.8, label="NC_A (skalad)")
    ax.plot(t[z] * 1e3, no[z] * 4.6, label="NO_A (skalad)"); ax.plot(t[z] * 1e3, oe[z], label="TX_OE_N")
    ax.set_title("Omslag panel -> ESP (break-before-make)"); ax.set_xlabel("ms"); ax.legend(loc="lower right")
    fig.tight_layout(); fig.savefig(PLOTS / "relay_changeover_zoom.png", dpi=110); plt.close(fig)


# ------------------------------------------------------------------ 4. relay drive
def sim_relay():
    net = """* Relay coil drive with flyback diode
.include models.lib
Vcc5 v5 0 5
Vg gpio 0 PWL(0 0 1m 0 1.00001m 3.3 21m 3.3 21.00001m 0)
R12 gpio g 1k
R13 g 0 100k
M1 coil g 0 0 AO3400A
Lk v5 cl 100m
Rk cl coil 237
D7 coil v5 D1N4148
Cds coil 0 75p
"""
    d = ngspice("relay_drive", net, ["v(coil)", "v(g)", "i(Vcc5)"], 1e-6, 40e-3)
    t = d["time"]; vd = d["v(coil)"]
    i_on = -float(np.median(d["i(Vcc5)"][(t > 18e-3) & (t < 20.9e-3)]))
    check("Relä: spolström i drag", i_on * 1e3 >= LIMITS["relay_on_ma"][0], "%.1f mA" % (i_on * 1e3), ">= 15.8 mA")
    vpk = float(np.max(vd))
    check("Relä: drainspik vid frånslag (frihjulsdiod)", vpk < LIMITS["drain_max"][0], "%.2f V" % vpk, "< 30 V")
    vgs = float(np.median(d["v(g)"][(t > 5e-3) & (t < 20e-3)]))
    check("Relä: Vgs i drag", vgs > 2.5, "%.2f V" % vgs, "> 2.5 V (AO3400A Rds spec @2.5 V)")
    fig, ax = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
    ax[0].plot(t * 1e3, d["v(g)"], label="Gate"); ax[0].plot(t * 1e3, vd, label="Drain (RELAY_COIL)"); ax[0].legend(); ax[0].set_ylabel("V")
    ax[1].plot(t * 1e3, -d["i(Vcc5)"] * 1e3, label="Ström från +5 V"); ax[1].legend(); ax[1].set_xlabel("ms"); ax[1].set_ylabel("mA")
    ax[0].set_title("Relädrivning AO3400A + 1N4148W (spole 237 Ohm, 100 mH antaget)")
    fig.tight_layout(); fig.savefig(PLOTS / "relay_drive.png", dpi=110); plt.close(fig)


# ------------------------------------------------------------------ 5. power: 12 V and a 24 V transient
def sim_power():
    net = """* Power path: averaged (non-switching) models of AP63205 and AP2114H-3.3
.include models.lib
* source: 12 V, 24 V for 1 ms at 30 ms (rise 10 us), ASSUMPTION source+cable 1 Ohm
Vs src 0 PWL(0 0 1m 12 30m 12 30.01m 24 31m 24 31.5m 12 60m 12)
Rsrc src a 1
* PTC 1812L110/33MR cold resistance 0.2 Ohm (datasheet max)
Rptc a b 0.2
D1 b vin DSS34
D2 0 vin DSMAJ15A
C1 vin 0 10u
C2 vin 0 100n
* --- AP63205 averaged: Vout = min(5, VIN - drop) with 4 ms soft start, UVLO 3.8 V, eta 88 %
Vss ss 0 PWL(0 0 1.2m 0 5.2m 1)
Bbuck b5 0 V = (v(vin) > 3.8) ? min(5*v(ss), v(vin)-0.4) : 0
Rbo b5 p5i 0.03
Vi5 p5i p5 0
Bin vin 0 I = (v(vin) > 3.8) ? max(i(Vi5),0)*v(p5)/(0.88*max(v(vin),3.8)) : 0
C4 p5 0 22u
C5 p5 0 22u
C6 p5 0 10u
* --- AP2114H-3.3 averaged (datasheet): typ dropout 450 mV @ 1 A, max 750 mV @ 1 A;
*     Iq typ 65 uA (60-75). Stabil med 4.7 uF keramik (C7 22u + C8 10u). Ingen loopmodell.
Bldo b3 0 V = min(3.3, max(v(p5)-0.45, 0))
Rlo b3 p3i 0.05
Vi3 p3i p3 0
Bq p5 0 I = max(i(Vi3),0) + 65u
C7 p3 0 22u
C8 p3 0 10u
* --- loads: ESP 80 mA + Wi-Fi bursts 500 mA (2 ms every 10 ms) on 3V3;
*     5 V: relay 21 mA, amp 0.4 A from 20 ms with 0.9 A peaks, IR LED 75 mA bursts
Iesp p3 0 PULSE(0.08 0.5 8m 10u 10u 2m 10m)
Irel p5 0 21m
Iamp p5 0 PULSE(0 0.9 20m 50u 50u 0.5m 1m)
Iamp0 p5 0 PWL(0 0 20m 0 20.1m 0.4)
Iir p5 0 PULSE(0 75m 40m 1u 1u 13u 26u)
"""
    d = ngspice("power_12v_24v", net, ["v(src)", "v(vin)", "v(p5)", "v(p3)", "i(Vs)"], 2e-6, 60e-3)
    t = d["time"]
    ss = t > 10e-3
    vinmax = float(np.max(d["v(vin)"]))
    check("Regulator: VIN max under 24 V-transient", vinmax < LIMITS["vin_max"][0], "%.2f V" % vinmax, "< 32 V (AP63205)")
    v5 = d["v(p5)"][ss]; v3 = d["v(p3)"][ss]
    check("Regulator: +5 V inom tolerans (12 V och 24 V)", v5.min() >= LIMITS["v5_min"][0] and v5.max() <= LIMITS["v5_max"][0],
          "%.3f..%.3f V" % (v5.min(), v5.max()), "4.75..5.25 V", "(medelvärdesmodell, ingen rippel)")
    check("Regulator: +3V3 inom tolerans med 500 mA-toppar", v3.min() >= LIMITS["v33_min"][0] and v3.max() <= LIMITS["v33_max"][0],
          "%.3f..%.3f V" % (v3.min(), v3.max()), "3.0..3.6 V")
    i12 = -float(np.mean(d["i(Vs)"][(t > 21e-3) & (t < 29e-3)]))
    RESULTS["input_current_12v_A"] = round(i12, 3)
    RESULTS["tvs_note"] = "VIN klämd till %.1f V; källa 1 Ohm antagen" % vinmax
    fig, ax = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    ax[0].plot(t * 1e3, d["v(src)"], label="källa"); ax[0].plot(t * 1e3, d["v(vin)"], label="VIN (efter PTC, SS34, SMAJ15A)")
    ax[0].axhline(32, ls="--", c="r", lw=0.8, label="AP63205 VIN max"); ax[0].legend(loc="upper right"); ax[0].set_ylabel("V")
    ax[0].set_title("Matning: 12 V, 24 V-transient 30-31 ms (1 Ohm källa)")
    ax[1].plot(t * 1e3, d["v(p5)"], label="+5 V"); ax[1].plot(t * 1e3, d["v(p3)"], label="+3V3")
    for y in (4.75, 5.25, 3.0, 3.6):
        ax[1].axhline(y, ls=":", c="gray", lw=0.7)
    ax[1].legend(loc="center right"); ax[1].set_xlabel("ms"); ax[1].set_ylabel("V")
    fig.tight_layout(); fig.savefig(PLOTS / "power_12v_24v.png", dpi=110); plt.close(fig)


# ------------------------------------------------------------------ 6. RGB strip channel (low side)
def sim_rgb():
    tstop = 2.5e-3
    net = """* One RGB channel: 12 V -> F2 (PTC) -> strip (2 A load) -> 2 m cable -> AO3400A low side, 1N5819WS freewheel
.include models.lib
V12 v12 0 12
* F2 BSMD2920-300-30V: R 12..48 mOhm -> worst 48 mOhm
Rptc v12 led12 0.048
* strip channel drawing 2 A at 12 V: ASSUMPTION modelled as 5.6 Ohm + 2 m cable each way
* (ASSUMPTION 1 uH/m loop inductance, 2x 2 m of 0.5 mm2 = 0.14 Ohm)
Rstrip led12 s1 5.6
Lcab s1 s2 2u
Rcab s2 drain 0.14
* gate: GPIO 3.3 V, 4 kHz PWM, 50 % then 100 % (DC) from 1.25 ms, through 100R with 100k pull-down
Vg gpio 0 PULSE(0 3.3 0 20n 20n 125u 250u 5)
Vdc gdc 0 PWL(0 0 1.25m 0 1.2501m 3.3)
Bsel gsrc 0 V = max(v(gpio), v(gdc))
R29 gsrc g 100
R32 g 0 100k
M3 drain g 0 0 AO3400A
* D9: 1N5819WS freewheel diode drain -> LED_12V (Schottky model as SS34, ASSUMPTION)
D9 drain led12 DSS34
* AO3400A body diode clamps in avalanche: model with a 33 V zener-ish diode (ASSUMPTION, VDS(BR) min 30 V)
Dav 0 drain DAV
.model DAV D (BV=33 IBV=1m RS=0.5)
"""
    d = ngspice("rgb_channel", net, ["v(drain)", "v(g)", "i(V12)"], 20e-9, tstop)
    t = d["time"]; vd = d["v(drain)"]; i = -d["i(V12)"]
    on = (t > 2.0e-3)
    i_on = float(np.median(i[on])); vds_on = float(np.median(vd[on]))
    p_on = i_on * vds_on
    check("RGB: kanalström vid 100 % PWM", i_on >= LIMITS["rgb_i_min"][0], "%.2f A" % i_on, ">= 2.0 A")
    check("RGB: förlust i AO3400A vid 2 A (DC)", p_on <= LIMITS["rgb_p_max"][0], "%.2f W (Vds %.0f mV)" % (p_on, vds_on * 1e3),
          "<= 0.5 W", "(modellen Rds ~77 mOhm, pessimistisk mot databladets <= 48 mOhm @2,5 V)")
    vpk = float(np.max(vd))
    check("RGB: drainspik vid frånslag (2 µH kabel, frihjulsdiod D9)", vpk < LIMITS["drain_max"][0],
          "%.1f V" % vpk, "< 30 V", "(ASSUMPTION 2 uH kabel)")
    pw = (t > 0.25e-3) & (t < 1.0e-3)
    et = edge_time(t[pw], vd[pw], float(np.min(vd[pw])), 12.0)
    check("RGB: flanktid drain vid 4 kHz", et < 0.05 * 250e-6, "%.0f ns" % (et * 1e9),
          "< 12.5 us (5 % av perioden)")
    fig, ax = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
    ax[0].plot(t * 1e3, d["v(g)"], label="Gate"); ax[0].plot(t * 1e3, vd, label="Drain (LED_x)"); ax[0].legend(loc="upper right"); ax[0].set_ylabel("V")
    ax[1].plot(t * 1e3, i, label="Kanalström"); ax[1].axhline(2.0, ls=":", c="gray"); ax[1].legend(loc="upper left")
    ax[1].set_xlabel("ms"); ax[1].set_ylabel("A")
    ax[0].set_title("RGB-kanal: AO3400A low side, 4 kHz 50 % och sedan 100 %, 2 A last, 2 m kabel, frihjulsdiod")
    fig.tight_layout(); fig.savefig(PLOTS / "rgb_channel.png", dpi=110); plt.close(fig)


if __name__ == "__main__":
    sim_rx(); sim_tx(); sim_idle(); sim_relay(); sim_power(); sim_rgb()
    ok = all(c["ok"] for c in RESULTS["checks"])
    RESULTS["all_pass"] = ok
    RESULTS["limits"] = {k: dict(value=v[0], source=v[1]) for k, v in LIMITS.items()}
    (HERE / "results.json").write_text(json.dumps(RESULTS, indent=2, ensure_ascii=False))
    print("ALL PASS" if ok else "SOME FAIL")
    sys.exit(0 if ok else 1)
