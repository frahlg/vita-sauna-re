# 04 – Injektion (PLAN – gör inte detta förrän protokollet är känt)

Förutsättning: `PROTOCOL.md` är ifylld och sniffern har visat att du kan återskapa en knappram byte för byte, inklusive checksumma.

## Princip
Originalpanelen sitter kvar. ESP32 lägger till egna kommandon på panelens sändlina **utan att störa**. Originalboxen är kvar som enda styrning av 230 V,
termisk säkring, timer och temperaturgräns. Inget i designen kan förbi dessa: ESP32 kan bara "trycka knappar" som en människa.

## A. Seriell injektion (om protokollet är UART)
- Panelens sändlina är oftast push-pull från panel-MCU. Direkt parallellkoppling kan skapa busskonflikt. Välj:
  1. **Seriemotstånd + öppen kollektor:** ESP32 TX → transistor (NPN/N-FET) som drar linan låg bara när ESP32 vill sända. Fungerar bara om linans idle är hög med pull-up.
  2. **Mux/switch i linan:** analog switch (74HC4053/CD4066) som kopplar antingen panel eller ESP32 till boxens RX. Panelen förblir kopplad till sin display via sin egen matning.
  3. **Man-in-the-middle:** boxens RX ← ESP32 ← panelen. ESP32 vidarebefordrar panelens byte och lägger till egna. Mest kontroll, men utan ESP32 slutar panelen fungera, så ha en bypass-kontakt tillgänglig.
- Nivåer: samma som sniffern (delare/nivåskiftare), men med en transistor/open-drain-driver för TX.
- **Kollisionshantering:** sänd bara i tyst fönster efter panelens ram (se tidsmönster i fas 3). Om boxen pollar periodiskt: svara/skicka direkt efter en ram. Backa slumpmässigt vid ramfel.
- **Begränsa:** implementera lokal tillstånds­maskin i ESP32: kräver lokal "armering" (fysiskt tryck eller dörrkontakt), maxtid (<= originalets timer), avbryt vid tappat status­svar från boxen, av efter omstart.
- Verifiering: efter varje injicerad kommandosekvens läser du status tillbaka från boxen och avbryter om avvikelse. Använd ev. effektmätare (Shelly Plug S) på nätuttaget för att bekräfta värmefunktion.
- Testa först med ofarliga kommandon: ljus, volym, display-timer. Först därefter TEMP/TIME/Power.

## B. Knappemulering (om protokollet är komplicerat)
- **Mekaniska knappar:** reläer/optokopplare (halvledar-SSR med låg läckström) parallellt över knappkontakterna. Mekaniska reed-reläer fungerar också.
- **Kapacitiva knappar (denna panel är kapacitiv):** (a) ledande kopplingspunkt ned till kontaktytan vid sensorpaden via en liten isolerad kabelsko och ett optokopplat/triac-fritt ställ,
  (b) "fingersimulering": en transistor/analog-switch från sensorpaden till GND via ett litet motstånd (100–1k) kan trigga vissa controller-IC; testa med oscilloskop.
  (c) Bästa vägen: lödda trådar till panelens touch-IC:s utgångar. Det kräver att du öppnar panelen; håll den separat från nätspänning.
- Sekvens: Power → vänta på status → TIME+ n gånger → TEMP+ n gånger. Läs alltid tillbaka status.

## C. Byte av panel (fas 5)
När protokollet är känt kan en egen panel (ESP32 + display) ersätta den. Boxen och dess säkerhetsfunktioner förblir. Gör bara detta om protokollet innehåller allt som originalpanelen gör.

## Det här gör vi INTE
- Ändrar inte maxtemperatur, timergräns eller säkringar. Tar inte bort eller överbryggar termisk säkring/NTC/säkring.
- Kopplar inte ESP32 mot nätspänning. Stänger inte av originalskydd i mjukvara.
