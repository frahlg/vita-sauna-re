#!/usr/bin/env python3
"""Small JLCPCB parts-library client (search + detail). Read-only, no login."""
from __future__ import annotations
import json, sys, urllib.request

SEARCH = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
DETAIL = "https://cart.jlcpcb.com/shoppingCart/smtGood/getComponentDetail?componentCode=%s"
HDR = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}


def search(keyword, n=12):
    body = json.dumps({"keyword": keyword, "currentPage": 1, "pageSize": n}).encode()
    req = urllib.request.Request(SEARCH, data=body, headers=HDR)
    d = json.load(urllib.request.urlopen(req, timeout=30))
    return d["data"]["componentPageInfo"]["list"] or []


def detail(code):
    req = urllib.request.Request(DETAIL % code, headers=HDR)
    return json.load(urllib.request.urlopen(req, timeout=30))["data"]


def row(c):
    pr = c.get("componentPrices") or c.get("prices") or []
    p1 = pr[0]["productPrice"] if pr else None
    return "%-10s %-6s pref=%-5s stock=%-8s $%-8s %-28s %-22s %s" % (
        c.get("componentCode"), c.get("componentLibraryType"), c.get("preferredComponentFlag"),
        c.get("stockCount"), p1, (c.get("componentModelEn") or "")[:28],
        (c.get("componentSpecificationEn") or c.get("encapsulationName") or "")[:22],
        (c.get("describe") or "")[:70])


if __name__ == "__main__":
    for kw in sys.argv[1:]:
        print("##", kw)
        for c in search(kw):
            print(row(c))
