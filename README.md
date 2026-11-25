# vita-sauna-re

Reverse engineering av styrningen i en **Vita 1 IR-bastu** (Sparmax SKU 380025, vänstervänd) så att den kan styras
från Home Assistant / ESP32 / Sourceful Zap, **parallellt med originalpanelen**. Privat repo.

## Verifierat (källor)
- Infraröd kabin: 6 kolfiberpaneler, 1300 W totalt + 350 W värmelampa, max 1650 W, 230 V / 10 A, jordad stickkontakt 3,5 m.
  Källa: Sparmax produktsida https://www.sparmax.se/bastu/infrarod-bastu/vita-1-sauna-vanster-1-person
- Manualen (`docs/refs/C6_manual.pdf`): styrbox på takplattan med huvudintag, värmarutgångar HT1–HT8, 12 V- och 24 V-utgång,
  NTC-givaringång, panelkontakt, återställbar 20 A-säkring. Panel: TEMP ±, TIME ± (5–90 min), ljus, musik, USB. Felkoder Er1–Er4.
  Manualen anger **inget** om kontaktens stiftning eller protokoll.
- Från Fredriks foton (beskrivning, bilderna ligger inte i repot): box märkt Ser No 119832, klistermärke A2YFX50711243,
  HEATER OUTPUT-uttag, 2-polig "Temp"-kontakt (NTC), vit flerpolig JST-kontakt (gul/grön/vit-ledare, troligen panelkabeln),
  röd slinga epoxylimmad på träbblock i taket (troligen termisk säkring/gränsbrytare – **gissning**).

## Gissningar (ej verifierade)
- Panel↔box är en seriell länk. Liknande generiska boxar (JCKZ-03) använder 12 V + två 5 V-UART, 9600 baud, ASCII:
  https://community.home-assistant.io/t/integrating-supersauna-infraplus-sauna-or-other-jckz-03-controlled-sauna/1020432
  Din box kan skilja sig helt. Detta ska mätas, inte antas.
- Costco-bastun (annat kort) styrs via UART-kommandon till ett relä­kort: https://www.awholenother.com/2026/02/12/remote-esphome-sauna-controller-update.html

## Säkerhetsprinciper (gäller i alla faser)
1. **Originalboxen behåller 230 V, värmarreläer, timer och temperaturreglering.** Vi ersätter inget i högspänningsdelen.
2. **Termisk säkring / gränsbrytare (den röda slingan) och den återställbara 20 A-säkringen stannar kvar orörda** i alla designer.
   Temperaturtaket (65 °C) och timergränsen (90 min) i originalet ska inte kringgås. Att höja dem är inte ett mål här.
3. ESP32 kopplas **bara på lågspänningsbussen** mellan panel och box. Aldrig mot nätspänning. Dra ur nätkabeln vid all fysisk kopplingsändring.
4. Nivåer: mät först. Anta aldrig 3,3 V. ESP32-GPIO tål 3,3 V – använd spänningsdelare/nivåskiftare/optokopplare.
5. Gemensam GND mot boxens logik-GND, men mät att den inte ligger på nätpotential (se `docs/01-matning.md`, steg 0).
6. Strömförsörja ESP32 från bussen bara om matningen är verifierad och räcker; annars USB.
7. Första fasen är **bara lyssna** (RX, inga TX-pinnar). Sändning kommer först när protokollet är känt.
8. Software ersätter aldrig skydd: lokal start, dörrkontakt, maxtid och oberoende temperaturstopp ligger utanför Home Assistant.

## Faser
| Fas | Mål | Dokument |
|---|---|---|
| 1 | Mäta: identifiera varje ledare på panelkontakten | `docs/01-matning.md` |
| 2 | Passiv avlyssning med logikanalysator | `docs/02-logikanalysator.md` |
| 3 | Avkoda: ramar, baud, checksumma | `tools/decode.py`, `PROTOCOL.md` |
| 3b | ESP32-sniffer (RX-only) | `docs/03-esp32-sniffer.md`, `docs/05-hardvara.md`, `firmware/` |
| 4 | Injicera kommandon parallellt med originalpanelen | `docs/04-injektion.md` |
| 5 | Egen panel / Home Assistant-integration | (senare) |

## Innehåll
- `docs/` – steg-för-steg-instruktioner (svenska). `docs/refs/` – manual och sammanfattningar av gamla ChatGPT-trådar.
- `firmware/sniffer.yaml`, `firmware/sniffer-waveshare-s3.yaml`, `firmware/baud-scan.md` – ESPHome-sniffer utan TX.
- `tools/decode.py` (inkl. `vita`-avkodning av fälten), `tools/test_decode.py` – avkodningsverktyg + test (`python3 tools/test_decode.py`). `tools/saunalog.py` – läs-only-loggern som kördes på RPi4.
- `PROTOCOL.md` – mall att fylla i. `captures/` – lägg dina inspelningar här (`.sr`/`.csv` ignoreras av git, ändra `.gitignore` om du vill checka in).
- `hardware/adapter/` – KiCad-adapterkort (M5Stack Dial mellan panel och aggregat), JLCPCB-gerber/BOM/CPL och kopplings-README. Ingenting är beställt.
