# Triage av Claude CLI-granskningen (2026-11-25)

Rå granskning: `claude-review-raw.md`. Claude fick bara README, SIM.md, förväntad nätlista, DRC-sammanfattning och BOM, inte PCB-filen, och markerade det själv.

| # | Påstående | Bedömning | Åtgärd |
|---|---|---|---|
| 1 | RGB-ström via panelkabelns 12 V utan känd kapacitet | Riktigt, redan känt | Kvar som risk (README, ORDER). Mät först, annars separat 12 V via J3. |
| 2 | Strömbanor ej verifierade | Kontrollerat nu: 12V_IN 1,2 mm, LED_12V/LED_x 1,2 mm (0,4–0,5 mm på korta diodspår), GND via kopparplan på båda lager | Ingen ändring |
| 3 | RGB-retur delar GND med UART | Riktigt, litet | Dokumenterat i README |
| 4 | Vit linje antas push-pull | Riktigt, redan känt | Dokumenterat, mät före beställning |
| 5 | Ingen hårdvaruwatchdog | Riktigt, redan känt | Dokumenterat |
| 6 | RELAY_FB läser kontakt B | Riktigt | Dokumenterat |
| 7 | PTC-derating vid värme | Riktigt | Dokumenterat |
| 8 | AMS1117 med keramik | Riktigt oro. Gäller datablad för C6186 som ej lästs | Dokumenterat, byte till AP2112K-3.3 föreslås. Inte gjort (kräver omlayout). Claudes påstående att AP2112K "inte kan" är fel: 600 mA räcker för ESP32-S3 i normal drift, men marginalen är lägre än AMS1117:s 1 A. |
| 9 | Hot-plug ringning med keramisk C1 | Rimligt, ej simulerat | Ej åtgärdat |
| 10 | Antennzon okontrollerad | Kontrollerat: modulens footprint har keepout (alla spår/koppar) till y 6,0 och DRC är ren | Ingen ändring |
| 11 | J8 PH2.0 vs Grove HY2.0 | Troligt men oprövat | Dokumenterat |
| 12 | USB-only ger ~4,35 V på +5V | Riktigt | Lagt i README |
| 13 | Återmatning via buckens utgång | Ej verifierat | Redan "overifierat" i README |
| 14 | Omvänd polaritet via F2/D9–11 | Riktigt: F2 sitter före D1 | Lagt i README |
| 15 | Strömlöst kort matas baklänges via R3 | Rimligt | Ej åtgärdat |
| 16 | Summa 3 A | Riktigt, redan känt | Dokumenterat |
| 17 | K1-stiftning ej verifierad | Redan i listan | Kvar |
| 18 | 4 kHz hörbart | Möjligt | ESPHome-frekvensen kan höjas (LEDC) |
