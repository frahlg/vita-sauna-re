# CONNECTORS – kabelskarven och dongelns anslutning

Status: **skarvens kontakt är INTE identifierad.** Inget mått är taget på den riktiga kontakten.
Default på kortet är **JST VH 3,96 mm**. Det är den mest sannolika serien utifrån husbredden ("ungefär en tumme" ≈ 15,8 mm för 4 poler), men det är ANTAGET tills Fredrik har mätt. Listan på kortet byts med `CONN=…` (se nedan).

## Vad som är fysiskt möjligt
- En kabelskarv är två kabelhalvor: ett **stift-hus** (hane, synliga metallstift) och ett **hylshus** (hona, hål med fjädrande hylsor).
- Kortmonterade kontakter i de här serierna är nästan alltid **stiftlister** (hane). En kortmonterad hona i 3,96 mm hittade jag inte hos JLC (sökning 2026-11-25). Dongeln kan därför inte själv ha "en hona på ena sidan och en hane på andra" direkt på kortet.
- Lösning: **två identiska stiftlister** på kortet och **två korta pigtails** som gör om dem till rätt halva av skarven. Man drar isär skarven och pluggar in dongeln emellan, utan verktyg. Ska dongeln bort trycker man ihop skarven igen.
- JST VH är enligt JST bara wire-to-board. JST gör inget fritt stift-hus i VH. Är skarven en VH-liknande kontakt är den alltså en klon eller en annan serie med samma delning (t.ex. Molex KK 396). Det påverkar bara pigtailens kabelände.

## Valt på kortet: J1 PANEL och J2 AGGREGAT
**JST S4P-VH(LF)(SN)**, vinklad stiftlist med stopp, 4 poler, 3,96 mm. LCSC **C160356**, Extended, JLC: `assemblyProcess` THT ("manualWeld"), alltså monterbar av JLC. Live 2026-11-25: 3 958 i lager, 0,31 USD/st (1–49 st). 10 A, 250 V, −25…+85 °C (JLC-attribut).
- **Varför vinklad:** husets öppning pekar ut genom lådans vägg. Pigtailens VHR-4N-hus skjuts in utifrån genom väggfönstret och låser på listan. Med vertikal lista (B4P-VH, C160317) hade huset pluggats in uppifrån och kabeln fått gå ut genom locket.
- **Layout enligt JST** (eVH.pdf s. 4, "Side entry type with stopper"): hål Ø1,65 +0,1/0 (KiCad-fotavtrycket har 1,7 mm, inom toleransen), kortkanten **minst 5,7 mm** från hålraden. Vi har 6,0 mm. Listans stift sticker ut 7,4 mm utanför kortkanten. Där sitter VHR-huset när det är inkopplat.
- Fotavtryck `Connector_JST:JST_VH_S4P-VH_1x04_P3.96mm_Horizontal`, 3D-modell från LCSC/EasyEDA (`lib/lcsc.3dshapes/CONN-TH_S4P-VH-LF-SN.step`).
- Stiftordning på båda listorna: **1 gul +12 V, 2 brun GND, 3 vit, 4 grön**. Stift 1 är märkt på listan ("No. 1 circuit") och VHR-huset är polariserat, så pigtailen kan inte vändas fel i kortänden. J1 och J2 är vridna 180° mot varandra (stift 1 överst på J1, nederst på J2).
- Inga skruvplintar längre: DB125-plintarna från steg 1–10 är **ersatta** (se DESIGN.md, historik).

## Pigtails (ingår inte i JLC-ordern, väntar på mätning)
Två korta pigtails, ≈ 10–15 cm, 4 ledare (AWG 20–18 rekommenderas, minst samma area som bastukabeln).

| Pigtail | Kortände (alltid) | Kabelände |
|---|---|---|
| **PANEL** (till J1) | VHR-4N (C157898) + 4 × SVH-21T-P1.1 (C160349, AWG 22–18) eller SVH-41T-P1.1 (C160350, AWG 20–16) | den halva som passar kabeländen som kommer **från panelen** |
| **AGGREGAT** (till J2) | samma | den halva som passar kabeländen som kommer **från aggregatet** |

Lager live 2026-11-25: VHR-4N 44 464, SVH-21T 42 363, SVH-41T 170 563 (LCSC/JLC). Crimpning kräver en tång för VH-kontakter (JST:s egen är AP-K2N med applikator, dyr). Enklast är färdiga VH-kablar ("VH3.96 4P" med kabel) om ledararea och längd passar. Inga priser räknade, inget beställt.

### Beslutsträd för kabeländen (efter mätning, bastun avstängd)
1. **Mät pitch** (stift 1–4 / 3) och **layout** (1 rad eller 2 × 2), se mätinstruktionen nedan.
2. Titta in i kabeländen som kommer **från panelen**:
   - Synliga metallstift (stift-hus) → pigtail PANEL får **hylshus-halvan** av samma serie.
   - Hål med hylsor (hylshus) → pigtail PANEL får **stift-hus-halvan** av samma serie.
3. Pigtail AGGREGAT får den **andra** halvan (den som passar aggregatänden). Normalt är det samma halva som satt på panelkabeln i skarven.
4. Färgordning: pigtailen kopplas så att **samma färg** går till samma stift som i skarven (gul → stift 1, brun → 2, vit → 3, grön → 4 på VHR-4N). Kontrollera med multimeter före spänning (README, "Före första spänningssättning").
5. Vilken lista på kortet:
   - **Pitch 3,96, 1 rad** (VH, KK 396 eller klon): kortlisten kan vara kvar (`CONN=VH396`). Bara pigtailens kabelände väljs efter serien. Kandidat-halvor: Molex KK 396 hylshus 09-50-3041 (ej kontrollerat hos JLC), VH-kloner med hanstift (t.ex. hanstift BXC-VH3.96-C5, C56510222, hus ej identifierat, ej verifierat).
   - **Pitch 2,5, 1 rad** (JST SM eller klon): JST SM har ingen kortlista. Byt till `CONN=XH25` (S4B-XH-A, C157925) och gör pigtails XHP-4 ↔ SM-halva: SMR-04V-N (C566661, hus för stift) + SYM-001T-P0.6 (C246760) eller SMP-04V-NC (C566659, hus för hylsor) + SYF-001T-P0.6 (C394371).
   - **2 × 2, pitch 4,2** (Mini-Fit Jr): `CONN=MINIFIT42`. **2 × 2, pitch 3,0** (Micro-Fit 3.0): `CONN=MICROFIT30`.
   - Annat: ny post i `CONNECTORS` i `scripts/design.py`.

Byter man lista (`CONN≠VH396`) måste placering, routning, DRC och lådan göras om för den varianten. Det är **inte** gjort (se tabellen).

## Varianter i koden (`scripts/design.py`, `CONNECTORS`)
Välj med `CONN=<nyckel> bash build.sh`. Pad → signal är 1 → 1 gul +12 V, 2 → 2 brun GND, 3 → 3 vit, 4 → 4 grön för alla. För 2 × 2 ligger pad 1/2 i en rad och 3/4 i den andra (KiCad/Molex-numrering). Pigtailen crimpas efter samma numrering.

| CONN | Lista | Fotavtryck (KiCad 9) | LCSC (live 2026-11-25) | JLC-monterbar | Status |
|---|---|---|---|---|---|
| **VH396** (default) | JST S4P-VH, vinklad | JST_VH_S4P-VH_1x04_P3.96mm_Horizontal (hål 1,7) | C160356, 3 958 st | ja (THT) | schema, layout, DRC 0, nätlista, låda, renders |
| KK396 | Molex KK 396 41792-0004 (26-60-5040), vinklad | Molex_KK-396_A-41792-0004_1x04_P3.96mm_Horizontal (hål 1,7, samma som VH i KiCad) | C587094, **0 st** | nej (inget lager) → handlöds | schema + ERC 0 |
| MINIFIT42 | Molex Mini-Fit Jr 5569-04A2 (39-30-1040), vinklad 2 × 2 | Molex_Mini-Fit_Jr_5569-04A2_2x02_P4.20mm_Horizontal | C293510, 3 175 st | ja (THT) | schema + ERC 0 |
| MICROFIT30 | Molex Micro-Fit 3.0 43045-0400, vinklad 2 × 2 | Molex_Micro-Fit_3.0_43045-0400_2x02_P3.00mm_Horizontal | C122413, 46 385 st | ja (THT) | schema + ERC 0 |
| XH25 | JST S4B-XH-A, vinklad | JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal | C157925, 26 639 st | ja (THT) | schema + ERC 0 |

Uppgiften nämnde Mini-Fit 5566-04A (vertikal, C293502). Jag tog den vinklade 5569-04A2 så att alla varianter kan sitta mot väggen som VH. Den vertikala finns som kandidat i `scripts/verify_parts.py`. "JLC-monterbar" = JLC:s `assemblyProcess` THT och lager > 0. Om JLC monterar varje specifik del i praktiken syns först i deras BOM-granskning.

## Vad vi vet (Fredriks foton och beskrivning 2026-11-23)
- Kabel "Control": svart rund kabel med 4 enkelledare. Brun = GND, gul = +12 V, grön och vit = 5 V UART (PROTOCOL.md).
- Skarven: vit 4-polig **wire-to-wire**-kontakt (båda halvorna sitter på kabel). Spärrhake på ovansidan. Liten präglad text.
- Husbredd "ungefär en tumme". **ANTAGET:** 15–20 mm. Det är en uppskattning, inte ett mått.
- PROTOCOL.md skriver "troligen XH 2,5". Det är en gissning. JST XH är enligt JST:s datablad bara wire-to-board, så en äkta XH-skarv mellan två kablar finns inte (se tabellen).

## Kandidater för skarven
"Primär" = läst i tillverkarens PDF. "Sekundär" = distributör eller sökresultat. "ej verifierat" = inte hittat.
Bredd = husets ytterbredd tvärs över raden, 4-polig. Mått i mm.

| Kandidat | Pitch | Bredd 4-pol | Layout | Färg | Ledare | A/stift | Wire-to-wire? | Källa |
|---|---|---|---|---|---|---|---|---|
| JST SM, SMR-04V (hus för stift) | 2,5 | 13,0 | 1 rad | -B svart, -N vit | AWG 28–22 (0,08–0,33 mm²) | 3 | **Ja**, armlås | Primär [1] |
| JST SM, SMP-04V (hus för hylsor) | 2,5 | 10,5 | 1 rad | -BC svart, -NC vit | AWG 28–22 | 3 | **Ja** | Primär [1] |
| JST VH, VHR-4N | 3,96 | 15,78 (stift 1–4: 11,88) | 1 rad | natur (vit) | AWG 22–16 (0,33–1,25 mm²) | 10 (AWG 16) | Nej, bara wire-to-board i databladet. Kortänden av pigtailen använder den mot S4P-VH. | Primär [2] |
| JST XH, XHP-4 | 2,5 | 12,3 (stift 1–4: 7,5) | 1 rad | natur (vit) | AWG 30–22 | 3 | Nej, bara wire-to-board | Primär [3] |
| JST EH, EHR-4 | 2,5 | 12,0 (stift 1–4: 7,5) | 1 rad, låg | natur (vit) | AWG 32–22 | 3 | Nej | Primär [4] |
| JST PH, PHR-4 | 2,0 | 9,8 (stift 1–4: 6,0) | 1 rad | natur (vit) | AWG 32–24 | 2 | Nej | Primär [5] |
| Molex KK 396, 09-50-3041 | 3,96 | 15,75 (sekundär) | 1 rad | natur | ej verifierat | ej verifierat | ej verifierat (KK 396 har hushalvor för stift, ej kontrollerat) | Sekundär [6] |
| Molex Mini-Fit Jr, 5557-04R | 4,2 | 15,1 (sekundär) | **2 × 2** | natur | ej verifierat | 13 (sekundär) | Ja, med 5559-hane | Sekundär [7] |
| Molex Micro-Fit 3.0, 43025-0400 | 3,0 | 11,56 eller 14 (källor går isär) | **2 × 2** | ej verifierat | ej verifierat | 5 (sekundär) | Ja, med 43020 | Sekundär [8] |
| Dupont 2,54 / kinesiska SM-kloner / TE Mate-N-Lok, CT | – | ej verifierat | – | – | – | – | – | ej undersökt |

Bedömning (**ANTAGET**, inte bekräftat):
- **JST VH / Molex KK 396** (3,96 mm) passar bredden bäst (≈ 15,8 mm, "en tumme") och tål mer ström. VH är wire-to-board enligt JST, så skarven kan vara KK 396 eller en klon med samma delning. Default på kortet är ändå VH, eftersom pigtailen kan bära en annan kabelände.
- **JST SM (eller klon), vit -N-version** är den enda verifierade äkta 4-poliga wire-to-wire-kontakten med spärrhake i listan. Bredd 13 mm. Om pitch är 2,5 mm byts kortlisten till XH25 eller en SM-kompatibel lista (XH25 finns som variant; en SM-lista är inte inlagd).
- **Mini-Fit Jr / Micro-Fit** har stiften i 2 × 2. Det syns direkt. Fredrik beskriver en rad (ej bekräftat).
- JST SM tar bara upp till 0,33 mm² (AWG 22). Är kabelns ledare 0,5 mm² är SM gränsfall. Mät ledarens diameter.

## Mätinstruktion till Fredrik
Rör inte aggregatets ledningar under spänning. Gör mätningen med bastun avstängd och kontakten isärdragen.

Mät med skjutmått:
1. **Pitch:** avståndet mellan stift 1 och stift 4, mitt till mitt. Dela med 3. (Enklare: mät ytterkant–ytterkant och innerkant–innerkant mellan stift 1 och 4 och ta medelvärdet. Dela med 3.)
2. **Husbredd:** tvärs över raden, största måttet, på båda halvorna.
3. **Hushöjd** och **låsets läge** (ovansida, sida, mitt).
4. **Ledarens diameter** (avskalad, utan isolation) eller märkning på kabeln.
5. Fotografera:
   - Båda halvorna rakt framifrån (in i kontakthålen) med skjutmåttet i bild.
   - Sidan med spärrhaken och eventuell präglad text ("JST", "VH", "SM", "Molex", sifferkod).
   - Vilken halva som sitter på panelkabeln och vilken som sitter på aggregatkabeln (märk dem).

## Mått → trolig kontakt
| Pitch (stift 1–4 / 3) | Bredd 4-pol | Layout | Trolig kontakt | Vad som byts på dongeln |
|---|---|---|---|---|
| ≈ 2,0 (6,0) | ≈ 9,8 | 1 rad | JST PH. Inte wire-to-wire, osannolikt. | ny lista (inte inlagd) |
| ≈ 2,5 (7,5) | ≈ 10,5 / 13,0 | 1 rad, spärrarm | **JST SM** (eller klon). Präglat "JST" eller "SM" talar för det. | pigtailens kabelände; ev. `CONN=XH25` |
| ≈ 2,5 (7,5) | ≈ 12,0–12,3 | 1 rad | JST XH/EH-hus. Kontrollera om en halva egentligen är ett kretskortshuvud. | `CONN=XH25` + pigtail |
| ≈ 3,96 (11,88) | ≈ 15,8 | 1 rad | Molex KK 396 eller JST VH (eller klon). **Default.** | bara pigtailens kabelände |
| ≈ 4,2 | ≈ 15, 2 × 2 | 2 × 2 | Mini-Fit Jr | `CONN=MINIFIT42` + pigtail |
| ≈ 3,0 | 2 × 2 | 2 × 2 | Micro-Fit 3.0 | `CONN=MICROFIT30` + pigtail |

## Källor
1. JST SM: https://www.jst-mfg.com/product/pdf/eng/eSM.pdf
2. JST VH: https://www.jst-mfg.com/product/pdf/eng/eVH.pdf, omläst 2026-11-25 i steg 11 (sha256 d51e669c…b899c). S. 2: VHR-4N (A 11,88 / B 15,78, höjd 10,5, djup 13,3), SVH-21T-P1.1 AWG 22–18, SVH-41T-P1.1 AWG 20–16. S. 3: S4P-VH = "Side entry type with stopper". S. 4: hål Ø1,65 +0,1/0, kortkant ≥ 5,7 mm från hålraden (med stopp), ≥ 7,2 mm (utan stopp, B4PS-VH). Strömmärkning 10 A med AWG 16. JST:s server svarar 403 utan webbläsar-User-Agent.
3. JST XH: https://www.jst-mfg.com/product/pdf/eng/eXH.pdf
4. JST EH: https://www.jst-mfg.com/product/pdf/eng/eEH.pdf
5. JST PH: https://www.jst-mfg.com/product/pdf/eng/ePH.pdf
6. Molex KK 396 09-50-3041: https://octopart.com/part/molex/09-50-3041 (bara sökutdrag).
7. Molex Mini-Fit Jr 39-01-2040: https://www.datasheets.com/molex/39012040 , https://www.waytekwire.com/product/molex-39-01-2040-mini-fit-jr-connector
8. Molex Micro-Fit 3.0 43025-0400: https://uk.rs-online.com/web/p/wire-housings-plugs/2332753 (bara sökutdrag)
9. LCSC/JLC-nummer, lager och `assemblyProcess`: `scripts/jlc_parts.py` och `scripts/verify_parts.py` (→ `sim/jlc_live.json`), live 2026-11-25.

Måtten i tabellen hämtades 2026-11-25 ur de länkade PDF:erna. De är inte omkontrollerade för hand mot den fysiska skarven. Kontrollera mot databladet innan du köper kontakter eller crimpverktyg. Inga pigtails är beställda.
