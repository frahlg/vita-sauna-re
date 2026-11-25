# vita-sauna-dongle

En liten ESP32-C3-dongel (48 × 34 mm) som kopplas in i kabelskarven mellan panelen och aggregatet på Vita 1-bastun.
Med den kan Home Assistant (ESPHome) läsa båda UART-linjerna och, när du slår på det, skicka egna ramar till aggregatet.

**Ingenting är beställt. Ingenting är provat på hårdvara.** Allt nedan kommer från datablad, simulering och KiCad-kontroller.
ANTAGET = inte uppmätt eller utan källa. BEKRÄFTAT = uppmätt av Fredrik eller läst i datablad.

## Vad den gör
- **Vit linje** (panel → aggregat): ESP:n läser panelen. I ESP-läge skickar den egna ramar till aggregatet via en 5 V-buffert.
- **Grön linje** (aggregat → panel): går rakt igenom. ESP:n lyssnar bara.
- **Bypassrelä K1 (NC):** utan ström, i reset eller vid krasch är panel och aggregat direkt förbundna på vit linje.
- 12 V, GND och grön går alltid rakt igenom J1 ↔ J2.
- USB-C används för programmering och logg. Status-LED, BOOT- och RESET-knapp finns på kortet.

## Blockschema
```
J1 PANEL                                                    J2 AGGREGAT
 1 gul  12V ─────────────────────────────────────────────── 1
 2 brun GND ─────────────────────────────────────────────── 2
 4 grön ──────────┬──────────────────────────────────────── 4   (rakt igenom)
                  └─ R5/R6 22k/39k ─→ GPIO6 (lyssna)
 3 vit ──┬── K1 NC_A ──────────────┐
         │                        COM_A ─────────────────── 3   (R11 47k upp, D5 ESD)
         ├─ R3/R4 22k/39k → GPIO5  │
         └─ R2 10k upp (DNP)     NO_A ← R1 470R ← 74AHCT1G125 ← GPIO4
                                          OE# ← K1 kontakt B (bara när K1 dragit)
12V → F1 PTC 1,1 A → D1 SS34 → VIN (D2 SMAJ15A, C1 10 µF, C12 47 µF elyt)
    → U1 AP63205 5 V → U4 AP2114H 3,3 V → ESP32-C3-MINI-1-N4
USB-C → D6 B5819W → 5 V (bara programmering)
```

## GPIO-karta (ur `scripts/design.py`)
| GPIO | Modulpad | Nät | Funktion | Vid reset |
|---|---:|---|---|---|
| GPIO4 | 18 | TX_3V3 | UART TX → 74AHCT1G125 → R1 470R → K1 NO_A → aggregat vit | flytande, R7 håller hög |
| GPIO5 | 19 | RX_W_3V3 | UART RX ← panel vit (22k/39k), intern pull-up av i firmware | flytande |
| GPIO6 | 20 | RX_G_3V3 | UART RX ← grön (22k/39k), bara lyssna, intern pull-up av i firmware | intern pull-up på tills firmware stänger av den |
| GPIO3 | 6 | RELAY_EN | K1: hög = ESP-läge, låg/flytande = panel direkt | ingen pull, R13 håller reläet av |
| GPIO10 | 16 | RELAY_FB | Återkoppling från kontakt B (låg = TX aktiv) | ingång |
| GPIO1 | 13 | STATUS_LED | Status-LED, aktiv hög | LED släckt |
| GPIO18/19 | 26/27 | USB_DN/DP | Native USB (programmering, logg) | USB |
| GPIO9 | 23 | BOOT | SW1, strapping (0 = nedladdning) | intern pull-up |
| GPIO8 / GPIO2 | 22 / 5 | STRAP_IO8 / STRAP_IO2 | Strapping, 10k till 3,3 V | ingång |
| EN | 8 | EN | SW2 RESET, 10k/1 µF | – |
| GPIO0, 7, 20, 21 | 12, 21, 30, 31 | – | Lediga | – |

## Plintar J1 PANEL och J2 AGGREGAT
Samma ordning på båda sidor. Då kan pigtailen färgmatchas rakt av. 3,5 mm skruvplint, 16–28 AWG.

| Stift | Färg | Signal | Status |
|---:|---|---|---|
| 1 | gul | +12 V | BEKRÄFTAT (multimeter 2026-11-23) |
| 2 | brun | GND | BEKRÄFTAT (multimeter 2026-11-23) |
| 3 | vit | 5 V UART panel → aggregat | Nivån BEKRÄFTAD. Riktningen ANTAGEN. |
| 4 | grön | 5 V UART aggregat → panel | Nivån BEKRÄFTAD. Riktningen ANTAGEN. |

PANEL-plinten ska till kabeländen som kommer från panelen, AGGREGAT-plinten till kabeländen från aggregatet.
Kontakttyp, pitch och vilken halva som är hane är **inte uppmätt**. Se `CONNECTORS.md`.

## Säkerhet
- **Bypass:** K1 är NC. Utan ström, i reset eller vid krasch går panelens vita signal direkt till aggregatet. TX når aggregatet bara via NO_A (break-before-make).
- **Vilonivå:** R7 håller TX-ingången hög. R8 håller 74AHCT:s OE# hög, så bufferten är av tills kontakt B har slutit. R11 47k håller VIT_AGG hög under omslaget. R13 håller reläet av i reset.
- **Firmware:** reläet drar bara när "Styrning via ESP" är på och det finns en färsk panelram (< 2 s). RELAY_FB måste bekräfta inom 100 ms. Vid fel släpper reläet och läget spärras. Task-watchdog 5 s.
- **Inte täckt:**
  - Firmware som hänger med GPIO3 hög. Bara ESP:ns watchdog skyddar mot det. Det finns ingen hårdvaruwatchdog.
  - RELAY_FB läser bara kontakt B. En fastsvetsad kontakt A syns inte.
- **12 V-bortfall i ESP-läge:** om dongelns egen matning försvinner medan reläet är draget, kan aggregatet se låg nivå (en UART-break) i **~3 ms** (simulerat 2,9 ms). Därefter släpper reläet och panelen når aggregatet igen. Det händer bara om dongelns matning bryts (F1 löser ut, fel på kortet) medan panel och aggregat är igång. Om aggregatet ignorerar en sådan break är inte verifierat.
- **SMAJ15A-begränsning:** dongeln är bara byggd för bastuns 12 V-matning (10,8–13,2 V ANTAGET). **Varaktig spänning över ≈ 16 V är inte tillåten.** Då leder TVS-dioden D2 flera ampere tills PTC:n F1 löser ut, och D2 kan förstöras. Korta transienter klarar den: 24 V i 1 ms och hot-plug är simulerade och godkända. Surge på 100 A 8/20 µs (IEC 61000-4-5-nivå för långa ledningar) ligger utanför vad dongeln är byggd för.
- **ESD på aggregatsidan i ESP-läge:** R1 470R begränsar strömmen in i 74AHCT:s klämdiod till 31 mA topp i 59 ns. Databladet anger 20 mA. Det är en medveten kompromiss mot den låga nivån vid aggregatet (se `sim/SIM.md`).
- **Temperatur:** reläet klarar högst +70 °C. Montera dongeln utanför bastun (`case/README.md`).

## Firmware
`../../firmware/sauna-dongle.yaml` (ESPHome 2026.11.1, esp-idf). Går igenom `esphome config` och `esphome compile`. Inte provad på kortet.
RX-pinnarna har `pullup: false`, och `on_boot` anropar `gpio_pullup_dis()` på GPIO5 och GPIO6. Med ESP:ns interna pull-up på och 22k/39k-delaren blir grön låg nivå för hög (0,84 V, simulerat).

## Filer
| Fil | Innehåll |
|---|---|
| `BRIEF.md` | Uppdraget |
| `DESIGN.md` | Komponentval, GPIO, säkerhet, ändringar i steg 7 |
| `CONNECTORS.md` | Kabelskarvens kontakt: kandidater och vad som ska mätas |
| `scripts/design.py` | Enda källan för delar, värden, nät och GPIO |
| `vita-sauna-dongle.kicad_sch/.kicad_pcb/.kicad_pro` | KiCad-projektet (genererat) |
| `sim/expected_connections.csv` | Handskriven förväntad nätlista |
| `sim/run_sim.py`, `sim/SIM.md`, `sim/results.json`, `sim/plots/` | ngspice-simuleringar och resultat |
| `jlcpcb/` | Gerber, BOM, CPL, priser (`prices.json`) |
| `BOM.md`, `ORDER.md` | BOM med live-pris, beställningsunderlag (inget beställt) |
| `case/` | FDM-låda (STL + STEP), `case/README.md` |
| `3d/vita-sauna-dongle.step` | Kortet i 3D (genererad, gitignorerad) |
| `renders/` | Bilder av kort och låda |
| `routing/vita-sauna-dongle.ses` | Freerouting-resultatet |
| `logs/drc.rpt` | Senaste DRC |

## Bygg om
Kör från `hardware/dongle/`:
```
python3 scripts/gen_sch.py
kicad-cli sch erc --severity-all vita-sauna-dongle.kicad_sch                     # 0 fel, 0 varningar
python3 scripts/gen_pcb.py --reuse-ses                                           # utan flagga: ny Freerouting
kicad-cli pcb drc --schematic-parity --severity-all -o logs/drc.rpt vita-sauna-dongle.kicad_pcb   # 0
python3 scripts/check_netlist.py                                                 # PASS
python3 scripts/export_jlcpcb.py
python3 scripts/make_bom.py                                                      # live JLC-pris
python3 scripts/verify_parts.py                                                  # live lager/MPN
kicad-cli pcb export step --subst-models --include-pads -f -o 3d/vita-sauna-dongle.step vita-sauna-dongle.kicad_pcb
/home/box/cqvenv/bin/python scripts/make_case.py
kicad-cli pcb export glb --subst-models --include-pads --include-silkscreen --include-soldermask \
    -f -o /tmp/dongle-case/board.glb vita-sauna-dongle.kicad_pcb
python3 scripts/render_case.py /tmp/dongle-case/board.glb
kicad-cli pcb render -w 1600 -h 1208 --quality high --background opaque --side top -o renders/board-top.png vita-sauna-dongle.kicad_pcb
kicad-cli pcb render -w 1600 -h 1208 --quality high --background opaque --side bottom -o renders/board-bottom.png vita-sauna-dongle.kicad_pcb
kicad-cli pcb render -w 1600 -h 1208 --quality high --background opaque --perspective --zoom 0.9 --rotate 315,0,45 -o renders/board-iso-front.png vita-sauna-dongle.kicad_pcb
kicad-cli pcb render -w 1600 -h 1208 --quality high --background opaque --perspective --zoom 0.9 --rotate 315,0,225 -o renders/board-iso-back.png vita-sauna-dongle.kicad_pcb
python3 sim/run_sim.py                                                           # skriver SIM.md
```
Obs: `kicad-cli pcb render --rotate` tar inte negativa vinklar (−45° skrivs 315°).

## Status för kontrollerna (2026-11-25, steg 7)
- ERC 0/0. DRC 0 (inklusive schematic parity, 0 oanslutna). Nätlistkontrollen PASS.
- ngspice: 115 kontroller. 108 godkända, 4 fallerade, 3 dokumenterade begränsningar. Vad som återstår och varför: se `sim/SIM.md`.
- Komponenter för 5 kort: 43,67 USD (live JLC 2026-11-25 13:13). PCBA-delsumma 59,50 USD, eller 99,41 USD med feeder-avgifter. PCB-pris, frakt och moms är okända (`ORDER.md`).

## Inte verifierat
- Ingenting är byggt eller provat på hårdvara: kort, firmware, låda.
- Riktningen på vit och grön linje (stark gissning, PROTOCOL.md).
- Panelens och aggregatets drivsteg och ingångar: push-pull/open-collector, upp-pull och trösklar. Aggregatets upp-pull är ANTAGEN till 10k. Med R1 470R och en upp-pull starkare än ≈ 1,5 kΩ blir låg nivå vid aggregatet för hög.
- Att `gpio_pullup_dis()` faktiskt stänger av GPIO6:s pull-up på ESP32-C3 (kan mätas: grön låg nivå vid GPIO6 ska vara ≈ 0 V).
- Hur aggregatet reagerar på en break på ~3 ms vid 12 V-bortfall i ESP-läge, och på att den vita linjen tystnar.
- Kabelskarvens kontakttyp, pitch och ledararea (`CONNECTORS.md`).
- PTC:ns tripptid. TVS:ens tålighet vid varaktig överspänning.
- Reläets studs, överföringstid och spolinduktans (ANTAGET i simuleringen).
- Wi-Fi-räckvidd genom lådan. Lådans passform.
- Regulatorernas reglerloop och EMC (bara medelvärdesmodeller).
- JLC:s rotationer i CPL och feeder-avgifterna (kontrollera i JLC:s preview och kassa).

## Ingenting beställt
Inga kort, komponenter, pigtails eller verktyg är beställda. `ORDER.md` är bara underlag.
