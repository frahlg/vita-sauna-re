# PROTOCOL – mall (fyll i med mätningar; skriv "OKÄNT" tills verifierat)

## Hårdvara
| Fält | Värde | Källa/verifierat? |
|---|---|---|
| Box | Ser No 119832, klistermärke A2YFX50711243 | foto (beskrivning) |
| PCB-kod på sidoetikett | OKÄNT (läsning "PCB04A S810? SJK 20A" ej säker) | foto |
| Panelkontakt | vit JST, antal stift: ? pitch: ? | |
| Panelkabelns ledare | gul/grön/vit + ? | |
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
