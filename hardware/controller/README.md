# Variant C: ESP32-S3 controller

![Controller board](renders/board-iso-front.png)
*The ESP32-S3 controller board. J1 PANEL (left) goes to the panel, J2 (right) to the heater control box. Render.*

**What it is.** An inline board with an ESP32-S3-WROOM-1 that sits in the Vita 1 "Control" cable between the panel and the heater control box. It listens to both UART lines and can send commands to the box on the white line. A bypass relay connects the panel straight through whenever the board is unpowered, in reset or not in control. It adds an RGB strip output, an audio amplifier, an IR receiver and a Grove connector.

**When to pick it.** If you want the fullest board, with lighting, sound or IR on the same board, controlled from Home Assistant.

**Status.** Designed, simulated, ERC and DRC clean. **Not built, not ordered and not tested on a sauna.**

**Files.**

| Path | Contents |
|---|---|
| `vita-sauna-controller.kicad_pro/.kicad_sch/.kicad_pcb` | KiCad project |
| `scripts/` | Generators, netlist check, JLCPCB export, BOM and case |
| `sim/` | ngspice simulations, [sim/SIM.md](sim/SIM.md), plots |
| `jlcpcb/` | Gerber zip, BOM and CPL |
| `BOM.md`, `ORDER.md` | BOM and ordering proposal (nothing ordered) |
| `case/` | Two-part FDM case, [case/README.md](case/README.md) |
| `renders/` | Renders of board and case |
| `reviews/` | Review notes |

**Ordering and case.** Upload the files in [jlcpcb/](jlcpcb/) to JLCPCB; see [ORDER.md](ORDER.md). Print the case yourself from [case/](case/).

**Firmware.** [firmware/sauna-controller.yaml](../../firmware/sauna-controller.yaml), an ESPHome draft that compiles but has not been tested on hardware.

Assembly video: [English](../../media/video/assembly-en.mp4), [Swedish](../../media/video/montering.mp4).

---

## Design notes (Swedish)

### vita-sauna-controller – ESP32-S3 direkt på kortet

En av tre hårdvaruvarianter, se [jämförelsen](../README.md). Dial-adaptern ([hardware/adapter](../adapter/)) är ett annat alternativ. Styrningen går via Home Assistant: telefon, väggplatta eller en Dial som trådlös fjärr.

**Status: ritat, simulerat, DRC/ERC rent. Inte tillverkat och inte provat på bastun. Ingenting beställt.**

## Blockschema

```
panel J1 ──12V/GND──────────────────────────────── J2 aggregat
         ──grön (box→panel)────────────────────── (rakt igenom, ESP lyssnar via R5/R6)
         ──vit (panel→box)──┬─ K1 NC_A ───────┐
                            │                COM_A ── J2 vit
                   R3/R4 → GPIO18      TX → K1 NO_A ┘
12V ─ F1 PTC ─ D1 SS34 ─ D2 SMAJ15A ─ AP63205 5 V ─ AP2114H-3.3 3,3 V ─ ESP32-S3
12V ─ F2 PTC 3 A ─ J9 RGB-list gemensam + ; R/G/B low side via Q3–Q5
```

## GPIO-karta (ESP32-S3-WROOM-1-N8R2)

| GPIO | Modulpinne | Nät | Funktion |
|---|---:|---|---|
| GPIO17 | 10 | TX_3V3 | UART1 TX → 74AHCT1G125 → 100R → K1 NO_A → aggregat vit |
| GPIO18 | 11 | RX_W_3V3 | UART1 RX ← panel vit (delare 10k/18k) |
| GPIO8 | 12 | RX_G_3V3 | UART2 RX ← grön (box → panel), bara lyssning |
| GPIO4 | 4 | RELAY_EN | Bypassrelä K1 (hög = ESP-läge, låg/flytande = panel direkt) |
| GPIO7 | 7 | RELAY_FB | Återkoppling från reläkontakten (låg = kontakt B sluten = TX aktiv) |
| GPIO5 | 5 | IR_RX | IR-mottagare IRM-H638T, 38 kHz, aktiv låg |
| GPIO6 | 6 | IR_TX | IR-LED-drivning (Q2), **DNP-option** |
| GPIO38 | 31 | RGB_R | RGB röd, LEDC-PWM → Q3 |
| GPIO39 | 32 | RGB_G | RGB grön, LEDC-PWM → Q4 (MTCK, fri så länge USB-JTAG används) |
| GPIO40 | 33 | RGB_B | RGB blå, LEDC-PWM → Q5 (MTDO, fri så länge USB-JTAG används) |
| GPIO15 | 8 | I2S_BCLK | MAX98357A BCLK |
| GPIO16 | 9 | I2S_LRCLK | MAX98357A LRCLK |
| GPIO9 | 17 | I2S_DOUT | MAX98357A DIN |
| GPIO10 | 18 | AMP_SD | MAX98357A SD_MODE via 680k (låg = av) |
| GPIO21 | 23 | STATUS_LED | Status-LED (aktiv hög) |
| GPIO1 | 39 | I2C_SDA | Grove I2C (reserv), 4,7k pull-up |
| GPIO2 | 38 | I2C_SCL | Grove I2C (reserv), 4,7k pull-up |
| GPIO19/20 | 13/14 | USB_DN/DP | Native USB (programmering, logg) |
| GPIO0 | 27 | BOOT | BOOT-knapp |
| EN | 3 | EN | RESET-knapp, 10k/1 µF |

Strapping-pinnarna GPIO3, 45 och 46 används inte. GPIO35–37 är lediga, så även en R8-modul (oktal PSRAM) fungerar.

## Säkerhet (F4/F5)

- **F5, bypass:** K1 (G6K-2F-Y, DPDT växlande) kopplar panelens vita linje till aggregatet via NC_A i vila, det vill säga strömlöst, i reset, oprogrammerad eller kraschad. Panelen fungerar då exakt som utan kortet. ESP:ns TX når aggregatet bara via NO_A. En växlande kontakt är break-before-make, så panel och TX kan aldrig driva samma nod.
- **F4, definierad nivå:** OE# på 74AHCT1G125 hålls hög (R8 4,7k till 5 V), så utgången är högimpediv. Bara kontakt B (NO_B → GND) aktiverar bufferten, alltså bara när K1 faktiskt har dragit. R7 håller TX-ingången hög (UART idle) när GPIO17 flyter. R11 47k håller VIT_AGG hög under omslaget (~0,3 ms). R13 håller relägaten låg i reset.
- **RELAY_FB** låter firmware kontrollera att kontakten verkligen har slagit om. Gör den inte det släpper firmware K1.
- Aggregatets termiska säkring, timer och 65 °C-tak finns kvar. Firmware begränsar dessutom börvärdet till 25–65 °C och timern till 5–60 min.
- **Inte täckt av hårdvaran:** en firmware som hänger med GPIO4 kvar hög. Det fallet bygger på ESP:ns task-watchdog (reset → pinnar Hi-Z → reläet släpper). Det finns ingen extern hårdvaruwatchdog.

## RGB-list (J9) – alternativ till IR

LED-färgen syns inte på UART-bussen (se `PROTOCOL.md`). Den styrs separat via fjärrkontrollen (IR/RF, obekräftat). J9 låter därför ESP:n driva en 12 V RGB-list med gemensam anod direkt, i stället för att skicka IR till den ursprungliga LED-styrningen.

| J9-pinne | Signal |
|---|---|
| 1 | +12 V (via F2, BSMD2920-300-30V, 3 A hållström) |
| 2 | R (low side, Q3) |
| 3 | G (low side, Q4) |
| 4 | B (low side, Q5) |

- Q3–Q5 är AO3400A (30 V, 5,7 A, Rds(on) ≤ 48 mΩ vid Vgs 2,5 V) med 100R gate-motstånd och 100k pull-down (listen är släckt i reset). Varje kanal är simulerad vid 2 A: 0,33 W förlust i den pessimistiska modellen.
- D9–D11 (1N5819WS) är frihjulsdioder från varje kanal till +12 V. Utan dem går FET:en i avalanche vid frånslag med 2 m listkabel (34 V i simuleringen, 12,5 V med dioden).
- **F2 begränsar totalen till 3 A** (alla tre kanalerna tillsammans, till exempel vitt på full styrka ≈ 36 W). 2 A per kanal samtidigt (6 A) går inte genom F2 och panelkabeln. För en större list: mata den från ett separat 12 V-nätaggregat och byt F2.
- Listens 12 V kommer från panel-/aggregatkabeln (`12V_IN`, före F1). **Hur mycket den 12 V-matningen tål är okänt.** Mät strömmen eller använd ett separat nätaggregat innan du kopplar in en list större än några watt.
- PWM: LEDC 4 kHz i `firmware/sauna-controller.yaml`.

## IR

- **IR-mottagaren** U7 IRM-H638T (38 kHz) är monterad. Använd den för att lära in originalfjärrens koder (`remote_receiver: dump: all`).
- **IR-sändaren** (Q2, R14, R15, R16, R20, J7) är en **DNP-option**: fotavtrycken finns på kortet men JLC monterar inget. Löd dit delarna för hand om lyset visar sig kräva IR. Det sparar ingen plats på kortet, men kostnad och två feeder-avgifter.
- Att bastuns LED styrs med 38 kHz IR är **obekräftat**.

## Ljud

MAX98357A via I2S till J6 (högtalare 4–8 Ω). Förstärkningen väljs med R19 (GAIN_SLOT → GND):

| R19 | Förstärkning |
|---|---|
| 100k | 15 dB |
| **0R (monterad)** | **12 dB** |
| ej monterad | 9 dB |

(6 och 3 dB kräver GAIN mot VDD. Den footprinten är borttagen för att få plats, men det går att löda en tråd/ett motstånd från R19:s GAIN-pad till +5V.)

SD_MODE: GPIO10 hög genom 680k → 0,42 V → (L+R)/2. Låg → avstängd.

## Matning

- 12 V → F1 1,1 A PTC → D1 SS34 (polaritetsskydd) → D2 SMAJ15A → AP63205 (3,8–32 V, 2 A) 5 V → AP2114H-3.3 (1 A, SOT-223, C150716) 3,3 V. LDO:n är stabil med ≥4,7 µF keramik (C7 22 µF + C8 10 µF). Dropout typ 450 mV vid 1 A, så 3,3 V klarar sig från +5 V även vid 500 mA Wi-Fi-toppar. AP2112K-3.3 (600 mA, SOT-23-5) valdes inte: 600 mA med tillverkarens 30 % termiska marginal räcker inte mot 500 mA-toppar, och (5−3,3)×0,5 A = 0,85 W är för mycket för SOT-23-5.
- J3 (12V AUX) matar VIN direkt efter D1. Det finns **ingen PTC** i J3-vägen.
- SMAJ15A klämmer korta transienter (24 V/1 ms simulerat: VIN max 19,2 V). **Varaktig 24 V-matning är inte tillåten.**
- Enbart USB-matning: VBUS → B5819W → +5V (matar baklänges in på buckens utgång, ofarligt, **overifierat**). +5V blir då ~4,3–4,4 V, under 74AHCT1G125:s VCC-min 4,5 V, men över AP2114:s dropout (typ 450 mV vid 1 A, lägre vid programmeringsström). Använd USB bara för programmering/felsökning, inte för att köra mot aggregatet.
- **RGB-vägen saknar polaritetsskydd:** F2 sitter på 12V_IN före D1. Omvänd matning går via F2 → D9–D11 → Q3–Q5:s kropps-dioder tills F2 (3 A) löser ut. Räkna med att kopplingen inte tål omvänd polaritet.
- F1 (1,1 A) och F2 (3 A) är specade vid 23 °C. Hållströmmen sjunker i en varm kopplingsbox, derating är inte kontrollerad.

## Filer

| Sökväg | Innehåll |
|---|---|
| `scripts/design.py` | Alla delar, nät och LCSC-nummer (enda källan) |
| `scripts/gen_sch.py`, `gen_pcb.py` | Genererar schema och PCB (Freerouting 1.9) |
| `scripts/check_netlist.py` | Schema + PCB mot handskrivna `sim/expected_connections.csv` |
| `scripts/export_jlcpcb.py`, `make_bom.py` | JLC-filer och livepriser → `jlcpcb/`, `BOM.md` |
| `scripts/make_case.py` | FDM-case (CadQuery) → `case/` |
| `sim/` | ngspice-simuleringar, `SIM.md`, plottar |
| `ORDER.md` | Beställningsförslag (ingenting beställt) |
| `renders/` | Renderingar av kort och case |
| `../../firmware/sauna-controller.yaml` | ESPHome-utkast |

Bygg om allt:

```
python3 scripts/gen_sch.py && python3 scripts/gen_pcb.py && python3 scripts/check_netlist.py
python3 sim/run_sim.py && python3 scripts/export_jlcpcb.py && python3 scripts/make_bom.py
python scripts/make_case.py   # a Python with CadQuery
```

## Inte verifierat

- Aggregatets ingångssteg (antaget 5 V CMOS med 10k pull-up) och panelens drivförmåga.
- Hur mycket panelkabelns 12 V tål (avgörande för ljudtoppar och RGB-listen).
- Reläspolens induktans och operate-tid (antagna, respektive databladets maxvärde).
- K1:s stiftning är läst ur Omrons ritning (ovanifrån). Kontrollera mot komponenten innan du löder för hand.
- Rotation och polaritet i JLC:s förhandsvisning.
- Regulatorerna är simulerade med medelvärdesmodeller (ingen rippel, ingen loopstabilitet).
- IR-protokollet, och om lyset kan styras direkt.
- Antennens prestanda i caset.
- Loopstabilitet hos AP2114 är inte simulerad (medelvärdesmodell). Databladet anger stabilitet med 4,7 µF keramik; C7+C8 är större än så.
- RGB-listen delar GND med UART-referensen: upp till 3 A PWM i GND-vägen kan ge några hundra mV markskift mot aggregatet. Rymms inom antagna 5 V CMOS-marginaler, men inte mätt.
- Panelens vita linje antas vara push-pull. Är den open-collector, läser ESP:n i ESP-läge konstant låg. Mät med multimeter/skop på panelen innan beställning (rör inte aggregatets ledningar).
- Ingen hårdvarudriven watchdog för reläet (bara ESP-watchdog + R13 pull-down). RELAY_FB läser kontakt B, inte A, så fastsvetsad kontakt A syns inte.
- J8 är ett JST-PH2.0-hus (ZX-PH2.0-4PWT). Seeed Grove-kontakter är HY2.0 med samma delning, men passformen är inte provad.
- Gerber/BOM/CPL är inte uppladdade till JLC, så deras DFM-kontroll och rotationer är ostestade.
