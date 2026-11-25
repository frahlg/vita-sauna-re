# Beställningsförslag – vita-sauna-dongle, 5 kort, JLCPCB PCBA

**Ingenting är beställt.** Det här är underlag.
Komponentpriser i USD är hämtade live från JLC 2026-11-25 13:13 Europe/Stockholm (efter steg 7: R3/R5 22k, R4/R6 39k, R1 470R; alla tre är Basic) (`scripts/make_bom.py`, se `BOM.md` och `jlcpcb/prices.json`).
Monteringsavgifterna är JLC:s publicerade Economic PCBA-tabell. Jag läste om den 2026-11-25 (https://jlcpcb.com/help/article/pcb-assembly-price, "Last updated on Oct 22, 2026").
PCB-priset, frakt till Sverige och moms/tull är **okända**. Du ser dem först i JLC-kassan. De gissas inte.

## 1. PCB + PCBA, 5 st

Kortet är 48 × 34 mm, 2 lager och 1,6 mm tjockt. Alla delar sitter på ovansidan.
J1/J2 (skruvplintar) och J3:s fyra skalben (USB-C) är THT och monteras i samma order.
Ingen impedanskontroll behövs (USB 2.0 FS, korta ledare).

Ladda upp:

- `jlcpcb/gerber-vita-sauna-dongle.zip`
- `jlcpcb/BOM-vita-sauna-dongle.csv`: 34 rader, 53 monterade delar. R2 (DNP) och H1/H2 (hål) ingår inte. Kortet har inga fiducials.
- `jlcpcb/CPL-vita-sauna-dongle.csv`: 53 rader inklusive THT, alla på Top.

Kontrollera i JLC:s förhandsvisning:

- Rotation och pinne 1 på U1 (TSOT-23-6), U2 (SOT-23-5), U4 (SOT-223), U5 (SOT-23-6), Q1 (SOT-23) och K1 (G6K: pinne 1 = spole +).
- U3 (ESP32-C3-MINI-1): antennen ska ligga mot kortkanten, utanför kopparen.
- Katodmarkering på D1/D2 (SMA), D6/D7 (SOD-123) och D8 (LED, katod = pad 1 mot GND). D3–D5 är dubbelriktade och har ingen polaritet.
- Polaritet på C12 (elyt, pad 1 = +).
- Att J3 (USB-C) ligger i kortkanten och att J1/J2:s skruvöppningar pekar utåt.

KiCad-rotationerna är exporterade rakt av. JLC:s footprint-nollor kan skilja sig, och det syns bara i deras preview.

### Kostnader (5 kort, USD)

| Post | Underlag | USD |
| --- | --- | ---: |
| PCB, 5 st, 48 × 34 mm, 2 lager, 1,6 mm | Inget live-pris. JLC:s pris-API kräver konto och signering (api.jlcpcb.com). Hjälpsidan "How do I place an order" (uppdaterad 2026-11-10) skriver "The cheapest option is $2 for 5pcs, 2-layer, PCB sizes ≤ 10cmx10cm". Det är JLC:s billigaste publicerade alternativ, inte ett pris för just den här beställningen med PCBA. | **okänt – se JLC-kassan** |
| Economic PCBA setup | publicerad tabell | 8.18 |
| Stencil | publicerad tabell | 1.53 |
| SMT-fog: 195 paddar/kort × 5 = 975 | 0,0016 USD/fog (1–100 000 fogar) | 1.56 |
| Manuell fog (THT): 12 paddar/kort × 5 = 60 | 0,0164 USD/fog (1–10 000 fogar). ANTAGET att THT-benen räknas som "Manual Assembly". Tabellen har också "Pre-reflow Soldering" för 0,016 USD/fog. Med den avgiften blir raden 0,96 USD i stället. | 0.98 |
| Handlödning, arbetsavgift per order | publicerad tabell, 3,58 USD per order | 3.58 |
| Komponenter inkl. loss och minsta antal | `BOM.md`, live | 43.67 |
| Extended-feeder | Tabellen anger "Feeder Loading: $3.07 Extend". 13 unika Extended-delar, och ingen har Preferred-flagga i JLC:s sök-API. 13 × 3,07 = 39,91. Hjälpsidan nämner inte Preferred-undantaget. Att Preferred Extended slipper avgiften är ANTAGET (från controllerns räkning). Bekräfta i kassan. | 39.91 eller 0 |
| Bekräfta placering ("Confirm Parts Placement") | valfritt, 0,45 USD. Inte medräknat. | (0.45) |
| Packning | "Free" | 0 |
| **Delsumma utan PCB, frakt och moms** | utan feeder / med alla 13 feeder-avgifter | **59.50 / 99.41** |
| PCB | se ovan | **okänt** |
| Frakt till Sverige | visas först på offertsidan | **okänd** |
| Moms 25 %, tull, IOSS, hanteringsavgift | beror på hur JLC klassar sändningen | **okänd** |
| **Landad totalsumma** | kräver live-offert | **okänd** |

Fogantalen kommer från `jlcpcb/joints.txt`, som `export_jlcpcb.py` räknar fram från den routade PCB:n. 12 THT-paddar = 2 × 4 plintben + 4 skalben på USB-C. Hur JLC själv räknar USB-C:s skalben är inte kontrollerat.

Den största posten är ESP32-C3-MINI-1-N4: 5 × 3,13 USD = 15,64 USD. Näst störst är reläet G6K-2F-Y-5V: 5,62 USD.
Feeder-avgifterna (upp till 39,91 USD) är större än alla komponenter utom modulen. Det är den viktigaste osäkra posten.

### Lager (live 2026-11-25 13:13)

Alla 34 LCSC-nummer finns i `jlcpcb/prices.json` med lager > 0. Ingen uppslagning misslyckades.
Lägst lager:

| LCSC | Del | Lager | Beställs |
| --- | --- | ---: | ---: |
| C150716 | AP2114H-3.3TRG1 (U4) | 6 194 | 7 |
| C2982926 | G6K-2F-Y-5V (K1) | 14 573 | 5 |
| C7484 | SN74AHCT1G125DBVR (U2) | 22 236 | 7 |
| C2838502 | ESP32-C3-MINI-1-N4 (U3) | 23 305 | 5 |

### Extended-delar (13, ingen Preferred)

C2836440 (C12 elyt), C113958 (SMAJ15A), C19224 (PESD5V0S1BA), C142747 (PTC), C2757925 (plint J1/J2), C165948 (USB-C), C2982926 (relä), C57269 (spole), C2071056 (AP63205), C7484 (74AHCT1G125), C2838502 (ESP32-C3), C150716 (AP2114H), C7519 (USBLC6).

## 2. Låda

Skrivs ut hemma (FDM). **JLC3DP ingår inte.** STL/STEP för botten och lock finns i `case/` (se `case/README.md`). Lådan är inte provskriven.

## 3. Ingår INTE (JLC monterar inte, och inget pris är räknat)

| Del | Antal | Status |
| --- | ---: | --- |
| Pigtail PANEL-sida (kontakthalva som passar panelkabelns ände) | 1 per dongel | **Väntar på Fredriks mätning.** Typ och hane/hona är okänt. |
| Pigtail AGGREGAT-sida (motsatt halva) | 1 per dongel | Samma |
| Ändhylsor 0,5 mm² till skruvplintarna (DESIGN.md) | 8 per dongel | Ej vald, okänt pris |
| USB-C-kabel (data, inte bara laddning) för första flashningen | 1 | Finns hemma (ANTAGET) |
| Låda | 1 per dongel | Egen 3D-utskrift, filer i `case/` |
| M2×8-skruvar + M2-muttrar till H1/H2 (`case/README.md`) | 2 + 2 per dongel | Inget pris kontrollerat för den här ordern. |

### Så handlar du pigtails (förslag)

1. Fredrik mäter enligt `CONNECTORS.md` (pitch över stift 1–4, husbredd, layout 1 rad eller 2 × 2, präglad text, vilken halva som är hane).
2. Slå upp måttet i tabellen "Mått → trolig kontakt" i `CONNECTORS.md`. Kandidater därifrån:
   - **JST SM** 2,5 mm, wire-to-wire med armlås: SMR-04V-N (hus för stift) + SMP-04V-NC (hus för hylsor), vit. Tar bara upp till AWG 22 (0,33 mm²).
   - **Molex KK 396 / JST VH** 3,96 mm (≈ 15,8 mm bred). VH är bara wire-to-board enligt JST, så en skarv är troligen KK 396 eller en klon.
   - **Molex Mini-Fit Jr** 4,2 mm (5557-04R + 5559-hane) eller **Micro-Fit 3.0** 3,0 mm (43025-0400 + 43020). Båda har 2 × 2 stift.
   - JST XH, EH och PH är wire-to-board och är osannolika i en kabelskarv.
3. Enklast: köp **färdigcrimpade pigtail-par** (hane + hona med kabel) i rätt familj. Annars köper du hus + kontakter av rätt serie och en crimptång för just den serien. Kontaktnumren och ledararean ska läsas i tillverkarens datablad innan du köper. De är inte kontrollerade här.
4. Köp båda halvorna, så att dongeln kan sättas in **och** tas bort (då kopplas den gamla skarven ihop igen).
5. Pigtailen på dongelsidan skruvas in i J1/J2 i ordningen 1 gul, 2 brun, 3 vit, 4 grön.

Inga priser anges för pigtails eller crimpverktyg. Inget är verifierat.

## Summering

- JLC PCBA + komponenter, 5 st, utan PCB, frakt och moms: **59,50 USD**, eller **99,41 USD** om alla 13 feeder-avgifter tas ut.
- PCB-tillverkning: **okänt – se JLC-kassan** (billigaste publicerade alternativet är "$2 for 5pcs", men det är inte en offert).
- Frakt, moms och tull: **okänt**.
- Pigtails, ändhylsor, USB-C-kabel, låda och skruvar ingår inte.
- Beställ inte från det här dokumentet utan att samma dag kontrollera lager, feeder-avgifter och rotation i JLC:s preview.
