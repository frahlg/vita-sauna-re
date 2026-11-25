# Simulering och kontroller – vita-sauna-controller

Allt här körs om med:

```
python3 sim/run_sim.py          # ngspice 44 batch -> sim/out/, sim/plots/, sim/results.json
python3 scripts/check_netlist.py  # schema + PCB mot sim/expected_connections.csv -> sim/netlist_check.json
kicad-cli sch erc --severity-all vita-sauna-controller.kicad_sch
kicad-cli pcb drc --severity-all --schematic-parity vita-sauna-controller.kicad_pcb
```

## Sammanfattning

| Kontroll | Resultat |
|---|---|
| ngspice, 28 kontroller | **ALLA GODKÄNDA** |
| Nätlista mot handskriven tabell (243 pinnar, 47 nät, schema + PCB) | **GODKÄND** |
| ERC (alla nivåer) | 0 fel, 0 varningar |
| DRC (alla nivåer, inkl. schema-paritet) | 0 överträdelser, 0 oanslutna, 0 fotavtrycksfel |

## ngspice-resultat

| Kontroll | Värde | Gräns | Status |
|---|---|---|---|
| RX vit: hognivå vid ESP | 3.193 V | >= 2.475 och <= 3.60 V | GODKÄND |
| RX vit: lågnivå vid ESP | -0.000 V | <= 0.825 V | GODKÄND |
| RX vit: flanktid 10-90 % | 0.25 us | < 5.2 us | GODKÄND |
| RX vit: avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |
| RX gron: hognivå vid ESP | 3.193 V | >= 2.475 och <= 3.60 V | GODKÄND |
| RX gron: lågnivå vid ESP | 0.069 V | <= 0.825 V | GODKÄND |
| RX gron: flanktid 10-90 % | 0.25 us | < 5.2 us | GODKÄND |
| RX gron: avkodade byte | 00 00 1D 00 55 72 | 00 00 1D 00 55 72 | GODKÄND |
| RX: delare vid 5,25 V (statisk) | 3.375 V | <= 3.6 V | GODKÄND |
| TX: hognivå vid aggregatet | 5.000 V | >= 3.5 V | GODKÄND | (ASSUMPTION last)
| TX: lågnivå vid aggregatet | 0.090 V | <= 1.5 V | GODKÄND |
| TX: flanktid 10-90 % | 0.10 us | < 5.2 us | GODKÄND |
| TX: avkodade byte vid aggregatet | 41 0F 80 08 00 D8 | 41 0F 80 08 00 D8 | GODKÄND |
| F5: NC_A och NO_A aldrig slutna samtidigt | max overlapp 0 | 0 | GODKÄND |
| F4: 74AHCT-utgång av (OE# hög) när panelen är kopplad | min OE# 4.36 V när NC sluten | >= 2.0 V (VIH) | GODKÄND |
| F5: reset/oprogrammerad -> VIT_AGG följer panelen | max avvikelse 0.001 V | < 0.1 V | GODKÄND |
| F4: vilonivå VIT_AGG, ESP-läge utan sändning | min 5.000 V | > 3.5 V | GODKÄND |
| F4: ingen falsk startbit under omslaget 60-70 ms | min 4.962 V | > 3.5 V | GODKÄND |
| ESP-ram når aggregatet i ESP-läge | 41 0F 80 08 00 D8 | 41 0F 80 08 00 D8 | GODKÄND |
| F5: ESP hänger/reset (140 ms) -> tillbaka till panel | max avvikelse 0.001 V | < 0.1 V | GODKÄND |
| RELAY_FB: kontakt öppen -> hög | 3.00 V | 2.475..3.6 V | GODKÄND |
| RELAY_FB: kontakt sluten -> låg | 0.00 V | <= 0.825 V | GODKÄND |
| Relä: spolström i drag | 21.1 mA | >= 15.8 mA | GODKÄND |
| Relä: drainspik vid frånslag (frihjulsdiod) | 5.74 V | < 30 V | GODKÄND |
| Relä: Vgs i drag | 3.27 V | > 2.5 V (AO3400A Rds spec @2.5 V) | GODKÄND |
| Regulator: VIN max under 24 V-transient | 19.20 V | < 32 V (AP63205) | GODKÄND |
| Regulator: +5 V inom tolerans (12 V och 24 V) | 4.943..4.997 V | 4.75..5.25 V | GODKÄND | (medelvärdesmodell, ingen rippel)
| Regulator: +3V3 inom tolerans med 500 mA-toppar | 3.275..3.296 V | 3.0..3.6 V | GODKÄND |

Ström in vid 12 V (ESP + relä + IR + ljudtopp, medelvärde): 0.547 A. VIN klämd till 19.2 V; källa 1 Ohm antagen.

### Plottar

| Fil | Innehåll |
|---|---|
| `plots/rx_9600.png` | Panelens vita ram och den gröna ramen genom 10k/18k-delaren, 9600 8N1, med VIH/VIL |
| `plots/tx_9600.png` | GPIO17 -> 74AHCT1G125 -> 100R -> relä NO -> 2 m kabel -> aggregatingång |
| `plots/idle_failsafe.png` | F4/F5-förlopp: ESP i reset (panel direkt), relä drar, ESP sänder, ESP hänger (Hi-Z) -> tillbaka till panel |
| `plots/relay_changeover_zoom.png` | Omslaget: break-before-make, OE# och VIT_AGG under 0,3 ms överföringstid |
| `plots/relay_drive.png` | Spolström, drainspänning med frihjulsdiod, Vgs |
| `plots/power_12v_24v.png` | VIN, +5 V, +3V3 vid 12 V och 1 ms 24 V-transient, med 500 mA-toppar på 3V3 |

Kopior ligger i `/workspace/sauna/sim/`.

## Gränsvärden och källor

| Nyckel | Värde | Källa |
|---|---|---|
| `esp_vih` | 2.475 | ESP32-S3 VIH = 0.75 x VDD (datasheet, VDD 3.3 V) |
| `esp_vil` | 0.825 | ESP32-S3 VIL = 0.25 x VDD |
| `esp_vmax` | 3.6 | ESP32-S3 abs. max pin voltage VDD + 0.3 V |
| `agg_vih` | 3.5 | ASSUMPTION: aggregatet har 5 V CMOS-ingang, VIH = 0.7 x 5 V |
| `agg_vil` | 1.5 | ASSUMPTION: VIL = 0.3 x 5 V |
| `edge_frac` | 0.05 | 10-90 % flank < 5 % av bittiden |
| `v5_min` | 4.75 | +5 V -5 % (74AHCT VCC min 4.5 V, MAX98357A 2.5-5.5 V) |
| `v5_max` | 5.25 | +5 V +5 % |
| `v33_min` | 3.0 | ESP32-S3-WROOM-1 VDD min 3.0 V |
| `v33_max` | 3.6 | ESP32-S3-WROOM-1 VDD max 3.6 V |
| `vin_max` | 32.0 | AP63205 VIN max 32 V |
| `relay_on_ma` | 15.8 | G6K-2F-Y 5 V: must-operate 75 % av 5 V -> 15.8 mA genom 237 Ohm |
| `drain_max` | 30.0 | AO3400A VDS max 30 V |

## Modeller (sim/models.lib)

- AO3400A: nivå-1 MOSFET anpassad till databladets Vth (0,65–1,45 V) och Rds(on); inte tillverkarens modell.
- 1N4148W: standard-SPICE-modell. SS34/B5819W: ungefärlig Schottky (0,5 V vid 3 A). SMAJ15A: BV 17,6 V, RS 0,41 Ω räknat ur VC 24,4 V vid 16,4 A. PESD5V0S1BA: bara 35 pF mot GND.
- 74AHCT1G125: beteendemodell (tröskel 1,4 V, 50 Ω utgång, OE#-styrd Hi-Z), inte tillverkarens IBIS.
- G6K-2F-Y: spole 237 Ω + antagen induktans, två kontaktpar som spänningsstyrda brytare (100 mΩ); antagen överföringstid 0,3 ms där NC öppnar innan NO sluter (växlande kontakt, break-before-make).
- AP63205 och AMS1117: medelvärdesmodeller (styrd källa + utgångsimpedans + kondensatorer). Ingen switchrippel, ingen loopstabilitet.

## Antaganden (ej verifierade mot riktig hårdvara)

- Panelens drivning på vit linje: 5 V push-pull med 220 Ω källimpedans; 2 m kabel 200 pF.
- Aggregatets ingång: 10k pull-up till 5 V, 20 pF, VIH 3,5 V / VIL 1,5 V (5 V CMOS). Den verkliga ingången är inte uppmätt.
- Reläspolens induktans 100 mH och operate-tid 1,5 ms (databladet: max 3 ms).
- 24 V-transienten är 1 ms från en källa med 1 Ω. En **varaktig** 24 V-matning tål inte SMAJ15A; en högre TVS skulle släppa igenom mer än AP63205:s 32 V.
- Panelkabelns 12 V-kapacitet är okänd. Ljudtoppar ger ~0,5 A vid 12 V; J3 (12V AUX) kan mata separat.

## Nätlistkontroll

`sim/expected_connections.csv` är skriven för hand ur databladens pinout och blockschemat och importerar inte `scripts/design.py`. `scripts/check_netlist.py` jämför den i båda riktningarna med nätlistan som `kicad-cli` exporterar ur schemat och med paddarnas nät i PCB:n (oanslutna pinnar = `NC`). Ett avsiktligt fel (K1.4 -> TX_DRV) fångades vid ett negativt test. Dessutom kontrolleras säkerhetsinvarianter:

- panel and TX never share a node: OK
- aggregate white is relay COM A: OK
- NC contact goes to panel white: OK
- buffer OE# pulled up to 5V: OK
- OE# only pulled low by contact B NO: OK
- relay gate pulled down: OK
- flyback across coil: OK
- green line straight through: OK

## Vad simuleringen inte täcker

- En ESP som hänger med GPIO4 kvar hög: hårdvaran släpper inte reläet själv. Det skyddet bygger på ESP:ns watchdog (reset -> pinnar Hi-Z -> R13 drar gaten låg -> reläet släpper). Ingen extern hårdvaruwatchdog finns.
- EMI, termik, kontaktstuds och reläets mekaniska livslängd.
- RF: antennens prestanda i caset.
- Ljudkvalitet och MAX98357A:s klass D-utgång (bara SD_MODE-nivån är räknad: 680k -> 0,42 V, över tröskeln för (L+R)/2).
