# Beställningsförslag – vita-sauna-dongle, 5 kort, JLCPCB PCBA

**Ingenting är beställt.** Det här är underlag.

> **Steg 10, K1 rättad:** fram till steg 9 var reläets NC- och NO-kontakter omkastade i konstruktionen (bypass inverterad: strömlöst var panelen bortkopplad och TX-bufferten aktiv). Det är rättat enligt Omrons datablad (G6K-2F-Y TOP VIEW, s. 6: NC_A = 2, NO_A = 4, NC_B = 7, NO_B = 5) och kontrolleras nu automatiskt mot `sim/datasheet_relay_pins.json`. Gerber/BOM/CPL är genererade efter rättelsen. Ladda inte upp äldre filer.
> **Steg 11, kontakter:** J1/J2 är nu två JST S4P-VH-stiftlister (C160356, JLC monterar THT). Kortet växte från 48 × 34 till 50 × 34 mm och är omroutat. Ladda inte upp Gerber/BOM/CPL från steg 10.

Komponentpriser i USD är hämtade live från JLC 2026-11-25 15:19 Europe/Stockholm (steg 11; summan är densamma som 15:11) (`scripts/make_bom.py`, se `BOM.md` och `jlcpcb/prices.json`).
Monteringsavgifterna är JLC:s publicerade Economic PCBA-tabell. Jag läste om den 2026-11-25 (https://jlcpcb.com/help/article/pcb-assembly-price, "Last updated on Oct 22, 2026").
PCB-priset, frakt till Sverige och moms/tull är **okända**. Du ser dem först i JLC-kassan. De gissas inte.

## 1. PCB + PCBA, 5 st

Kortet är **50 × 34 mm**, 2 lager och 1,6 mm tjockt. J1/J2:s plastkropp hänger ut 7,4 mm över västra och östra kortkanten (JST:s layout för S4P-VH). Det är avsiktligt. Alla delar sitter på ovansidan.
J1/J2 (JST S4P-VH, vinklad stiftlist) och J3:s fyra skalben (USB-C) är THT och monteras i samma order.
Ingen impedanskontroll behövs (USB 2.0 FS, korta ledare).

Ladda upp:

- `jlcpcb/gerber-vita-sauna-dongle.zip`
- `jlcpcb/BOM-vita-sauna-dongle.csv`: 34 rader, 53 monterade delar. R2 (DNP) och H1/H2 (hål) ingår inte. Kortet har inga fiducials.
- `jlcpcb/CPL-vita-sauna-dongle.csv`: 53 rader inklusive THT, alla på Top.

Kontrollera i JLC:s förhandsvisning:

- Rotation och pinne 1 på U1 (TSOT-23-6), U2 (SOT-23-5), U4 (SOT-223), U5 (SOT-23-6) och Q1 (SOT-23).
- **K1 (G6K-2F-Y, CPL-rotation 90°):** reläets orienteringsmärke (vid stift 1/8) ska ligga vid pad 1 i JLC:s preview. Pad 1 = spole + (mot +5V), pad 8 = spole −. Ett relä vridet 180° byter NC och NO. Då är bypassen inverterad igen, och felet syns inte elektriskt förrän kortet är i drift.
- U3 (ESP32-C3-MINI-1): antennen ska ligga mot kortkanten, utanför kopparen.
- Katodmarkering på D1/D2 (SMA, D2 = SMAJ18A), D6/D7 (SOD-123) och D8 (LED, katod = pad 1 mot GND). D3–D5 är dubbelriktade och har ingen polaritet.
- Polaritet på C12 (elyt, pad 1 = +).
- Att J3 (USB-C) ligger i kortkanten och att J1/J2 (S4P-VH) är vinklade utåt genom kortkanten, antennen mot kortkanten.

KiCad-rotationerna är exporterade rakt av. JLC:s footprint-nollor kan skilja sig, och det syns bara i deras preview.

### Kostnader (5 kort, USD)

| Post | Underlag | USD |
| --- | --- | ---: |
| PCB, 5 st, 50 × 34 mm, 2 lager, 1,6 mm | Inget live-pris. JLC:s pris-API kräver konto och signering (api.jlcpcb.com). Hjälpsidan "How do I place an order" (uppdaterad 2026-11-10) skriver "The cheapest option is $2 for 5pcs, 2-layer, PCB sizes ≤ 10cmx10cm". Det är JLC:s billigaste publicerade alternativ, inte ett pris för just den här beställningen med PCBA. | **okänt – se JLC-kassan** |
| Economic PCBA setup | publicerad tabell | 8.18 |
| Stencil | publicerad tabell | 1.53 |
| SMT-fog: 195 paddar/kort × 5 = 975 | 0,0016 USD/fog (1–100 000 fogar) | 1.56 |
| Manuell fog (THT): 12 paddar/kort × 5 = 60 | 0,0164 USD/fog (1–10 000 fogar). ANTAGET att THT-benen räknas som "Manual Assembly". Tabellen har också "Pre-reflow Soldering" för 0,016 USD/fog. Med den avgiften blir raden 0,96 USD i stället. | 0.98 |
| Handlödning, arbetsavgift per order | publicerad tabell, 3,58 USD per order | 3.58 |
| Komponenter inkl. loss och minsta antal | `BOM.md`, live 15:19 | 42.60 |
| Extended-feeder | Tabellen anger "Feeder Loading: $3.07 Extend". 13 unika Extended-delar, och ingen har Preferred-flagga i JLC:s sök-API. 13 × 3,07 = 39,91. Hjälpsidan nämner inte Preferred-undantaget. Att Preferred Extended slipper avgiften är ANTAGET (från controllerns räkning). Bekräfta i kassan. | 39.91 eller 0 |
| Bekräfta placering ("Confirm Parts Placement") | valfritt, 0,45 USD. Inte medräknat. | (0.45) |
| Packning | "Free" | 0 |
| **Delsumma utan PCB, frakt och moms** | utan feeder / med alla 13 feeder-avgifter | **58.43 / 98.34** |
| PCB | se ovan | **okänt** |
| Frakt till Sverige | visas först på offertsidan | **okänd** |
| Moms 25 %, tull, IOSS, hanteringsavgift | beror på hur JLC klassar sändningen | **okänd** |
| **Landad totalsumma** | kräver live-offert | **okänd** |

Fogantalen kommer från `jlcpcb/joints.txt`, som `export_jlcpcb.py` räknar fram från den routade PCB:n. 12 THT-paddar = 2 × 4 stift på S4P-VH + 4 skalben på USB-C. Hur JLC själv räknar USB-C:s skalben är inte kontrollerat.

Den största posten är ESP32-C3-MINI-1-N4: 5 × 3,13 USD = 15,64 USD. Näst störst är reläet G6K-2F-Y-5V: 5,62 USD.
Feeder-avgifterna (upp till 39,91 USD) är större än alla komponenter utom modulen. Det är den viktigaste osäkra posten.

### Lager (live 2026-11-25 15:19)

Alla 34 LCSC-nummer finns i `jlcpcb/prices.json` med lager > 0. Ingen uppslagning misslyckades.
Lägst lager:

| LCSC | Del | Lager | Beställs |
| --- | --- | ---: | ---: |
| C160356 | S4P-VH(LF)(SN) (J1, J2) | 3 958 | 10 |
| C150716 | AP2114H-3.3TRG1 (U4) | 6 169 | 7 |
| C2982926 | G6K-2F-Y-5V (K1) | 14 603 | 5 |
| C7484 | SN74AHCT1G125DBVR (U2) | 22 528 | 7 |
| C2838502 | ESP32-C3-MINI-1-N4 (U3) | 23 399 | 5 |

### Extended-delar (13, ingen Preferred)

C2836440 (C12 elyt), C173513 (SMAJ18A), C19224 (PESD5V0S1BA), C142747 (PTC), C160356 (S4P-VH J1/J2), C165948 (USB-C), C2982926 (relä), C57269 (spole), C2071056 (AP63205), C7484 (74AHCT1G125), C2838502 (ESP32-C3), C150716 (AP2114H), C7519 (USBLC6).

## 2. Låda

Skrivs ut hemma (FDM). **JLC3DP ingår inte.** STL/STEP för botten och lock finns i `case/` (se `case/README.md`). Lådan är inte provskriven.

## 3. Ingår INTE (JLC monterar inte, och inget pris är räknat)

| Del | Antal | Status |
| --- | ---: | --- |
| Pigtail PANEL: kortände VHR-4N (C157898) + 4 × SVH-21T-P1.1 (C160349) eller SVH-41T-P1.1 (C160350); kabelände = halvan som passar panelkabeln | 1 per dongel | **Ingår ej, väntar på Fredriks mätning.** Inget pris räknat. |
| Pigtail AGGREGAT: samma kortände; kabelände = halvan som passar aggregatkabeln | 1 per dongel | **Ingår ej, väntar på mätning.** |
| Ledare 10–15 cm, AWG 20–18, 4 färger (gul, brun, vit, grön) | 2 × 4 per dongel | Ingår ej |
| Crimptång för VH (och för kabeländens serie), eller färdiga VH-kablar | – | Ingår ej, inte vald |
| USB-C-kabel (data, inte bara laddning) för första flashningen | 1 | Finns hemma (ANTAGET) |
| Låda | 1 per dongel | Egen 3D-utskrift, filer i `case/` |
| M2×8-skruvar + M2-muttrar till H1/H2 (`case/README.md`) | 2 + 2 per dongel | Inget pris kontrollerat för den här ordern. |

Handlödd lista: ingen. S4P-VH (C160356) monteras av JLC (THT). Byts kontakten till `CONN=KK396` (C587094, 0 i lager) blir J1/J2 handlödda och hamnar utanför JLC-BOM:en (`make_bom.py` listar dem separat).

### Så handlar du pigtails (förslag)

1. Fredrik mäter enligt `CONNECTORS.md` (pitch över stift 1–4, husbredd, layout, präglad text, vilken halva som har stift).
2. Följ beslutsträdet i `CONNECTORS.md`. Kortänden är alltid VHR-4N så länge `CONN=VH396`.
3. Exakta kandidater för kabeländen (LCSC-lager live 2026-11-25, inga priser räknade):
   - **3,96 mm, 1 rad:** samma serie som skarven. Molex KK 396 hylshus 09-50-3041 (inte hittat hos JLC). VH-kloner med hanstift: hanstift BXC-VH3.96-C5 (C56510222), passande hus inte identifierat.
   - **JST SM 2,5 mm:** SMR-04V-N (C566661, hus för stift) + SYM-001T-P0.6(N) (C246760), eller SMP-04V-NC (C566659, hus för hylsor) + SYF-001T-P0.6 (C394371). Då byts kortlistan till `CONN=XH25` och kortänden till XHP-4 (görs om i layouten först).
   - **Mini-Fit Jr / Micro-Fit (2 × 2):** 5557-04R / 43025-0400 med kontakter; kortlistan byts (`CONN=MINIFIT42` / `MICROFIT30`).
4. Köp båda halvorna och reservkontakter. Mät färgordningen med multimeter innan spänning (README).
5. Pigtailens VHR-4N skjuts in i J1/J2 genom lådans väggfönster tills låset klickar. Inga verktyg.

Inga priser anges för pigtails, ledare eller crimpverktyg. Inget är verifierat.

## Summering

- JLC PCBA + komponenter, 5 st, utan PCB, frakt och moms: **58,43 USD**, eller **98,34 USD** om alla 13 feeder-avgifter tas ut (live 2026-11-25 15:19). Steg 10 (plintar): 59,52 / 99,43 USD.
- PCB-tillverkning: **okänt – se JLC-kassan** (billigaste publicerade alternativet är "$2 for 5pcs", men det är inte en offert).
- Frakt, moms och tull: **okänt**.
- Pigtails (väntar på mätning), crimpverktyg, USB-C-kabel, låda och skruvar ingår inte.
- Beställ inte från det här dokumentet utan att samma dag kontrollera lager, feeder-avgifter och rotation i JLC:s preview (särskilt K1:s pin 1/orienteringsmärke).
- **Före montering/installation:** mät ett löst G6K-2F-Y (eller det monterade reläet, strömlöst kort) med multimeter: strömlöst ska **3–2 och 6–7 vara slutna** (3–4 och 6–5 öppna). Med 5 V på 1(+)/8(−) ska 3–4 och 6–5 vara slutna. Stämmer det inte: installera inte.
