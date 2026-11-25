# Vita 1 / M5Stack Dial UART-adapter

Litet 2-lagerskort som sätter en [M5Stack Dial v1.1](https://docs.m5stack.com/en/core/Dial_v1.1) mellan bastuns panel och aggregat. Vit linje (kommando, 5 V UART 9600 8N1) bryts och går via Dialen. Grön linje (status) går rakt igenom; Dialen lyssnar bara.

Kortet är ritat för JLCPCB med SMT-montering. **Beställ ingenting automatiskt** — det här dokumentet är underlag.

Mått: 70 × 50 mm, 1,6 mm, två lager, komponenter på ovansidan, fyra M2-hål (2,2 mm) och tre fiducialer. 40 × 30 mm gick inte med två 4-polig 5,08 mm skruvplintar (varje MSTBA-4 har ca 13 × 23 mm courtyard) plus Grove, LDO och skyddsdelar.

ERC: 0 anmärkningar. DRC: 0 anmärkningar, 0 oanslutna nät. Rapporter ligger i `reports/`.

## Koppling mot bastun (inline)

Båda sidornas 4-poligplintar har samma stiftordning, så kortet kan sitta i brott på den vita Control-kabeln (brun = GND, gul = +12 V, vit = kommando, grön = status — uppmätt, se `docs/01-matning.md` och PROTOCOL.md).

| Stift | J1 PANEL (vänster) | J2 AGG (höger) | Nät |
| --- | --- | --- | --- |
| 1 | +12 V från panelen | +12 V vidare till aggregatet | `12V_IN` (genomgående) |
| 2 | GND | GND | `GND` (genomgående) |
| 3 | VIT från panelen (in) | VIT till aggregatet (ut) | `VIT_PANEL` / `VIT_AGG` (brutet) |
| 4 | GRÖN | GRÖN | `GRON` (genomgående) |

J3 (2-polig, ovankant): `12V_SAFE` och GND efter PTC + polaritetsskydd, till Dialens bakre skruvplint (KF2EDGV-2.54-2P). Officiell v1.1-spec: DC **6–36 V**.

## Dial: portar, GPIO och kablar

Verifierat mot [docs.m5stack.com/en/core/Dial_v1.1](https://docs.m5stack.com/en/core/Dial_v1.1) och schemat `Sch_Dial_v1.1.pdf` (2026-11-25). Grove-portarnas VCC är **+5VOUT**. Parallelkoppla inte med kortets 5 V-LDO.

Använd vanliga Grove HY2.0-4P-kablar. **Röd ledare (5 V) ansluts inte** — tejpa eller klipp ur den i båda ändar.

### J4 → Dial PORT.A (HY2.0-4P)

Port A: svart GND, röd 5 V, gul G13, vit G15.

| Grove-stift | Färg | På kortet | På Dialen |
| --- | --- | --- | --- |
| 1 | Svart | GND | GND |
| 2 | Röd | NC (ej ansluten) | lämna öppen |
| 3 | Gul | TX_3V3 | **G13 = TX** mot aggregatet (vit linje ut) |
| 4 | Vit | NC | G15 används inte |

### J5 → Dial PORT.B (HY2.0-4P)

Port B: svart GND, röd 5 V, gul G2, vit G1.

| Grove-stift | Färg | På kortet | På Dialen |
| --- | --- | --- | --- |
| 1 | Svart | GND | GND |
| 2 | Röd | NC | lämna öppen |
| 3 | Gul | RX_G_3V3 | **G2 = RX** status (grön linje, lyssna) |
| 4 | Vit | RX_W_3V3 | **G1 = RX** kommando (vit linje in från panelen) |

GPIO1, GPIO2 och GPIO13 är inte ESP32-S3-strapping (strapping är GPIO0/3/45/46). USB är GPIO19/20.

## Signalvägar

- **Vit in (`VIT_PANEL`):** 100 Ω + 10 k / 20 k-delare (10 k + 2×10 k mot jord) → ca 3,3 V på G1, plus PESD5V0S1UL.
- **Grön (`GRON`):** går rakt J1–J2. Avtappning med samma 100 Ω + 10 k / 20 k till G2, plus TVS. Ingen serieimpedans i genomgången.
- **Vit ut (`VIT_AGG`):** från G13 till 74AHCT1G125 (matad med 5 V, OE# till jord, icke-inverterande) via **R1 100 Ω** (standard). **R2 100 Ω är DNP** — montera R2 och ta bort R1 bara om du vill köra TX rakt ut på 3,3 V. Montera aldrig båda. TVS även på utgången.
- **12 V:** PTC 0,5 A (1812) + Schottky SS14 (polaritet) + SMAJ15A. AMS1117-5.0 ger 5 V bara till bufferten (några mA; effektförlusten är liten).

## Återskapande och export

KiCad 9. Projektfil: `vita-sauna-adapter.kicad_pro`. Generatorer (om schemat eller kortet behöver ritas om):

```bash
python3 scripts/generate_board.py   # skriver .kicad_sch och .kicad_pcb
kicad-cli sch erc --exit-code-violations vita-sauna-adapter.kicad_sch
kicad-cli pcb drc --exit-code-violations vita-sauna-adapter.kicad_pcb
python3 scripts/export_jlcpcb.py    # gerber, drill, BOM, CPL, PNG
```

## Beställning hos JLCPCB (manuellt)

Inget är beställt härifrån. Typiskt steg för hand:

1. Ladda upp `jlcpcb/gerber-vita-sauna-adapter.zip` under PCB (2 lager, 1,6 mm, 70 × 50 mm). Behåll standardlödmask (grön) och HASL eller ENIG efter eget val.
2. Slå på SMT Assembly, ovansida. Ladda upp `jlcpcb/BOM-vita-sauna-adapter.csv` och `jlcpcb/CPL-vita-sauna-adapter.csv`.
3. Kontrollera komponentrotation i JLCPCB:s preview (särskilt SOT-23-5, SMA, SOD-323 och JST PH). KiCad-rotationen är exporterad som den är; vissa kapslar kan behöva +90°/±180° hos JLC.
4. Extended-delar (U1, U2, ev. Grove) ger extra feeder-avgift. THT-plintarna J1–J3 är **inte** i CPL — löds för hand, eller välj JLCPCB THT om du själv pekar ut LCSC-nummer när du beställer.
5. R2 ska vara DNP (Do not place).
6. När korten kommer: montera plintar, anslut Dialens 12 V-plint till J3, Grove enligt tabellerna ovan, mät att logik-GND är isolerad från skyddsjord/nät **innan** gemensam jord används mot bastun.

### Kostnad

En live-offert (PCB + frakt + detaljpriser + antal) är **okänd här** — den måste tas fram i JLCPCB:s kalkylator vid beställning. Gissa inte ihop en totalsumma.

Publicerad Economic PCBA-avgiftstabell (JLCPCB help, uppdaterad 2026-10-22): setup 8,18 USD, stencil 1,53 USD, SMT 0,0016 USD/lodfog, extended feeder 3,07 USD, plus typisk PCB-fabrikation och frakt som inte är prissatt här. Komponentpriser beror på lager och antal.

## BOM i korthet

SMT som ska monteras (R2 undantagen):

| Ref | Vara | LCSC | Klass |
| --- | --- | --- | --- |
| R1, R3, R7 | 100 Ω 0603 | C22775 | Basic |
| R4–R6, R8–R10 | 10 kΩ 0603 | C25804 | Basic |
| C3, C4 | 100 nF 0603 | C14663 | Basic |
| C1 | 10 µF 25 V 0805 | C15850 | Check |
| C2 | 22 µF 16 V 0805 | C45783 | Check |
| F1 | PTC 0,5 A 1812 | C141946 | Check |
| D1 | SS14 SMA | C8678 | Check |
| D2 | SMAJ15A | C13479 | Check |
| D3–D5 | PESD5V0S1UL SOD-323 | C82421 | Check |
| U1 | AMS1117-5.0 SOT-223 | C917153 | Extended |
| U2 | 74AHCT1G125 SOT-23-5 | C2675565 | Extended — **kontrollera kapsel** |
| J4, J5 | JST PH 4P SMD 2,0 mm | C160402 eller motsv. | Extended |
| J1, J2 | 4-polig 5,08 mm skruvplint | THT, handlöds ev. | THT |
| J3 | 2-polig 5,08 mm skruvplint | THT, handlöds ev. | THT |
| R2 | 100 Ω 0603 | C22775 | DNP |

Klass "Check" betyder att LCSC-numret är en kandidat; lagerstatus och Basic/Extended måste bekräftas i JLC:s BOM-granskning.

## Bilder

- Schema: `renders/schematic.png` (även `renders/schematic.pdf`)
- Kort ovansida, 3D: `renders/board-top.png`
- Kort isometriskt, 3D: `renders/board-iso.png`

## Vad som inte är verifierat

- LCSC lager/klass för flera "Check"-rader; bekräfta i offerten.
- **C2675565** har i vissa katalograder listats som SC-70. Footprint här är SOT-23-5 (DBVR/motsvarande). Byt LCSC om JLC visar fel kapsel.
- Exakt mekanisk passning JST PH SMD mot officiell Grove-hölje (pitch 2,0 mm är rätt; lås/mekanik kan skilja sig).
- Dial v1.1 bakre 12 V-ström är inte angiven i v1.1-tabellen (äldre Dial-sida hade 12 V @ 82,5 mA — behandla inte som verifierat för v1.1).
- Port A-schema visar inga tydliga hårdvaru-pull-ups på G13/G15, men det är avläst från schemat, inte mätt på en fysisk Dial.
- Bastukabelns exakta don (sannolikt JST XH 2,5 mm) och kön — kortet har skruvplint, inte samma don.
- Om bastuns logik-GND är isolerad från PE/nät måste fortfarande mätas innan gemensam jord.
- CPL-rotation mot JLCPCB:s typbibliotek är inte jämförd maskinellt.
- Ingen offert är hämtad; ingenting är beställt.
