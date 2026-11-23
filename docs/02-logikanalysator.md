# 02 – Logikanalysator och loggning (fas 2–3)

## Utrustning
- 8-kanals 24 MHz Saleae-klon (CY7C68013A), ca 100–200 kr. Duger för UART upp till några Mbaud.
- Mjukvara: PulseView + sigrok (`sudo apt install pulseview sigrok-cli`) eller Saleae Logic 2.
- Mätkablar med klämmor (IC-kläm) eller hakar; matchande JST-Y-kabel (se 01).

## Nivåvarning
Många klonernas ingångar tål 5 V (de är 3,3 V-logik med 5 V-tolerans) men inte 12 V. **Kontrollera din modell.**
Om en datalinje visar >5 V i steg 1: använd spänningsdelare (t.ex. 10k/4,7k för 12 V → ~3,8 V, finjustera efter mätning) eller optokopplare.
Anslut alltid GND först.

## Anslutning
- Kanal 0: datalinje 1. Kanal 1: datalinje 2. Kanal 2: ev. tredje lina. GND till boxens logik-GND.
- Sondera på panelkontakten (Y-kabel). Anslut inte något till 230 V-delar.

## Inspelning (sampla ≥ 1 MS/s; för 9600 baud räcker 100 kS/s, men 1–4 MS/s ger marginal)
Spela in **separata filer** så att du kan jämföra. Namnge `captures/NN-beskrivning.sr`:
1. `01-idle.sr` – bastun av, panel ansluten, 10 s.
2. `02-power-on.sr` – Power tryckt (på), vänta tills den värmer.
3. `03-temp-plus.sr` – ett (1) tryck på TEMP+.
4. `04-temp-minus.sr` – ett tryck på TEMP−.
5. `05-time-plus.sr` – ett tryck på TIME+. Därefter `06-time-minus.sr`.
7. `07-light.sr`, `08-power-off.sr`.
Gör varje tryck två till tre gånger (`03a`, `03b`) för att särskilja brus från signal. Skriv ner tidpunkter och panelens display efter varje tryck.
Exportera till CSV för verktygen: `sigrok-cli -i capture.sr -O csv > capture.csv` (eller PulseView: Save as CSV med UART-decoder, välj "annotations").

## Baud-detektion
1. Mät kortaste pulsbredd i PulseView (markör): baud ≈ 1 / bitbredd. Vanliga: 2400, 4800, 9600, 19200, 38400, 57600, 115200.
2. Lägg till UART-avkodare i PulseView, prova 8N1, sedan 8E1/8O1, och se om byte-flödet ger rimlig ASCII eller upprepade ramar.
3. **Inverterad logik:** om idle ligger lågt och startbit är hög, slå på "Invert". Vissa paneler använder inverterad UART.
4. **RS485/differentiell:** om två linor är varandras inversa (A/B) är det RS485/differentiell – då behövs en RS485-transceiver (MAX485/SP3485), inte direkt UART.
5. **Enkeltråd (half-duplex):** om bara en lina rör sig och både panel och box använder den.
6. **Synkron (klocka + data):** om en lina har regelbunden klockpuls (t.ex. 100 kHz) och en annan data, är det SPI/I²C-liknande, inte UART. Då gäller `docs/04` med andra metoder.

## Avkodningsguide
- **Ramstruktur:** leta efter startbyte(s) (t.ex. `0xAA`, `0x7E`) eller avslutare (`0x0D 0x0A`, `;`). ASCII-protokoll: titta efter läsbar text.
- **Periodiska ramar:** boxen skickar ofta status med fast intervall; panelen skickar knappramar bara vid tryck.
- **Diffa:** kör `python3 tools/decode.py diff captures/01-idle.csv captures/03-temp-plus.csv` – byten som ändras med TEMP syns direkt.
  Jämför innan/efter ett tryck och se vilken byte som ändras med exakt ±1 (°C eller min).
- **Värdemappning:** sätt TEMP till kända värden (t.ex. 40, 45, 50 °C) och se vilken byte som följer; på samma sätt TIME (5, 10, 15 min).
- **Checksumma:** sista byte(n) i ramen. `decode.py check` provar summa, XOR, två-komplement och några CRC8-varianter (poly 0x07, 0x31, 0x1D, CRC-8/MAXIM). Hittas ingen: provsätt med/utan startbyte.
- **Statusbitar:** en byte där enskilda bitar växlar med ljus/värme/power är bitfält.
- Dokumentera allt i `PROTOCOL.md` med exempel på råa ramar.
