# 03 – ESP32-sniffer (RX-only)

Mål: logga panelens och boxens trafik på en ESP32 utan att sända något. Gör detta efter fas 1 (när du vet GND, matning och nivåer).

## Hårdvara
- ESP32 DevKit v1 eller ESP32-S3. Valfritt: ESP32-C3.
- Nivåanpassning per datalinje (mät först i `01-matning.md`):
  - 3,3 V-logik: direkt (via 1 kΩ seriemotstånd som skydd).
  - 5 V-logik: spänningsdelare 10 kΩ (uppifrån signal) / 20 kΩ (till GND) → ~3,3 V. Eller nivåskiftare (BSS138-baserad).
  - 12 V-logik: delare t.ex. 33 kΩ / 12 kΩ, eller optokopplare (t.ex. PC817 + 1 kΩ) – kontrollera nivån du ser vid mätning.
  - RS485: MAX485/SP3485-transceiver med RX-only (DE/RE låga).
- Gemensam GND bara om steg 5 i `01-matning.md` visade att logik-GND är isolerad från nätet. Annars optokopplare/isolerad adapter.
- Strömförsörjning: **USB** som standard. Från bussens 5 V/12 V bara om verifierad matning och strömbehov (ESP32 ~100–250 mA vid wifi; 12 V → 5 V via buck, inte linjär).
- Koppla en pull-down/pull-up bara om mätningen visar att linan är öppen. Lägg aldrig något som belastar bussen mer än nödvändigt.

## Koppling (standard i `sniffer.yaml`, ändra under `substitutions:`)
| Signal | ESP32-pin |
|---|---|
| Panel→box RX | GPIO16 |
| Box→panel RX | GPIO17 |
| GND | GND |
(Ingen TX-pin är tilldelad.)

## Flasha
1. `cp firmware/secrets.yaml.example firmware/secrets.yaml` och fyll i.
2. Via webben: installera ESPHome (`pip install esphome`), kör `esphome run firmware/sniffer.yaml` första gången över USB. Alternativ: bygg binären och flasha på https://web.esphome.io.
3. Därefter OTA över wifi.

## Läsa loggar
- `esphome logs firmware/sniffer.yaml` visar rader som `[panel->box] 12 34 ...` med hex och ASCII.
- Webbgränssnittet på enhetens IP (port 80) visar loggen och det senaste ramen i en textsensor.
- Spara loggen: `esphome logs firmware/sniffer.yaml | tee captures/esp32-$(date +%F).log`. Verktyget `tools/decode.py` läser ESPHome-loggrader.
- Okänd baud? Se `firmware/baud-scan.md`.

## Begränsningar
UART-hårdvaran i ESP32 klarar vanliga baud. Är protokollet synkront (klocka+data) eller har du inverterade nivåer, sätt `invert: true` under `rx_pin` i ESPHome eller använd logikanalysatorn.
