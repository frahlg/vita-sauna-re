# DESIGN – vita-sauna-dongle (komponentval, schema, nätlista; uppdaterad steg 11)

Status 2026-11-25 (steg 11): J1/J2 är JST S4P-VH-stiftlister (var skruvplintar), kort 50 × 34 mm. Schema ERC 0/0, PCB DRC 0 med schematic parity, nätlistkontroll PASS, ngspice 133 kontroller (4 fallerade, 5 dokumenterade begränsningar, se `sim/SIM.md`), firmware `esphome config` + `esphome compile` OK (steg 9a). **K1:s NC/NO var omkastade fram till steg 9. Rättat i steg 10**, se nedan.
Ingenting beställt. Inget är provat på hårdvara. Översikt och säkerhet: `README.md`.
Priser och lager är hämtade live från JLC 2026-11-25 (`scripts/verify_parts.py` → `sim/jlc_live.json`). De ändras.

## Blockschema

```
J1 PANEL (S4P-VH) ──1 gul 12V─────────────────────────────── J2 AGGREGAT (S4P-VH)
         ──2 brun GND──────────────────────────────────────────
         ──4 grön────────────┬──────────────────────────────── (rakt igenom)
                             └ R5/R6 22k/39k → GPIO6 (lyssna)
         ──3 vit──┬─ K1 NC_A (2) ─────┐
                  │              COM_A (3) ── J2.3 vit (R11 47k upp, D5 ESD vid J2.3)
  R3/R4 22k/39k → GPIO5 GPIO4 → 74AHCT1G125 → R1 470R → K1 NO_A (4) ┘
         (R2 10k upp, DNP; D3 ESD vid J1.3)   OE# ← K1 NO_B (5) / COM_B (6) = GND, R8 upp

12V_IN → F1 PTC 1,1 A → D1 SS34 → VIN (D2 SMAJ18A, C1 10 µF, C12 47 µF elyt)
      → U1 AP63205 5 V → U4 AP2114H-3.3 → ESP32-C3-MINI-1
USB-C J3 → D6 B5819W → +5V (bara programmering)
```

## Komponentval

### (a) ESP-modul: **ESP32-C3-MINI-1-N4 (C2838502)**

| Modul | Mått (mm) | Yta | LCSC | Klass | Lager | $/st @1 | UART | USB |
|---|---|---|---|---|---|---|---|---|
| **ESP32-C3-MINI-1-N4** | 13,2 × 16,6 | 219 mm² | C2838502 | Extended | 23 415 | 3,13 | 2 | USB Serial/JTAG |
| ESP32-S3-MINI-1-N8 | 15,4 × 20,5 | 316 mm² | C2913206 | Extended | 17 573 | 4,72 | 3 | USB OTG + Serial/JTAG |
| ESP32-S3-WROOM-1-N8R2 | 18 × 25,5 | 459 mm² | C2913204 | Extended | 9 109 | 4,67 | 3 | USB OTG + Serial/JTAG |

Källor: mått för C3 och WROOM är JLC:s kapselangivelse. Mått för S3-MINI-1 är courtyard i LCSC:s fotavtryck (easyeda2kicad). C3 har två UART enligt ESP32-C3-datablad v2.5 ("Two UARTs"). Att S3 har tre UART kommer från Espressifs S3-datablad och är inte omläst i den här sessionen.

Motiv:
- Minst och billigast. Modulen är ungefär hälften så stor som WROOM. Inga moduler är Basic, så feeder-avgiften är densamma för alla tre.
- Två UART räcker. Loggern går via USB Serial/JTAG (`logger: hardware_uart: USB_SERIAL_JTAG`), så båda UART blir lediga: en med TX+RX för vit, en med bara RX för grön. C3 kan lägga UART på valfria pinnar via GPIO-matrisen.
- ESPHome: `../../firmware/sauna-dongle.yaml` (esp-idf, två `uart` på GPIO4/5 och GPIO6, logger på USB_SERIAL_JTAG) går igenom både `esphome config` och `esphome compile` med ESPHome 2026.11.1 (ESP-IDF 5.5.6), senast i steg 7. Att två UART och USB-loggen fungerar samtidigt **på hårdvara** är inte provat.
- Beprövad: ESP32-C3-MINI-1 sitter på Espressifs ESP32-C3-DevKitM-1 och används i många ESPHome-enheter. Pinnarna i `design.py` är kontrollerade mot LCSC:s symbol/fotavtryck (53 pads) och stämmer med datablad v2.5.
- Temperatur: modulen klarar −40 till +85 °C. Reläet (−40 till +70 °C) sätter ändå den lägre gränsen. Varianterna -H4 (C2934569) och -H4X (C41349510) klarar 105 °C men ger ingenting så länge reläet begränsar.
- Nackdel: inget PSRAM, en kärna och 4 MB flash. Det räcker för två UART-lyssnare och ett relä (ANTAGET, inte mätt).

### (b) J1/J2: **JST S4P-VH(LF)(SN) (C160356)**, vinklad stiftlist 3,96 mm, Extended, JLC THT-monterad, 3 958 i lager, 0,31 $/st (live 2026-11-25)
- Två identiska listor. Pigtails (VHR-4N i kortänden) gör om dem till rätt halva av bastuns skarv. Motiv, beslutsträd och pigtail-delar: `CONNECTORS.md`.
- Vinklad så att VHR-huset skjuts in utifrån genom lådans vägg. Layout enligt JST eVH.pdf s. 4: hål Ø1,65 +0,1/0 (fotavtrycket 1,7), kortkant ≥ 5,7 mm från hålraden (här 6,0). Kroppen och stiften når 13,4 mm ut från hålraden, alltså 7,4 mm utanför kortkanten.
- 10 A, 250 V, −25…+85 °C (JLC-attribut). VH-kontakten SVH-41T tar AWG 20–16.
- Utbytbar: `CONN=` väljer post i tabellen `CONNECTORS` i `design.py` (VH396, KK396, MINIFIT42, MICROFIT30, XH25). Bara VH396 är placerad och routad.

**Ersatt (historik, gäller inte längre):** steg 1–10 hade 3,5 mm skruvplintar DB125-3.5-4P-GN-S (C2757925) med ändhylsor för 16–28 AWG-ledare. Fredrik vill inte ha skruvplintar: dongeln ska kunna pluggas in i skarven utan verktyg. De är borttagna ur design.py, biblioteket och BOM:en.

### (c) USB-C: **TYPE-C-31-M-12 (C165948)**, 16 pin, Extended, 438 077 i lager, 0,19 $
- **6-pinnars USB-C går inte.** 6P-uttagen (t.ex. C456012) har bara VBUS, GND och CC1/CC2, inga D+/D−. Native USB kräver D+/D−. Därför 16-pinnars.
- Samma del som i controllern. Bredden (cirka 9 mm) är den samma för alla USB-C-uttag, så ett annat 16-pinnars uttag ger inget mindre kort.

### (d) Relä: **G6K-2F-Y-5V (C2982926)**, kvar. Extended, 14 577 i lager, 1,12 $
- 10 × 6,5 mm SMD, DPDT. Det minsta DPDT-reläet hos JLC som jag hittade. HFD4/5 (C23510) har samma yta men är hålmonterat. Ett enpoligt relä tappar kontakt B, och därmed OE#-grinden och RELAY_FB. Ingen byte.
- Begränsning: −40 till +70 °C (JLC-attribut). Avgör var dongeln får sitta.

### (e) Övriga delar
Samma LCSC-nummer som controllern där funktionen är densamma: alla 0603-motstånd, kondensatorer, SS34, PESD5V0S1BA, 1N4148W, B5819W, AO3400A, SN74AHCT1G125, AP63205WU-7, SWPA4030S4R7MT, AP2114H-3.3TRG1, USBLC6-2SC6, KT-0603R, 1812L110/33MR.

Ändringar mot controllern:
| Ändring | Varför |
|---|---|
| Knappar TS-1187A (5,1 × 5,1) → **TS-1088-AR02016 (C720477)**, 3,9 × 3 mm, **Basic**, 2 pads | Mindre. Basic = ingen feeder-avgift. |
| **C12 47 µF 35 V elyt (C2836440)**, 6,3 × 5,4 mm | Hot-plug: lång kabel (L) mot keramiska C1 kan ringa. En elyt har ESR som dämpar. ESR står inte i JLC:s data (ANTAGET 0,5–2 Ω). Simuleras med 24 V-transient i steg 2. |
| **R2 10k VIT_PANEL → +5V, DNP** | Option om panelens vita utgång är open-collector (granskningen). |
| **R18/R19 10k** på GPIO8/GPIO2 | C3-strapping: GPIO8 måste vara 1 vid nedladdning och har ingen pull vid reset. GPIO2 rekommenderas 1 (datablad tabell 3-3). |
| Bort: ljud, RGB, IR, Grove, J3 12 V aux, F2 | Inte i BRIEF. |
| F1 kvar 1812L110/33MR | 1206-PTC:er hos JLC (t.ex. 1206L050/24V) är klassade för högst 24 V, under kravet 30 V. Ingen vinst. |
| D2 SMAJ15A → **SMAJ18A (C173513)** i steg 10 (inte SMF15A) | Granskningspunkt 8: tål oreglerad 12 V upp till 18 V. Samma tillverkare (MDD) och kapsel (SMA, 400 W). SMF15A (SOD-123FL, 200 W) är mindre men inte simulerad. |

Extended-delar: 13 unika (feeder-avgift per unik del, beloppet tas live i steg 2). Delsumma komponenter vid 1 kort: **7,51 USD** (53 monterade delar, utan feeder-avgifter, PCB, frakt och moms).

## GPIO-karta (ESP32-C3-MINI-1-N4)
Resetläge från ESP32-C3-datablad v2.5, tabell 2-1 (IE = ingång, WPU = svag pull-up).

| GPIO | Modulpad | Nät | Funktion | Vid reset |
|---|---:|---|---|---|
| GPIO4 | 18 | TX_3V3 | UART TX → 74AHCT1G125 → R1 470R → K1 NO_A → aggregat vit | flytande, R7 håller hög |
| GPIO5 | 19 | RX_W_3V3 | UART RX ← panel vit (22k/39k), intern pull-up av i firmware | flytande |
| GPIO6 | 20 | RX_G_3V3 | UART RX ← grön (22k/39k), bara lyssna, intern pull-up av i firmware | IE, WPU (tills firmware stänger av den) |
| GPIO3 | 6 | RELAY_EN | K1 (hög = ESP-läge, låg/flytande = panel direkt) | IE, ingen pull → R13 håller Q1 av |
| GPIO10 | 16 | RELAY_FB | Kontakt B (låg = NO_B sluten = TX aktiv) | IE |
| GPIO1 | 13 | STATUS_LED | Status-LED, aktiv hög | flytande, LED släckt |
| GPIO18/19 | 26/27 | USB_DN/DP | Native USB (programmering, logg) | USB |
| GPIO9 | 23 | BOOT | SW1, strapping (0 = nedladdning), R17 10k | IE, WPU |
| GPIO8 | 22 | STRAP_IO8 | R18 10k upp (måste vara 1 vid nedladdning) | IE |
| GPIO2 | 5 | STRAP_IO2 | R19 10k upp | IE |
| EN | 8 | EN | SW2 RESET, R16 10k / C10 1 µF | – |
| GPIO0, 7, 20, 21 | 12, 21, 30, 31 | – | Lediga | – |

Valen:
- RELAY_EN på GPIO3: ingen intern pull vid reset och ingen glitch (tabell 2-2). GPIO6 (MTCK) har WPU efter reset, så den används inte till reläet.
- Strapping-pinnarna och UART0-pinnarna (GPIO20/21, ROM-logg vid boot) används inte till bastu-signalerna.
- GPIO18 har en hög glitch på 50 µs vid uppstart. Den är bara USB D−.

## Säkerhet (samma princip som controllern)
- K1 strömlöst = vit linje panel → aggregat via NC_A (K1.3–K1.2). TX når aggregatet bara via NO_A (K1.4). Break-before-make inom en pol garanteras av den växlande DPDT-kontakten (datablad), inte av simuleringen.
- OE# hålls hög av R8 och dras låg bara av kontakt B (NO_B = K1.5), alltså bara när K1 har dragit.
- R7 håller TX-ingången hög. R11 håller VIT_AGG hög under omslaget. R13 håller Q1 av i reset.
- 12 V, GND och grön går alltid rakt igenom J1 ↔ J2, även utan ström.
- **Inte täckt:** firmware som hänger med GPIO3 hög. Det bygger på ESP:ns watchdog. Ingen hårdvaruwatchdog.
- **RELAY_FB läser bara kontakt B.** En fastsvetsad kontakt A syns inte.

## Kontroller
```
python3 scripts/gen_sch.py
kicad-cli sch erc --severity-all vita-sauna-dongle.kicad_sch     # 0 fel, 0 varningar
python3 scripts/check_netlist.py                                 # PASS, 197 pinnar, 33 nät, 14 invarianter, schema + PCB
python3 scripts/verify_parts.py                                  # PASS, alla LCSC-nummer har lager och rätt MPN
```
`sim/expected_connections.csv` är skriven för hand från datablad och blockschema. Ett negativtest (två rader ändrade) gav FAIL med rätt orsak. **Men tabellen och design.py hade samma K1-fel** (båda skrivna från samma felaktiga kommentar). Därför finns sedan steg 10 en tredje, oberoende källa: `sim/datasheet_relay_pins.json` (Omron s. 6, URL + sha256). `check_netlist.py` jämför K1 i tabellen, schemat och PCB:n mot den och kontrollerar att footprintens padordning är databladets top view. Negativtest i `logs/k1_negtest.log`: samma omkastning i både design.py och tabellen ger FAIL (7).

Invarianter i `check_netlist.py` (K1-stiften ur databladsfilen): panel och TX delar aldrig nod; COM_A = aggregat; i vila når panelen aggregatet via NC_A; OE# pull-up; i vila dras OE# inte låg (bara NO_B); spolpolaritet (+ till +5V, − till Q1); K1 = databladet; relägate pull-down; frihjulsdiod över spolen; grön rakt igenom; 12 V/GND rakt igenom; R2 är DNP; bara R2 är DNP; TX-ingång vilar hög.

## Öppna frågor och ANTAGET
- Kontakttyp och pitch på kabelskarven: okänt, se CONNECTORS.md.
- Panelens vita utgång: push-pull antas. Om den är open-collector, montera R2 (med 22k/39k räcker 10k upp-pull, simulerat). R2 hjälper inte när dongeln är strömlös: då kräver aggregatet (utan egen upp-pull) en panel-upp-pull starkare än ≈ 9 kΩ (SIM 3f). Mät före installation.
- C12:s ESR och kabelns induktans: ANTAGET, simuleras i steg 2.
- ESPHome med två UART på C3: validerar och kompilerar; test på hårdvara återstår. Att `gpio_pullup_dis()` verkligen stänger av GPIO6:s pull-up är inte mätt.
- ESP32-C3-MINI-1-N4:s livscykelstatus hos Espressif är inte kontrollerad. -H4X (C41349510) har samma kapselangivelse, men om den passar fotavtrycket och stöds av ESP-IDF är inte kontrollerat.
- Strömlöst kort matas baklänges: panelens vita 5 V via R3 in i GPIO5:s skyddsdiod, och VIT_AGG via R11 in i +5V. Simulerat (SIM.md, 3d Spök): högst 0,27 mA ur panelens vita utgång, reläet kan inte dra.
- Var dongeln sitter (temperatur): reläet klarar högst 70 °C.
- Aggregatets ingångssteg och panelens drivförmåga: ej mätt (samma som controllern).

## Steg 7 – ändringar efter simuleringen (2026-11-25)

Beslutade av orkestratorn efter `sim/SIM.md` steg 3 (115 kontroller, 14 fallerade). Resultat efter ändringarna: 115 kontroller, 4 fallerade, 3 dokumenterade begränsningar.

| Ändring | Varför | Effekt (ngspice, se SIM.md) |
|---|---|---|
| R3/R5 10k → **22k** (C31850, Basic), R4/R6 18k → **39k** (C23153, Basic, nytt LCSC-nummer) | Med 10k/18k nådde en open-collector-linje med 10k upp-pull (R2 eller panelens) bara 2,37 V vid ESP:n, under VIH 2,475 V. | 2,75 V, rätt byte. Toleranshörn godkända. ESD-ström in i ESP-pinnen 1,16 → 0,40 mA. |
| GPIO5/GPIO6 **intern pull-up av** i firmware (`pullup: false` + `gpio_pullup_dis()` i `on_boot`) | Med 22k/39k och ESP:s 45k pull-up på blir grön låg nivå 0,80–0,84 V mot VIL 0,81–0,825 V. ESPHome 2026.11.1 rör inte pinnen när `pullup: false` (källkod `uart_component_esp_idf.cpp`: `pin->setup()` bara om en pull-flagga är satt), så GPIO6:s WPU från reset skulle ligga kvar utan den uttryckliga avstängningen. | Huvudfallet i simuleringen är pull-up av: låg nivå ≤ 0,07 V. |
| R1 100R → **470R** (C23179, Basic) | ESD 8 kV på VIT_AGG i ESP-läge gav 139 mA in i 74AHCT:s klämdiod (IOK 20 mA). 1k hade krävt att aggregatets okända upp-pull är svagare än ≈ 3 kΩ. | 31 mA topp, över 20 mA i 59 ns (fortfarande FALLERAD, men en kompromiss). Låg nivå vid aggregatet 0,30 V med ANTAGEN 10k upp-pull, 1,02 V med 2,2k, 1,78 V med 1k. Flank < 0,5 µs. |
| D2 **SMAJ15A behålls** (ersatt av SMAJ18A i steg 10) | Orkestratorns beslut. | Varaktigt > ≈ 16 V på 12 V-ingången är **inte tillåtet**: TVS:en leder ampere och PTC:n måste lösa ut. 24 V i 1 ms och hot-plug godkända. Varaktig 24 V och 100 A 8/20 µs redovisas som *dokumenterad begränsning*. |
| C3-modulens 3D-modell +2,7 mm (gen_pcb.py `ESP_MODEL_DY`) | STEP-kroppen är centrerad på sitt origo, fotavtryckets origo är padfältets mitt. | Renders/STEP stämmer med courtyard (y 0,05–16,65). |

Avvikelser från uppdraget: inga i värdena. Utöver uppdraget: `sim/run_sim.py` godtar nu bara transienter som når sluttiden (två idle-körningar avbröts av ngspice och körs om med `method=gear`; tidigare hade en sådan avbrytning kunnat passera obemärkt). R18K (C25810) och R100 (C22775) används inte längre och är borttagna ur `design.py`.

## Steg 10 – K1-rättelse, ESD-placering, SMAJ18A (2026-11-25)

| Ändring | Varför | Effekt |
|---|---|---|
| **K1-stiftning rättad:** 2 = VIT_PANEL (NC_A), 4 = TX_DRV (NO_A), 5 = TX_OE_N (NO_B), 7 = oansluten (NC_B) | `reviews/k1-verify.md` och Omrons datablad s. 6 (G6K-2F-Y TOP VIEW): bladet från 3 vilar mot 2, från 6 mot 7. Tidigare var 4/5 NC, så bypassen var inverterad: strömlöst var panelen bortkopplad och 74AHCT aktiv mot aggregatet. | Schema, PCB, CSV, check_netlist och simuleringen rättade. Oberoende kontroll mot `sim/datasheet_relay_pins.json`. SIM 3e: strömlöst/reset når panelramen aggregatet och 74AHCT är av (OE# 4,36 V); draget relä kopplar bort panelen. |
| **D3/D4/D5 vid plintpaddarna** (J1.3, J1.4, J2.3; plintarna ersatta i steg 11), K1 1,7 mm åt vänster, SW1/SW2 1,3 mm åt höger | Granskningspunkt 10: D3 satt ≈ 25 mm och D5 ≈ 8 mm från plinten. | Stubb 4,41 mm c–c / 3,06 mm kant–kant, GND-via 0,7–1,7 mm (`logs/esd_stubs.json`). Ny Freerouting, DRC 0. Känslighetskörning med 10 nH/mm i SIM.md. |
| TX-hörnet förroutat (TX_5V, TX_OE_N längs U2:s vänstersida, +5V U2.5/C11 → R8 via B.Cu) | Freerouting lämnade annars +5V eller TX_DRV oanslutna. | DRC 0, 0 oanslutna. |
| **D2 SMAJ15A → SMAJ18A** (C173513, MDD, 22 729 i lager live) | Granskningspunkt 8: oreglerad 12 V kan vara 14–17 V på tomgång. | Varaktigt ≤ 18 V tillåtet (förut 15 V). Varaktig 18 V och hot-plug på 24 V godkända. Surge 100 A 8/20 µs: VIN 54 V (förut 45 V), fortfarande dokumenterad begränsning. |

Kvar: K1:s rotation i JLC:s CPL (90°) och den fysiska delens märkning är inte kontrollerade. Ett relä vridet 180° byter NC och NO. Se ORDER.md: kontrollera i preview och mät ett löst relä.

## Steg 11 – riktiga kontakter i stället för skruvplintar (2026-11-25)

| Ändring | Varför | Effekt |
|---|---|---|
| J1/J2: skruvplint DB125-3.5 → **JST S4P-VH** (C160356), vinklad, mot kortkanten | Fredrik: inga skruvplintar, inkoppling utan verktyg. | Kortet 48 × 34 → **50 × 34 mm** (listan kräver ≥ 5,7 mm från hålrad till kortkant, plintens rad satt 3,7 mm in). Allt övrigt flyttat 1,0 mm åt höger. |
| Kontaktvarianter i `design.py` (`CONNECTORS`, `CONN=`), `build.sh`, `scripts/check_variants.py` | Kontakten ska kunna bytas när Fredrik har mätt. | VH396 full kedja; KK396/MINIFIT42/MICROFIT30/XH25 schema + ERC 0. |
| D3/D4/D5 direkt bakom listans signalpaddar (J1.3, J1.4, J2.3) | Behålla ESD-placeringen från steg 10. | Stubb 3,12 mm c–c / 1,47 mm kant–kant (var 4,41 / 3,06), GND-via 0,70–0,95 mm. |
| F1/C1/C2 lite åt höger, R11–R13 0,4 mm upp, silk omflyttad (PANEL/AGGREGAT ovanför listorna) | Plats för listornas courtyard (16,8 mm hög). | DRC 0 (courtyard, silk). |
| Ny Freerouting med 300 pass (100 lämnade BOOT och TX_DRV oanslutna). Sy-vior som bara band ihop två öar som tas bort tas nu bort automatiskt. | | DRC 0 med schematic parity, 0 oanslutna. Nätlista PASS. |
| Lådan: väggfönster + öppna stiftkåpor i stället för trådslitsar och buntbandsklackar | VHR-huset ska in utifrån. | 54,6 × 38,4 × 19,2 mm (66,6 med kåpor). 0 kollisioner mot kortets STEP och mot en schablonkloss för inkopplat hus. |

Simuleringen påverkas inte av kontakttypen (samma nät och värden). Omkörd: 133 kontroller, samma utfall som steg 10. ESD-känslighetskörningen använder de nya, kortare stubbarna.
