# Variant B: inline cable dongle

![Dongle board](renders/board-iso-front.png)
*The ESP32-C3 dongle, 50 × 34 mm, with a pin header at each end. Render.*

**What it is.** A small ESP32-C3 board that plugs inline into the joint of the Vita 1 "Control" cable, between the panel cable and the heater control box, using short pigtails. It listens to both UART lines and can send commands to the box. A bypass relay keeps the panel connected straight through when the dongle is unpowered, in reset or not in control.

**When to pick it.** If you want the smallest board and a tool-free installation in the existing cable joint. The connector type of that joint has not been measured; the board defaults to JST VH 3.96 mm headers, which is an assumption (see [CONNECTORS.md](CONNECTORS.md)).

**Status.** Designed, simulated, ERC and DRC clean. **Not built, not ordered and not tested on a sauna.**

**Files.**

| Path | Contents |
|---|---|
| `vita-sauna-dongle.kicad_pro/.kicad_sch/.kicad_pcb` | KiCad project |
| `BRIEF.md`, `DESIGN.md`, `CONNECTORS.md` | Brief, design decisions, cable joint and connectors |
| `scripts/`, `build.sh` | Generators, checks and the full build chain |
| `sim/` | ngspice simulations, [sim/SIM.md](sim/SIM.md), plots |
| `jlcpcb/` | Gerber zip, BOM and CPL |
| `BOM.md`, `ORDER.md` | BOM and ordering proposal (nothing ordered) |
| `case/` | Two-part FDM case, [case/README.md](case/README.md) |
| `renders/`, `reviews/`, `logs/` | Renders, review notes and check logs |

**Ordering and case.** Upload the files in [jlcpcb/](jlcpcb/) to JLCPCB; see [ORDER.md](ORDER.md). Print the case yourself from [case/](case/).

**Firmware.** [firmware/sauna-dongle.yaml](../../firmware/sauna-dongle.yaml), an ESPHome draft that compiles but has not been tested on hardware.

---

## Design notes (Swedish)

### vita-sauna-dongle

En liten ESP32-C3-dongel (50 × 34 mm) som kopplas in i kabelskarven mellan panelen och aggregatet på Vita 1-bastun.
Med den kan Home Assistant (ESPHome) läsa båda UART-linjerna och, när du slår på det, skicka egna ramar till aggregatet.

**Ingenting är beställt. Ingenting är provat på hårdvara.** Allt nedan kommer från datablad, simulering och KiCad-kontroller.

> **K1-rättelse (steg 10, 2026-11-25):** fram till steg 9 var reläets NC och NO omkastade i konstruktionen. Simuleringen och nätlistkontrollen hade samma fel och kunde inte se det. Följden hade varit inverterad bypass: strömlöst skulle panelen vara bortkopplad och TX-bufferten aktiv mot aggregatet. Nu gäller Omrons datablad (G6K-2F-Y TOP VIEW, s. 6): spole + 1 / − 8, pol A COM 3 / NC 2 / NO 4, pol B COM 6 / NC 7 / NO 5 (`reviews/k1-verify.md`). Databladsfakta ligger separat i `sim/datasheet_relay_pins.json` och kontrolleras av både `check_netlist.py` och `sim/run_sim.py`. Ett negativtest (stift bytta) ger FAIL med rätt orsak (`logs/k1_negtest.log`). Footprintens padnummer stämmer med databladets top view.
ANTAGET = inte uppmätt eller utan källa. BEKRÄFTAT = uppmätt av Fredrik eller läst i datablad.

## Vad den gör
- **Vit linje** (panel → aggregat): ESP:n läser panelen. I ESP-läge skickar den egna ramar till aggregatet via en 5 V-buffert.
- **Grön linje** (aggregat → panel): går rakt igenom. ESP:n lyssnar bara.
- **Bypassrelä K1 (NC):** utan ström, i reset eller vid krasch är panel och aggregat direkt förbundna på vit linje.
- 12 V, GND och grön går alltid rakt igenom J1 ↔ J2.
- USB-C används för programmering och logg. Status-LED, BOOT- och RESET-knapp finns på kortet.

## Blockschema
```
J1 PANEL (JST S4P-VH)                                       J2 AGGREGAT (JST S4P-VH)
 1 gul  12V ─────────────────────────────────────────────── 1
 2 brun GND ─────────────────────────────────────────────── 2
 4 grön ──────────┬──────────────────────────────────────── 4   (rakt igenom)
                  └─ R5/R6 22k/39k ─→ GPIO6 (lyssna)
 3 vit ──┬── K1 NC_A (2) ──────────┐
         │                     COM_A (3) ────────────────── 3   (R11 47k upp, D5 ESD vid J2.3)
         ├─ R3/R4 22k/39k → GPIO5  │
         └─ R2 10k upp (DNP)   NO_A (4) ← R1 470R ← 74AHCT1G125 ← GPIO4
         (D3 ESD vid J1.3, D4 vid J1.4)  OE# ← K1 NO_B (5) / COM_B (6) = GND (bara när K1 dragit)
12V → F1 PTC 1,1 A → D1 SS34 → VIN (D2 SMAJ18A, C1 10 µF, C12 47 µF elyt)
    → U1 AP63205 5 V → U4 AP2114H 3,3 V → ESP32-C3-MINI-1-N4
USB-C → D6 B5819W → 5 V (bara programmering)
```

## GPIO-karta (ur `scripts/design.py`)
| GPIO | Modulpad | Nät | Funktion | Vid reset |
|---|---:|---|---|---|
| GPIO4 | 18 | TX_3V3 | UART TX → 74AHCT1G125 → R1 470R → K1 NO_A → aggregat vit | flytande, R7 håller hög |
| GPIO5 | 19 | RX_W_3V3 | UART RX ← panel vit (22k/39k), intern pull-up av i firmware | flytande |
| GPIO6 | 20 | RX_G_3V3 | UART RX ← grön (22k/39k), bara lyssna, intern pull-up av i firmware | intern pull-up på tills firmware stänger av den |
| GPIO3 | 6 | RELAY_EN | K1: hög = ESP-läge, låg/flytande = panel direkt | ingen pull, R13 håller reläet av |
| GPIO10 | 16 | RELAY_FB | Återkoppling från kontakt B (låg = TX aktiv) | ingång |
| GPIO1 | 13 | STATUS_LED | Status-LED, aktiv hög | LED släckt |
| GPIO18/19 | 26/27 | USB_DN/DP | Native USB (programmering, logg) | USB |
| GPIO9 | 23 | BOOT | SW1, strapping (0 = nedladdning) | intern pull-up |
| GPIO8 / GPIO2 | 22 / 5 | STRAP_IO8 / STRAP_IO2 | Strapping, 10k till 3,3 V | ingång |
| EN | 8 | EN | SW2 RESET, 10k/1 µF | – |
| GPIO0, 7, 20, 21 | 12, 21, 30, 31 | – | Lediga | – |

## Kontakter J1 PANEL och J2 AGGREGAT
Båda sidor har identiska vinklade stiftlister **JST S4P-VH (LF)(SN)**, 3,96 mm, LCSC C160356, JLC-monterad THT. Stiftordningen är densamma, så pigtailen kan färgmatchas rakt av.

| Stift | Färg | Signal | Status |
|---:|---|---|---|
| 1 | gul | +12 V | BEKRÄFTAT (multimeter 2026-11-23) |
| 2 | brun | GND | BEKRÄFTAT (multimeter 2026-11-23) |
| 3 | vit | 5 V UART panel → aggregat | Nivån BEKRÄFTAD. Riktningen ANTAGEN. |
| 4 | grön | 5 V UART aggregat → panel | Nivån BEKRÄFTAD. Riktningen ANTAGEN. |

Dongeln pluggas in i kabelskarven **utan verktyg**: dra isär skarven och sätt en kort pigtail mellan varje kabelände och kortets lista. Pigtailens ena ände är alltid VHR-4N (passar S4P-VH). Den andra änden ska vara den halva som passar kabeln – typ och hane/hona är **inte uppmätta**. Se `CONNECTORS.md` för beslutsträd och vad som ska mätas.

Listans stift sticker ut 7,4 mm utanför kortkanten (JST:s layout: kortkant ≥ 5,7 mm från hålraden, här 6,0). Lådans vägg har ett fönster per sida där VHR-4N-huset skjuts in utifrån, och en öppen kåpa skyddar stiften (`case/README.md`).

**Byta kontakt:** `CONN=VH396` är default (full layout, DRC 0). Andra serier finns i tabellen `CONNECTORS` i `scripts/design.py`: `CONN=KK396 bash build.sh` (likaså MINIFIT42, MICROFIT30, XH25) ger schema + ERC 0. PCB, låda och BOM är **inte** gjorda för dem; build.sh stannar efter ERC. `VARIANTS=1 bash build.sh` kontrollerar alla varianter (fotavtryck finns, paddar stämmer, ERC 0).

## Säkerhet
- **Bypass:** K1 är NC. Utan ström, i reset eller vid krasch går panelens vita signal direkt till aggregatet (NC_A, K1.3–K1.2). TX når aggregatet bara via NO_A (K1.4). Break-before-make inom en pol garanteras av reläets växlande kontakt (DPDT, form C). Simuleringen bevisar det inte (`sim/SIM.md`, Begränsningar).
- **Vilonivå:** R7 håller TX-ingången hög. R8 håller 74AHCT:s OE# hög, så bufferten är av tills kontakt B har slutit. R11 47k håller VIT_AGG hög under omslaget. R13 håller reläet av i reset.
- **Firmware:** reläet drar bara när "Styrning via ESP" är på och det finns en färsk panelram (< 2 s). RELAY_FB måste bekräfta inom 100 ms. Vid fel släpper reläet och läget spärras. Task-watchdog 5 s.
- **Inte täckt:**
  - Firmware som hänger med GPIO3 hög. Bara ESP:ns watchdog skyddar mot det. Det finns ingen hårdvaruwatchdog.
  - RELAY_FB läser bara kontakt B. En fastsvetsad kontakt A syns inte.
- **12 V-bortfall i ESP-läge:** om dongelns egen matning försvinner medan reläet är draget, kan aggregatet se låg nivå (en UART-break) i **~3 ms** (simulerat 2,9 ms). Därefter släpper reläet och panelen når aggregatet igen. Det händer bara om dongelns matning bryts (F1 löser ut, fel på kortet) medan panel och aggregat är igång. Om aggregatet ignorerar en sådan break är inte verifierat.
- **Spänningsgräns, D2 SMAJ18A (steg 10, var SMAJ15A):** dongeln är byggd för bastuns 12 V-matning. **Varaktigt högst 18 V** (D2:s VRWM; med SMAJ15A var gränsen 15 V). Över ≈ 20 V (VBR 20,0–22,1 V) leder D2 flera ampere tills PTC:n F1 löser ut, och D2 kan förstöras. AP63205 tål 35 V DC (abs max), så det är TVS:en som sätter gränsen. **Aggregatets 12 V är bara uppmätt som nominellt värde.** En oreglerad trafo kan ligga på 14–17 V på tomgång. Mät tomgångsspänningen (och med värmen på) innan dongeln kopplas in. Korta transienter klarar den: 24 V i 1 ms och hot-plug är simulerade och godkända. Surge på 100 A 8/20 µs (IEC 61000-4-5-nivå för långa ledningar) ligger utanför vad dongeln är byggd för.
- **ESD:** D3/D4/D5 sitter vid kontaktpaddarna J1.3, J1.4 och J2.3 (steg 11: stubb 3,1 mm c–c / 1,5 mm kant–kant, `logs/esd_stubs.json`; steg 10 med plintar: 4,4 mm). På aggregatsidan i ESP-läge är 74AHCT ändå svagaste punkten. Utan ledningsinduktans ger simuleringen 31 mA topp in i klämdioden. Med 10 nH/mm × verklig stubblängd (ANTAGET) blir det flera hundra mA under ≈ 100 ns. IOK är 20 mA. Det gäller bara när reläet är draget (`sim/SIM.md`, Begränsningar). Möjlig förbättring, inte gjord: R1 1 kΩ eller en extra PESD vid U2.
- **Temperatur:** reläet klarar högst +70 °C. Montera dongeln utanför bastun (`case/README.md`).
- **Open-collector-panel + strömlös dongel:** om panelens vita utgång är open-collector med svag upp-pull, belastar den strömlösa dongeln linjen (R3+R4 61k, R11 47k mot baklängesmatad +5V). Simulerat (3f): utan upp-pull i aggregatet ser aggregatet VIH 3,5 V (ANTAGET) bara om panelens upp-pull är starkare än ≈ 9 kΩ. Med 10k i aggregatet (ANTAGET) räcker upp till ≈ 57 kΩ. 30k utan upp-pull i aggregatet ger ≈ 2,1 V, och då kan panelen sluta fungera just när dongeln är strömlös. R2 hjälper inte strömlöst. **Mät panelens vita utgång före installation** (tomgångsspänning, och spänningen med 10k mot GND).

## Före första spänningssättning (risker)
1. **Oreglerad 12 V:** mät gul–brun på tomgång och med värmen på. Varaktigt över 18 V: koppla inte in.
2. **Kontrollera färgerna** på båda pigtails mot silk-märkningen (1 gul, 2 brun, 3 vit, 4 grön) innan spänning: mät genom pigtail + skarvhalva att gul hamnar på J1.1/J2.1 osv. J1 och J2 är vridna 180° mot varandra (stift 1 överst på J1, nederst på J2). 12 V på stift 3 eller 4 leder direkt genom PESD-dioderna D3–D5 och förstör dem.
3. **Kontrollera K1** med multimeter på det strömlösa kortet: PANEL vit (J1.3) – AGGREGAT vit (J2.3) ska vara ≈ 0 Ω.
4. **Lyssna i bypass först:** kör dongeln med "Styrning via ESP" av och kontrollera att panelramar syns på vit linje och aggregatramar på grön (riktningen är ANTAGEN). Slå inte på ESP-läget förrän riktningen är bekräftad.
5. **Open-collector:** mät panelutgången (se ovan) innan dongeln lämnas installerad.
6. **Blanka stift:** när bara ena pigtailen sitter i och den andra sidan har spänning ligger 12 V på den lösa listans stift (de sticker ut 7,4 mm, kåpan skyddar bara underifrån och från sidorna). Koppla in/ur med bastun avstängd.

## Firmware
`../../firmware/sauna-dongle.yaml` (ESPHome 2026.11.1, esp-idf). Går igenom `esphome config` och `esphome compile`. Inte provad på kortet.
RX-pinnarna har `pullup: false`, och `on_boot` anropar `gpio_pullup_dis()` på GPIO5 och GPIO6. Med ESP:ns interna pull-up på och 22k/39k-delaren blir grön låg nivå för hög (0,84 V, simulerat).

## Filer
| Fil | Innehåll |
|---|---|
| `BRIEF.md` | Uppdraget |
| `DESIGN.md` | Komponentval, GPIO, säkerhet, ändringar i steg 7, 10 och 11 |
| `CONNECTORS.md` | Kabelskarven: kandidater, pigtails, beslutsträd och vad som ska mätas |
| `build.sh` | Hela kedjan (`CONN=VH396` default) |
| `scripts/check_variants.py` | Kontroll av vald kontaktvariant: fotavtryck, paddar, 3D-modell |
| `lib/lcsc.3dshapes/CONN-TH_S4P-VH-LF-SN.step` | 3D-modell för S4P-VH (LCSC/EasyEDA C160356) |
| `logs/erc-<CONN>.rpt` | ERC per kontaktvariant |
| `scripts/design.py` | Enda källan för delar, värden, nät och GPIO |
| `vita-sauna-dongle.kicad_sch/.kicad_pcb/.kicad_pro` | KiCad-projektet (genererat) |
| `sim/expected_connections.csv` | Handskriven förväntad nätlista |
| `sim/run_sim.py`, `sim/SIM.md`, `sim/results.json`, `sim/plots/` | ngspice-simuleringar och resultat |
| `jlcpcb/` | Gerber, BOM, CPL, priser (`prices.json`) |
| `BOM.md`, `ORDER.md` | BOM med live-pris, beställningsunderlag (inget beställt) |
| `case/` | FDM-låda (STL + STEP), `case/README.md` |
| `3d/vita-sauna-dongle.step` | Kortet i 3D (genererad, gitignorerad) |
| `renders/` | Bilder av kort och låda |
| `routing/vita-sauna-dongle.ses` | Freerouting-resultatet |
| `logs/drc.rpt` | Senaste DRC |
| `logs/esd_stubs.json` | ESD-stubbarnas längd och anslutning, mätt i PCB:n av gen_pcb.py |
| `logs/k1_negtest.log` | Negativtest av K1-kontrollen |
| `sim/datasheet_relay_pins.json` | K1:s stiftning ur Omrons datablad (handskriven, källa + sha256) |

## Bygg om
Från `hardware/dongle/`: `bash build.sh` (default `CONN=VH396`). `ROUTE=1` gör en ny Freerouting. `VARIANTS=1` kör ERC för alla kontaktvarianter. `SIM=0` hoppar över ngspice.

Samma steg för hand:
```
python3 scripts/gen_sch.py
kicad-cli sch erc --severity-all vita-sauna-dongle.kicad_sch                     # 0 fel, 0 varningar
python3 scripts/gen_pcb.py --reuse-ses                                           # utan flagga: ny Freerouting
kicad-cli pcb drc --schematic-parity --severity-all -o logs/drc.rpt vita-sauna-dongle.kicad_pcb   # 0
python3 scripts/check_netlist.py                                                 # PASS
python3 scripts/export_jlcpcb.py
python3 scripts/make_bom.py                                                      # live JLC-pris
python3 scripts/verify_parts.py                                                  # live lager/MPN
kicad-cli pcb export step --subst-models --include-pads -f -o 3d/vita-sauna-dongle.step vita-sauna-dongle.kicad_pcb
python scripts/make_case.py   # a Python with CadQuery
kicad-cli pcb export glb --subst-models --include-pads --include-silkscreen --include-soldermask \
    -f -o /tmp/dongle-case/board.glb vita-sauna-dongle.kicad_pcb
python3 scripts/render_case.py /tmp/dongle-case/board.glb
kicad-cli pcb render -w 1600 -h 1208 --quality high --background opaque --side top -o renders/board-top.png vita-sauna-dongle.kicad_pcb
kicad-cli pcb render -w 1600 -h 1208 --quality high --background opaque --side bottom -o renders/board-bottom.png vita-sauna-dongle.kicad_pcb
kicad-cli pcb render -w 1600 -h 1208 --quality high --background opaque --perspective --zoom 0.9 --rotate 315,0,45 -o renders/board-iso-front.png vita-sauna-dongle.kicad_pcb
kicad-cli pcb render -w 1600 -h 1208 --quality high --background opaque --perspective --zoom 0.9 --rotate 315,0,225 -o renders/board-iso-back.png vita-sauna-dongle.kicad_pcb
python3 sim/run_sim.py                                                           # skriver SIM.md
```
Obs: `kicad-cli pcb render --rotate` tar inte negativa vinklar (−45° skrivs 315°).

## Status för kontrollerna (2026-11-25, steg 11)
- Kort **50 × 34 mm** (var 48 × 34), 2 lager. J1/J2 är JST S4P-VH; listorna hänger ut 7,4 mm över kortkanterna enligt JST:s layout.
- ERC 0/0 (VH396, och schema-ERC 0/0 för KK396, MINIFIT42, MICROFIT30, XH25). DRC 0 (inklusive schematic parity, 0 oanslutna) efter ny Freerouting (300 pass). Nätlistkontrollen PASS (197 pinnar, 33 nät, 14 invarianter, K1 mot databladsfilen).
- ngspice: 133 kontroller. 124 godkända, 4 fallerade, 5 dokumenterade begränsningar (samma utfall som steg 10: kontakterna ändrar inte kretsen). Se `sim/SIM.md`.
- Komponenter för 5 kort: **42,60 USD** (live JLC 2026-11-25 15:11). PCBA-delsumma **58,43 USD**, eller **98,34 USD** med feeder-avgifter (13 Extended). PCB-pris, frakt och moms är okända (`ORDER.md`).
- Låda 54,6 × 38,4 × 19,2 mm (med kåpor 66,6 mm lång). 0 kollisioner mot kortets STEP. Inte provskriven.

## Inte verifierat
- Ingenting är byggt eller provat på hårdvara: kort, firmware, låda.
- Riktningen på vit och grön linje (stark gissning, PROTOCOL.md).
- Panelens och aggregatets drivsteg och ingångar: push-pull/open-collector, upp-pull och trösklar. Aggregatets upp-pull är ANTAGEN till 10k. Med R1 470R och en upp-pull starkare än ≈ 1,5 kΩ blir låg nivå vid aggregatet för hög.
- Att `gpio_pullup_dis()` faktiskt stänger av GPIO6:s pull-up på ESP32-C3 (kan mätas: grön låg nivå vid GPIO6 ska vara ≈ 0 V).
- Hur aggregatet reagerar på en break på ~3 ms vid 12 V-bortfall i ESP-läge, och på att den vita linjen tystnar.
- Kabelskarvens kontakttyp, pitch och ledararea (`CONNECTORS.md`). Om VH är rätt är ANTAGET. Pigtails är inte valda.
- VHR-4N-husets läge i höjd mot stiftaxeln (lådfönstret är dimensionerat med marginal, kontrollerat mot en schablonkloss, inte mot en riktig 3D-modell av huset).
- PTC:ns tripptid. TVS:ens tålighet vid varaktig överspänning.
- Reläets studs, överföringstid och spolinduktans (ANTAGET i simuleringen).
- Wi-Fi-räckvidd genom lådan. Lådans passform.
- Regulatorernas reglerloop och EMC (bara medelvärdesmodeller).
- JLC:s rotationer i CPL och feeder-avgifterna (kontrollera i JLC:s preview och kassa). **K1:** orienteringsmärket ska ligga vid pad 1. Vridet 180° byter NC och NO.
- K1 som fysisk del: att C2982926 verkligen är G6K-2F-Y med Omrons stiftning, och att ritningen visar viloläget (Omron-konvention, inte uttryckligt i texten). **Mät ett löst relä strömlöst: 3–2 och 6–7 ska vara slutna.** Med 5 V på 1(+)/8(−): 3–4 och 6–5 slutna.
- USB utan 12 V: VBUS går via D6 till +5V och baklänges genom U1 till VIN (≈ 4,2 V). D1 spärrar mot 12 V. Troligen ofarligt, inte simulerat.

## Ingenting beställt
Inga kort, komponenter, pigtails eller verktyg är beställda. `ORDER.md` är bara underlag.
