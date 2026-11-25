# Granskning av vita-sauna-dongle

Jag har inte ändrat några filer i repot och inte gjort några commits. Den enda fil jag skrev är en kort anteckning i plan-filen som plan-läget kräver.

Hittat totalt: 3 BLOCKER, 9 VIKTIGT och 6 SMÅTT. Hårdvarans grundprincip håller. Det farliga sitter i firmware: ramsynken kan låsa fel och skicka okända bytes till aggregatet, och panelens av-knapp vinner inte i ESP-läge. Dessutom är rotationerna i CPL okontrollerade och måste ses över i JLC:s preview innan beställning.

**Märkning:** **[K]** = jag har kontrollerat det själv (kört verktyg eller räknat). **[L]** = bara läst eller bedömt.

## BLOCKER

1. **Ramsynken kan låsa i fel läge och skicka fel bytes till aggregatet.** `firmware/sauna-dongle.yaml:294-312` (tolkningen) och `:350-360` (vidarebefordran). Ramgränsen hittas bara med checksumman, och bufferten töms efter en träff. Det betyder att en felaktig synk sitter kvar för alltid, eftersom ramen upprepas. **[K]** Jag sökte igenom 6 888 realistiska ramar (25–65 °C, timer 5–60 min, byte 3 = 00/80/87) och fick 48 felaktiga träffar. Exempel: `3C 3C 80 08 00 00` läses som `00 3C 3C 80 08 00`. Då blir byte 3 = 0x3C (okända styrbitar) och byte 4/5 = 80/08, och det skickas vidare till aggregatet i ESP-läge. Bara byte 1 och 2 begränsas.
   - **Åtgärd:**
     - Kräv att byte 4 = 0x08 och byte 5 = 0x00, och att börvärdet ligger inom tillåtet intervall.
     - Använd paus på linjen som ramgräns (UART-timeout).
     - Kräv två lika ramar i rad.
     - Bygg den utgående ramen bara av kända fält.

2. **Panelens av-knapp vinner inte i ESP-läge.** `yaml:355`: med `ovr_on=1` tvingas bit 0x80 till på, oavsett vad panelen skickar. Den som sitter i bastun kan alltså inte stänga av. Det enda som stoppar är session-vakten, som slår till först efter timer + 5 min (högst 65 min). **[L]**
   - **Åtgärd:** varje ändring i panelramen, och särskilt 0x80 som går från 1 till 0, ska anropa `release_relay`.

3. **Rotationerna i CPL är okontrollerade.** `scripts/export_jlcpcb.py:53` skriver KiCads rotation rakt av, utan korrigering. KiCads standardfotavtryck kräver ofta en förskjutning hos JLC. Det gäller Q1/U2/U5 (SOT-23), U4 (SOT-223), C12 (CP_Elec), D1/D2 (SMA), D6/D7 (SOD-123), D3–D5, D8 och J3 (HRO). Följder om det blir fel:
   - C12 bakvänd på VIN (upp till 13,2 V) går sönder.
   - D2 bakvänd kortsluter VIN, och då löser F1 ut.
   - **[K]** Pad 1 sitter på rätt nät i pcbnew för D1, D2, C12, D6, D7, D8, U1, U2, U4, U5, Q1 och K1.
   - **[L]** Hur JLC själva vänder delarna har jag inte kunnat kontrollera.
   - **Åtgärd:** kontrollera varje polariserad del i JLC:s preview innan beställning.

## VIKTIGT

4. **Reläet slår om mitt i en ram.** `yaml:338` och `release_relay`. NC_A öppnar när som helst, så aggregatet kan få en avhuggen panelram följd av en ESP-ram. Aggregatets egen ramsynk kan då låsa fel på samma sätt som i punkt 1. **[L]**
   - **Åtgärd:** slå om direkt efter en hel panelram och lämna en paus. Vid släpp: stoppa sändningen, vänta tills den är klar och släpp reläet sist.

5. **Grön linje kontrolleras inte i övervakningen.** `yaml:320-336`. Session-vakten använder `box_frame`, men utan att kontrollera att ramen är färsk. Om grön linje tystnar och sista ramen säger "av" slår vakten aldrig till. **[L]**
   - **Åtgärd:** kräv `box_alive` i ESP-läge.

6. **Reläet hålls under OTA och utan Home Assistant.** Under OTA står main-loopen still: reläet förblir draget och inga ramar skickas till aggregatet. Hur aggregatet reagerar på en tyst linje är okänt. **[L]**
   - **Åtgärd:** släpp reläet i `ota: on_begin`. Överväg att även släppa det när API-klienten kopplar ifrån.

7. **Ett fastnat relä upptäcks inte.** Om Q1 kortsluts eller kontakt B svetsas fast visar RELAY_FB låg medan `relay_out` är av. Det övervakas inte, och bypassen är då förlorad. **[L]**
   - **Åtgärd:** larma i det läget och låt ESP:n skicka panelramen orörd vidare, som en transparent repeater.

8. **12 V-matningens tålighet.** `design.py:95`: D2 är SMAJ15A med VRWM 15 V. De 12 V:n är bara uppmätta som nominellt värde. Om aggregatet har en oreglerad trafo kan tomgångsspänningen ligga på 14–17 V. **[L]**
   - **Åtgärd:** mät på tomgång och med värmen på. Överväg SMAJ18A (VC 29,2 V, under 32 V). Den är inte simulerad.

9. **Bypass utan ström om panelen är open-collector med svag upp-pull.** Utan ström ligger R11 mot spök-5 V (≈1,3 V) och R3+R4 (61k) mot GND. **[K, handräkning]** Med 30k upp-pull får aggregatet ≈2,7 V, under den antagna VIH 3,5 V. Då kan panelen sluta fungera just när dongeln saknar ström. SIM V6 täcker bara fallet med 10k.
   - **Åtgärd:** mät panelutgångens impedans före installation, till exempel med 10k last mot GND.

10. **ESD-dioderna sitter långt från plintarna.** **[K, pcbnew]**
    - D3 sitter på en stickledning ≈25 mm från J1.3 (vägen går via B.Cu).
    - D5 sitter på en stickledning ≈8 mm från J2.3, medan K1.3 → R1 → 74AHCT nås direkt (6 mm).
    - Simuleringen saknar ledningsinduktans, så resultatet 31 mA för 74AHCT är för optimistiskt.
    - **Åtgärd:** flytta D3–D5 intill pads på J1/J2.

11. **Två omslagskontroller är för snälla.** 3c "NC_A och NO_A aldrig slutna samtidigt" och "74AHCT av när NC_A sluten" bekräftar bara den PWL som skriptet självt lägger på (`SIM.md:255,316`). De bevisar inte att reläet bryter före det sluter eller att polerna A och B går i takt. **[L]**

12. **K1:s stiftning och spolpolaritet är inte oberoende kontrollerade.** `design.py:183-186` mappar 1 spole+, 3/6 COM, 4/5 NC, 2/7 NO. Fotavtryckets pad-nummer kommer från LCSC. **[L]** Kontrollera mot Omrons "Terminal arrangement (top view)" och polariteten för G6K. Rotationen 90° måste också ses i JLC:s preview.

## SMÅTT

13. **12 V/GND genom kortet räcker.** **[K]** Båda går som 0,8 mm på B.Cu, cirka 50 mm (J1.1 → J2.1 och J1.2 → J2.2), plus GND-ytor. Det ger ≈30 mΩ och räcker gott för under 2 A. Två små nackdelar:
    - 12V_IN går tvärs över hela kortet på y = 23,45, rakt under U1 (bucken), och delar B.Cu-jordytan.
    - GRON och VIT_PANEL tar långa omvägar på B.Cu, och GRON går under ESP-modulen.
    - Det påverkar EMC, inte funktionen.

14. **Antennzonen ser rimlig ut.** **[K]** Den täcker x 15,4–32,6 och y ≤ 5,65 på båda lagren, utan kopparfyllning, och modulen sitter vid kortkanten. U4 och U2 sitter dock bara ≈2 mm utanför zonen. Wi-Fi-räckvidden är inte provad.

15. **Felkoppling ger skador.** Om 12 V hamnar på stift 3 eller 4 i pigtailen leder PESD-dioderna D3–D5 direkt från den osäkrade 12 V-matningen. **[L]** J1 och J2 är 180° vridna mot varandra (**[K]** stift 1 på y 21,7 respektive 32,2). Kontrollera silk och etiketter på lådan.

16. **USB utan 12 V är inte simulerat.** VBUS går via D6 och L1 och baklänges genom U1 till VIN (≈4,2 V). D1 stoppar strömmen ut mot 12 V. Troligen ofarligt. **[L]**

17. **Home Assistant-reglagen är tysta utan relä.** När reläet är av ignoreras de utan återkoppling, men `number` står i optimistiskt läge och visar ändå det nya värdet. Det är vilseledande. **[L]**

18. **Riktning vit/grön.** Om riktningen visar sig vara fel begränsar R1 470R krocken till ≈10 mA. Det är bra. **[L]** Aktivera inte ESP-läget förrän riktningen är bekräftad genom att lyssna i bypass.

## Det här höll när jag kontrollerade det
- **DRC:** jag körde om den och fick 0 fel, 0 oanslutna och 0 paritetsavvikelser. **[K]**
- **OE#-logiken:** med reläet släppt blir OE# ≈4,36 V och RELAY_FB ≈3,0 V. Bufferten är bara kopplad till NO_A. **[K, handräkning]**
- **Pull-up på RX:** firmwarens resonemang stämmer. I ESP-IDF 5.5.6 rör `uart_set_pin` inte pull-up på RX via GPIO-matrisen, och ESPHome anropar `pin->setup()` bara när en pull-flagga är satt. Därför behövs `gpio_pullup_dis()` i `on_boot`. **[K, källkoden]**

Jag har inte kört ngspice på nytt, inte sett JLC:s preview och inte läst Omrons datablad.
