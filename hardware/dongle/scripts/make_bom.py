#!/usr/bin/env python3
"""Fetch live JLC data for every LCSC part in the BOM and write BOM.md + jlcpcb/prices.json.

Order quantity for N boards = max(leastNumber, N*qty + lossNumber); unit price from the
price break that quantity falls in. Nothing is guessed: a failed lookup is written as unknown.
"""
from __future__ import annotations
import datetime, json, sys, time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import PARTS, PROJ, CONN, CONNECTOR
import jlc_parts

ROOT = Path(__file__).resolve().parents[1]
N = 5


def main():
    groups = defaultdict(list)
    dnp = sorted(r for r, p in PARTS.items() if p["lcsc"] and p["dnp"])
    holes = sorted(r for r, p in PARTS.items() if not p["lcsc"] and p["sym"] == "MH")
    hand = sorted(r for r, p in PARTS.items() if not p["dnp"] and p["sym"] != "MH" and (not p["lcsc"] or not p.get("jlc", True)))
    for ref, p in PARTS.items():
        if p["lcsc"] and not p["dnp"] and p.get("jlc", True):
            groups[p["lcsc"]].append(ref)
    rows, total, unknown, errors = [], 0.0, [], {}
    for (lc, mpn), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
        q = len(refs)
        try:
            d = jlc_parts.detail(lc)
            time.sleep(0.3)
            hit = [c for c in jlc_parts.search(lc, 5) if c.get("componentCode") == lc]
            d["_pref"] = hit[0].get("preferredComponentFlag") if hit else None   # only the search API carries it
            time.sleep(0.3)
        except Exception as e:  # noqa
            errors[lc] = repr(e)
            d = None
        if not d:
            unknown.append(lc)
            rows.append(dict(lcsc=lc, mpn=mpn, refs=refs, qty=q, cls="?", pref=None, stock=None,
                             order=None, unit=None, line=None, desc=""))
            continue
        least, loss = d.get("leastNumber") or 1, d.get("lossNumber") or 0
        order = max(least, N * q + loss)
        unit = None
        for pr in d.get("prices") or []:
            if pr["startNumber"] <= order and (pr["endNumber"] in (None, -1) or order <= pr["endNumber"]):
                unit = pr["productPrice"]
        if unit is None and d.get("prices"):
            unit = d["prices"][-1]["productPrice"]
        line = unit * order if unit is not None else None
        if line is not None:
            total += line
        rows.append(dict(lcsc=lc, mpn=mpn, refs=refs, qty=q, cls=d.get("componentLibraryType"),
                         pref=d.get("_pref"), stock=d.get("stockCount"),
                         order=order, least=least, loss=loss, unit=unit, line=line,
                         desc=(d.get("describe") or "")[:70]))
    ext = [r for r in rows if r["cls"] == "expand"]
    ext_fee = [r for r in ext if r["pref"] is not True]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    data = dict(fetched=now + " Europe/Stockholm", boards=N, rows=rows, components_usd=round(total, 2),
                extended=len(ext), extended_feeder=[r["lcsc"] for r in ext_fee], unknown=unknown, errors=errors,
                dnp=dnp, not_placed=holes, hand_soldered=hand, conn=CONN, source="cart.jlcpcb.com getComponentDetail + jlcpcb.com selectSmtComponentList")
    (ROOT / "jlcpcb" / "prices.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
    cname = {"base": "Basic", "expand": "Extended"}
    lines = ["# BOM – %s" % PROJ, "",
             "Hämtat live från JLCPCB (`cart.jlcpcb.com` `getComponentDetail`) %s (Europe/Stockholm) av `scripts/make_bom.py`. USD." % now, "",
             "Kontaktvariant J1/J2: `CONN=%s` (%s)." % (CONN, CONNECTOR["name"]), "",
             "Antal JLC = beställningsantal för %d kort: `max(leastNumber, %d × antal/kort + lossNumber)`. Inte monterade: %s (DNP), %s (monteringshål). Kortet har inga fiducials." % (N, N, ", ".join(dnp), ", ".join(holes)), "",
             "| Ref | Antal/kort | LCSC | MPN | Klass | Preferred | Lager | Antal JLC | Styck | Rad |",
             "|---|---:|---|---|---|---|---:|---:|---:|---:|"]
    for r in rows:
        f = lambda v, fmt: (fmt % v) if v is not None else "okänt"
        lines.append("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            ", ".join(r["refs"]), r["qty"], r["lcsc"], r["mpn"], cname.get(r["cls"], "okänd"),
            "ja" if r["pref"] else ("nej" if r["pref"] is not None else "?"), f(r["stock"], "%d"),
            f(r["order"], "%d"), f(r["unit"], "%.4f"), f(r["line"], "%.2f")))
    lines += ["", "**Komponentsumma, %d kort: %.2f USD**%s" % (N, total, (" (saknar pris: %s)" % ", ".join(unknown)) if unknown else ""), "",
              "Extended-delar: %d. Av dem utan Preferred-flagga (feeder-avgift kan tas ut): %d – %s." % (
                  len(ext), len(ext_fee), ", ".join(r["lcsc"] for r in ext_fee)), "",
              "Lägsta lager i listan: %s st." % min((r["stock"] for r in rows if r["stock"] is not None), default="okänt"), ""]
    if hand:
        lines += ["**Ingår inte i JLC-ordern (handlöds, inte prissatt här):** %s – %s. JLC kan inte montera den här varianten "
                  "(se `CONNECTORS.md`)." % (", ".join(hand), CONNECTOR["lcsc"][1] if CONNECTOR["lcsc"] else "ingen LCSC-del"), ""]
    lines += ["Pigtails (2 per dongel) ingår inte: väntar på Fredriks mätning, se `CONNECTORS.md` och `ORDER.md`.", ""]
    (ROOT / "BOM.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
