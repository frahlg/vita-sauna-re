# 05 – Hårdvara att beställa (priser som visades 2026-11-23)

Uppmätt panelkabel ("Control", 4-polig vit kontakt, troligen JST XH 2,5/2,54 mm): **brun = GND, gul = +12 V, grön = 5 V UART (idle hög), vit = 5 V UART (idle hög)**, en lina per riktning.
Mål: ESP32 som drivs från 12 V på kabeln, lyssnar passivt på de två 5 V-linorna, och en T-/Y-kabel så att originalpanelen sitter kvar utan att något klipps.
Verifierat = sida laddade (HTTP 200) och priset är läst från sidan. Allt annat är slutsatser.

## Rekommenderat kit: "Waveshare-boxen" (inkapslat, 12 V in på skruvplint)

| # | Artikel | Butik / länk | Pris (visat) | Varför |
|---|---|---|---|---|
| 1 | Waveshare ESP32-S3-RS485-CAN (ESP32-S3, 16 MB flash, DIN-skena-kapsling, USB-C, matning 7–36 V på skruvplint, SH1.0-kontakt med GND, 3V3, **GPIO1, GPIO2**; kabel SH1.0 4-pol ca 150 mm medföljer) | Amazon.se, säljare Waveshare: https://www.amazon.se/-/en/Waveshare-Industrial-ESP32-S3-Communication-Interfaces/dp/B0FMYL5SZX – specifikation: https://www.waveshare.com/esp32-s3-rs485-can.htm | 329,89 kr + 66,80 kr frakt (leverans 5–10 dec), "In stock" | Färdig kapsling, 12 V rakt på plint, två fria GPIO på SH1.0 = exakt de två UART-linorna. RS485/CAN-delen används inte. Generisk ESP32-S3 i ESPHome (ingen särskild ESPHome-sida hittad). |
| 2 | 4 st XH 2.54 4P hona + hane med kabel (30 cm, kabelfärger svart/röd/gul/vit) | pchbutik: https://shop.pchbutik.se/sv/xh-kit/1932-4-st-xh-254-5p-hona-och-hane-med-kabel-och-kontakt.html | 29,00 kr, i lager (sökträff: ca 7 st) | Färdiga XH-pigtails: 1 hona + 1 hane + grenledning ger T-kabeln. Du får 4+4 st, räcker till reserver. |
| 3 | Motstånd kolfilm 0,25 W 10 kΩ ×6 (min. 10 st) | Electrokit: https://www.electrokit.com/motstand-kolfilm-0.25w-10kohm-10k | 10 st = 10 kr, i lager (7 553 st) | Spänningsdelare per linje: 10k seriemotstånd + 2×10k i serie mot GND = 3,33 V från 5 V. Passiv avlyssning utan nivåskiftare. |
| | **Summa** | | **ca 369 kr + frakt (Amazon 66,80 kr, Electrokit och pchbutik frakt tillkommer)** | |

Du behöver även: lödkolv, krympslang, ev. liten bit pertinax. Lödda delarna kan sitta i krympslang i grenledningen, inget extra hus krävs.

### Tillägg inför TX-injektion (fas 4, köp först då)
| Artikel | Länk | Pris |
|---|---|---|
| Nivåomvandlare 4 kanaler dubbelriktad (EKM039, BSS138) | https://www.electrokit.com/nivaomvandlare-4-kanaler-dubbelriktad | 35 kr, i lager (105 st) |
| DCDC-omvandlare 8–23 V / 5 V 3 A (för HV-referens på 5 V) | https://www.electrokit.com/dcdc-omvandlare-8-23v-/-5v-3a | 129 kr, i lager (77 st) |
| Apparatlåda för ovanstående, 60×60×40 mm ABS IP65 | https://www.electrokit.com/apparatlada-60x60x40mm-abs-ip65 | 59 kr, i lager (6 st) |
Skälet: BSS138-omvandlaren behöver 5 V på HV-sidan. Kapslingen i kit A har ingen 5 V-utgång.

## Alternativ: Electrokit, allt i lager, byggs själv i apparatlåda

| # | Artikel | Länk | Pris |
|---|---|---|---|
| 1 | ESP32-S3-DEV-KIT-N16R8 (Waveshare, USB-C, 5 V/3,3 V matning, ESPHome-kompatibel med DevKitC-1) | https://www.electrokit.com/esp32-s3-utvecklingskort-16mb-psram-8mb | 179 kr, 48 st |
| 2 | DCDC 8–23 V / 5 V 3 A (12 V → 5 V till devkitet) | https://www.electrokit.com/dcdc-omvandlare-8-23v-/-5v-3a | 129 kr, 77 st |
| 3 | Nivåomvandlare 4 kanaler EKM039 (3,3 V ↔ 5 V, för RX nu, TX senare) | https://www.electrokit.com/nivaomvandlare-4-kanaler-dubbelriktad | 35 kr, 105 st |
| 4 | Apparatlåda 60×60×40 mm IP65 | https://www.electrokit.com/apparatlada-60x60x40mm-abs-ip65 | 59 kr |
| 5 | XH-pigtails (som kit A, pchbutik) | https://shop.pchbutik.se/sv/xh-kit/1932-4-st-xh-254-5p-hona-och-hane-med-kabel-och-kontakt.html | 29 kr |
| | **Summa** | | **431 kr + frakt** |
Fördel: leverans 1–3 dagar och 5 V-referens för TX finns redan. Nackdel: inte färdig kapsling, mer lödning, devkitet har stiftlist som kan behöva lödas (variant "med headers" var slut).
Obs: devkitet tål 5 V på 5V-pinnen; förse det från bucken, inte från 12 V.

Övriga alternativ jag hittade (ej rekommenderade nu): M5Stack Atomic RS485 Base med Atom Lite (Kopplo, https://www.kopplo.se/en/esp32/m5stack-atomic-rs485-base-a131, matar Atom från 6–24 V men har bara RS485-gränssnitt och döljer GPIO, passar inte våra 5 V-TTL-linor); LilyGO T-CAN485 (Bad Energy, 200 kr, matning bara 5–12 V och RS485/CAN-fokus); Redisage P01 (12–30 V, dyr, ingen wifi på P01).

## Koppling (kit A)

```
Sauna-boxens panelkontakt ──(hona-pigtail F1)──┐
                                                ├── grenledning (4 ledare, lödd + krympslang) ── mot ESP-boxen
Panelkabelns kontakt  ──(hane-pigtail M1)──────┘
```
Krav: originalpanelen ska fortfarande ansluta till boxen genom T-kabeln. Du sätter F1 på boxens kontaktlist och M1 in i panelkabelns kontakt. Om panelkabelns kontakt visar sig vara en hane (list), använd två honor eller två hanor i stället. Kolla könen på dina foton först.
Håll ledarfärgen lika i alla tre grenar (använd brun/gul/grön/vit i dina egna ledare eller märk pigtailens svart/röd/gul/vit enligt en tabell).

| Sauna-ledare | Till ESP-boxen | Anmärkning |
|---|---|---|
| Brun (GND) | Plint **V−** (power negative) **och** SH1.0 GND | Gemensam jord. Mät med summer att V− och SH1.0-GND är samma nät (borde vara; verifiera). |
| Gul (+12 V) | Plint **V+** (power positive, 7–36 V) | **Bara** till matningsplinten. Matningen är dessutom skyddad av boxens egen DC-DC. Sätt gärna en liten 250 mA-säkring i serie. Koppla inte USB-C samtidigt (Waveshare: kan skada). |
| Grön (5 V UART) | 10k seriemotstånd → nod → **GPIO1** (SH1.0); noden → 2×10k i serie → GND | Delare 5 V → 3,33 V. |
| Vit (5 V UART) | samma delare → **GPIO2** (SH1.0) | Vilken lina som är panel→box och box→panel är OKÄNT. Byt GPIO1/2 i `substitutions` om fel. |

SH1.0-kabeln som medföljer har stiftordning (enligt Waveshare): GND, 3V3, GPIO2, GPIO1. Använd GND, GPIO2 och GPIO1; **3V3 lämnas orörd**. Ställ ledarna så att 5 V aldrig kan nå 3V3- eller GPIO-stiften direkt: delaren sitter alltid emellan.
Delarna kan lödas på en liten bit perfboard i krympslang eller direkt på SH1.0-pigtailens ledare.

Firmware: `firmware/sniffer-waveshare-s3.yaml` (ESPHome-konfiguration validerad med `esphome config`; inte kompilerad för S3 än, och inte provad på kortet). Flashning: första gången med USB-C (ej samtidigt med plintmatning), därefter OTA.

## Kit B – kopplingsschema
- 12 V (gul) → DCDC-ingång +, brun → DCDC −. DCDC ut 5 V → devkit 5V, GND → devkit GND. Samma 5 V → EKM039 HV, 3V3 från devkit → EKM039 LV, GND gemensam.
- Grön/vit → EKM039 HV1/HV2, LV1/LV2 → devkit GPIO (t.ex. 4 och 5).
- Obs: EKM039 har 10k-pullups på båda sidor; det belastar ev. 5 V-linorna lite. Okej för dessa slöa linor, men mät att linorna fortfarande går till 5 V.

## Verifiera innan du köper/kopplar
1. Panelkontaktens verkliga tonhöjd (2,5/2,54 mm) och kön (hane/hona) på båda sidor.
2. Att gul verkligen är 12 V mot brun med belastning (panelen på), inte bara tomgång.
3. Hur mycket ström panelen drar på 12 V (mät) – ESP32-S3-boxen drar upp till några hundra mA i wifi-toppar. Kontrollera att boxens 12 V-utgång klarar panel + ESP.
4. Att V− och SH1.0-GND är samma nät på Waveshare-kortet (summer).
5. Att linorna inte är RS485 (A/B): du mätte 5 V idle hög på båda, vilket pekar på TTL-UART, men se `02-logikanalysator.md`.
