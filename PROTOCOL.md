# PROTOCOL – Vita 1 panel ↔ styrbox

Källa: live-sniff med RPi4 tisdag 2026-11-24 18:58–19:10 (svensk tid), logger `tools/saunalog.py`, loggar i `captures/2026-11-24/`. Endast lyssning, inget skickat till bussen.

**Bekräftat** = sett i loggen och stämmer med knapptryck. **Gissning** = trolig tolkning, inte bevisad.

## Hårdvara
| Fält | Värde | Källa/verifierat? |
|---|---|---|
| Box | Ser No 119832, klistermärke A2YFX50711243 | foto (beskrivning) |
| PCB-kod på sidoetikett | OKÄNT (läsning "PCB04A S810? SJK 20A" ej säker) | foto |
| Panelkontakt | vit JST, antal stift: ? pitch: ? | |
| Panelkabel ("Control", 4-pol, troligen XH 2,5) | brun=GND, gul=+12 V, grön=5 V UART idle hög, vit=5 V UART idle hög | uppmätt av Fredrik 2026-11-23 |
| Panel-MCU | OKÄNT | |

## Stiftning (uppmätt 2026-11-23, Control-kabeln 4-pol)
| Färg | Funktion | Verifierad |
|---|---|---|
| Brun | GND | ja (multimeter) |
| Gul | +12 V | ja (multimeter) |
| Grön | 5 V UART, box → panel (status) | nivå ja; riktning gissning |
| Vit | 5 V UART, panel → box (kommando) | nivå ja; riktning gissning |
Stiftnummer i kontakten: ej dokumenterat.

## Fysiskt lager (bekräftat)
- Två separata TTL-UART-linor, 5 V, idle hög. 9600 baud, 8N1, inte inverterad.
- Vit lina = Pi `ttyAMA3`, grön lina = Pi `ttyAMA0`.
- Båda linorna sänder 6-byte-ramar kontinuerligt (samma ram upprepas tills något ändras). Ingen start-/slutbyte; ramgräns hittas med checksumman.
- **Checksumma (bekräftad på alla loggade ramar):** `byte6 = (byte1 + byte2 + byte3 + byte4 + byte5) & 0xFF`.

Riktning (gissning, stark): vit = panel → box (kommando/inställning), grön = box → panel (status). Grundat på att vit ändras direkt vid knapptryck och grön speglar den.

## Vit lina – panel → box (ttyAMA3)
Vila (bastu av): `41 0F 00 08 00 58`

| Byte | Betydelse | Status | Exempel |
|---|---|---|---|
| 1 | Börvärde °C, 1 °C per steg | Bekräftat. Min 0x19 = 25 °C, max 0x41 = 65 °C | `1E`→`19` = 30→25 °C |
| 2 | Timer, minuter, 1 per steg | Bekräftat 11–40 min (0x0B–0x28). 0x0F = 15 före testet. Övre gräns ej testad (manualen: 5–90 min) | `0B`…`28` |
| 3 | Styrbitar | Bekräftat: 0x80 = bastu på. Med lampa på: 0x87; lampa av: 0x80. **Gissning:** bit 0–2 (0x07) är lampa på/av *eller* lampnivå 0–7, okänt vilket | `00`, `80`, `87` |
| 4 | Okänd | Konstant 0x08 under hela testet | `08` |
| 5 | Okänd | Konstant 0x00 under hela testet | `00` |
| 6 | Checksumma | Bekräftat | |

## Grön lina – box → panel (ttyAMA0)
Vila: `00 00 1D 00 55 72`

| Byte | Betydelse | Status | Exempel |
|---|---|---|---|
| 1 | Speglar vit byte 3, plus 0x20 när värmeelementet är på | Bekräftat i testet: `A7` = på+lampa+värmer, `87` = på+lampa, värmer ej (börvärde under ärvärde), `80` = på, lampa av | `A7`, `87`, `80` |
| 2 | Okänd | Konstant 0x00 | |
| 3 | Ärvärde °C | **Gissning (trolig):** gick 0x1D→0x1C (29→28 °C) när det svalnade | `1D`, `1C` |
| 4 | Okänd | Konstant 0x00 | |
| 5 | Okänd | Ändrades 0x55→0x54 under testet. Gissning: annan temperatur/givare, spänning eller räknare | `55`, `54` |
| 6 | Checksumma | Bekräftat | |

## Inte på bussen
LED-färg och LED-ljusstyrka (fjärrkontrollen), radio och Bluetooth-musik syns inte i någon ram. **Gissning:** de styrs separat via IR/RF-mottagare och ljudmodul.

## Öppna frågor
- Vit byte 4/5 och grön byte 2/4/5.
- Lampbitarna: på/av eller nivå.
- Timerns övre gräns och vad som händer när timern löper ut (räknar panelen ned i byte 2?).
- Vad boxen gör om vit lina tystnar (failsafe?). Testa **inte** genom att sända.
- Felkoder (Er1–Er4 enligt manualen) – var syns de?

## Injektion
Inte påbörjad. Se `docs/04-injektion.md`. Originalpanel, box, termisk säkring, 65 °C-tak och timergräns lämnas orörda.

## Referenser
- Manual: `docs/refs/C6_manual.txt`
- JCKZ-03 (annat kort, 9600 baud ASCII): https://community.home-assistant.io/t/integrating-supersauna-infraplus-sauna-or-other-jckz-03-controlled-sauna/1020432
