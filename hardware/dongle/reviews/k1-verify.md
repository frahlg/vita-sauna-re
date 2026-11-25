# K1 – Omron G6K-2F-Y (5 VDC): stiftning kontrollerad mot databladet (granskningspunkt 12)

Datum 2026-11-25. Jag har bara läst. Inga filer i layout/BOM/sim/scripts är ändrade.

## Källa
- Omron G6K Surface Mounting Relay, dokument K106-E1-11:
  https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf
  (sha256 `25d20461…c0bec57`, lokal kopia `/tmp/k1-ds/en-g6k.pdf`, tillfällig).
- Sidan 6, "Dimensions ● Single-side Stable", blocket **G6K-2F-Y**: "Mounting Dimensions (TOP VIEW)" och "Terminal Arrangement/Internal Connections (TOP VIEW)".
- Sidan 1 ger modellnyckeln:
  - "None : Single-side stable model"
  - "2 : 2-pole/DPDT (2c)"
  - "Y : Terminal Arrangement Between Coil-Contact Terminal 3.2 mm"
- Två oberoende ritade symboler har jag också jämfört mot. Båda är troligen ritade från samma Omron-blad:
  - KiCad `Relay.kicad_sym` "G6K-2" (datasheet-länk till samma PDF).
  - LCSC/EasyEDA-symbolen `lib/lcsc.kicad_sym` "G6K-2F-Y-5V_C2982926".

## Vad databladet visar (TOP VIEW, G6K-2F-Y)
```
   8    7    6    5        övre raden
  (-)  NC_B COM_B NO_B
  [spole]
  (+)  NC_A COM_A NO_A
   1    2    3    4        nedre raden
```
Orientation mark (streckad oval) sitter vid kortsidan intill 1/8.

- **Spole:** + vid stift 1 och − vid stift 8. Det står tryckt i ritningen, och bladet säger "Note: Check carefully the coil polarity of the Relay."
- **Pol A:** COM = **3**. Kontaktbladet från 3 vilar mot pilen från **2**, så **NC_A = 2** och **NO_A = 4**.
- **Pol B:** COM = **6**. Kontaktbladet vilar mot pilen från **7**, så **NC_B = 7** och **NO_B = 5**.
- **Vila = strömlös:** Bladet säger inte uttryckligen att ritningen visar viloläget. Det är Omrons konvention för single-side stable. Både KiCad- och LCSC-symbolen ritar också bladet mot 2 respektive 7. Jag bedömer det som säkert men inte bevisat i text.
- **"S"-markeringen** finns bara på de låsande G6KU-varianterna (sidan 7, "S R" = set/reset). Den gäller inte G6K-2F-Y.
- **Mått:**
  - Stiftavstånd från 1/8-kolumnen: 3,2 / 5,4 / 7,6 mm, alltså 3,2 – 2,2 – 2,2.
  - Radavstånd 7 mm.
  - Pad 0,8 × 1,8 mm (tolerans ±0,1).
  - Kropp 10 × 6,5 mm.

## Jämförelse med design.py (`scripts/design.py:186-189`, version 2026-11-25 efter steg 9b-ändringar, K1-mappningen oförändrad)
| Stift | design.py (kommentar) | Nät i design.py | Datablad | Stämmer? |
|---|---|---|---|---|
| 1 | spole+ | +5V | spole + | ja |
| 8 | spole− | RELAY_COIL (Q1 drain) | spole − | ja |
| 3 | COM_A | VIT_AGG | COM A | ja |
| 4 | **NC_A** | VIT_PANEL | **NO A** | **NEJ** |
| 2 | **NO_A** | TX_DRV | **NC A** | **NEJ** |
| 6 | COM_B | GND | COM B | ja |
| 5 | **NC_B** | (ingen) | **NO B** | **NEJ** |
| 7 | **NO_B** | TX_OE_N | **NC B** | **NEJ** |

### FEL: NC och NO är omkastade på båda polerna
Med nuvarande mappning blir det så här när reläet är **strömlöst** (reset, krasch, ingen ström):
- **Pol A:** COM_A (3, VIT_AGG) är sluten mot stift 2 = **TX_DRV**. Panelen (stift 4) är **bortkopplad** från aggregatet. Hela bypass-principen faller.
- **Pol B:** COM_B (6, GND) är sluten mot stift 7 = **TX_OE_N**. OE# dras låg och 74AHCT1G125 är **aktiv i vila**. Då driver ESP:ns TX (eller R7-hög, när ESP:n är i reset) aggregatets vita linje direkt.
- **När reläet drar** kopplas panelen till aggregatet och OE# släpps. Logiken blir alltså precis inverterad.
- **RELAY_FB** blir också inverterad: låg i vila. Firmware skulle då larma "Relä fastnat" direkt, och "RELAY_FB bekräftar inte" när reläet dras. Det stoppar ESP-läget men räddar inte bypassen.

**Korrekt mappning enligt databladet** (ändra i design.py, inte gjort här):
```
# G6K-2F-Y top view: 1 coil+, 8 coil-, pole A: 3 COM, 2 NC, 4 NO; pole B: 6 COM, 7 NC, 5 NO
{"1": "+5V", "8": "RELAY_COIL", "3": "VIT_AGG", "2": "VIT_PANEL", "4": "TX_DRV",
 "6": "GND", "7": None, "5": "TX_OE_N"}
```
Samma omkastning måste göras på fler ställen:
- `scripts/check_netlist.py:92-100`: invarianterna kontrollerar K1.4 = VIT_PANEL, K1.2 = TX_DRV, K1.7 = TX_OE_N och K1.5 = NC. De bekräftar alltså felet i stället för att fånga det.
- `sim/run_sim.py:107` `SIM_RELAY_PINS` har samma fel (4 = VIT_PANEL, 2 = TX_DRV, 7 = TX_OE_N). Simuleringen modellerar alltså reläet med samma omkastning, så den säger inget om den verkliga komponenten. Rätta tillsammans med design.py.
- PCB-routningen: K1.2 och K1.4 respektive K1.5 och K1.7 byter nät. Därefter måste DRC och nätlistkontrollen köras om.

Pad-geometrin påverkas inte. Bara näten byter pad.

## Footprint `lib/lcsc.pretty/RELAY-SMD_G6K-2F-Y.kicad_mod`
- **Padnummer och placering** (KiCad, y nedåt, sett ovanifrån F.Cu):
  - pad 1/2/3/4 vid x = −3,80 / −0,60 / 1,60 / 3,80, y = +3,62 (nedre raden)
  - pad 8/7/6/5 vid samma x, y = −3,62 (övre raden)
- Det är **samma bild som databladets top view**: 1–4 nederst vänster→höger, 8–5 överst, och 1 under 8. Footprinten är inte spegelvänd. **Padnumren stämmer.**
- **Avstånd:**
  - Stiftavstånd 3,20 – 2,20 – 2,20 mm. Stämmer.
  - Radavstånd c–c 7,24 mm mot databladets 7 mm. Paddarna är 1,70 mm långa, alltså y 2,77–4,47 mot databladets 2,6–4,4, och överlappar terminalfoten (terminalspetsar 7,8 mm över). Acceptabelt.
  - Padbredd 1,15 mm mot databladets 0,8. Det ger bredare lödpunkt. Spalten mellan pad 2 och 3 blir 1,05 mm. Acceptabelt.
- **Silk:**
  - Kropp ±5,08 × ±3,17 (10,2 × 6,3 mm). Stämmer ungefär med 10 × 6,5.
  - Pin 1-prickar vid (−4,57; 2,29) och (−4,96; 3,81), alltså vid pad 1. Det motsvarar databladets orientation mark vid 1/8-änden.
- **Ingen "+"-markering** för spolen i footprinten. Polariteten ges bara av att pad 1 = + enligt databladet. design.py lägger +5V på 1 och Q1 (drain) på 8, och D7 har K mot +5V. Det **stämmer**.

## Inte verifierat
- Att ritningen visar strömlöst läge står inte i text. Det bygger på konvention och två symboler (se ovan).
- Hur JLC roterar K1 (90° i `gen_pcb.py`) i CPL. Kontrollera pin 1/orienteringsmärket i JLC:s preview.
- Märkningen på den fysiska komponenten (var orientation mark sitter på kroppen) har jag inte sett. Datablad och 3D-skiss visar ett märke vid ena kortsidan.
- Att C2982926 hos LCSC verkligen är Omron G6K-2F-Y 5 VDC och inte en klon med annan stiftning. Jag har bara läst BOM-uppgiften.
- Kontakterna har jag inte mätt. **Rekommendation:** mät en lös G6K med multimeter före montering: strömlös ska 3–2 och 6–7 vara slutna, med 5 V på 1(+)/8(−) ska 3–4 och 6–5 vara slutna.
