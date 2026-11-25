# SIM – vita-sauna-dongle, steg 10 (ngspice 44)

Genererad av `python3 sim/run_sim.py` (kör från `hardware/dongle/`). Rådata: `sim/out/`, resultat: `sim/results.json`, plottar: `sim/plots/` (kopior: `/workspace/sauna/sim/dongle-*.png`). **Ingenting är provat på hårdvara.** Allt som inte är ett databladsvärde är märkt ANTAGET.

## Sammanfattning

- Kontroller med gräns: **133**: 124 godkända, **4 FALLERADE**, **5 DOKUMENTERAD BEGRÄNSNING** (skulle vara fallerade mot gränsen, men är en känd och dokumenterad begränsning). Dessutom 40 INFO-rader (värden utan gräns, jämförelser, pull-up på).
- Komponentvärden läses ur `scripts/design.py` och jämförs med en hårdkodad kopia i skriptet (kontroll 0). K1:s stiftning jämförs dessutom med databladsfilen `sim/datasheet_relay_pins.json`, och reläkontakterna i alla nätlistor byggs ur design.py-stiften via databladets roller (COM/NC/NO).
- Steg 10: K1 NC/NO rättade (var omkastade fram till steg 9; simuleringen hade samma fel och kunde inte se det). Nya kontroller 3e (strömlöst/reset/draget med verklig stiftning), 3f (strömlös bypass med open-collector), ESD-känslighet med stubbinduktans ur PCB:n, D2 = SMAJ18A.
- Fallerade:
  - [1 RX] V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): flanktid 10–90 %: 7.40 µs (gräns < 5.2 µs)
  - [1 RX] G3 grön open-collector, 10k upp i panelingången: flanktid 10–90 %: 8.29 µs (gräns < 5.2 µs)
  - [3c Omslag] 12 V-bortfall i ESP-läge: VIT_AGG hög från bortfall till NC_A sluten (140–150.21 ms): min 0.256 V (gräns > 3,5 V)
  - [6 ESD] 8 kV på VIT_AGG i ESP-läge: ström in i 74AHCT-utgången: 31 mA topp (> 20 mA i 59 ns), 5.37 nC (gräns ≤ 20 mA (IOK abs max, TI))
- Dokumenterad begränsning:
  - [3f Strömlös OC] Dongel strömlös (bypass), panel open-collector med 10k upp-pull, aggregatets upp-pull ingen: VIT_AGG hög: 3.32 V (gräns ≥ 3,5 V (VIH ANTAGET))
  - [3f Strömlös OC] Dongel strömlös (bypass), panel open-collector med 30k upp-pull, aggregatets upp-pull ingen: VIT_AGG hög: 2.12 V (gräns ≥ 3,5 V (VIH ANTAGET))
  - [5b Kraft] 24 V steg (varaktigt), källa 1.0 Ω: SMAJ18A leder inte varaktigt: 1.30 A, 28.7 W i TVS; ingång 1.33 A (gräns ≈ 0 (24 V > VRWM 18 V))
  - [5b Kraft] 24 V steg (varaktigt), källa 0.3 Ω: SMAJ18A leder inte varaktigt: 2.11 A, 47.5 W i TVS; ingång 2.14 A (gräns ≈ 0 (24 V > VRWM 18 V))
  - [6 Surge] 8/20 µs 100 A in i VIN: VIN max: 54.4 V (TVS 57 A, 50 mJ) (gräns ≤ 40 V (AP63205 abs max 400 ms))

## Analys

### Steg 10: K1-stiftningen rättad, ESD-dioder vid kontaktdonen, SMAJ18A

1. **K1 NC/NO var omkastade** i design.py, i `expected_connections.csv`, i `check_netlist.py`-invarianterna och i den här simuleringen (SIM_RELAY_PINS) fram till steg 9. Omron G6K-datablad s. 6 (G6K-2F-Y, TOP VIEW): COM_A 3, NC_A 2, NO_A 4; COM_B 6, NC_B 7, NO_B 5; spole + 1, − 8. Tidigare simulering bekräftade bara samma fel. Nu: reläkontakterna byggs ur design.py-stiften via databladsfilen, och 3e kontrollerar vilotillståndet direkt: 7 av 7 godkända. Med den gamla stiftningen fallerar alla 8 (negativtest, `logs/k1_negtest.log`).
2. **D3/D4/D5 sitter nu vid kontaktdonets paddar** (granskningspunkt 10). Stubb kontaktdon → diod 3.12/3.12/3.12 mm c–c (1.47/1.47/1.47 mm kant–kant), diodens GND-pad → via 0.79/0.95/0.70 mm. Kretsen ansluter enligt PCB:n vid D3: kontaktdonet, D4: kontaktdonet, D5: dioden. Se känslighetskörningen nedan.
3. **D2 SMAJ15A → SMAJ18A** (MDD C173513, live hos JLC 2026-11-25 med 22489 st i lager). Varaktigt ≤ 18 V tillåtet (tidigare ≤ 15 V). Kontroller 5b: varaktig 18 V från 1 Ω och 0,05 Ω, hot-plug på 24 V: Varaktig 18 V (= VRWM), hot-plug från 1.00 Ω: 17.75 V GODKÄND; Varaktig 18 V, källa 1.00 Ω: 2.31e-08 mA GODKÄND; Varaktig 18 V, källa 1.00 Ω: 4.998 / 3.298 V GODKÄND; Varaktig 18 V (= VRWM), hot-plug från 0.05 Ω: 17.77 V GODKÄND; Varaktig 18 V, källa 0.05 Ω: 2.67e-08 mA GODKÄND; Varaktig 18 V, källa 0.05 Ω: 4.998 / 3.298 V GODKÄND; Hot-plug direkt på 24 V, 0,3 Ω: 22.64 V GODKÄND. Priset för den högre VBR: 8/20 µs 100 A ger VIN 54.4 V med SMAJ18A mot 45.0 V med SMAJ15A (båda över 40 V, dokumenterad begränsning); hot-plug på 24 V ger 22.64 V (SMAJ15A 20.70 V).

### Steg 7: ändringar sedan steg 3 (då 115 kontroller, 14 fallerade)

1. **RX-delare R3/R5 10k → 22k, R4/R6 18k → 39k** (kvot 0,639 i stället för 0,643). Open-collector med 10 kΩ upp-pull (R2 monterad, eller panelens egen) når nu VIH: V4 hög nivå vid ESP 2.746 V (topp 2.746); avkodade byte 41 0F 00 08 00 58; G3 hög nivå vid ESP 2.746 V (topp 2.746); avkodade byte 00 00 1D 00 55 72. Toleranshörnen (R ±1 %, källa 4,75/5,25 V, VDD ±1,5 %) och OC + R2-hörnen är godkända. Ström in i ESP-pinnen vid ESD: 0.40 mA topp (steg 3: 1,16 mA); extra ström ur panelens vita utgång vid baklängesmatning: max 0.268 mA (steg 3: 0,490 mA).
2. **GPIO5/GPIO6 intern pull-up AV** är huvudfallet i alla RX-kontroller. Firmware stänger av den (`gpio_pullup_dis()` i `on_boot`, plus `pullup: false` på rx_pin; ESPHome 2026.11.1 rör inte pinnen när `pullup: false`, så den uttryckliga avstängningen behövs för GPIO6 som har WPU efter reset). Med pull-upen PÅ: grön push-pull med panelens 10k (G1p) 3.213 / 0.842 V, 0.33 µs, ingen startbit hittad, dvs. ramen går förlorad; i DC-hörnet 0.800 V (marginal 13 mV). Pull-upen är på under reset/boot (innan firmware kör), och då lyssnar ESP:n ändå inte.
3. **R1 100 Ω → 470 Ω.** ESD 8 kV på VIT_AGG i ESP-läge: ström in i 74AHCT:s klämdiod 31 mA topp, över 20 mA i 59 ns, 5.37 nC (tidigare 100 Ω: 139.4 mA topp (> 20 mA i 400 ns), 23.69 nC; 1 kΩ: 14.7 mA topp (> 20 mA i 0 ns), 2.63 nC). Nivå vid aggregatet med ANTAGEN 10k upp-pull: se T1–T3 (låg nivå ≈ 0,3 V, flank < 0,5 µs). Svep över aggregatets okända upp-pull (Rut 87 Ω, VCC 4,75 V): 10k → 0.30 V, 4.7k → 0.55 V, 2.2k → 1.02 V, 1k → 1.78 V. Gränsen VIL 1,5 V är ANTAGEN; en upp-pull svagare än ≈ 1,5 kΩ krävs.
4. **D2 (steg 10: SMAJ18A).** Varaktig spänning över 18 V på 12 V-ingången är inte tillåten. Kontrollerna för varaktig 24 V och 100 A-surge redovisas som **dokumenterad begränsning** i stället för FALLERAD. 24 V i 1 ms och hot-plug är fortsatt godkända.

### Kvar: flanktid med open-collector + 10 kΩ + 2×2 m kabel (inte en dongelbrist)

V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): 7.40 µs; G3 grön open-collector, 10k upp i panelingången: 8.29 µs överskrider projektgränsen 5 % av bittiden (5,2 µs). Orsaken är den ANTAGNA externa kretsen: 10 kΩ upp-pull som laddar 200–400 pF kabel (τ ≈ 2–4 µs). Den högre delaren (22k/39k) ger något långsammare flank vid ESP-pinnen (8 pF ingång). Gränsen är en tumregel: UART:en samplar mitt i biten (52 µs), och avkodningen lyckas (V6 och G3: rätt byte). Ingen ändring. Om panelen visar sig vara open-collector: montera R2 (snabbare upp-pull).

### Kvar: 12 V försvinner medan reläet är draget: aggregatet ser låg nivå i ~2.9 ms (känd risk, dokumenterad)

Orsak: 74AHCT1G125 driver VIT_AGG med sin VCC = +5V. När 12 V försvinner sjunker +5V under 3,5 V innan spolströmmen har fallit under släppnivån, så aggregatet ser en låg nivå (UART-break) 146.03–148.91 ms. Därefter sluter NC_A och panelen når aggregatet igen (kontroll 3d godkänd). Panelen matas från samma 12 V rakt igenom J1–J2 (inte via F1), så om aggregatet stänger av sin 12 V är alla strömlösa och glappet saknar betydelse. Det syns bara om dongelns egen matning bryts (F1 löser, fel på kortet) medan aggregat och panel är igång. Om aggregatet förkastar en break utan giltig ram är inte verifierat. Ingen enkel komponentändring löser det (reläet håller ned till 10 % spolspänning). Möjlig förbättring: spänningsvakt på VIN som drar RELAY_G låg vid VIN < ~9 V (inte simulerad). Dokumenteras i README.

### Kvar: ESD på VIT_AGG i ESP-läge: ström in i 74AHCT:s klämdiod (kompromiss)

31 mA topp (> 20 mA i 59 ns), 5.37 nC. R1 470 Ω är ett medvetet val: 1 kΩ skulle ge 14.7 mA topp (> 20 mA i 0 ns), 2.63 nC, men höjer låg nivå vid aggregatet och kräver att aggregatets upp-pull är svagare än ≈ 3 kΩ. TI anger IOK ±20 mA som abs max utan pulslängd. Pulsen är 59 ns över gränsen och laddningen är 4.4 gånger mindre än med 100 Ω. Det är en risk, inte ett säkert fel, och den gäller bara när reläet är draget (i bypass går ESD-pulsen inte till 74AHCT). Med stubbinduktans (steg 10) blir strömmen betydligt större, se Begränsningar i simuleringen.

### Dokumenterade begränsningar (inte dolda, räknas separat)

- [3f Strömlös OC] Dongel strömlös (bypass), panel open-collector med 10k upp-pull, aggregatets upp-pull ingen: VIT_AGG hög: 3.32 V (gräns ≥ 3,5 V (VIH ANTAGET))
- [3f Strömlös OC] Dongel strömlös (bypass), panel open-collector med 30k upp-pull, aggregatets upp-pull ingen: VIT_AGG hög: 2.12 V (gräns ≥ 3,5 V (VIH ANTAGET))
- [5b Kraft] 24 V steg (varaktigt), källa 1.0 Ω: SMAJ18A leder inte varaktigt: 1.30 A, 28.7 W i TVS; ingång 1.33 A (gräns ≈ 0 (24 V > VRWM 18 V))
- [5b Kraft] 24 V steg (varaktigt), källa 0.3 Ω: SMAJ18A leder inte varaktigt: 2.11 A, 47.5 W i TVS; ingång 2.14 A (gräns ≈ 0 (24 V > VRWM 18 V))
- [6 Surge] 8/20 µs 100 A in i VIN: VIN max: 54.4 V (TVS 57 A, 50 mJ) (gräns ≤ 40 V (AP63205 abs max 400 ms))

Varaktig 24 V: D2 SMAJ18A har VRWM 18 V och VBR 20,0–22,1 V. Vid varaktigt > ≈ 20 V leder den ampere och PTC:n (1,95 A trip, tid okänd) måste lösa ut innan TVS:en förstörs; TVS:er går typiskt sönder som kortslutning. Därför: **varaktigt högst 18 V på 12 V-ingången** (SMAJ18A VRWM; med tidigare SMAJ15A var gränsen 15 V). AP63205 tål 35 V DC abs max (32 V rekommenderat), så det är TVS:en, inte regulatorn, som sätter gränsen. Korta transienter (24 V i 1 ms, hot-plug) är godkända. 100 A 8/20 µs: en IEC 61000-4-5-nivå för långa ledningar. Dongeln sitter på en intern 2 m-kabel; nivån ingår inte i vad den är byggd för. Krävs högre tålighet: D2 → SMCJ18A (1500 W, ej simulerad, större kapsel). Strömlös bypass med open-collector-panel och ingen upp-pull i aggregatet (3f): se avsnittet Begränsningar i simuleringen.

## Resultat

| Modul | Kontroll | Värde | Gräns | Status | Not |
|---|---|---|---|---|---|
| 0 design | Simuleringens värden/nät/MPN = scripts/design.py | 54 poster, 0 avvikelser | 0 avvikelser | GODKÄND |  |
| 6 ESD | PESD-modell: VCL @ 1 A / 12 A | 10.00 / 14.00 V | 10 / 14 V (datablad max) | GODKÄND |  |
| 6 ESD | PESD-modell: VBR @ 1 mA inom datablad | 9.29 V | 5,5–9,5 V | GODKÄND |  |
| 5 Kraft | SMAJ18A-modell: VC @ 13,7 A / VBR @ 1 mA | 29.20 V / 21.05 V | 29,2 V max / 20,0–22,1 V | GODKÄND |  |
| 1 RX | V1 vit push-pull, ESP-läge, ingen upp-pull: hög nivå vid ESP | 3.185 V (topp 3.185) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | V1 vit push-pull, ESP-läge, ingen upp-pull: låg nivå vid ESP | 0.000 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V1 vit push-pull, ESP-läge, ingen upp-pull: flanktid 10–90 % | 0.33 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | V1 vit push-pull, ESP-läge, ingen upp-pull: avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 1 RX | V2 vit push-pull, bypass: + R11, D5, kabel, aggregat 10k upp: hög nivå vid ESP | 3.186 V (topp 3.186) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | V2 vit push-pull, bypass: + R11, D5, kabel, aggregat 10k upp: låg nivå vid ESP | 0.148 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V2 vit push-pull, bypass: + R11, D5, kabel, aggregat 10k upp: flanktid 10–90 % | 0.39 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | V2 vit push-pull, bypass: + R11, D5, kabel, aggregat 10k upp: avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 1 RX | V3 vit push-pull, ESP-läge, 10k upp-pull i panelen: hög nivå vid ESP | 3.185 V (topp 3.185) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | V3 vit push-pull, ESP-läge, 10k upp-pull i panelen: låg nivå vid ESP | 0.069 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V3 vit push-pull, ESP-läge, 10k upp-pull i panelen: flanktid 10–90 % | 0.33 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | V3 vit push-pull, ESP-läge, 10k upp-pull i panelen: avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 1 RX | V4 vit open-collector, R2 10k monterad, ESP-läge: hög nivå vid ESP | 2.746 V (topp 2.746) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | V4 vit open-collector, R2 10k monterad, ESP-läge: låg nivå vid ESP | 0.016 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V4 vit open-collector, R2 10k monterad, ESP-läge: flanktid 10–90 % | 4.32 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | V4 vit open-collector, R2 10k monterad, ESP-läge: avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 1 RX | V5 vit open-collector, 10k upp i panelen, R2 ej monterad: hög nivå vid ESP | 2.746 V (topp 2.746) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | V5 vit open-collector, 10k upp i panelen, R2 ej monterad: låg nivå vid ESP | 0.016 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V5 vit open-collector, 10k upp i panelen, R2 ej monterad: flanktid 10–90 % | 4.32 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | V5 vit open-collector, 10k upp i panelen, R2 ej monterad: avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 1 RX | V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): hög nivå vid ESP | 2.816 V (topp 2.816) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): låg nivå vid ESP | 0.019 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): flanktid 10–90 % | 7.40 µs | < 5.2 µs | FALLERAD |  |
| 1 RX | V6 vit open-collector, ingen upp i panel, R2 ej monterad, bypass (bara aggregatets 10k + R11): avkodade byte | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 1 RX | G1 grön push-pull, 10k upp i panelingången: hög nivå vid ESP | 3.185 V (topp 3.185) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | G1 grön push-pull, 10k upp i panelingången: låg nivå vid ESP | 0.069 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | G1 grön push-pull, 10k upp i panelingången: flanktid 10–90 % | 0.39 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | G1 grön push-pull, 10k upp i panelingången: avkodade byte | 00 00 1D 00 55 72 | 00 00 1D 00 55 72 | GODKÄND |  |
| 1 RX | G2 grön push-pull, panelingång utan upp-pull: hög nivå vid ESP | 3.185 V (topp 3.185) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | G2 grön push-pull, panelingång utan upp-pull: låg nivå vid ESP | 0.000 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | G2 grön push-pull, panelingång utan upp-pull: flanktid 10–90 % | 0.39 µs | < 5.2 µs | GODKÄND |  |
| 1 RX | G2 grön push-pull, panelingång utan upp-pull: avkodade byte | 00 00 1D 00 55 72 | 00 00 1D 00 55 72 | GODKÄND |  |
| 1 RX | G3 grön open-collector, 10k upp i panelingången: hög nivå vid ESP | 2.746 V (topp 2.746) | ≥ 2.475 och ≤ 3.60 V | GODKÄND |  |
| 1 RX | G3 grön open-collector, 10k upp i panelingången: låg nivå vid ESP | 0.016 V | ≤ 0.825 V | GODKÄND |  |
| 1 RX | G3 grön open-collector, 10k upp i panelingången: flanktid 10–90 % | 8.29 µs | < 5.2 µs | FALLERAD |  |
| 1 RX | G3 grön open-collector, 10k upp i panelingången: avkodade byte | 00 00 1D 00 55 72 | 00 00 1D 00 55 72 | GODKÄND |  |
| 1 RX pull-up på | G1p grön push-pull, GPIO6 intern pull-up 45k PÅ (inte huvudfall): hög/låg/flank/byte | 3.213 / 0.842 V, 0.33 µs, ingen startbit hittad | – | INFO | jämför VIH 2,475 V, VIL 0,825 V, 5,2 µs; firmware stänger av pull-upen (gpio_pullup_dis) |
| 1 RX pull-up på | V5p vit open-collector, 10k upp i panelen, GPIO5 intern pull-up 45k PÅ (inte huvudfall): hög/låg/flank/byte | 2.902 / 0.799 V, 4.04 µs, 41 0F 00 08 00 58 | – | INFO | jämför VIH 2,475 V, VIL 0,825 V, 5,2 µs; firmware stänger av pull-upen (gpio_pullup_dis) |
| 2 TX | T1 VCC 5,0 V, Rut 50 Ω (typ), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): hög nivå vid aggregatet | 5.000 V | ≥ 3,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T1 VCC 5,0 V, Rut 50 Ω (typ), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): låg nivå vid aggregatet | 0.277 V | ≤ 1,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T1 VCC 5,0 V, Rut 50 Ω (typ), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): flanktid 10–90 % | 0.23 µs | < 5,2 µs | GODKÄND |  |
| 2 TX | T1 VCC 5,0 V, Rut 50 Ω (typ), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): avkodad ram vid aggregatet | 41 0F 80 08 00 D8 | 41 0F 80 08 00 D8 | GODKÄND |  |
| 2 TX | T1 VCC 5,0 V, Rut 50 Ω (typ), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): toppström 74AHCT-utgång | 10.2 mA (> 25 mA i 0 ns per flank) | – | INFO | IO ±25 mA är kontinuerlig abs max (TI); laddning av 200 pF kabel. Medelström ≪ 25 mA. |
| 2 TX | T2 VCC 4,75 V, Rut 87 Ω (värsta VOH), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): hög nivå vid aggregatet | 4.763 V | ≥ 3,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T2 VCC 4,75 V, Rut 87 Ω (värsta VOH), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): låg nivå vid aggregatet | 0.296 V | ≤ 1,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T2 VCC 4,75 V, Rut 87 Ω (värsta VOH), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): flanktid 10–90 % | 0.28 µs | < 5,2 µs | GODKÄND |  |
| 2 TX | T2 VCC 4,75 V, Rut 87 Ω (värsta VOH), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): avkodad ram vid aggregatet | 41 0F 80 08 00 D8 | 41 0F 80 08 00 D8 | GODKÄND |  |
| 2 TX | T2 VCC 4,75 V, Rut 87 Ω (värsta VOH), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): toppström 74AHCT-utgång | 8.9 mA (> 25 mA i 0 ns per flank) | – | INFO | IO ±25 mA är kontinuerlig abs max (TI); laddning av 200 pF kabel. Medelström ≪ 25 mA. |
| 2 TX | T3 VCC 5,25 V, Rut 25 Ω (stark, toppström), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): hög nivå vid aggregatet | 5.238 V | ≥ 3,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T3 VCC 5,25 V, Rut 25 Ω (stark, toppström), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): låg nivå vid aggregatet | 0.264 V | ≤ 1,5 V (ANTAGET) | GODKÄND |  |
| 2 TX | T3 VCC 5,25 V, Rut 25 Ω (stark, toppström), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): flanktid 10–90 % | 0.23 µs | < 5,2 µs | GODKÄND |  |
| 2 TX | T3 VCC 5,25 V, Rut 25 Ω (stark, toppström), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): avkodad ram vid aggregatet | 41 0F 80 08 00 D8 | 41 0F 80 08 00 D8 | GODKÄND |  |
| 2 TX | T3 VCC 5,25 V, Rut 25 Ω (stark, toppström), R1 470 Ω, aggregatets upp-pull 10k (ANTAGET): toppström 74AHCT-utgång | 11.3 mA (> 25 mA i 0 ns per flank) | – | INFO | IO ±25 mA är kontinuerlig abs max (TI); laddning av 200 pF kabel. Medelström ≪ 25 mA. |
| 2 TX jämförelse | JÄMFÖRELSE tidigare R1 = 100 Ω, VCC 5,25 V, Rut 25 Ω: nivåer/flank/ram/toppström | 5.25/-0.23 V, 0.08 µs, 41 0F 80 08 00 D8, 43.6 mA | – | INFO |  |
| 2 TX svep | Aggregatets upp-pull 10k (ANTAGET okänd), R1 470 Ω, Rut 87 Ω: låg nivå / ram | 0.296 V / 41 0F 80 08 00 D8 | – | INFO | jämför VIL 1,5 V (ANTAGET) |
| 2 TX svep | Aggregatets upp-pull 4.7k (ANTAGET okänd), R1 470 Ω, Rut 87 Ω: låg nivå / ram | 0.555 V / 41 0F 80 08 00 D8 | – | INFO | jämför VIL 1,5 V (ANTAGET) |
| 2 TX svep | Aggregatets upp-pull 2.2k (ANTAGET okänd), R1 470 Ω, Rut 87 Ω: låg nivå / ram | 1.023 V / 41 0F 80 08 00 D8 | – | INFO | jämför VIL 1,5 V (ANTAGET) |
| 2 TX svep | Aggregatets upp-pull 1k (ANTAGET okänd), R1 470 Ω, Rut 87 Ω: låg nivå / ram | 1.782 V / ingen startbit hittad | – | INFO | jämför VIL 1,5 V (ANTAGET) |
| 3 Vila | Tvåpass-konsistens: spolström < 10 % efter 12 V-bortfall | 148.408 / 148.408 ms | skillnad < 50 µs | GODKÄND |  |
| 3a Vila | Reset/relä släppt: VIT_AGG följer VIT_PANEL 0–57.7 ms | max 0.0015 V | < 0,1 V | GODKÄND |  |
| 3a Vila | Paneluppstart (panel driver låg 0–5 ms) syns låg vid aggregatet | max 0.130 V | ≤ 1,5 V | GODKÄND |  |
| 3a Vila | Panelramar avkodade vid aggregatingången i bypass (3 ramar) | 41 0F 00 08 00 58 ×3 | 41 0F 00 08 00 58 | GODKÄND |  |
| 3b Vila | ESP-läge utan sändning: VIT_AGG hög | min 4.998 V | > 3,5 V | GODKÄND |  |
| 3b Vila | ESP-ram 41 0F 80 08 00 D8 når aggregatet i ESP-läge | 41 0F 80 08 00 D8 | 41 0F 80 08 00 D8 | GODKÄND |  |
| 3b Vila | ESP tar emot panelramen i ESP-läge | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND |  |
| 3c Omslag | NC_A och NO_A aldrig slutna samtidigt (även med studs) | överlapp 0 | 0 | GODKÄND |  |
| 3c Omslag | 74AHCT av (OE# ≥ 2,0 V) när NC_A är sluten och +5V finns | min OE# 3.93 V | ≥ 2,0 V (VIH 74AHCT) | GODKÄND |  |
| 3c Omslag | Relädrag (57.5–59.0 ms, studs 0,5 ms): ingen falsk startbit | min 4.982 V | > 3,5 V | GODKÄND |  |
| 3c Omslag | 12 V-bortfall i ESP-läge: VIT_AGG hög från bortfall till NC_A sluten (140–150.21 ms) | min 0.256 V | > 3,5 V | FALLERAD | 74AHCT följer +5V nedåt innan reläet släpper |
| 3c Omslag | Låg nivå vid aggregatet efter 12 V-bortfall i ESP-läge | 146.03–148.91 ms (2.89 ms lång); +5V < 3,5 V från 145.94 ms | – | INFO | 74AHCT:s höga nivå = VCC = +5V som sjunker medan reläet fortfarande håller (NO_A sluten) |
| 3c Omslag | +5V när NO_A öppnar vid strömbortfall | 1.09 V | – | INFO | R11 47k håller ingen nivå om +5V är borta; aggregatets egen upp-pull (ANTAGET 10k) gör det |
| 3d Bortfall | 12 V bort, ESP hänger med GPIO3 hög: VIT_AGG följer VIT_PANEL igen | max 0.0015 V | < 0,1 V | GODKÄND | släpp 8.91 ms efter bortfallet |
| 3d Bortfall | Panelramar efter släpp avkodade vid aggregatet (2 ramar) | 41 0F 00 08 00 58 ×2 | 41 0F 00 08 00 58 | GODKÄND |  |
| 3d Bortfall | Relä släpper inom 100 ms efter 12 V-bortfall | 8.91 ms | < 100 ms (ANTAGET krav) | GODKÄND |  |
| 3 Vila | RELAY_FB med kontakt B öppen (hög) | 3.00 V | 2,475–3,6 V | GODKÄND |  |
| 3 Vila | RELAY_FB med kontakt B sluten (låg) | 0.000 V | ≤ 0,825 V | GODKÄND |  |
| 3d Bortfall | Spökspänning +3V3 / +5V efter bortfall (ESP som resistiv last) | 0.01 / 0.39 V | – | INFO | se DC-svepet för andra laster |
| 3e K1 vila | Dongel strömlös (+5V = +3V3 = 0 V), spole strömlös: panelramen når aggregatet direkt (NC_A = K1.2) | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND | kontakter ur design.py + datablad (sim/datasheet_relay_pins.json) |
| 3e K1 vila | Dongel strömlös (+5V = +3V3 = 0 V), spole strömlös: ingen väg TX-buffert → VIT_AGG (ström i R1) | 0.000494 µA | < 1 µA | GODKÄND |  |
| 3e K1 vila | +5V finns, ESP i reset/kraschad, spole strömlös, GPIO4 låg (värsta fall): panelramen når aggregatet direkt (NC_A = K1.2) | 41 0F 00 08 00 58 | 41 0F 00 08 00 58 | GODKÄND | kontakter ur design.py + datablad (sim/datasheet_relay_pins.json) |
| 3e K1 vila | +5V finns, ESP i reset/kraschad, spole strömlös, GPIO4 låg (värsta fall): ingen väg TX-buffert → VIT_AGG (ström i R1) | 0.000477 µA | < 1 µA | GODKÄND |  |
| 3e K1 vila | +5V finns, ESP i reset/kraschad, spole strömlös, GPIO4 låg (värsta fall): TX-bufferten av (OE# ≥ 2,0 V) | min 4.36 V | ≥ 2,0 V (VIH 74AHCT) | GODKÄND |  |
| 3e K1 vila | Spole draget (ESP-läge), GPIO4 vilar hög: panelen bortkopplad, aggregatet ser ingen panelram | min 5.000 V | > 3,5 V hela ramen | GODKÄND |  |
| 3e K1 vila | Spole draget (ESP-läge), GPIO4 vilar hög: TX-bufferten på (OE# ≤ 0,8 V via NO_B = K1.5) | max 0.000 V | ≤ 0,8 V (VIL 74AHCT) | GODKÄND |  |
| 3d Spök | Strömlös: reläspänning kan inte nå must-release (relä kan inte dra) | max 0.064 V över spolen | < 0,5 V (10 %, säkert släppt) | GODKÄND |  |
| 3d Spök | Strömlös: VIT_AGG hög trots baklängesmatning | min 4.941 V | > 3,5 V | GODKÄND |  |
| 3d Spök | Strömlös: extra ström ur panelens vita utgång | max 0.268 mA | – | INFO | via R3 + R11 + aggregatets 10k |
| 3d Spök | Strömlös: +3V3 ≤ 3,6 V även om ESP drar ~0 (1 MΩ) | 2.28 V (35 Ω-last: 0.01 V) | ≤ 3,6 V | GODKÄND | spökmatningen ger högst ~0.36 mA |
| 3f Strömlös OC | Dongel strömlös (bypass), panel open-collector med 10k upp-pull, aggregatets upp-pull 10k (ANTAGET): VIT_AGG hög | 3.97 V | ≥ 3,5 V (VIH ANTAGET) | GODKÄND | dongelns last: R3+R4 61k mot GND, R11 47k mot baklängesmatad +5V; R2 hjälper inte strömlöst. Mät panelutgång och aggregatingång (README) |
| 3f Strömlös OC | Dongel strömlös (bypass), panel open-collector med 30k upp-pull, aggregatets upp-pull 10k (ANTAGET): VIT_AGG hög | 3.61 V | ≥ 3,5 V (VIH ANTAGET) | GODKÄND | dongelns last: R3+R4 61k mot GND, R11 47k mot baklängesmatad +5V; R2 hjälper inte strömlöst. Mät panelutgång och aggregatingång (README) |
| 3f Strömlös OC | Dongel strömlös (bypass), panel open-collector med 10k upp-pull, aggregatets upp-pull ingen: VIT_AGG hög | 3.32 V | ≥ 3,5 V (VIH ANTAGET) | DOKUMENTERAD BEGRÄNSNING | dongelns last: R3+R4 61k mot GND, R11 47k mot baklängesmatad +5V; R2 hjälper inte strömlöst. Mät panelutgång och aggregatingång (README) |
| 3f Strömlös OC | Dongel strömlös (bypass), panel open-collector med 30k upp-pull, aggregatets upp-pull ingen: VIT_AGG hög | 2.12 V | ≥ 3,5 V (VIH ANTAGET) | DOKUMENTERAD BEGRÄNSNING | dongelns last: R3+R4 61k mot GND, R11 47k mot baklängesmatad +5V; R2 hjälper inte strömlöst. Mät panelutgång och aggregatingång (README) |
| 3f Strömlös OC | Största panel-upp-pull som ger VIH vid aggregatet, strömlös dongel, aggregatets upp-pull ingen | ≈ 9 kΩ | – | INFO | 4.7k → 4.01 V; 10k → 3.32 V; 15k → 2.88 V; 22k → 2.45 V; 30k → 2.12 V; 47k → 1.68 V; 100k → 1.12 V |
| 3f Strömlös OC | Största panel-upp-pull som ger VIH vid aggregatet, strömlös dongel, aggregatets upp-pull 10k (ANTAGET) | ≈ 57 kΩ | – | INFO | 4.7k → 4.28 V; 10k → 3.97 V; 15k → 3.81 V; 22k → 3.69 V; 30k → 3.61 V; 47k → 3.52 V; 100k → 3.42 V |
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
| 5b Kraft | 24 V 1 ms, källa 1.0 Ω: VIN max | 21.98 V | < 32 V | GODKÄND |  |
| 5b Kraft | 24 V 1 ms, källa 1.0 Ω: +5V/+3V3 inom gräns under och efter | 4.998–4.998 / 3.298–3.298 V | 4,75–5,25 / 3,0–3,6 V | GODKÄND |  |
| 5b Kraft | 24 V 1 ms, källa 1.0 Ω: TVS toppström / energi | 1.30 A / 24 mJ | – | INFO | SMAJ18A 400 W @ 10/1000 µs ≈ 0,58 J (400 W × 1,44 ms, ANTAGET ekvivalens) |
| 5b Kraft | 24 V steg (varaktigt), källa 1.0 Ω: VIN max | 21.98 V | < 32 V | GODKÄND |  |
| 5b Kraft | 24 V steg (varaktigt), källa 1.0 Ω: +5V/+3V3 inom gräns under och efter | 4.998–4.998 / 3.298–3.298 V | 4,75–5,25 / 3,0–3,6 V | GODKÄND |  |
| 5b Kraft | 24 V steg (varaktigt), källa 1.0 Ω: SMAJ18A leder inte varaktigt | 1.30 A, 28.7 W i TVS; ingång 1.33 A | ≈ 0 (24 V > VRWM 18 V) | DOKUMENTERAD BEGRÄNSNING | Varaktigt > 18 V är inte tillåtet (README/DESIGN): PTC 1812L110 löser vid 1,95 A (tid okänd); TVS:en tål inte 29 W i sekunder |
| 5b Kraft | 24 V 1 ms, källa 0.3 Ω: VIN max | 22.46 V | < 32 V | GODKÄND |  |
| 5b Kraft | 24 V 1 ms, källa 0.3 Ω: +5V/+3V3 inom gräns under och efter | 4.998–4.998 / 3.298–3.298 V | 4,75–5,25 / 3,0–3,6 V | GODKÄND |  |
| 5b Kraft | 24 V 1 ms, källa 0.3 Ω: TVS toppström / energi | 2.11 A / 44 mJ | – | INFO | SMAJ18A 400 W @ 10/1000 µs ≈ 0,58 J (400 W × 1,44 ms, ANTAGET ekvivalens) |
| 5b Kraft | 24 V steg (varaktigt), källa 0.3 Ω: VIN max | 22.46 V | < 32 V | GODKÄND |  |
| 5b Kraft | 24 V steg (varaktigt), källa 0.3 Ω: +5V/+3V3 inom gräns under och efter | 4.998–4.998 / 3.298–3.298 V | 4,75–5,25 / 3,0–3,6 V | GODKÄND |  |
| 5b Kraft | 24 V steg (varaktigt), källa 0.3 Ω: SMAJ18A leder inte varaktigt | 2.11 A, 47.5 W i TVS; ingång 2.14 A | ≈ 0 (24 V > VRWM 18 V) | DOKUMENTERAD BEGRÄNSNING | Varaktigt > 18 V är inte tillåtet (README/DESIGN): PTC 1812L110 löser vid 1,95 A (tid okänd); TVS:en tål inte 47 W i sekunder |
| 5b Kraft | Varaktig 18 V (= VRWM), hot-plug från 1.00 Ω: VIN max | 17.75 V | < 32 V (AP63205 rek.) och < 35 V (C12) | GODKÄND |  |
| 5b Kraft | Varaktig 18 V, källa 1.00 Ω: TVS-ström efter insvängning | 2.31e-08 mA | < 1 mA (IR ≤ 1 µA @ VRWM enligt datablad; modellen är grov under VBR) | GODKÄND |  |
| 5b Kraft | Varaktig 18 V, källa 1.00 Ω: +5V/+3V3 inom gräns | 4.998 / 3.298 V | 4,75–5,25 / 3,0–3,6 V | GODKÄND |  |
| 5b Kraft | Varaktig 18 V (= VRWM), hot-plug från 0.05 Ω: VIN max | 17.77 V | < 32 V (AP63205 rek.) och < 35 V (C12) | GODKÄND |  |
| 5b Kraft | Varaktig 18 V, källa 0.05 Ω: TVS-ström efter insvängning | 2.67e-08 mA | < 1 mA (IR ≤ 1 µA @ VRWM enligt datablad; modellen är grov under VBR) | GODKÄND |  |
| 5b Kraft | Varaktig 18 V, källa 0.05 Ω: +5V/+3V3 inom gräns | 4.998 / 3.298 V | 4,75–5,25 / 3,0–3,6 V | GODKÄND |  |
| 5b Kraft | Hot-plug direkt på 24 V, 0,3 Ω: VIN max (SMAJ18A) | 22.64 V | < 35 V (AP63205 abs max DC, även C12 35 V) | GODKÄND | varaktigt 24 V är ändå inte tillåtet |
| 5b Kraft jämförelse | Hot-plug direkt på 24 V, 0,3 Ω: VIN max med tidigare SMAJ15A | 20.70 V | – | INFO | steg 7-värdet |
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
| 6 ESD | 8 kV kontakt på VIT_PANEL (D3, R3 22k → GPIO5), ESP-läge: klämspänning vid kontaktdonet | 20.3 V (TVS 29.9 A) | < 30 V (ANTAGET, se not) | GODKÄND | 30 A > datablad 12 A @ 8/20 µs; IEC-tålighet ej omläst |
| 6 ESD | 8 kV på VIT_PANEL (D3, R3 22k → GPIO5), ESP-läge: ström in i ESP-pinnens diod | 0.40 mA topp, 0.08 nC, pinne 3.93 V | < 5 mA (ANTAGET, ingen injektionsgräns i ESP-datablad) | GODKÄND |  |
| 6 ESD | 8 kV kontakt på GRON (D4, R5 22k → GPIO6), kabel båda sidor: klämspänning vid kontaktdonet | 20.3 V (TVS 29.9 A) | < 30 V (ANTAGET, se not) | GODKÄND | 30 A > datablad 12 A @ 8/20 µs; IEC-tålighet ej omläst |
| 6 ESD | 8 kV på GRON (D4, R5 22k → GPIO6), kabel båda sidor: ström in i ESP-pinnens diod | 0.40 mA topp, 0.08 nC, pinne 3.93 V | < 5 mA (ANTAGET, ingen injektionsgräns i ESP-datablad) | GODKÄND |  |
| 6 ESD | 8 kV på VIT_AGG (D5, R11, NO_A → R1 470 Ω → 74AHCT), ESP-läge: klämspänning | 20.3 V (TVS 29.9 A) | < 30 V (ANTAGET) | GODKÄND |  |
| 6 ESD | 8 kV på VIT_AGG i ESP-läge: ström in i 74AHCT-utgången | 31 mA topp (> 20 mA i 59 ns), 5.37 nC | ≤ 20 mA (IOK abs max, TI) | FALLERAD | IOK har ingen pulsgräns i databladet (gäller som DC-gräns); R1 470 Ω är en kompromiss mot låg nivå vid aggregatet |
| 6 ESD jämförelse | 8 kV på VIT_AGG med tidigare R1 = 100 Ω: ström in i 74AHCT | 139.4 mA topp (> 20 mA i 400 ns), 23.69 nC | – | INFO | jämför IOK 20 mA |
| 6 ESD jämförelse | 8 kV på VIT_AGG med R1 = 1 kΩ: ström in i 74AHCT | 14.7 mA topp (> 20 mA i 0 ns), 2.63 nC | – | INFO | jämför IOK 20 mA |
| 6 Surge | 8/20 µs 100 A in i VIN: VIN max | 54.4 V (TVS 57 A, 50 mJ) | ≤ 40 V (AP63205 abs max 400 ms) | DOKUMENTERAD BEGRÄNSNING | SMAJ18A:s 8/20-tålighet saknas i underlaget; modellens RS är anpassad vid 13,7 A. 100 A-surge ligger utanför vad dongeln är byggd för (README/DESIGN) |
| 6 Surge | 8/20 µs 100 A: +5V / +3V3 under pulsen | 4.998–4.998 / 3.298–3.298 V | – | INFO | medelvärdesmodellen följer inte 20 µs-dynamiken i regulatorn |
| 6 Surge jämförelse | 8/20 µs 100 A in i VIN med tidigare SMAJ15A: VIN max | 45.0 V (TVS 68 A) | – | INFO | steg 7-värdet |
| 6 ESD känslighet | D3 VIT_PANEL, ny placering (stubb 3.1 mm = 31 nH, GND 8 nH), krets ansluten vid kontaktdon (= kortet): topp kontaktdon / ström in i ESP-pinne | 555 V / 24.9 mA | – | INFO | 10 nH/mm och via 0,5 nH ANTAGET; huvudkörningen (6 ESD) har ingen induktans |
| 6 ESD känslighet | D3 VIT_PANEL, ny placering (stubb 3.1 mm = 31 nH, GND 8 nH), krets ansluten vid diod: topp kontaktdon / ström in i ESP-pinne | 556 V / 1.8 mA | – | INFO | 10 nH/mm och via 0,5 nH ANTAGET; huvudkörningen (6 ESD) har ingen induktans |
| 6 ESD känslighet | D3 VIT_PANEL, granskning placering (stubb 25.0 mm = 250 nH, GND 20 nH), krets ansluten vid kontaktdon: topp kontaktdon / ström in i ESP-pinne | 1219 V / 55.1 mA | – | INFO | 10 nH/mm och via 0,5 nH ANTAGET; huvudkörningen (6 ESD) har ingen induktans |
| 6 ESD känslighet | D4 GRON, ny placering (stubb 3.1 mm = 31 nH, GND 10 nH), krets ansluten vid kontaktdon (= kortet): topp kontaktdon / ström in i ESP-pinne | 402 V / 18.0 mA | – | INFO | 10 nH/mm och via 0,5 nH ANTAGET; huvudkörningen (6 ESD) har ingen induktans |
| 6 ESD känslighet | D4 GRON, ny placering (stubb 3.1 mm = 31 nH, GND 10 nH), krets ansluten vid diod: topp kontaktdon / ström in i ESP-pinne | 403 V / 2.6 mA | – | INFO | 10 nH/mm och via 0,5 nH ANTAGET; huvudkörningen (6 ESD) har ingen induktans |
| 6 ESD känslighet | D4 GRON, granskning placering (stubb 25.0 mm = 250 nH, GND 20 nH), krets ansluten vid kontaktdon: topp kontaktdon / ström in i ESP-pinne | 807 V / 36.4 mA | – | INFO | 10 nH/mm och via 0,5 nH ANTAGET; huvudkörningen (6 ESD) har ingen induktans |
| 6 ESD känslighet | D5 VIT_AGG, ny placering (stubb 3.1 mm = 31 nH, GND 7 nH), krets ansluten vid kontaktdon: topp kontaktdon / ström in i 74AHCT | 534 V / 1112.4 mA (> 20 mA i 120.5 ns, 26.49 nC) | – | INFO | 10 nH/mm och via 0,5 nH ANTAGET; huvudkörningen (6 ESD) har ingen induktans |
| 6 ESD känslighet | D5 VIT_AGG, ny placering (stubb 3.1 mm = 31 nH, GND 7 nH), krets ansluten vid diod (= kortet): topp kontaktdon / ström in i 74AHCT | 550 V / 245.6 mA (> 20 mA i 100.2 ns, 8.76 nC) | – | INFO | 10 nH/mm och via 0,5 nH ANTAGET; huvudkörningen (6 ESD) har ingen induktans |
| 6 ESD känslighet | D5 VIT_AGG, granskning placering (stubb 8.0 mm = 80 nH, GND 20 nH), krets ansluten vid kontaktdon: topp kontaktdon / ström in i 74AHCT | 801 V / 1676.3 mA (> 20 mA i 242.1 ns, 49.39 nC) | – | INFO | 10 nH/mm och via 0,5 nH ANTAGET; huvudkörningen (6 ESD) har ingen induktans |
| 7 Tolerans | RX hög nivå, källa 4,75 V, R ±1 % värsta, VDD +1,5 % | 3.004 V | ≥ 2.512 V (0,75 × 3.349) | GODKÄND |  |
| 7 Tolerans | RX hög nivå, källa 5,25 V, R ±1 % värsta, VDD −1,5 % | 3.369 V | ≤ 3.550 V (VDD + 0,3) | GODKÄND |  |
| 7 Tolerans | Grön låg nivå, GPIO6 intern pull-up AV (firmware, huvudfall) | 0.000 V | ≤ 0.813 V | GODKÄND |  |
| 7 Tolerans | OC + R2: hög nivå vid +5V 4,95 V och R ±1 % värsta | 2.694 V | ≥ 2.512 V | GODKÄND |  |
| 7 Tolerans | OC + R2: hög nivå vid +5V 5,05 V och R ±1 % värsta | 2.799 V | ≤ 3.550 V | GODKÄND |  |
| 7 Tolerans pull-up på | Grön låg nivå med GPIO6 intern pull-up 45k PÅ (reset-läge, eller om firmware inte stänger av den), VDD +1,5 % | 0.800 V (marginal 13 mV) | – | INFO | jämför VIL 0.813 V; 45k är typvärde, min-värdet är inte omläst |
| 7 Tolerans | Monte Carlo 20 000 (R ±1 % likformig): min/max vid 4,75 / 5,25 V | 3.004 / 3.368 V | – | INFO | analytiskt, samma ekvation som ngspice-hörnen |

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
| `smaj_vrwm` | 18 | SMAJ18A VRWM 18 V (MDD SMAJ-datablad, LCSC C173513) |
| `vin_abs_dc` | 35 | AP63205 datablad abs max VIN 35 V DC |
| `c12_v` | 35 | C12 RVT47UF35V: märkspänning 35 V (JLC) |
| `relay_vop` | 4 | G6K-2F-Y 5 VDC: must operate 80 % av 5 V (Omron G6K-datablad) |
| `relay_vrel` | 0.5 | G6K-2F-Y 5 VDC: must release 10 % av 5 V min (Omron) |
| `relay_top` | 0.003 | G6K: operate time 3 ms max (Omron) |
| `drain_max` | 30 | AO3400A VDS max 30 V (JLC-attribut) |
| `vgs_rds` | 2.5 | AO3400A Rds(on) 48 mOhm specificerad vid VGS 2,5 V (JLC-attribut) |
| `ahct_io` | 0.025 | SN74AHCT1G125 (TI SCLS378P) abs max IO +-25 mA kontinuerlig |
| `ahct_iok` | 0.02 | SN74AHCT1G125 abs max IOK +-20 mA (utgångsklämdiod) |
| `pesd_vcl1` | 10 | PESD5V0S1BA: VCL max 10 V @ IPP 1 A (8/20 us) |
| `pesd_vcl12` | 14 | PESD5V0S1BA: VCL max 14 V @ IPP 12 A (8/20 us) |

Datablad som lästes i den här sessionen: ESP32-C3 Series Datasheet v2.5 (tabell 5-1, 5-2, 5-4), Omron G6K K106-E1-11 (Ratings/Characteristics; s. 6 G6K-2F-Y Terminal Arrangement TOP VIEW, sha256 25d20461…c0bec57), Diodes AP63200/1/3/5 och AP2114, TI SN74AHCT1G125 SCLS378P, Nexperia PESD5V0S1BA (via sökresultat ur databladet: VBR 5,5–9,5 V @ 1 mA, VCL 10 V @ 1 A och 14 V @ 12 A, Cd 35/45 pF). SMAJ18A (MDD, C173513: VRWM 18 V, VBR max 22,1 V, VC 29,2 V @ 13,7 A, 400 W 10/1000 µs; VBR min 20,0 V = standard-SMAJ-tabell, MDD-PDF:en gick inte att hämta), SS34, AO3400A, PTC och elektrolyten: JLC-attribut i `sim/jlc_live.json`.

## Plottar

| Fil | Innehåll |
|---|---|
| `plots/rx_vit.png` | RX vit (22k/39k): push-pull ESP-läge, bypass med aggregatlast, open-collector + R2, open-collector med panelens 10k, open-collector utan R2 i bypass |
| `plots/rx_gron.png` | RX grön (22k/39k): push-pull med/utan panelens upp-pull, open-collector, och G1p med ESP:s interna pull-up PÅ (visar varför den stängs av) |
| `plots/rx_edge_oc_r2.png` | Långsammaste RX-flanken (open-collector + R2) |
| `plots/tx_9600.png` | TX genom 74AHCT1G125 + R1 470 Ω + NO_A + 2 m kabel (aggregat 10k upp ANTAGET); utgångsström vid flank (470 Ω och tidigare 100 Ω) |
| `plots/idle_failsafe.png` | Hela förloppet: panel låg vid start, reset, relädrag, ESP sänder, 12 V bort med ESP hängd |
| `plots/relay_changeover_zoom.png` | Zoom på drag och släpp med studs |
| `plots/k1_rest.png` | K1 ur design.py + datablad: strömlös dongel, reset (GPIO4 låg) och draget relä medan panelen sänder |
| `plots/ghost_backfeed.png` | Baklängesmatning utan 12 V som funktion av den strömlösa ESP:ns last |
| `plots/oc_unpowered.png` | Strömlös dongel i bypass: hög nivå vid aggregatet mot panelens upp-pull (open-collector), med/utan aggregatets upp-pull |
| `plots/relay_drive.png` | Spolström, drainspänning och VGS, 20/50/100 mH |
| `plots/power_hotplug.png` | Hot-plug 12 V (ESR-svep och utan C12), uppstart +5V/+3V3 |
| `plots/power_24v.png` | 24 V 1 ms-puls (godkänd) och varaktigt 24 V-steg (dokumenterad begränsning) från 1 Ω och 0,3 Ω |
| `plots/power_load.png` | Wi-Fi-toppar 500 mA vid 10,8/12/13,2 V |
| `plots/esd_signal.png` | ESD 8 kV kontakt på VIT_PANEL, GRON, VIT_AGG med R1 470 Ω (jämförelse 100 Ω och 1 kΩ) |
| `plots/surge_vin.png` | 8/20 µs 100 A in i VIN (dokumenterad begränsning) |
| `plots/esd_stub_l.png` | ESD 8 kV med stubbinduktans (10 nH/mm × längd ur PCB): ström in i ESP-pinne/74AHCT, ny placering och granskningens |
| `plots/sens_rx.png` | Toleransfördelning för RX-delaren |

## Modeller

- `sim/models.lib` (utgår från controllerns). PESD5V0S1BA: två antiseriella dioder, anpassade: BV 8.75 V, RS 0.176 Ω per diod → VCL 10.00 V @ 1 A, 14.00 V @ 12 A, VBR 9.29 V @ 1 mA.
- D2 SMAJ18A: BV 21.04 V, RS 0.578 Ω → VC 29.20 V @ 13,7 A, VBR 21.05 V @ 1 mA. Tidigare SMAJ15A (BV 17,6 V, RS 0,399 Ω) finns kvar bara för jämförelser.
- ESD-puls: i = k(e^(−t/τ2) − e^(−t/τ1)), τ1 = 0.496 ns, τ2 = 82.2 ns → 10–90 % 1.00 ns, 50 % vid 60.0 ns, topp 30 A.
- Surge: 8/20 µs enligt IEEE C62.45-approximationen i = I·(t/τ)³·e^(3−t/τ)/27, τ = 3.911 µs → T1 = 8.02 µs, T2 = 19.94 µs, topp 100 A (dubbelexponential gav ingen lösning för 8/20).
- Reläets kontakter: `k1_contacts()` lägger en brytare COM–NC och en COM–NO per pol. Vilken pad som är COM/NC/NO tas ur `sim/datasheet_relay_pins.json`, vilket nät som sitter på paden ur design.py. Ett omkastat stift ger alltså fel beteende i simuleringen (negativtest: 8 av 8 kontroller i 3e fallerar med den gamla stiftningen, se `logs/k1_negtest.log`).
- I modul 3 styrs kontakterna av PWL från skriptet (tvåpass: pass 1 ger tiden då spolströmmen faller under 10 %, pass 2 använder den). Spolen är 237 Ω + L + 1N4148W.
- AP63205 och AP2114H-3.3 är **medelvärdesmodeller** (ingen switchning, ingen reglerloop). Se ANTAGET nedan.

Tidslinjen i modul 3: NO_A sluter 58.0 ms, 12 V bort 140 ms, spolström < 10 % vid 148.41 ms, NO_A öppnar 148.91 ms. Panelramar startar vid 10, 30, 50, 70, 90, 110, 130, 170, 190 ms (ramar som skulle krocka med släppfönstret är borttagna).

### Baklängesmatning (12 V borta, panelens vit och grön höga)

| GPIO3 | ANTAGEN ESP-last | +3V3 | +5V | spolspänning | ström ur panelens vita |
|---|---|---|---|---|---|
| låg | 35 Ω | 0.01 V | 1.28 V | 0.000 V | 0.268 mA |
| låg | 1000 Ω | 0.32 V | 1.29 V | 0.000 V | 0.255 mA |
| låg | 10000 Ω | 1.52 V | 1.29 V | 0.000 V | 0.203 mA |
| låg | 100000 Ω | 2.18 V | 1.77 V | 0.000 V | 0.165 mA |
| låg | 1e+06 Ω | 2.28 V | 1.86 V | 0.000 V | 0.159 mA |
| = +3V3 | 35 Ω | 0.01 V | 1.28 V | 0.000 V | 0.268 mA |
| = +3V3 | 1000 Ω | 0.32 V | 1.29 V | 0.000 V | 0.255 mA |
| = +3V3 | 10000 Ω | 1.07 V | 0.62 V | 0.039 V | 0.236 mA |
| = +3V3 | 100000 Ω | 1.07 V | 0.59 V | 0.062 V | 0.237 mA |
| = +3V3 | 1e+06 Ω | 1.07 V | 0.59 V | 0.064 V | 0.237 mA |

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
| Aggregatets ingång | 5 V CMOS, 10 kΩ upp-pull, 10 pF, VIH 3,5 V / VIL 1,5 V; upp-pull svept 10k/4,7k/2,2k/1k i TX-svepet | Ej uppmätt (samma som controllern). Kabelns 200 pF ligger i kabelmodellen. Med R1 470 Ω beror låg nivå vid aggregatet på upp-pullen. |
| ESP:s interna pull-up | AV i alla RX-kontroller (firmware gpio_pullup_dis); 45 kΩ i varianterna 'pull-up på' | 45 kΩ är typvärde för ESP32-C3:s svaga pull-up; min/max är inte omlästa. GPIO6 har den påslagen efter reset. |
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
| ESD-källa | Dubbelexponentiell ström 30 A topp, 1 ns 10–90 %, 50 % vid 60 ns, parallellt 330 Ω | Förenklad IEC 61000-4-2 8 kV kontakt (uppdraget). Huvudkörningen (6 ESD) utan ledningsinduktans; känslighetskörningen med 10 nH/mm × stubblängd ur PCB + 0,5 nH per via. |
| Ledningsinduktans | 10 nH/mm spår, 0,5 nH via | Tumregel (uppdraget), inte beräknad för kortets uppbyggnad. |
| Aggregatets ingång | 10k upp-pull till 5 V (huvudfall) eller ingen + 1 MΩ | Inte uppmätt. 3f visar båda. |
| Surge | 8/20 µs 100 A rakt in i VIN | Uppdragets puls. SMAJ18A:s 8/20-tålighet saknas i underlaget (bara 10/1000 µs). |
| PESD-modell | Två antiseriella dioder, anpassade till VCL max 10 V @ 1 A och 14 V @ 12 A | Ger databladets värsta klämspänning, inte typvärdet. |
| SMAJ18A-modell | BV 21,05 V @ 1 mA (mitt i 20,0–22,1 V), RS anpassad till VC 29,2 V @ 13,7 A | VBR/VC ur MDD-databladet; VC gäller 10/1000 µs; linjär extrapolering till 100 A är osäker. Tidigare SMAJ15A (BV 17,6 V, RS 0,399 Ω) bara i jämförelser. |
| Matning 12 V tolerans | 10,8–13,2 V (±10 %) | Aggregatets 12 V är bara uppmätt som nominellt 12 V. |

## Begränsningar i simuleringen

### Omslagskontrollerna bevisar inte break-before-make

Kontrollerna 3c "NC_A och NO_A aldrig slutna samtidigt" och "74AHCT av när NC_A är sluten" kontrollerar bara den kontakt-PWL som skriptet självt lägger på (NC öppnar 0,3 ms före NO sluter, ANTAGET). De bevisar inte att reläet bryter före det sluter, och inte att polerna A och B går i takt. Det garanteras av komponenten: G6K-2F-Y är ett DPDT-relä med växlande kontakt (form C, "2c" i Omrons modellnyckel), där ett kontaktblad rör sig mellan NC och NO och inte kan röra båda. Att A och B går i takt är inte specificerat i databladet. Kontakt B styr OE# och kontakt A linjen. Om B sluter lite före A blir bufferten aktiv mot en öppen NO_A (ofarligt). Om B öppnar lite efter A vid släpp driver bufferten en öppen kontakt (ofarligt). Det som simuleringen däremot bevisar sedan steg 10 är **stiftningen**: 3e använder K1 så som den sitter på kortet.

### ESD med ledningsinduktans (känslighetskörning)

Huvudkörningen 6 ESD saknar induktans mellan kontaktdon och TVS. Känslighetskörningen lägger in 10 nH/mm × stubblängden ur PCB:n (`logs/esd_stubs.json`, mätt av gen_pcb.py) i diodgrenen, plus 10 nH/mm × avståndet till GND-vian + 0,5 nH (båda ANTAGET). Två topologier, eftersom routern bestämmer var resten av nätet ansluter: vid kontaktdonets pad (induktansen bara i diodgrenen, sämst) eller vid diodens pad (induktansen i serie före kretsen).

| Diod | Placering | Stubb | Krets vid | Topp vid kontaktdon | Ström in i skyddad krets |
|---|---|---|---|---|---|
| D3 VIT_PANEL | ny | 3.1 mm (31 nH) | kontaktdon (= kortet) | 555 V | 24.9 mA |
| D3 VIT_PANEL | ny | 3.1 mm (31 nH) | diod | 556 V | 1.8 mA |
| D3 VIT_PANEL | granskningens (≈) | 25.0 mm (250 nH) | kontaktdon | 1219 V | 55.1 mA |
| D4 GRON | ny | 3.1 mm (31 nH) | kontaktdon (= kortet) | 402 V | 18.0 mA |
| D4 GRON | ny | 3.1 mm (31 nH) | diod | 403 V | 2.6 mA |
| D4 GRON | granskningens (≈) | 25.0 mm (250 nH) | kontaktdon | 807 V | 36.4 mA |
| D5 VIT_AGG | ny | 3.1 mm (31 nH) | kontaktdon | 534 V | 1112.4 mA, > 20 mA i 120 ns, 26.5 nC |
| D5 VIT_AGG | ny | 3.1 mm (31 nH) | diod (= kortet) | 550 V | 245.6 mA, > 20 mA i 100 ns, 8.8 nC |
| D5 VIT_AGG | granskningens (≈) | 8.0 mm (80 nH) | kontaktdon | 801 V | 1676.3 mA, > 20 mA i 242 ns, 49.4 nC |

Slutsats: med induktans blir strömmen in i den skyddade kretsen mycket större än i huvudkörningen. Den flyttade placeringen hjälper: D3 55 → 25 mA in i ESP-pinnen, D5 1676 → 246 mA in i 74AHCT. **74AHCT1G125 i ESP-läge är fortfarande svagaste punkten:** 246 mA topp på kortet (1112 mA om kretsen satt vid kontaktdonet), långt över IOK 20 mA. Det gäller bara när reläet är draget. I bypass når pulsen inte 74AHCT. Verklig tålighet beror på 74AHCT:s egna ESD-strukturer (inte simulerade). Möjliga förbättringar, inte gjorda: R1 1 kΩ (kräver att aggregatets upp-pull är svagare än ≈ 3 kΩ), eller en andra PESD direkt vid U2.4. ESP-pinnarna (25/18 mA på kortet, D3/D4) skyddas av R3/R5 22k. ESP-databladet anger ingen injektionsgräns.

### Open-collector med svag upp-pull + strömlös dongel (bypass)

Utan ström är K1 släppt och panelen går direkt till aggregatet. Dongeln belastar ändå linjen: R3+R4 (61k) mot GND via ESP-pinnens diod, och R11 47k mot en baklängesmatad +5V. Om panelens vita utgång är open-collector är den höga nivån en spänningsdelare (3f, `plots/oc_unpowered.png`):

| Panelens upp-pull | Aggregat utan upp-pull | Aggregat med 10k upp-pull (ANTAGET) |
|---|---|---|
| 4.7k | 4.01 V | 4.28 V |
| 10k | 3.32 V | 3.97 V |
| 15k | 2.88 V | 3.81 V |
| 22k | 2.45 V | 3.69 V |
| 30k | 2.12 V | 3.61 V |
| 47k | 1.68 V | 3.52 V |
| 100k | 1.12 V | 3.42 V |

Aggregatet ser inte VIH 3,5 V (ANTAGET) när panelens upp-pull är svagare än ≈ 9 kΩ utan egen upp-pull i aggregatet, eller ≈ 57 kΩ med 10k i aggregatet. R2 hjälper inte när dongeln är strömlös (den går till +5V). Det är ingen simulerad brist i en känd krets, utan en okänd kombination: panelutgången och aggregatingången är inte uppmätta. Åtgärd i README: mät panelens vita utgång (tomgång och med 10k mot GND) innan installation.


## Vad som INTE är simulerat

- Reglerloopar och stabilitet (AP63205, AP2114H); switchrippel och EMI från bucken. Medelvärdesmodellerna visar bara nivåer och energiflöden.
- EMC (utstrålning, immunitet), kabelns verkliga utbredning (bara en π-länk per 2 m). Layoutens induktans i ESD-vägen bara som känslighetskörning (10 nH/mm ANTAGET), ingen fältlösning.
- Temperatur (reläet −40…+70 °C, PTC-tripptid, elektrolytens ESR i kyla), åldring.
- Verkligt relä: kontaktstuds, överföringstid och spolinduktans är ANTAGET; mekanisk livslängd.
- Verklig panel och verkligt aggregat: drivsteg, ingångssteg, tröskelnivåer och kabelns längd är inte uppmätta.
- ESP32-C3 internt: strömlös förbrukning, uppstart vid låg matning (brownout), pinnarnas injektionsgräns.
- USB-C-matningen (D6 B5819W), USB utan 12 V (VBUS → D6 → +5V och baklänges genom U1 till VIN ≈ 4,2 V, D1 spärrar mot 12 V; troligen ofarligt, inte simulerat) och samtidig USB + 12 V.
- PTC:ns tripptid och temperaturförlopp vid varaktig överström.
