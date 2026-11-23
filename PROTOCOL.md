# PROTOCOL – mall (fyll i med mätningar; skriv "OKÄNT" tills verifierat)

## Hårdvara
| Fält | Värde | Källa/verifierat? |
|---|---|---|
| Box | Ser No 119832, klistermärke A2YFX50711243 | foto (beskrivning) |
| PCB-kod på sidoetikett | OKÄNT (läsning "PCB04A S810? SJK 20A" ej säker) | foto |
| Panelkontakt | vit JST, antal stift: ? pitch: ? | |
| Panelkabel ("Control", 4-pol, troligen XH 2,5) | brun=GND, gul=+12 V, grön=5 V UART idle hög, vit=5 V UART idle hög | uppmätt av Fredrik 2026-11-23 |
| Panel-MCU | OKÄNT | |

## Stiftning (fas 1)
| Stift | Färg | Funktion | Nivå | Verifierad |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |
| 4 | | | | |
| 5 | | | | |
| 6 | | | | |
| 7 | | | | |

## Fysiskt lager
- Typ (UART/RS485/enkeltråd/synkron): OKÄNT
- Baud / paritet / stoppbitar: OKÄNT
- Inverterad? OKÄNT
- Idle-nivå: OKÄNT

## Ramformat
- Startbyte(s): OKÄNT
- Längd/avslutare: OKÄNT
- Adress: OKÄNT
- Checksumma: OKÄNT (testa `tools/decode.py check`)
- Pollintervall box→panel: OKÄNT

## Kommandon (panel→box)
| Knapp | Ram (hex) | Anteckning |
|---|---|---|
| Power | | |
| TEMP+ | | |
| TEMP− | | |
| TIME+ | | |
| TIME− | | |
| Ljus | | |
| Musik / spela / nästa / volym | | |

## Status (box→panel)
| Fält | Byte/bit | Skalning | Exempel |
|---|---|---|---|
| Aktuell temp | | | |
| Mål temp | | | |
| Timer | | | |
| Värme på | | | |
| Ljus | | | |
| Fel (Er1–Er4) | | | |

## Referenser
- Manual: `docs/refs/C6_manual.txt`
- JCKZ-03 (annat kort, 9600 baud ASCII): https://community.home-assistant.io/t/integrating-supersauna-infraplus-sauna-or-other-jckz-03-controlled-sauna/1020432
- Costco ESPHome-relä (annat kort): https://www.awholenother.com/2026/02/12/remote-esphome-sauna-controller-update.html

## Uppmätt pinout, Control-kabeln (2026-11-23)

4-polig vit kontakt, kabel märkt "Control". Mätt med multimeter, panel ansluten och strömsatt, i vila.

| Färg | Funktion (trolig) | Spänning mot brun |
|------|-------------------|-------------------|
| Brun | GND | 0 V |
| Gul  | +12 V matning till panelen | +12 V |
| Grön | Data, UART-lina A (idle hög) | +5 V |
| Vit  | Data, UART-lina B (idle hög) | +5 V |

Kontroll: gul–grön = 7,2 V (12 − 4,8), stämmer.

Slutsats: två 5 V-UART-linor, en per riktning (vilken som är panel→box är ännu okänt). ESP32 tål bara 3,3 V → spänningsdelare (10 kΩ/20 kΩ) eller nivåskiftare på grön och vit. Gul får ALDRIG kopplas till ESP32. Brun → ESP32 GND.

Sniffer-koppling tills riktningen är känd: grön → GPIO16, vit → GPIO17 (via delare). Byt namn i `sniffer.yaml` när riktningen är fastställd.
