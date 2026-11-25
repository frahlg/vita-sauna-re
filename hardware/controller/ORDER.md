# Beställningsförslag – vita-sauna-controller, 5 kort, JLCPCB PCBA

**Ingenting är beställt.** Det här är underlag. Komponentpriser i USD är hämtade live från JLC 2026-11-25 10:02 Europe/Stockholm (`scripts/make_bom.py`, se `BOM.md`). Monteringsavgifterna är JLC:s publicerade Economic PCBA-tabell, som hämtades samma dag till den tidigare adapterordern (`hardware/adapter/ORDER.md`). Frakt till Sverige och moms/tull är **okända** utan en live-offert i kassan och gissas inte.

Casen skrivs ut hemma (FDM). **JLC3DP ingår inte.**

## 1. PCB + PCBA, 5 st

Kortet är 86 × 62 mm, 2 lager, 1,6 mm, HASL. SMT sitter på ovansidan och THT-plintarna (J1, J2, J3, J6, J7) monteras i samma order. Ingen impedanskontroll behövs (USB 2.0 FS med korta ledare).

Ladda upp:

- `jlcpcb/gerber-vita-sauna-controller.zip`
- `jlcpcb/BOM-vita-sauna-controller.csv` (utan R28/DNP, hål och fiducials)
- `jlcpcb/CPL-vita-sauna-controller.csv` (inklusive THT)

Kontrollera i JLC:s förhandsvisning:

- Rotation och pinne 1 på U1 (TSOT-23-6), U2 (SOT-23-5), U4 (SOT-223), U5 (SOT-23-6), U6 (TQFN-16), U7 och K1 (G6K: pinne 1 = spole +).
- Katodmarkering på D1/D2 (SMA), D6/D7 (SOD-123), D3–D5 (SOD-323, dubbelriktade) och D8 (LED, katod = pad 1 mot GND).
- Att J4 (USB-C) ligger i kortkanten och att U3:s antenn sticker ut till ovankanten.

KiCad-rotationerna är exporterade rakt av. JLC:s egna footprint-nollor kan skilja sig, och det kan bara bekräftas i deras preview.

### Kostnader (5 kort, USD)

| Post | Underlag | USD |
| --- | --- | ---: |
| PCB, 5 st, 2 lager ≤ 100 × 100 mm | publicerat «$2 for 5pcs» | 2.00 |
| Economic PCBA setup | publicerad tabell | 8.18 |
| Stencil | publicerad tabell | 1.53 |
| SMT-fog: 236 paddar/kort × 5 = 1180 | 0,0016 USD/fog | 1.89 |
| THT-fog: 18 paddar/kort × 5 = 90 | 0,0164 USD/fog | 1.48 |
| Handlödning, arbetsavgift per order | publicerad tabell | 3.58 |
| Komponenter inkl. loss/minsta antal | `BOM.md`, live | 61.90 |
| Extended-feeder | 3,07 USD × 16 Extended-delar utan Preferred-flagga (R18 är Preferred och gratis). Bekräfta i kassan. | 49.12 eller 0 |
| **Delsumma utan frakt och moms** | utan feeder / med alla feeder-avgifter | **80.56 / 129.68** |
| Frakt till Sverige | visas först på offertsidan | **okänd** |
| Moms 25 %, tull, IOSS, hanteringsavgift | beror på hur JLC klassar sändningen | **okänd** |
| **Landad totalsumma** | kräver live-offert | **okänd** |

Den största posten är ESP32-S3-WROOM-1-N8R2: 5 × 4.67 USD. Lagret räckte för alla rader vid anropet. Lägst var ESP-modulen, med 9113 st.

## 2. Case

Skrivs ut hemma: `case/vita-sauna-controller-case-bottom.stl` och `-lid.stl`. Se `case/README.md`. Ingen JLC3DP.

## 3. Lösa delar (monteras inte av JLC)

| Del | Antal | Pris |
| --- | ---: | --- |
| M2×8 insexskruv A2 (Electrokit, samma källa som adapterordern) | 4 | 1,35 SEK/st |
| Mutter M2 A2 | 4 | 0,50 SEK/st |
| Högtalare 4–8 Ω, ca 3 W | 1 | **ej vald/okänt pris** |
| IR-diod 940 nm 5 mm + kabel | 1 | **ej vald/okänt pris** |
| USB-C-kabel för programmering | 1 | finns hemma (antaget) |

## Summering

- JLC PCB + PCBA + delar, 5 st, utan frakt och moms: **80.56 USD**, eller **129.68 USD** om alla 16 feeder-avgifter tas ut.
- Frakt, moms och tull: **okänt**.
- Beställ inte från det här dokumentet utan att först kontrollera lager och rotation i JLC:s preview samma dag.
