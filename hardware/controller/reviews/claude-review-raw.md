Jag fick inte köra mitt skript mot PCB-filen. Spårbredder, zoner och antennzon har jag alltså inte kontrollerat, och de punkterna nedan är markerade som obekräftade. Resten bygger bara på det du klistrade in.

## BLOCKER

1. **RGB-strömmen tas från aggregatets/panelens 12 V utan någon känd kapacitet.** F2 sitter på `12V_IN` före F1, så upp till 3 A (plus kortets ~0,55 A) går genom J1/J2 och panelkabeln. Du anger själv att det är okänt vad den matningen tål. Om 12 V sjunker, eller rippar med 4 kHz PWM, kan aggregatets egen styrning resetta eller göra fel. Mät matningen före montering. Annars bör J9 få en separat 12 V-ingång och inte gå via `12V_IN`.
2. **Strömbanorna är inte verifierade.** DRC fångar inte för smala ledare. Följande vägar måste klara ≥3–4 A (ungefär ≥1,5–2 mm på 1 oz ytterlager, eller polygon): `12V_IN` J1↔J2↔F2, `LED_12V`, `LED_R/G/B` och GND-returen från Q3–Q5:s source till J1/J2. Jag har inte kunnat se vilken bredd Freerouting har gett dem.

## VIKTIGT

3. **RGB-returen delar GND med UART-referensen.** Upp till 3 A PWM i GND-ledaren mot aggregatet förskjuter jordnivån för vit/grön linje i takt med 4 kHz. Med ~0,1 Ω i kabeln blir det ~0,3 V. Det ryms inom de antagna 5 V CMOS-marginalerna, men felet växer om aggregatets ingång inte är CMOS. Lägg en separat stjärnretur från Q3–Q5 till kontaktens GND-pinne.
4. **Panelens drivsteg är antaget push-pull.** Om vit linje i själva verket är open-collector med pull-up i aggregatet: i ESP-läge är VIT_PANEL bortkopplad från den pull-upen och dras låg av R4 (18k). ESP:n ser då konstant break och kan inte läsa panelen. I bypass sänker R3/R4 dessutom högnivån till ~3,7 V vid 10k pull-up, vilket ligger nära 3,5 V. Lägg till en DNP-pull-up (t.ex. 10k till +5V) på VIT_PANEL som option.
5. **Ingen hårdvaruwatchdog för reläet.** Om firmware hänger med GPIO4 hög och GPIO17 fast låg får aggregatet konstant break, och det är okänt hur det reagerar. Det här är redan dokumenterat, men för en bastu skulle jag lägga till en billig AC-kopplad reläsdrivning (laddningspump som kräver att pinnen togglar). Det kostar 2 C, 2 D och 1 R.
6. **RELAY_FB läser kontakt B, inte A.** Om kontakt A har svetsat fast eller är smutsig syns det inte. Det är en inneboende begränsning, så dokumentera den.
7. **F2 och F1 vid bastutemperatur.** PTC:ers hållström sjunker med omgivningstemperaturen. Kontrollera derateringskurvan för BSMD2920-300 och 1812L110 vid den temperatur boxen faktiskt får. 3 A gäller vid 23 °C.
8. **AMS1117 med enbart keramik på utgången** (C7 22 µF X5R). Många AMS1117-varianter kräver ESR för att vara stabila, och simuleringen säger inget om loopstabilitet. Byt till en LDO som är stabil med keramik (t.ex. AP2112K kan inte, den klarar bara 600 mA; ME6211 eller RT9080 är exempel), eller lägg till en liten serie-ESR. Kontrollera mot JLC-delens datablad.
9. **Ingångskondensatorn är keramisk och kabeln lång.** C1 10 µF/50 V 1206 X5R har bara ~3–4 µF kvar vid 12 V. Vid hot-plug kan LC-ringning nära fördubbla spänningen. D2 fångar det, men en liten elektrolyt (≥47 µF) skulle dämpa. Förlusten i SMAJ15A vid upprepade inkopplingar är inte simulerad.
10. **Antennzonen är inte kontrollerad.** Jag kunde inte se om det finns en keepout under/vid WROOM-antennen, eller om J9-strömbanor, K1 eller L1 ligger nära den.

## SMÅTT

11. **J8 är ett PH2.0-hus (ZX-PH2.0-4PWT).** Grove-kablar har HY2.0-kontakt och passar troligen inte. Kontrollera eller byt namn i README.
12. **Bara USB-matning:** VBUS 4,75 V minus B5819W ~0,4 V ger ~4,35 V på +5V. Det ligger under 74AHCT VCC min 4,5 V och ger knapp marginal till AMS1117:s dropout. Gäller bara vid felsökning, men bör stå i README.
13. **Återmatning via buckens utgång** (README säger "ofarligt"). AP63205 är synkron, så +5V kan nå VIN via high-side-FET:ens body diode när 12 V saknas. Troligen ofarligt, men det är inte verifierat.
14. **Omvänd polaritet på J1** går via F2 → D9–D11 → Q3–Q5:s body diode → GND tills F2 löser ut. Det skyddas alltså bara av PTC:n, och D1 hjälper inte för den vägen.
15. **Strömlöst kort** (F1 utlöst): panelens 5 V matar ESP:n baklänges via R3 (~0,1–0,4 mA). Ofarligt men odefinierat.
16. **Simuleringen:** "2 A per kanal" är kontrollerat, men summan är bara 3 A. Firmware måste begränsa summan av duty × kanalström. RGB-flanken på 4 ns och de antagna värdena för aggregatets ingång och reläets induktans är fortfarande inte verifierade, vilket du redan har noterat.
17. **K1:s stiftning** (COM_A=3, NC_A=4, NO_A=2, COM_B=6, NO_B=7) och spolpolariteten. G6K är såvitt jag vet polariserad. Jag har inte kunnat verifiera stiftningen mot databladet, så kontrollera den mot Omrons ritning innan JLC-beställningen, inte först vid handlödning.
18. **4 kHz PWM** hörs ibland i keramikkondensatorer och listkabeln. Om det låter kan du gå upp till ≥20 kHz, eftersom flanken med 100 Ω/600 pF fortfarande är kort.

**Uppfattat som OK:** GPIO-kartan (inga flash-, PSRAM- eller strapping-konflikter för N8R2/R8), SD_MODE-nivån 0,42 V (förutsätter MAX98357A:s interna 100k pull-down), relädelaren 3,0 V, AHCT som nivåskiftare och att OE# styrs av kontakt B.

Det viktigaste att få bekräftat innan något beställs är punkt 1, 2 och 4. Kör gärna skriptet mot PCB-filen själv, eller ge mig lov att köra det, så kan jag kontrollera punkt 2 och 10.
