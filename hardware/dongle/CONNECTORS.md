# CONNECTORS – kabelskarven och dongelns anslutning

Status: **skarvens kontakt är INTE identifierad.** Inget mått är taget på den riktiga kontakten.
Default på kortet är **JST VH 3,96 mm** (mest sannolik utifrån husbredd "ungefär en tumme" och Fredriks beskrivning). Det är ANTAGET tills Fredrik har mätt. Kontaktlisten på kortet byts med `CONN=…` om pitch visar sig vara en annan.

## Hur dongeln kopplas in (utan verktyg)

En kabelskarv består av två kabelhalvor: typiskt ett **stift-hus** (synliga metallstift) och ett **hylshus** (hål). Kortmonterade honkontakter i 3,96 mm finns sällan hos JLC, så lösningen är:

1. **Två identiska vinklade stiftlister på kortet**, J1 PANEL och J2 AGGREGAT: **JST S4P-VH (LF)(SN)**, LCSC **C160356**, Extended, JLC monteras (THT). Live 2026-11-25 15:11: 3 958 i lager, 0,31 USD/st. Stiftordning 1 gul +12 V, 2 brun GND, 3 vit, 4 grön.
2. **Två korta pigtails** (cirka 10–15 cm), en mot panelkabeln och en mot aggregatkabeln. De ingår inte i JLC-ordern och väntar på mätningen.

Varje pigtail har:
- **Kortänden:** alltid **VHR-4N**-hus med crimp **SVH-21T-P1.1** (AWG 22–18) eller **SVH-41T-P1.1** (AWG 20–16). Den pluggas i S4P-VH utifrån genom lådans vägg, utan verktyg.
- **Kabeländen:** den halva som passar den ände Fredrik drog ur.

### Beslutsträd för kabeländen (görs efter mätning, bastun avstängd)

Titta in i den ände som kommer **från panelen**:
- Synliga metallstift (hane / stift-hus) → pigtail PANEL ska ha **hylshus** av samma serie.
- Öppna hål / hylsor (hona) → pigtail PANEL ska ha **stift-hus** av samma serie.

Pigtail AGGREGAT får den **motsatta** halvan, så att den passar aggregatänden.

Om skarven är 3,96 mm men inte JST VH (t.ex. Molex KK 396) byts bara pigtailens kabelände; kortlisten kan vara kvar. Om pitch inte är 3,96 byts listan: `CONN=XH25 bash build.sh` (2,5 mm) eller `CONN=MINIFIT42` / `MICROFIT30` (2×2). Bara VH396 har full layout och DRC.

Skruvplintar (DB125-3.5) är **ersatta** och används inte.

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
2. JST VH: https://www.jst-mfg.com/product/pdf/eng/eVH.pdf (wire-to-board, −40 till +105 °C). S4P-VH och VHR-4N står där.
3. JST XH: https://www.jst-mfg.com/product/pdf/eng/eXH.pdf
4. JST EH: https://www.jst-mfg.com/product/pdf/eng/eEH.pdf
5. JST PH: https://www.jst-mfg.com/product/pdf/eng/ePH.pdf
6–8. Molex: sekundära källor, se tidigare version; mått märkta sekundär/ej verifierat.

Måtten i tabellen hämtades 2026-11-25 ur de länkade PDF:erna. De är inte omkontrollerade för hand mot den fysiska skarven. Kontrollera mot databladet innan du köper kontakter eller crimpverktyg. Inga pigtails är beställda.
