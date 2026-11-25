# CONNECTORS – Fredriks befintliga kabelskarv

Status: **kontakten är INTE identifierad.** Inget här är mätt på den riktiga kontakten.
Dongeln är oberoende av kontakttypen: J1/J2 är 4-poliga skruvplintar (3,5 mm). Fredrik gör två korta pigtails (hane + hona) när kontakten är identifierad.

## Vad vi vet (Fredriks foton och beskrivning 2026-11-23)
- Kabel "Control": svart rund kabel med 4 enkelledare. Brun = GND, gul = +12 V, grön och vit = 5 V UART (PROTOCOL.md).
- Skarven: vit 4-polig **wire-to-wire**-kontakt (båda halvorna sitter på kabel). Spärrhake på ovansidan. Liten präglad text.
- Husbredd "ungefär en tumme". **ANTAGET:** 15–20 mm. Det är en uppskattning, inte ett mått.
- PROTOCOL.md skriver "troligen XH 2,5". Det är en gissning. JST XH är enligt JST:s datablad bara wire-to-board, så en äkta XH-skarv mellan två kablar finns inte (se tabellen).

## Kandidater
"Primär" = läst i tillverkarens PDF. "Sekundär" = distributör eller sökresultat. "ej verifierat" = inte hittat.
Bredd = husets ytterbredd tvärs över raden, 4-polig. Mått i mm.

| Kandidat | Pitch | Bredd 4-pol | Layout | Färg | Ledare | A/stift | Wire-to-wire? | Källa |
|---|---|---|---|---|---|---|---|---|
| JST SM, SMR-04V (hus för stift) | 2,5 | 13,0 | 1 rad | -B svart, -N vit | AWG 28–22 (0,08–0,33 mm²) | 3 | **Ja**, armlås | Primär [1] |
| JST SM, SMP-04V (hus för hylsor) | 2,5 | 10,5 | 1 rad | -BC svart, -NC vit | AWG 28–22 | 3 | **Ja** | Primär [1] |
| JST VH, VHR-4N | 3,96 | 15,78 (stift 1–4: 11,88) | 1 rad | natur (vit) | AWG 22–16 (0,33–1,25 mm²) | 10 (AWG 16) | Nej, bara wire-to-board i databladet | Primär [2] |
| JST XH, XHP-4 | 2,5 | 12,3 (stift 1–4: 7,5) | 1 rad | natur (vit) | AWG 30–22 | 3 | Nej, bara wire-to-board | Primär [3] |
| JST EH, EHR-4 | 2,5 | 12,0 (stift 1–4: 7,5) | 1 rad, låg | natur (vit) | AWG 32–22 | 3 | Nej | Primär [4] |
| JST PH, PHR-4 | 2,0 | 9,8 (stift 1–4: 6,0) | 1 rad | natur (vit) | AWG 32–24 | 2 | Nej | Primär [5] |
| Molex KK 396, 09-50-3041 | 3,96 | 15,75 (sekundär) | 1 rad | natur | ej verifierat | ej verifierat | ej verifierat (KK 396 har hushalvor för stift, ej kontrollerat) | Sekundär [6] |
| Molex Mini-Fit Jr, 5557-04R | 4,2 | 15,1 (sekundär) | **2 × 2** | natur | ej verifierat | 13 (sekundär) | Ja, med 5559-hane | Sekundär [7] |
| Molex Micro-Fit 3.0, 43025-0400 | 3,0 | 11,56 eller 14 (källor går isär) | **2 × 2** | ej verifierat | ej verifierat | 5 (sekundär) | Ja, med 43020 | Sekundär [8] |
| Dupont 2,54 / kinesiska SM-kloner / TE Mate-N-Lok, CT | – | ej verifierat | – | – | – | – | – | ej undersökt |

Bedömning (**ANTAGET**, inte bekräftat):
- **JST SM (eller klon), vit -N-version** är den enda verifierade äkta 4-poliga wire-to-wire-kontakten med spärrhake i listan. Den är vanlig på LED-slingor och apparatkablar. Bredd 13 mm passar "en tumme" hyfsat.
- **JST VH / Molex KK 396** (3,96 mm) passar bredden bäst (≈ 15,8 mm) och tål mer ström. Men VH är wire-to-board enligt JST. Om kontakten är 3,96 mm är det troligen KK 396-familjen eller en klon.
- **Mini-Fit Jr / Micro-Fit** har stiften i 2 × 2. Det syns direkt. Fredrik beskriver en rad (ej bekräftat).
- JST SM tar bara upp till 0,33 mm² (AWG 22). Är kabelns ledare 0,5 mm² är SM gränsfall. Mät ledarens diameter.

## Mätinstruktion till Fredrik
Rör inte aggregatets ledningar under spänning. Gör mätningen med bastun avstängd och kontakten isärdragen.

Mät med skjutmått:
1. **Pitch:** avståndet mellan stift 1 och stift 4, mitt till mitt. Dela med 3. (Enklare: mät ytterkant–ytterkant och innerkant–innerkant mellan stift 1 och 4 och ta medelvärdet. Dela med 3.)
2. **Husbredd:** tvärs över raden, största måttet, på båda halvorna.
3. **Hushöjd:** från undersida till toppen av spärrhaken.
4. **Huslängd:** längs kabeln, för båda halvorna.
5. **Stift:** runt eller fyrkantigt, ungefärlig tjocklek. Vilken halva har stift (hane) och vilken har hylsor (hona)?
6. **Layout:** en rad med 4, eller 2 × 2?
7. **Ledare:** ytterdiameter på en enkelledare med isolering (ger ungefärlig area).

Fotografera:
- Båda halvorna rakt framifrån (in i kontakthålen) med skjutmåttet i bild.
- Ovansidan med spärrhaken, och sidan i profil.
- Den präglade texten, så skarpt som möjligt (gärna med ficklampa snett från sidan).
- Vilken halva som sitter på panelsidan och vilken som sitter på aggregatsidan.
- Färgordningen i båda halvorna (vilken färg i vilket hål, sett framifrån).

## Mått → trolig kontakt
| Pitch (stift 1–4 / 3) | Bredd 4-pol | Layout | Trolig kontakt |
|---|---|---|---|
| ≈ 2,0 (6,0) | ≈ 9,8 | 1 rad | JST PH. Inte wire-to-wire, osannolikt. |
| ≈ 2,5 (7,5) | ≈ 10,5 / 13,0 | 1 rad, spärrarm | **JST SM** (eller klon). Präglat "JST" eller "SM" talar för det. |
| ≈ 2,5 (7,5) | ≈ 12,0–12,3 | 1 rad | JST XH/EH-hus. Kontrollera om en halva egentligen är ett kretskortshuvud. |
| ≈ 2,54 (7,62) | ej verifierat | 1 rad | Dupont-typ / klon. |
| ≈ 3,96 (11,88) | ≈ 15,8 | 1 rad | Molex KK 396 eller JST VH (eller klon). |
| ≈ 3,0 | 11,6–14 | 2 × 2 | Molex Micro-Fit 3.0. |
| ≈ 4,2 | ≈ 15,1 | 2 × 2 | Molex Mini-Fit Jr. |

Skillnaden mellan 2,5 och 2,54 mm syns först över flera stift: 7,50 mot 7,62 mm över stift 1–4. Mät noga.

## Källor
1. JST SM: https://www.jst-mfg.com/product/pdf/eng/eSM.pdf ("2.5 mm pitch/Disconnectable Crimp style wire-to-wire connectors", armlås, PA 6, 250 V, −25 till +85 °C).
2. JST VH: https://www.jst-mfg.com/product/pdf/eng/eVH.pdf (wire-to-board, −40 till +105 °C).
3. JST XH: https://www.jst-mfg.com/product/pdf/eng/eXH.pdf
4. JST EH: https://www.jst-mfg.com/product/pdf/eng/eEH.pdf
5. JST PH: https://www.jst-mfg.com/product/pdf/eng/ePH.pdf
6. Molex KK 396 09-50-3041: https://octopart.com/part/molex/09-50-3041 , https://www.farnell.com/datasheets/85605.pdf (bara sökutdrag, PDF:en gick inte att hämta). Källorna säger olika om låsramp eller friktionsramp.
7. Molex Mini-Fit Jr 39-01-2040: https://www.datasheets.com/molex/39012040 , https://www.waytekwire.com/product/molex-39-01-2040-mini-fit-jr-connector
8. Molex Micro-Fit 3.0 43025-0400: https://uk.rs-online.com/web/p/wire-housings-plugs/2332753 (bara sökutdrag)

Måtten i tabellen hämtades av en underagent som läste de länkade PDF:erna 2026-11-25. De är inte omkontrollerade för hand. Kontrollera mot databladet innan du köper kontakter eller crimpverktyg.
