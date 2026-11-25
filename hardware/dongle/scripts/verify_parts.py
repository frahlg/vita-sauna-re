#!/usr/bin/env python3
"""Verify every LCSC number in design.py (plus the rejected candidates in DESIGN.md) live
against the JLC parts API. Writes sim/jlc_live.json and prints a table. Read-only, no login."""
from __future__ import annotations
import json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jlc_parts
from design import L, PARTS

ROOT = Path(__file__).resolve().parents[1]
# candidates compared in DESIGN.md but not used
CANDIDATES = {
    "ESP_S3MINI": "C2913206", "ESP_S3WROOM": "C2913204", "ESP_C3MINI_H4": "C2934569",
    "ESP_C3MINI_H4X": "C41349510", "ESP_C3MINI1U": "C2911374",
    "TB4_254": "C918122", "TB4_254_SPRING": "C475116", "TB4_KF128": "C474922",
    "USBC_6P": "C456012", "BTN_CTRL": "C318884", "RELAY_HFD4": "C23510",
    "PTC_1206_24V": "C49318361", "SMF15A": "C123802",
}


def info(code):
    d = jlc_parts.detail(code)
    pr = d.get("prices") or []
    return dict(code=code, mpn=d.get("componentModelEn"), cls=d.get("componentLibraryType"),
                stock=d.get("stockCount"), price1=(pr[0]["productPrice"] if pr else None),
                package=d.get("componentSpecificationEn"), describe=(d.get("describe") or "")[:120])


def main():
    qty = {}
    for p in PARTS.values():
        if p["lcsc"] and not p["dnp"]:
            qty[p["lcsc"][0]] = qty.get(p["lcsc"][0], 0) + 1
    out = {"fetched": time.strftime("%Y-%m-%d %H:%M"), "used": {}, "candidates": {}}
    errs = []
    for key, (code, mpn) in L.items():
        i = info(code)
        i["qty_per_board"] = qty.get(code, 0)
        out["used"][key] = i
        if (i["mpn"] or "").replace(" ", "") != mpn.replace(" ", ""):
            errs.append("%s %s: MPN %r != design %r" % (key, code, i["mpn"], mpn))
        if not i["stock"]:
            errs.append("%s %s: no stock" % (key, code))
    for key, code in CANDIDATES.items():
        out["candidates"][key] = info(code)
    (ROOT / "sim" / "jlc_live.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print("%-8s %-10s %-24s %-7s %8s %8s %3s  %s" % ("key", "LCSC", "MPN", "klass", "lager", "$/st@1", "st", "kapsel"))
    for sect in ("used", "candidates"):
        print("--", sect)
        for k, i in out[sect].items():
            print("%-8s %-10s %-24s %-7s %8s %8s %3s  %s" % (k[:8], i["code"], (i["mpn"] or "")[:24],
                  "Basic" if i["cls"] == "base" else "Ext", i["stock"], i["price1"], i.get("qty_per_board", ""),
                  (i["package"] or "")[:22]))
    for e in errs:
        print("FAIL", e)
    print("PASS" if not errs else "FAIL (%d)" % len(errs))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
