# Variant A: M5Stack Dial adapter

![Dial adapter board](renders/board-iso-front.png)
*The M5Stack Dial adapter board, underside view with the screw terminals. Render.*

**What it is.** A small 2-layer board (70 × 50 mm) that puts an [M5Stack Dial v1.1](https://docs.m5stack.com/en/core/Dial_v1.1) inline in the Vita 1 "Control" cable, between the panel and the heater control box. The white command line is broken and routed through the Dial; the green status line passes straight through and the Dial only listens to it. The Dial is powered from the cable's 12 V through the board.

**When to pick it.** If you have an M5Stack Dial and want its round screen and knob as the control in the cable. It is one of the three hardware variants in this repo; see the [comparison](../README.md).

**Status.** Designed, ERC and DRC clean. **Not built, not ordered and not tested on a sauna.** The Dial firmware is not in this repo. Things left open in the design include the TX line state when the Dial is off or booting, and a possible bypass (see "Vad som inte är verifierat" below).

**Files.**

| Path | Contents |
|---|---|
| `vita-sauna-adapter.kicad_pro/.kicad_sch/.kicad_pcb` | KiCad 9 project |
| `scripts/` | Generators for schematic, PCB, 3D models and case, and JLCPCB export |
| `jlcpcb/` | Gerber zip, BOM and CPL for JLCPCB |
| `BOM.md`, `ORDER.md` | BOM and ordering proposal (nothing ordered) |
| `case/` | Two-part FDM case, STL and STEP, [case/README.md](case/README.md) |
| `renders/` | Renders of board, schematic and case |
| `reports/`, `reviews/` | ERC/DRC reports and review notes |

**Ordering and case.** Upload `jlcpcb/gerber-vita-sauna-adapter.zip`, `jlcpcb/BOM-vita-sauna-adapter.csv` and `jlcpcb/CPL-vita-sauna-adapter.csv` to JLCPCB; details in [ORDER.md](ORDER.md). Print the case yourself from [case/](case/).

**Firmware.** No firmware for the Dial is included in this repo. The receive-only sniffers in [firmware/](../../firmware/) can be used to watch the bus.

---

## Design notes (Swedish)

### Vita 1 / M5Stack Dial UART-adapter

Litet 2-lagerskort som sätter en [M5Stack Dial v1.1](https://docs.m5stack.com/en/core/Dial_v1.1) mellan bastuns panel och aggregat. Vit linje (kommando, 5 V UART 9600 8N1) bryts och går via Dialen. Grön linje (status) går rakt igenom; Dialen lyssnar bara.

Kortet är ritat för JLCPCB med SMT + THT-montering (skruvplintarna ingår). **Beställ ingenting automatiskt** — se `ORDER.md` för underlag.

Mått: 70 × 50 mm, 1,6 mm, två lager, komponenter på ovansidan, fyra M2-hål (2,2 mm) och tre fiducialer.

ERC: 0 anmärkningar. DRC: 0 anmärkningar, 0 oanslutna nät. Rapporter ligger i `reports/`. Oberoende granskning 2026-11-25: `reviews/claude-2026-11-25.md`, triage i `reviews/triage-2026-11-25.md`.

## Koppling mot bastun (inline)

Båda sidornas 4-poligplintar har samma stiftordning, så kortet kan sitta i brott på den vita Control-kabeln (brun = GND, gul = +12 V, vit = kommando, grön = status — uppmätt, se `docs/01-matning.md` och PROTOCOL.md). J1–J3 är fasta skruvplintar (DORABO DB128L, 5,08 mm), inte instickbara MSTBA-stiftlister.

| Stift | J1 PANEL (vänster) | J2 AGG (höger) | Nät |
| --- | --- | --- | --- |
| 1 | +12 V från panelen | +12 V vidare till aggregatet | `12V_IN` (genomgående) |
| 2 | GND | GND | `GND` (genomgående) |
| 3 | VIT från panelen (in) | VIT till aggregatet (ut) | `VIT_PANEL` / `VIT_AGG` (brutet) |
| 4 | GRÖN | GRÖN | `GRON` (genomgående) |

J3 (2-polig, ovankant): `12V_SAFE` och GND efter PTC + polaritetsskydd, till Dialens bakre skruvplint (KF2EDGV-2.54-2P). Officiell v1.1-spec: DC **6–36 V**.

## Dial: portar, GPIO och kablar

Verifierat mot [docs.m5stack.com/en/core/Dial_v1.1](https://docs.m5stack.com/en/core/Dial_v1.1) och schemat `Sch_Dial_v1.1.pdf` (2026-11-25). Grove-portarnas VCC är **+5VOUT**. Parallelkoppla inte med kortets 5 V-LDO.

Använd vanliga Grove HY2.0-4P-kablar (1:1). **Röd ledare (5 V) ansluts inte** — tejpa eller klipp ur den i båda ändar. Kontrollera med DMM att svart hamnar på stift 1 / GND mot den fysiska Dialen innan första inkopplingen.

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

- **Vit in (`VIT_PANEL`):** 100 Ω + 10 k / 20 k-delare (10 k + 2×10 k mot jord) → ca 3,3 V på G1, plus PESD5V0S1BA (bidirektionell SOD-323).
- **Grön (`GRON`):** går rakt J1–J2. Avtappning med samma 100 Ω + 10 k / 20 k till G2, plus samma ESD-diod. Ingen serieimpedans i genomgången.
- **Vit ut (`VIT_AGG`):** från G13 till 74AHCT1G125 (matad med 5 V, OE# till jord, icke-inverterande, SOT-23-5) via **R1 100 Ω** (standard). **R2 100 Ω är DNP** — montera R2 och ta bort R1 bara om du vill köra TX rakt ut på 3,3 V. Montera aldrig båda. ESD även på utgången.
- **12 V:** PTC 0,5 A 30 V (1812) + Schottky SS34 (polaritet; 3 A i stället för SS14, samma SMA) + SMAJ15A (katod mot `12V_SAFE`). AMS1117-5.0 (Basic, C6187) ger 5 V bara till bufferten (några mA; effektförlusten är liten). Obs: typisk abs. max på AMS1117 är 15 V, medan SMAJ15A kan klämma högre vid en transiant — se F10 i triage.

## Kapsling

En FDM-låda (botten + lock, ca 2 mm vägg, 0,2 mm tolerans, utan stödmaterial) ligger i `case/`. Skriv ut den själv, se `case/README.md`. Den ingår inte i JLCPCB-ordern.

## Återskapande och export

KiCad 9. Projektfil: `vita-sauna-adapter.kicad_pro`. Generatorer (om schemat eller kortet behöver ritas om):

```bash
python3 scripts/generate_board.py   # skriver .kicad_sch och .kicad_pcb
kicad-cli sch erc --exit-code-violations vita-sauna-adapter.kicad_sch
kicad-cli pcb drc --exit-code-violations vita-sauna-adapter.kicad_pcb
python3 scripts/export_jlcpcb.py    # gerber, drill, BOM, CPL
# 3D-modeller (CadQuery): scripts/make_3d_models.py och scripts/make_case.py
```

Sätt `KICAD9_3DMODEL_DIR=/usr/share/kicad/3dmodels` vid 3D-export och render. Egna modeller ligger i `3d/` och refereras med `${KIPRJMOD}/3d/...`.

## Beställning hos JLCPCB (manuellt)

Inget är beställt härifrån. Det kompletta förslaget, med publicerade avgifter, API-priser, vad som är okänt (frakt, moms) och lösa Electrokit-delar, finns i **`ORDER.md`**. Komplett BOM i **`BOM.md`**.

Kort sagt: ladda upp `jlcpcb/gerber-vita-sauna-adapter.zip`, `jlcpcb/BOM-vita-sauna-adapter.csv` och `jlcpcb/CPL-vita-sauna-adapter.csv`. SMT ovansida, Economic, THT för J1–J3. Kontrollera rotation i JLC:s preview. R2 ska inte monteras.

## Bilder

- Schema: `renders/schematic.png` (även `renders/schematic.pdf`)
- Kort ovansida / undersida: `renders/board-top.png`, `renders/board-bottom.png`
- Isometriskt fram / bak: `renders/board-iso-front.png`, `renders/board-iso-back.png` (även `renders/board-iso.png`)
- Kontakter: `renders/board-connectors-j1j2.png`, `renders/board-connectors-grove.png`, `renders/board-connectors-j3-side.png`
- Låda ensam: `renders/case-parts.png`, `renders/case-assembly.png`
- Låda med kort: `renders/case-with-board.png`

## Vad som inte är verifierat

- Att en fysisk 1:1 Grove-kabel verkligen lägger svart på stift 1 mot Dialens HY2.0 (F14) — mät innan första inkopplingen.
- Exakt mekanisk passning ZX-PH2.0-4PWT mot officiellt Grove-hölje (pitch 2,0 mm och lödöron stämmer med JST PH SM4; lås/mekanik kan skilja sig). Officiell JST C265102 var slut hos JLC 2026-11-25.
- Dial v1.1 bakre 12 V-ström är inte angiven i v1.1-tabellen (äldre Dial-sida hade 12 V @ 82,5 mA — behandla inte som verifierat för v1.1).
- Port A-schema visar inga tydliga hårdvaru-pull-ups på G13/G15, men det är avläst från schemat, inte mätt på en fysisk Dial.
- Bastukabelns exakta don (sannolikt JST XH 2,5 mm) och kön — kortet har skruvplint, inte samma don.
- Om bastuns logik-GND är isolerad från PE/nät måste fortfarande mätas innan gemensam jord.
- CPL-rotation mot JLCPCB:s typbibliotek är inte jämförd maskinellt.
- TX-linjens läge när Dialen är av eller startar (F4) och ev. bypass (F5) är medvetet lämnade till ett senare beslut.
- AMS1117 vs SMAJ15A-klämnivå (F10) är en känd risk.
- Ingen live-offert med frakt till Kalmar är hämtad; ingenting är beställt.
