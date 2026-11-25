# SIM – vita-sauna-dongle, steg 3 (ngspice 44)

Genererad av `python3 sim/run_sim.py` (kör från `hardware/dongle/`). Rådata: `sim/out/`, resultat: `sim/results.json`, plottar: `sim/plots/` (kopior: `/workspace/sauna/sim/dongle-*.png`). **Ingenting är provat på hårdvara.** Allt som inte är ett databladsvärde är märkt ANTAGET.

## Sammanfattning

- Kontroller (godkänd/fallerad): **115**, varav **14 FALLERADE**. Dessutom 32 INFO-rader (värden utan gräns, och förslag).
- Komponentvärden läses ur `scripts/design.py` och jämförs med en hårdkodad kopia i skriptet (kontroll 0).
- Fallerade:
  - [1 RX] V4 vit open-collector, R2 10k monterad, ESP-läge: hög nivå vid ESP: 2.368 V (topp 2.368) (gräns ≥ 2.475 och ≤ 3.60 V)
  - [1 RX] V4 vit open-collector, R2 10k monterad, ESP-läge: avkodade byte: ?? ?? ?? ?? ?? ?? (gräns 41 0F 00 08 00 58)
  - [1 RX] V5 vit open-collector, 10k upp i panelen, R2 ej monterad: hög nivå vid ESP: 2.368 V (topp 2.368) (gräns ≥ 2.475 och ≤ 3.60 V)
  - [1 RX] V5 vit open-collector, 10k upp i panelen, R2 ej monterad: avkodade byte: ?? ?? ?? ?? ?? ?? (gräns 41 0F 00 08 00 58)
  - [1 RX] V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): flanktid 10–90 %: 6.50 µs (gräns < 5.2 µs)
  - [1 RX] G3 grön open-collector, 10k upp i panelingången: hög nivå vid ESP: 2.368 V (topp 2.368) (gräns ≥ 2.475 och ≤ 3.60 V)
  - [1 RX] G3 grön open-collector, 10k upp i panelingången: flanktid 10–90 %: 7.12 µs (gräns < 5.2 µs)
  - [1 RX] G3 grön open-collector, 10k upp i panelingången: avkodade byte: ?? ?? ?? ?? ?? ?? (gräns 00 00 1D 00 55 72)
  - [3c Omslag] 12 V-bortfall i ESP-läge: VIT_AGG hög från bortfall till NC_A sluten (140–150.21 ms): min 0.077 V (gräns > 3,5 V)
  - [5b Kraft] 24 V steg (varaktigt), källa 1.0 Ω: SMAJ15A leder inte varaktigt: 3.51 A, 67.4 W i TVS; ingång 3.54 A (gräns ≈ 0 (24 V > VRWM 15 V))
  - [5b Kraft] 24 V steg (varaktigt), källa 0.3 Ω: SMAJ15A leder inte varaktigt: 6.12 A, 124.0 W i TVS; ingång 6.15 A (gräns ≈ 0 (24 V > VRWM 15 V))
  - [6 ESD] 8 kV på VIT_AGG i ESP-läge: ström in i 74AHCT-utgången: 139 mA topp (> 20 mA i 400 ns), 23.69 nC (gräns ≤ 20 mA (IOK abs max, TI))
  - [6 Surge] 8/20 µs 100 A in i VIN: VIN max: 45.0 V (TVS 68 A, 49 mJ) (gräns ≤ 40 V (AP63205 abs max 400 ms))
  - [7 Tolerans] OC + R2: hög nivå vid +5V 4,95 V och R ±1 % värsta: 2.320 V (gräns ≥ 2.512 V)

## Analys av fallerade kontroller

### A. Open-collector: R2-optionen och delarna 10k/18k räcker inte (DESIGNBRIST)

Orsak: en 10 kΩ upp-pull (R2 på dongeln, eller panelens egen) mot delaren R3+R4 = 28 kΩ ger högnivån 5·28/38 = 3,68 V på linjen och 3,68·18/28 = 2,37 V på GPIO5, under VIH = 0,75·3,3 = 2,475 V (ESP32-C3 v2.5 tabell 5-4). Samma för grön (G3) som inte ens har en R2-option. Avkodaren ger därför `??` (samplen hamnar mellan VIL och VIH). Med push-pull (V1–V3, G1–G2) är allt godkänt.

Föreslagen ändring i `scripts/design.py` (båda RX-delarna, samma kvot ≈ 0,64):

```python
r("R3", "22k", "R22K", "VIT_PANEL", "RX_W_3V3", group=G)
r("R4", "39k", "R39K", "RX_W_3V3", "GND", group=G)
r("R5", "22k", "R22K", "GRON", "RX_G_3V3", group=G)
r("R6", "39k", "R39K", "RX_G_3V3", "GND", group=G)
# och i L: R39K=("<LCSC för 0603WAF3902T5E, ej kontrollerat>", "0603WAF3902T5E")
```

Förslagskörningarna (INFO-rader '1 RX förslag' och '7 Tolerans förslag'): V4f (open-collector + R2) 2.746 / 0.016 V, 4.32 µs, 41 0F 00 08 00 58; G3f (grön open-collector) 2.746 / 0.016 V, 8.29 µs, 00 00 1D 00 55 72; push-pull V1f 3.185 / 0.000 V, 0.33 µs, 41 0F 00 08 00 58. Toleranshörnen (R ±1 %, källa 4,75/5,25 V, VDD ±1,5 %) ligger inom gränserna. Notera: grön låg nivå med GPIO6:s interna pull-up (45k, aktiv vid reset) blir 0,79 V mot VIL 0,81 V, liten marginal; slå av pull-up i firmware (ESPHome `rx_pin: {number: GPIO6, mode: {input: true, pullup: false}}`). Sidovinst: hälften så stor ström vid ESD och vid baklängesmatning. `expected_connections.csv` påverkas inte (bara värden). R2 kan stå kvar 10k DNP.

### B. Flanktid med open-collector + 10 kΩ + 2×2 m kabel (inte en dongelbrist)

V6 (6.50 µs) och G3 (7.12 µs) överskrider projektgränsen 5 % av bittiden. Orsaken är den ANTAGNA externa kretsen: 10 kΩ upp-pull som laddar 200–400 pF kabel (τ ≈ 2–4 µs). Dongelns delare ändrar det nästan inte. Gränsen är en tumregel: UART:en samplar mitt i biten (52 µs), och avkodningen lyckas när nivåerna räcker (V6 och G3f avkodar rätt). Ingen ändring föreslås. Om panelen visar sig vara open-collector: montera R2 (snabbare upp-pull).

### C. 12 V försvinner medan reläet är draget: aggregatet ser låg nivå i ~2.9 ms

Orsak: 74AHCT1G125 driver VIT_AGG med sin VCC = +5V. När 12 V försvinner sjunker +5V (efter ~6 ms) under 3,5 V innan spolströmmen har fallit under släppnivån, så aggregatet ser en låg nivå (UART-break) 145.97–148.92 ms. Därefter sluter NC_A och panelen når aggregatet igen (kontroll 3d godkänd). Bypassen fungerar alltså, men övergången är inte 'tyst'. När händer det? Panelen matas från samma 12 V genom dongeln rakt igenom J1–J2 (inte via F1), så om aggregatet stänger av sin 12 V är alla strömlösa och glappet saknar betydelse. Det syns bara om dongelns egen matning bryts (F1 löser, fel på kortet) medan aggregat och panel är igång. En break utan giltig ram (fel stoppbit, fel checksumma) bör förkastas av aggregatet, men det är inte verifierat. Ingen enkel komponentändring löser det (reläet håller ned till 10 % spolspänning). Ändring föreslås inte; dokumentera som risk. Möjlig förbättring om det behövs: en spänningsvakt på VIN som drar RELAY_G låg vid VIN < ~9 V (t.ex. en extra NMOS + delare), inte simulerad.

### D. Varaktig 24 V: SMAJ15A leder flera ampere (DESIGNBRIST mot BRIEF om 24 V kan förekomma)

Orsak: SMAJ15A har VRWM 15 V och VBR 16,7–18,5 V. Vid 24 V från 0,3–1 Ω leder den 6.12 A, 124.0 W i TVS; ingång 6.15 A / 3.51 A, 67.4 W i TVS; ingång 3.54 A. En 1 ms-puls klarar den (energi långt under 0,58 J), men varaktigt måste PTC:n lösa (1,95 A trip, tid okänd) innan TVS:en förstörs, och TVS:er går typiskt sönder som kortslutning. BRIEF kräver att ingången tål ≥ 30 V varaktigt enligt datablad: AP63205 gör det (32 V), TVS:en inte.

Föreslagen ändring i `scripts/design.py`: `SMAJ15A=("<LCSC för SMAJ24A, ej kontrollerat>", "SMAJ24A")` och `part("D2", "D_TVS", "SMAJ24A", ...)`. Förslagskörningen (modell ANTAGET: VBR 26,7–29,5 V, VC 38,9 V @ 10,3 A ur Littelfuse-tabellen, ej omläst) ger 23.73 V / 0.0 mA. Nackdel: VC 38,9 V vid full puls ligger över AP63205:s 35 V DC (under 40 V/400 ms). Om 24 V aldrig kan förekomma i aggregatet: behåll SMAJ15A och stryk kravet.

### E. ESD på VIT_AGG i ESP-läge: ström in i 74AHCT:s klämdiod

Orsak: efter D5 (klämmer ~20 V vid 30 A) går strömmen via NO_A och R1 = 100 Ω in i 74AHCT:s utgångsdiod till +5V: 139 mA topp (> 20 mA i 400 ns), 23.69 nC. TI anger IOK ±20 mA abs max utan pulslängd, så det är en risk och inte ett säkert fel. Föreslagen ändring i `scripts/design.py`: `r("R1", "1k", "R1K", "TX_5V", "TX_DRV", group=G)` (R1K finns redan i BOM). Förslagskörningar: ESD 30.9 mA topp / 14.7 mA topp; TX med 1k vid VCC 4,75 V och 87 Ω: 4.77/0.57 V, 0.48 µs, 41 0F 80 08 00 D8, 4.5 mA. Med 1k blir låg nivå vid aggregatet 5·1,09/(8,25+1,09) ≈ 0,6 V med ANTAGEN 10k upp-pull; är aggregatets upp-pull starkare än ~3 kΩ blir låg nivå för hög. 470 Ω är kompromissen (5.00/0.26 V, 0.23 µs, 41 0F 80 08 00 D8, 10.8 mA).

### F. Surge 100 A 8/20 µs rakt in i VIN

45.0 V (TVS 68 A, 49 mJ). Orsak: SMAJ15A-modellens RS (anpassad till VC 24,4 V @ 16,4 A, 10/1000 µs) ger hög klämspänning vid 100 A, och 100 A ligger troligen över vad en 400 W SMA-TVS klarar (8/20-värde saknas i underlaget). 100 A 8/20 är en IEC 61000-4-5-nivå för långa ledningar; dongeln sitter på en intern 2 m-kabel. Ingen ändring rekommenderas utan krav. Om nivån krävs: D2 → SMCJ15A (1500 W, VC 24,4 V @ 61,5 A i standardtabellen, ej omläst; SMC-kapsel, större).

## Resultat

| Modul | Kontroll | Värde | Gräns | Status | Not |
|---|---|---|---|---|---|
| 0 design | Simuleringens värden/nät/MPN = scripts/design.py | 45 poster, 0 avvikelser | 0 avvikelser | GODKÄND |  |
| 6 ESD | PESD-modell: VCL @ 1 A / 12 A | 10.00 / 14.00 V | 10 / 14 V (datablad max) | GODKÄND |  |
| 6 ESD | PESD-modell: VBR @ 1 mA inom datablad | 9.29 V | 5,5–9,5 V | GODKÄND |  |
| 5 Kraft | SMAJ15A-modell: VC @ 16,4 A / VBR @ 1 mA | 24.40 V / 17.61 V | 24,4 V max / 16,7–18,5 V | GODKÄND |  |
| 1 RX | V1 vit push-pull, ESP-läge, ingen upp-pull: hög nivå vid ESP | 3.189 V (topp 3.189) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | V1 vit push-pull, ESP-läge, ingen upp-pull: låg nivå vid ESP | -0.000 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V1 vit push-pull, ESP-läge, ingen upp-pull: flanktid 10–90 % | 0.19 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | V1 vit push-pull, ESP-läge, ingen upp-pull: avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 1 RX | V2 vit push-pull, bypass: + R11, D5, kabel, aggregat 10k upp: hög nivå vid ESP | 3.190 V (topp 3.190) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | V2 vit push-pull, bypass: + R11, D5, kabel, aggregat 10k upp: låg nivå vid ESP | 0.148 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V2 vit push-pull, bypass: + R11, D5, kabel, aggregat 10k upp: flanktid 10–90 % | 0.27 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | V2 vit push-pull, bypass: + R11, D5, kabel, aggregat 10k upp: avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 1 RX | V3 vit push-pull, ESP-läge, 10k upp-pull i panelen: hög nivå vid ESP | 3.190 V (topp 3.190) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | V3 vit push-pull, ESP-läge, 10k upp-pull i panelen: låg nivå vid ESP | 0.069 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V3 vit push-pull, ESP-läge, 10k upp-pull i panelen: flanktid 10–90 % | 0.19 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | V3 vit push-pull, ESP-läge, 10k upp-pull i panelen: avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 1 RX | V4 vit open-collector, R2 10k monterad, ESP-läge: hög nivå vid ESP | 2.368 V (topp 2.368) | ≥ 2.475 och ≤ 3.60 V | FALLERAD |  |
| 1 RX | V4 vit open-collector, R2 10k monterad, ESP-läge: låg nivå vid ESP | 0.016 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V4 vit open-collector, R2 10k monterad, ESP-läge: flanktid 10–90 % | 3.71 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | V4 vit open-collector, R2 10k monterad, ESP-läge: avkodade byte | ?? ?? ?? ?? ?? ?? | 41 0F 00 08 00 58 | FALLERAD |  |
| 1 RX | V5 vit open-collector, 10k upp i panelen, R2 ej monterad: hög nivå vid ESP | 2.368 V (topp 2.368) | ≥ 2.475 och ≤ 3.60 V | FALLERAD |  |
| 1 RX | V5 vit open-collector, 10k upp i panelen, R2 ej monterad: låg nivå vid ESP | 0.016 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V5 vit open-collector, 10k upp i panelen, R2 ej monterad: flanktid 10–90 % | 3.70 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | V5 vit open-collector, 10k upp i panelen, R2 ej monterad: avkodade byte | ?? ?? ?? ?? ?? ?? | 41 0F 00 08 00 58 | FALLERAD |  |
| 1 RX | V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): hög nivå vid ESP | 2.483 V (topp 2.483) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): låg nivå vid ESP | 0.010 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): flanktid 10–90 % | 6.50 µs | < 5.2 µs | FALLERAD |  |
| 1 RX | V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 1 RX | G1 grön push-pull, 10k upp i panelingången: hög nivå vid ESP | 3.190 V (topp 3.190) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | G1 grön push-pull, 10k upp i panelingången: låg nivå vid ESP | 0.069 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | G1 grön push-pull, 10k upp i panelingången: flanktid 10–90 % | 0.26 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | G1 grön push-pull, 10k upp i panelingången: avkodade byte | 00 00 1D 00 55 72 | 00 00 1D 00 55 72 | GODKÄND |  |
| 1 RX | G2 grön push-pull, panelingång utan upp-pull: hög nivå vid ESP | 3.189 V (topp 3.189) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | G2 grön push-pull, panelingång utan upp-pull: låg nivå vid ESP | -0.000 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | G2 grön push-pull, panelingång utan upp-pull: flanktid 10–90 % | 0.27 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | G2 grön push-pull, panelingång utan upp-pull: avkodade byte | 00 00 1D 00 55 72 | 00 00 1D 00 55 72 | GODKÄND |  |
| 1 RX | G3 grön open-collector, 10k upp i panelingången: hög nivå vid ESP | 2.368 V (topp 2.368) | ≥ 2.475 och ≤ 3.60 V | FALLERAD |  |
| 1 RX | G3 grön open-collector, 10k upp i panelingången: låg nivå vid ESP | 0.008 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | G3 grön open-collector, 10k upp i panelingången: flanktid 10–90 % | 7.12 µs | < 5.2 µs | FALLERAD |  |
| 1 RX | G3 grön open-collector, 10k upp i panelingången: avkodade byte | ?? ?? ?? ?? ?? ?? | 00 00 1D 00 55 72 | FALLERAD |  |
| 1 RX förslag | V4f FÖRSLAG 22k/39k: vit open-collector, R2 10k monterad: hög/låg/flank/byte | 2.746 / 0.016 V, 4.32 µs, 41 0F 00 08 00 58 | – | INFO | jämför VIH 2,475 V, VIL 0,825 V, 5,2 µs |
| 1 RX förslag | V5f FÖRSLAG 22k/39k: vit open-collector, 10k upp i panelen: hög/låg/flank/byte | 2.746 / 0.016 V, 4.32 µs, 41 0F 00 08 00 58 | – | INFO | jämför VIH 2,475 V, VIL 0,825 V, 5,2 µs |
| 1 RX förslag | V1f FÖRSLAG 22k/39k: vit push-pull, ESP-läge: hög/låg/flank/byte | 3.185 / 0.000 V, 0.33 µs, 41 0F 00 08 00 58 | – | INFO | jämför VIH 2,475 V, VIL 0,825 V, 5,2 µs |
| 1 RX förslag | G3f FÖRSLAG 22k/39k: grön open-collector, 10k upp i panelingången: hög/låg/flank/byte | 2.746 / 0.016 V, 8.29 µs, 00 00 1D 00 55 72 | – | INFO | jämför VIH 2,475 V, VIL 0,825 V, 5,2 µs |
| 2 TX | T1 VCC 5,0 V, Rut 50 Ω (typ): hög nivå vid aggregatet | 5.000 V | ≥ 3,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T1 VCC 5,0 V, Rut 50 Ω (typ): låg nivå vid aggregatet | -0.097 V | ≤ 1,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T1 VCC 5,0 V, Rut 50 Ω (typ): flanktid 10–90 % | 0.08 µs | < 5,2 µs | GODKÄND |  |
| 2 TX | T1 VCC 5,0 V, Rut 50 Ω (typ): avkodad ram vid aggregatet | 41 0F 80 08 00 D8 | 41 0F 80 08 00 D8 | GODKÄND |  |
| 2 TX | T1 VCC 5,0 V, Rut 50 Ω (typ): toppström 74AHCT-utgång | 34.2 mA (> 25 mA i 3 ns per flank) | – | INFO | IO ±25 mA är kontinuerlig abs max (TI); laddning av 200 pF kabel. Medelström ≪ 25 mA. |
| 2 TX | T2 VCC 4,75 V, Rut 87 Ω (värsta VOH): hög nivå vid aggregatet | 4.755 V | ≥ 3,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T2 VCC 4,75 V, Rut 87 Ω (värsta VOH): låg nivå vid aggregatet | -0.004 V | ≤ 1,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T2 VCC 4,75 V, Rut 87 Ω (värsta VOH): flanktid 10–90 % | 0.08 µs | < 5,2 µs | GODKÄND |  |
| 2 TX | T2 VCC 4,75 V, Rut 87 Ω (värsta VOH): avkodad ram vid aggregatet | 41 0F 80 08 00 D8 | 41 0F 80 08 00 D8 | GODKÄND |  |
| 2 TX | T2 VCC 4,75 V, Rut 87 Ω (värsta VOH): toppström 74AHCT-utgång | 26.1 mA (> 25 mA i 0 ns per flank) | – | INFO | IO ±25 mA är kontinuerlig abs max (TI); laddning av 200 pF kabel. Medelström ≪ 25 mA. |
| 2 TX | T3 VCC 5,25 V, Rut 25 Ω (stark, toppström): hög nivå vid aggregatet | 5.247 V | ≥ 3,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T3 VCC 5,25 V, Rut 25 Ω (stark, toppström): låg nivå vid aggregatet | -0.234 V | ≤ 1,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T3 VCC 5,25 V, Rut 25 Ω (stark, toppström): flanktid 10–90 % | 0.08 µs | < 5,2 µs | GODKÄND |  |
| 2 TX | T3 VCC 5,25 V, Rut 25 Ω (stark, toppström): avkodad ram vid aggregatet | 41 0F 80 08 00 D8 | 41 0F 80 08 00 D8 | GODKÄND |  |
| 2 TX | T3 VCC 5,25 V, Rut 25 Ω (stark, toppström): toppström 74AHCT-utgång | 43.6 mA (> 25 mA i 5 ns per flank) | – | INFO | IO ±25 mA är kontinuerlig abs max (TI); laddning av 200 pF kabel. Medelström ≪ 25 mA. |
| 2 TX förslag | FÖRSLAG R1 = 470 Ω, VCC 5,0 V, Rut 25 Ω: nivåer/flank/ram/toppström | 5.00/0.26 V, 0.23 µs, 41 0F 80 08 00 D8, 10.8 mA | – | INFO |  |
| 2 TX förslag | FÖRSLAG R1 = 1 kΩ, VCC 4,75 V, Rut 87 Ω: nivåer/flank/ram/toppström | 4.77/0.57 V, 0.48 µs, 41 0F 80 08 00 D8, 4.5 mA | – | INFO |  |
| 3 Vila | Tvåpass-konsistens: spolström < 10 % efter 12 V-bortfall | 148.412 / 148.412 ms | skillnad < 50 µs | GODKÄND |  |
| 3a Vila | Reset/relä släppt: VIT_AGG följer VIT_PANEL 0–57.7 ms | max 0.0015 V | < 0,1 V | GODKÄND |  |
| 3a Vila | Paneluppstart (panel driver låg 0–5 ms) syns låg vid aggregatet | max 0.129 V | ≤ 1,5 V | GODKÄND |  |
| 3a Vila | Panelramar avkodade vid aggregatingången i bypass (3 ramar) | 41 0F 00 08 00 58 ×3 | 41 0F 00 08 00 58 | GODKÄND |  |
| 3b Vila | ESP-läge utan sändning: VIT_AGG hög | min 4.998 V | > 3,5 V | GODKÄND |  |
| 3b Vila | ESP-ram 41 0F 80 08 00 D8 når aggregatet i ESP-läge | 41 0F 80 08 00 D8 | 41 0F 80 08 00 D8 | GODKÄND |  |
| 3b Vila | ESP tar emot panelramen i ESP-läge | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 3c Omslag | NC_A och NO_A aldrig slutna samtidigt (även med studs) | överlapp 0 | 0 | GODKÄND |  |
| 3c Omslag | 74AHCT av (OE# ≥ 2,0 V) när NC_A är sluten och +5V finns | min OE# 3.93 V | ≥ 2,0 V (VIH 74AHCT) | GODKÄND |  |
| 3c Omslag | Relädrag (57.5–59.0 ms, studs 0,5 ms): ingen falsk startbit | min 4.962 V | > 3,5 V | GODKÄND |  |
| 3c Omslag | 12 V-bortfall i ESP-läge: VIT_AGG hög från bortfall till NC_A sluten (140–150.21 ms) | min 0.077 V | > 3,5 V | FALLERAD | 74AHCT följer +5V nedåt innan reläet släpper |
| 3c Omslag | Låg nivå vid aggregatet efter 12 V-bortfall i ESP-läge | 145.97–148.92 ms (2.95 ms lång); +5V < 3,5 V från 145.94 ms | – | INFO | 74AHCT:s höga nivå = VCC = +5V som sjunker medan reläet fortfarande håller (NO_A sluten) |
| 3c Omslag | +5V när NO_A öppnar vid strömbortfall | 1.10 V | – | INFO | R11 47k håller ingen nivå om +5V är borta; aggregatets egen upp-pull (ANTAGET 10k) gör det |
| 3d Bortfall | 12 V bort, ESP hänger med GPIO3 hög: VIT_AGG följer VIT_PANEL igen | max 0.0015 V | < 0,1 V | GODKÄND | släpp 8.91 ms efter bortfallet |
| 3d Bortfall | Panelramar efter släpp avkodade vid aggregatet (2 ramar) | 41 0F 00 08 00 58 ×2 | 41 0F 00 08 00 58 | GODKÄND |  |
| 3d Bortfall | Relä släpper inom 100 ms efter 12 V-bortfall | 8.91 ms | < 100 ms (ANTAGET krav) | GODKÄND |  |
| 3 Vila | RELAY_FB med kontakt B öppen (hög) | 3.00 V | 2,475–3,6 V | GODKÄND |  |
| 3 Vila | RELAY_FB med kontakt B sluten (låg) | 0.000 V | ≤ 0,825 V | GODKÄND |  |
| 3d Bortfall | Spökspänning +3V3 / +5V efter bortfall (ESP som resistiv last) | 0.03 / 0.40 V | – | INFO | se DC-svepet för andra laster |
| 3d Spök | Strömlös: reläspänning kan inte nå must-release (relä kan inte dra) | max 0.122 V över spolen | < 0,5 V (10 %, säkert släppt) | GODKÄND |  |
| 3d Spök | Strömlös: VIT_AGG hög trots baklängesmatning | min 4.892 V | > 3,5 V | GODKÄND |  |
| 3d Spök | Strömlös: extra ström ur panelens vita utgång | max 0.490 mA | – | INFO | via R3 + R11 + aggregatets 10k |
| 3d Spök | Strömlös: +3V3 ≤ 3,6 V även om ESP drar ~0 (1 MΩ) | 2.42 V (35 Ω-last: 0.03 V) | ≤ 3,6 V | GODKÄND | spökmatningen ger högst ~0.77 mA |
| 4 Relä | Spolspänning i drag vid 4,75 V, 261 Ω, GPIO 2,64 V | 4.748 V (18.2 mA) | ≥ 4,0 V (80 % must-operate) | GODKÄND |  |
| 4 Relä | Spolström når must-operate före 3 ms (20–100 mH) | max 0.71 ms | < 3 ms (operate max, inkl. mekanik) | GODKÄND | elektrisk del; mekaniken ligger ovanpå (ANTAGET ryms i 3 ms) |
| 4 Relä | Drainspik vid frånslag (1N4148W frihjul) | 5.99 V | < 30 V | GODKÄND |  |
| 4 Relä | VGS i drag med GPIO VOH min (0,8 × 3,3 = 2,64 V) | 2.61 V | ≥ 2,5 V | GODKÄND |  |
| 4 Relä | Spolström vid 4,75 V (237 Ω / 261 Ω) | 20.0 / 18.2 mA | – | INFO | Omron: 21,1 mA vid 5 V, ±10 % |
| 4 Relä | Tid tills spolströmmen < 10 % efter frånslag (20/50/100 mH) | 0.13 / 0.33 / 0.67 ms | – | INFO | frihjulsdioden förlänger släppet; ingår inte i Omrons 3 ms (mätt utan diod, ej verifierat) |
| 5a Kraft | Hot-plug 12 V, C12 ESR 0.5 Ω: VIN max | 11.77 V (överslag -2 %) | < 32 V | GODKÄND |  |
| 5a Kraft | Hot-plug 12 V, C12 ESR 1.0 Ω: VIN max | 11.76 V (överslag -2 %) | < 32 V | GODKÄND |  |
| 5a Kraft | Hot-plug 12 V, C12 ESR 2.0 Ω: VIN max | 11.90 V (överslag -1 %) | < 32 V | GODKÄND |  |
| 5a Kraft | Hot-plug 12 V UTAN C12 (bara MLCC): VIN max | 15.60 V | – | INFO | visar vad elektrolyten tillför |
| 5a Kraft | Hot-plug 12 V, källa+kabel bara 0,05 Ω (ANTAGET värsta), C12 ESR 2 Ω: VIN max | 15.43 V | < 32 V | GODKÄND |  |
| 5a Kraft | Uppstart: +5V maxvärde | 4.998 V | ≤ 5,25 V | GODKÄND |  |
| 5a Kraft | Uppstart: +3V3 maxvärde | 3.298 V | ≤ 3,6 V | GODKÄND |  |
| 5a Kraft | Uppstart: tid till +5V ≥ 4,75 V / +3V3 ≥ 3,0 V | 3.80 / 2.71 ms | < 10 ms (soft-start 4 ms) | GODKÄND |  |
| 5a Kraft | Uppstart: +3V3 stiger monotont (ingen foldback-låsning) | monoton | monoton | GODKÄND |  |
| 5a Kraft | Hot-plug: toppström från källan | 13.14 A | – | INFO | laddar C1/C12 genom 2 µH + 0,3 Ω + PTC |
| 5b Kraft | 24 V 1 ms, källa 1.0 Ω: VIN max | 19.21 V | < 32 V | GODKÄND |  |
| 5b Kraft | 24 V 1 ms, källa 1.0 Ω: +5V/+3V3 inom gräns under och efter | 4.998–4.998 / 3.298–3.298 V | 4,75–5,25 / 3,0–3,6 V | GODKÄND |  |
| 5b Kraft | 24 V 1 ms, källa 1.0 Ω: TVS toppström / energi | 3.51 A / 63 mJ | – | INFO | SMAJ15A 400 W @ 10/1000 µs ≈ 0,58 J (400 W × 1,44 ms, ANTAGET ekvivalens) |
| 5b Kraft | 24 V steg (varaktigt), källa 1.0 Ω: VIN max | 19.21 V | < 32 V | GODKÄND |  |
| 5b Kraft | 24 V steg (varaktigt), källa 1.0 Ω: +5V/+3V3 inom gräns under och efter | 4.998–4.998 / 3.298–3.298 V | 4,75–5,25 / 3,0–3,6 V | GODKÄND |  |
| 5b Kraft | 24 V steg (varaktigt), källa 1.0 Ω: SMAJ15A leder inte varaktigt | 3.51 A, 67.4 W i TVS; ingång 3.54 A | ≈ 0 (24 V > VRWM 15 V) | FALLERAD | PTC 1812L110 löser vid 1,95 A (tid okänd); TVS:en tål inte 67 W i sekunder |
| 5b Kraft | 24 V 1 ms, källa 0.3 Ω: VIN max | 20.27 V | < 32 V | GODKÄND |  |
| 5b Kraft | 24 V 1 ms, källa 0.3 Ω: +5V/+3V3 inom gräns under och efter | 4.998–4.998 / 3.298–3.298 V | 4,75–5,25 / 3,0–3,6 V | GODKÄND |  |
| 5b Kraft | 24 V 1 ms, källa 0.3 Ω: TVS toppström / energi | 6.12 A / 121 mJ | – | INFO | SMAJ15A 400 W @ 10/1000 µs ≈ 0,58 J (400 W × 1,44 ms, ANTAGET ekvivalens) |
| 5b Kraft | 24 V steg (varaktigt), källa 0.3 Ω: VIN max | 20.27 V | < 32 V | GODKÄND |  |
| 5b Kraft | 24 V steg (varaktigt), källa 0.3 Ω: +5V/+3V3 inom gräns under och efter | 4.998–4.998 / 3.298–3.298 V | 4,75–5,25 / 3,0–3,6 V | GODKÄND |  |
| 5b Kraft | 24 V steg (varaktigt), källa 0.3 Ω: SMAJ15A leder inte varaktigt | 6.12 A, 124.0 W i TVS; ingång 6.15 A | ≈ 0 (24 V > VRWM 15 V) | FALLERAD | PTC 1812L110 löser vid 1,95 A (tid okänd); TVS:en tål inte 124 W i sekunder |
| 5b förslag | FÖRSLAG D2 = SMAJ24A: 12→24 V steg 0,3 Ω: VIN max / TVS-ström varaktigt | 23.73 V / 0.0 mA | – | INFO | modell ANTAGET (Littelfuse-tabell ej omläst) |
| 5b förslag | Hot-plug 24 V, 0,3 Ω: VIN max SMAJ15A / SMAJ24A | 20.70 / 23.78 V | – | INFO | AP63205 abs max 35 V DC / 40 V 400 ms |
| 5c Kraft | Wi-Fi 80→500 mA, 12.0 V: +3V3 | 3.290–3.298 V | 3,0–3,6 V | GODKÄND | medelvärdesmodell: ingen loop/rippel |
| 5c Kraft | Wi-Fi 80→500 mA, 12.0 V: +5V | 4.990–4.998 V | 4,75–5,25 V | GODKÄND |  |
| 5d Kraft | PTC-spänningsfall vid 500 mA-topp (R1max 0,2 Ω) | 53 mV vid 0.265 A in | – | INFO | PTC 1812L110/33MR: Rmin 60 mΩ, R1max 200 mΩ (JLC) |
| 5d Kraft | PTC + SS34 fall vid topplast, 12 V | 388 mV | < 1 V (ANTAGET marginal) | GODKÄND |  |
| 5d Kraft | Ingångsström vid topplast < PTC hållström | 0.265 A | < 1,1 A (hold, JLC) | GODKÄND |  |
| 5c Kraft | Wi-Fi 80→500 mA, 10.8 V: +3V3 | 3.290–3.298 V | 3,0–3,6 V | GODKÄND | medelvärdesmodell: ingen loop/rippel |
| 5c Kraft | Wi-Fi 80→500 mA, 10.8 V: +5V | 4.990–4.998 V | 4,75–5,25 V | GODKÄND |  |
| 5c Kraft | Wi-Fi 80→500 mA, 13.2 V: +3V3 | 3.290–3.298 V | 3,0–3,6 V | GODKÄND | medelvärdesmodell: ingen loop/rippel |
| 5c Kraft | Wi-Fi 80→500 mA, 13.2 V: +5V | 4.990–4.998 V | 4,75–5,25 V | GODKÄND |  |
| 5d Kraft | VIN vid 10,8 V källa och topplast | 10.31 V | > 5,5 V (ANTAGET för 5 V ut) | GODKÄND |  |
| 5 Handräkning | Rippelström i C12 vid 1,1 MHz (handräkning) | 17.7 mA rms | < 50 mA (JLC: 50 mA @ 120 Hz, lägsta frekvensen = strängast) | GODKÄND |  |
| 5 Handräkning | Ingångsrippel på VIN (C1 5 µF eff., handräkning) | 23.8 mV p-p | – | INFO | ΔV ≈ Io·D(1−D)/(f·C); ESR i C1 ≈ 5 mΩ ANTAGET ger < 3 mV till |
| 6 ESD | 8 kV kontakt på VIT_PANEL (D3, R3 10k → GPIO5), ESP-läge: klämspänning vid plinten | 20.3 V (TVS 29.9 A) | < 30 V (ANTAGET, se not) | GODKÄND | 30 A > datablad 12 A @ 8/20 µs; IEC-tålighet ej omläst |
| 6 ESD | 8 kV på VIT_PANEL (D3, R3 10k → GPIO5), ESP-läge: ström in i ESP-pinnens diod via 10k | 1.16 mA topp, 0.21 nC, pinne 3.96 V | < 5 mA (ANTAGET, ingen injektionsgräns i ESP-datablad) | GODKÄND |  |
| 6 ESD | 8 kV kontakt på GRON (D4, R5 10k → GPIO6), kabel båda sidor: klämspänning vid plinten | 20.3 V (TVS 29.9 A) | < 30 V (ANTAGET, se not) | GODKÄND | 30 A > datablad 12 A @ 8/20 µs; IEC-tålighet ej omläst |
| 6 ESD | 8 kV på GRON (D4, R5 10k → GPIO6), kabel båda sidor: ström in i ESP-pinnens diod via 10k | 1.16 mA topp, 0.21 nC, pinne 3.96 V | < 5 mA (ANTAGET, ingen injektionsgräns i ESP-datablad) | GODKÄND |  |
| 6 ESD | 8 kV på VIT_AGG (D5, R11, NO_A → R1 100 Ω → 74AHCT), ESP-läge: klämspänning | 20.3 V (TVS 29.8 A) | < 30 V (ANTAGET) | GODKÄND |  |
| 6 ESD | 8 kV på VIT_AGG i ESP-läge: ström in i 74AHCT-utgången | 139 mA topp (> 20 mA i 400 ns), 23.69 nC | ≤ 20 mA (IOK abs max, TI) | FALLERAD | IOK har ingen pulsgräns i databladet; R1 100 Ω begränsar för lite |
| 6 ESD förslag | 8 kV på VIT_AGG med R1 = 470 Ω: ström in i 74AHCT | 30.9 mA topp | – | INFO | jämför IOK 20 mA |
| 6 ESD förslag | 8 kV på VIT_AGG med R1 = 1 kΩ: ström in i 74AHCT | 14.7 mA topp | – | INFO | jämför IOK 20 mA |
| 6 Surge | 8/20 µs 100 A in i VIN: VIN max | 45.0 V (TVS 68 A, 49 mJ) | ≤ 40 V (AP63205 abs max 400 ms) | FALLERAD | SMAJ15A:s 8/20-tålighet saknas i underlaget; modellens RS är anpassad vid 16 A |
| 6 Surge | 8/20 µs 100 A: +5V / +3V3 under pulsen | 4.998–4.998 / 3.298–3.298 V | – | INFO | medelvärdesmodellen följer inte 20 µs-dynamiken i regulatorn |
| 7 Tolerans | RX hög nivå, källa 4,75 V, R ±1 % värsta, VDD +1,5 % | 3.008 V | ≥ 2.512 V (0,75 × 3.349) | GODKÄND |  |
| 7 Tolerans | RX hög nivå, källa 5,25 V, R ±1 % värsta, VDD −1,5 % | 3.373 V | ≤ 3.550 V (VDD + 0,3) | GODKÄND |  |
| 7 Tolerans | Grön låg nivå med GPIO6 intern pull-up 45k (aktiv vid reset) | 0.417 V | ≤ 0.813 V | GODKÄND |  |
| 7 Tolerans | OC + R2: hög nivå vid +5V 4,95 V och R ±1 % värsta | 2.320 V | ≥ 2.512 V | FALLERAD |  |
| 7 Tolerans | OC + R2: hög nivå vid +5V 5,05 V och R ±1 % värsta | 2.417 V | ≤ 3.550 V | GODKÄND |  |
| 7 Tolerans förslag | 22k/39k: RX hög nivå, källa 4,75 V, R ±1 % värsta, VDD +1,5 % | 3.004 V (inom) | – | INFO | ≥ 2.512 V (0,75 × 3.349) |
| 7 Tolerans förslag | 22k/39k: RX hög nivå, källa 5,25 V, R ±1 % värsta, VDD −1,5 % | 3.369 V (inom) | – | INFO | ≤ 3.550 V (VDD + 0,3) |
| 7 Tolerans förslag | 22k/39k: Grön låg nivå med GPIO6 intern pull-up 45k (aktiv vid reset) | 0.788 V (inom) | – | INFO | ≤ 0.813 V |
| 7 Tolerans förslag | 22k/39k: OC + R2: hög nivå vid +5V 4,95 V och R ±1 % värsta | 2.694 V (inom) | – | INFO | ≥ 2.512 V |
| 7 Tolerans förslag | 22k/39k: OC + R2: hög nivå vid +5V 5,05 V och R ±1 % värsta | 2.799 V (inom) | – | INFO | ≤ 3.550 V |
| 7 Tolerans | Monte Carlo 20 000 (R ±1 % likformig): min/max vid 4,75 / 5,25 V | 3.008 / 3.372 V | – | INFO | analytiskt, samma ekvation som ngspice-hörnen |

## Gränser och källor

| Nyckel | Värde | Källa |
|---|---|---|
| `esp_vih` | 2.475 | ESP32-C3 datablad v2.5 tabell 5-4: VIH min 0,75 x VDD (VDD 3,3 V) |
| `esp_vil` | 0.825 | ESP32-C3 datablad v2.5 tabell 5-4: VIL max 0,25 x VDD |
| `esp_vmax` | 3.6 | ESP32-C3 datablad v2.5 tabell 5-4: VIH max VDD + 0,3 V |
| `esp_vdd_max` | 3.6 | ESP32-C3 datablad v2.5 tabell 5-1/5-2: matning max 3,6 V |
| `esp_vdd_min` | 3 | ESP32-C3 datablad v2.5 tabell 5-2: matning min 3,0 V |
| `ldo_tol` | 0.015 | AP2114-3.3 datablad: VOUT +-1,5 % |
| `agg_vih` | 3.5 | ANTAGET: aggregatets ingång 5 V CMOS, VIH 0,7 x 5 V |
| `agg_vil` | 1.5 | ANTAGET: VIL 0,3 x 5 V |
| `edge_frac` | 0.05 | Projektkrav (som controllern): 10-90 % flank < 5 % av bittiden 104 us |
| `v5_min` | 4.75 | Projektgräns +5 V -5 % (AP63205 FB 4,95-5,05 V; 74AHCT VCC 4,5-5,5 V; G6K must-operate 4,0 V) |
| `v5_max` | 5.25 | Projektgräns +5 V +5 % (AP2114 VIN max 6,0 V) |
| `vin_rec` | 32 | AP63205 datablad: VIN 3,8-32 V (rekommenderat) |
| `vin_abs400` | 40 | AP63205 datablad abs max: 40 V (400 ms), 35 V DC |
| `smaj_vrwm` | 15 | SMAJ15A VRWM 15 V (JLC-attribut) |
| `relay_vop` | 4 | G6K-2F-Y 5 VDC: must operate 80 % av 5 V (Omron G6K-datablad) |
| `relay_vrel` | 0.5 | G6K-2F-Y 5 VDC: must release 10 % av 5 V min (Omron) |
| `relay_top` | 0.003 | G6K: operate time 3 ms max (Omron) |
| `drain_max` | 30 | AO3400A VDS max 30 V (JLC-attribut) |
| `vgs_rds` | 2.5 | AO3400A Rds(on) 48 mOhm specificerad vid VGS 2,5 V (JLC-attribut) |
| `ahct_io` | 0.025 | SN74AHCT1G125 (TI SCLS378P) abs max IO +-25 mA kontinuerlig |
| `ahct_iok` | 0.02 | SN74AHCT1G125 abs max IOK +-20 mA (utgångsklämdiod) |
| `pesd_vcl1` | 10 | PESD5V0S1BA: VCL max 10 V @ IPP 1 A (8/20 us) |
| `pesd_vcl12` | 14 | PESD5V0S1BA: VCL max 14 V @ IPP 12 A (8/20 us) |

Datablad som lästes i den här sessionen: ESP32-C3 Series Datasheet v2.5 (tabell 5-1, 5-2, 5-4), Omron G6K (Ratings/Characteristics), Diodes AP63200/1/3/5 och AP2114, TI SN74AHCT1G125 SCLS378P, Nexperia PESD5V0S1BA (via sökresultat ur databladet: VBR 5,5–9,5 V @ 1 mA, VCL 10 V @ 1 A och 14 V @ 12 A, Cd 35/45 pF). SMAJ15A, SS34, AO3400A, PTC och elektrolyten: JLC-attribut i `sim/jlc_live.json`.

## Plottar

| Fil | Innehåll |
|---|---|
| `plots/rx_vit.png` | RX vit: push-pull ESP-läge, bypass med aggregatlast, open-collector + R2, open-collector utan R2 i bypass |
| `plots/rx_gron.png` | RX grön: push-pull med/utan panelens upp-pull, open-collector, förslag 22k/39k |
| `plots/rx_edge_oc_r2.png` | Långsammaste RX-flanken (open-collector + R2) |
| `plots/tx_9600.png` | TX genom 74AHCT1G125 + R1 + NO_A + 2 m kabel; utgångsström vid flank (100 Ω och förslag 470 Ω) |
| `plots/idle_failsafe.png` | Hela förloppet: panel låg vid start, reset, relädrag, ESP sänder, 12 V bort med ESP hängd |
| `plots/relay_changeover_zoom.png` | Zoom på drag och släpp med studs |
| `plots/ghost_backfeed.png` | Baklängesmatning utan 12 V som funktion av den strömlösa ESP:ns last |
| `plots/relay_drive.png` | Spolström, drainspänning och VGS, 20/50/100 mH |
| `plots/power_hotplug.png` | Hot-plug 12 V (ESR-svep och utan C12), uppstart +5V/+3V3 |
| `plots/power_24v.png` | 24 V 1 ms-puls och 24 V-steg från 1 Ω och 0,3 Ω; förslag SMAJ24A |
| `plots/power_load.png` | Wi-Fi-toppar 500 mA vid 10,8/12/13,2 V |
| `plots/esd_signal.png` | ESD 8 kV kontakt på VIT_PANEL, GRON, VIT_AGG (och förslag R1 470 Ω) |
| `plots/surge_vin.png` | 8/20 µs 100 A in i VIN |
| `plots/sens_rx.png` | Toleransfördelning för RX-delaren |

## Modeller

- `sim/models.lib` (utgår från controllerns). PESD5V0S1BA: två antiseriella dioder, anpassade: BV 8.75 V, RS 0.176 Ω per diod → VCL 10.00 V @ 1 A, 14.00 V @ 12 A, VBR 9.29 V @ 1 mA.
- SMAJ15A: BV 17.6 V, RS 0.399 Ω → VC 24.40 V @ 16,4 A.
- ESD-puls: i = k(e^(−t/τ2) − e^(−t/τ1)), τ1 = 0.496 ns, τ2 = 82.2 ns → 10–90 % 1.00 ns, 50 % vid 60.0 ns, topp 30 A.
- Surge: 8/20 µs enligt IEEE C62.45-approximationen i = I·(t/τ)³·e^(3−t/τ)/27, τ = 3.911 µs → T1 = 8.02 µs, T2 = 19.94 µs, topp 100 A (dubbelexponential gav ingen lösning för 8/20).
- Reläets kontakter styrs av PWL från skriptet (tvåpass: pass 1 ger tiden då spolströmmen faller under 10 %, pass 2 använder den). Spolen är 237 Ω + L + 1N4148W.
- AP63205 och AP2114H-3.3 är **medelvärdesmodeller** (ingen switchning, ingen reglerloop). Se ANTAGET nedan.

Tidslinjen i modul 3: NO_A sluter 58.0 ms, 12 V bort 140 ms, spolström < 10 % vid 148.41 ms, NO_A öppnar 148.91 ms. Panelramar startar vid 10, 30, 50, 70, 90, 110, 130, 170, 190 ms (ramar som skulle krocka med släppfönstret är borttagna).

### Baklängesmatning (12 V borta, panelens vit och grön höga)

| GPIO3 | ANTAGEN ESP-last | +3V3 | +5V | spolspänning | ström ur panelens vita |
|---|---|---|---|---|---|
| låg | 35 Ω | 0.03 V | 1.27 V | 0.000 V | 0.490 mA |
| låg | 1000 Ω | 0.60 V | 1.28 V | 0.000 V | 0.435 mA |
| låg | 10000 Ω | 1.90 V | 1.52 V | 0.000 V | 0.309 mA |
| låg | 100000 Ω | 2.36 V | 1.94 V | 0.000 V | 0.259 mA |
| låg | 1e+06 Ω | 2.42 V | 2.00 V | 0.000 V | 0.253 mA |
| = +3V3 | 35 Ω | 0.03 V | 1.27 V | 0.000 V | 0.490 mA |
| = +3V3 | 1000 Ω | 0.60 V | 1.28 V | 0.000 V | 0.435 mA |
| = +3V3 | 10000 Ω | 1.07 V | 0.57 V | 0.097 V | 0.406 mA |
| = +3V3 | 100000 Ω | 1.07 V | 0.56 V | 0.120 V | 0.406 mA |
| = +3V3 | 1e+06 Ω | 1.07 V | 0.56 V | 0.122 V | 0.406 mA |

### Relädrivning (svep)

| L | matning | spole | GPIO | ström | spolspänning | till must-operate | till < 10 % efter frånslag | drain topp |
|---|---|---|---|---|---|---|---|---|
| 20 mH | 5.00 V | 237 Ω | 3.30 V | 21.1 mA | 4.998 V | 0.14 ms | 0.13 ms | 5.74 V |
| 20 mH | 4.75 V | 261 Ω | 2.64 V | 18.2 mA | 4.748 V | 0.14 ms | 0.12 ms | 5.48 V |
| 20 mH | 5.25 V | 213 Ω | 3.30 V | 24.6 mA | 5.248 V | 0.14 ms | 0.15 ms | 5.99 V |
| 50 mH | 5.00 V | 237 Ω | 3.30 V | 21.1 mA | 4.998 V | 0.34 ms | 0.33 ms | 5.74 V |
| 50 mH | 4.75 V | 261 Ω | 2.64 V | 18.2 mA | 4.748 V | 0.35 ms | 0.30 ms | 5.48 V |
| 50 mH | 5.25 V | 213 Ω | 3.30 V | 24.6 mA | 5.248 V | 0.34 ms | 0.38 ms | 5.99 V |
| 100 mH | 5.00 V | 237 Ω | 3.30 V | 21.1 mA | 4.998 V | 0.68 ms | 0.67 ms | 5.74 V |
| 100 mH | 4.75 V | 261 Ω | 2.64 V | 18.2 mA | 4.748 V | 0.71 ms | 0.59 ms | 5.48 V |
| 100 mH | 5.25 V | 213 Ω | 3.30 V | 24.6 mA | 5.248 V | 0.67 ms | 0.76 ms | 5.99 V |

### Handräkning: ingångsrippel och elektrolytens ESR

Buckens ingångsström är pulsad. Rms-ström i ingångskondensatorerna: I_rms = Io·√(D(1−D)), D = 5 V/(η·VIN), η = 0,85 (ANTAGET), Io = 0,523 A (Wi-Fi-topp). C1 (10 µF, 5 µF effektivt) har |Z| ≈ 1/(2π·1,1 MHz·5 µF) + 5 mΩ ≈ 34 mΩ. C12 har ESR 0,5–2 Ω (ANTAGET), så den tar bara andelen 34 mΩ/ESR av rippelströmmen.

| VIN | D | I_rms (Cin) | ΔV (C1) | ESR C12 | I_rms i C12 |
|---|---|---|---|---|---|
| 10.8 V | 0.545 | 0.261 A | 23.6 mV | 0.5 Ω | 17.6 mA |
| 10.8 V | 0.545 | 0.261 A | 23.6 mV | 2.0 Ω | 4.4 mA |
| 12.0 V | 0.490 | 0.261 A | 23.8 mV | 0.5 Ω | 17.7 mA |
| 12.0 V | 0.490 | 0.261 A | 23.8 mV | 2.0 Ω | 4.4 mA |
| 13.2 V | 0.446 | 0.260 A | 23.5 mV | 0.5 Ω | 17.6 mA |
| 13.2 V | 0.446 | 0.260 A | 23.5 mV | 2.0 Ω | 4.4 mA |

Slutsats: C1 bär rippelströmmen; C12 är bara dämpning för hot-plug och värms inte märkbart. Elektrolytens ripple-märkning 50 mA gäller 120 Hz; vid 100 kHz+ är den normalt högre (ej kontrollerat).

## ANTAGET (med motivering)

| Vad | Värde | Motivering |
|---|---|---|
| Panelens/aggregatets UART-drivning | 5 V push-pull, 220 Ω utgångsimpedans | Ej uppmätt. 220 Ω är typiskt för en 5 V MCU-pinne med serieresistor (uppdragets värde). |
| Open-collector-variant | Transistor till GND med 50 Ω på-resistans, 10 kΩ upp-pull i panel/aggregat | Kontrollerar fallet om utgången inte är push-pull (granskningen). |
| Kabel 2 m | 200 pF + 1 µH + 0,1 Ω som π-länk, 2 m på BÅDA sidor om dongeln | Placeringen i skarven är okänd: värsta fall är lång kabel åt båda håll. |
| ESP-ingång | 8 pF + ESD-dioder till +3V3/GND (Is 1e-14) | Datablad: CIN 2 pF; resten är modulens ledning/pad. Diodmodellen är generisk. |
| ESP GPIO-drivning | 17 Ω | Från datablad IOH 40 mA vid VOH ≥ 2,64 V: (3,3−2,64)/40 mA. |
| Aggregatets ingång | 5 V CMOS, 10 kΩ upp-pull, 10 pF, VIH 3,5 V / VIL 1,5 V | Ej uppmätt (samma som controllern). Kabelns 200 pF ligger i kabelmodellen. |
| 74AHCT1G125 utgång | 50 Ω typ, 87 Ω värsta (VOH 3,8 V @ −8 mA, VCC 4,5 V) | Beteendemodell, inte TI:s IBIS. |
| Relä, kontaktförlopp | NO sluter vid 3,0 ms (operate max), NC öppnar 0,3 ms före; studs 0,5 ms (två avbrott); släpp 0,5 ms efter att spolströmmen passerat 10 % | Omron anger operate/release ≤ 3 ms och studs bara som fördelningsgraf. Studs 0,5 ms och överföringstid 0,3 ms är ANTAGET. |
| Relä, spolinduktans | Svep 20/50/100 mH | Inte i databladet. Typiskt för små signalreläer; varierar med ankarläget. |
| Panelens uppstart | Driver låg 0–5 ms efter tillslag | Värsta fall för bypassen: lång låg nivå ska följa rakt igenom. |
| Matningskabel | 2 µH + 0,3 Ω; källa 1 Ω eller 0,3 Ω | Okänd 12 V-källa i aggregatet; 2 µH ≈ 1 µH/m tur och retur. |
| C12 elektrolyt | ESR svep 0,5/1/2 Ω, ESL 5 nH | ESR finns inte i JLC-data (DESIGN.md: 0,5–2 Ω). |
| MLCC DC-bias | C1 (50 V) 50 % vid 12 V; C4/C5 70 %; C6/C7/C8 (0805) 60 % | Tillverkarens kurvor är inte lästa. Typiska X5R-värden. |
| AP63205 modell | Medelvärde: transkonduktans 50 A/V mot ref min(5 V·ss, VIN−0,3 V); strömgräns 2,8 A; η 85 %; soft-start 4 ms; UVLO 3,50/3,06 V | Ingen switchning, ingen reglerloop. Soft-start, UVLO och strömgräns är databladsvärden; η och 0,3 V fall är ANTAGET. |
| AP2114H-3.3 modell | Medelvärde: dropout 0,375 V vid 0,5 A (linjärt från 750 mV max @ 1 A), strömgräns 50 mA vid 0 V stigande linjärt till 1,2 A vid 3,3 V (foldback), Iq 65 µA | 50 mA kortslutningsström och 65 µA är databladsvärden; formen på foldback-kurvan är ANTAGET. |
| Kroppsdioder | AP2114 VOUT→VIN och AP63205 SW→VIN som dioder | Ger värsta fall för baklängesmatning. |
| ESP-last | 80 mA vid ≥ 2,8 V, resistiv under; Wi-Fi-toppar 500 mA 2 ms/10 ms | JLC-attribut anger 350 mA sändning; 500 mA är uppdragets marginal. |
| Strömlös ESP | Last på +3V3 svept 35 Ω–1 MΩ | Strömförbrukning hos en ESP32-C3 utan ordentlig matning är okänd. |
| Relä-, 5 V-last | 21,1 mA spole (datablad) + 4,7k/32k OE#-kedja | Från design.py och G6K-datablad. |
| ESD-källa | Dubbelexponentiell ström 30 A topp, 1 ns 10–90 %, 50 % vid 60 ns, parallellt 330 Ω | Förenklad IEC 61000-4-2 8 kV kontakt (uppdraget). Ingen ledningsinduktans på kortet. |
| Surge | 8/20 µs 100 A rakt in i VIN | Uppdragets puls. SMAJ15A:s 8/20-tålighet saknas i underlaget. |
| PESD-modell | Två antiseriella dioder, anpassade till VCL max 10 V @ 1 A och 14 V @ 12 A | Ger databladets värsta klämspänning, inte typvärdet. |
| SMAJ15A-modell | BV 17,6 V (mitt i 16,7–18,5 V), RS anpassad till VC 24,4 V @ 16,4 A | VC gäller 10/1000 µs; linjär extrapolering till 100 A är osäker. |
| Matning 12 V tolerans | 10,8–13,2 V (±10 %) | Aggregatets 12 V är bara uppmätt som nominellt 12 V. |

## Vad som INTE är simulerat

- Reglerloopar och stabilitet (AP63205, AP2114H); switchrippel och EMI från bucken. Medelvärdesmodellerna visar bara nivåer och energiflöden.
- EMC (utstrålning, immunitet), kabelns verkliga utbredning (bara en π-länk per 2 m), layoutens induktans i ESD-vägen.
- Temperatur (reläet −40…+70 °C, PTC-tripptid, elektrolytens ESR i kyla), åldring.
- Verkligt relä: kontaktstuds, överföringstid och spolinduktans är ANTAGET; mekanisk livslängd.
- Verklig panel och verkligt aggregat: drivsteg, ingångssteg, tröskelnivåer och kabelns längd är inte uppmätta.
- ESP32-C3 internt: strömlös förbrukning, uppstart vid låg matning (brownout), pinnarnas injektionsgräns.
- USB-C-matningen (D6 B5819W) och samtidig USB + 12 V.
- PTC:ns tripptid och temperaturförlopp vid varaktig överström.
