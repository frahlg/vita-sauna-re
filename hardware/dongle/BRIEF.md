# BRIEF – vita-sauna-dongle (styr-dokument till designarbetet)

Mål: en ENKEL, så liten som möjligt, dongel som kopplas in mellan panelkabelns befintliga kabelskarv på Vita 1-bastun.
Ingenting beställs. Ingenting påstås som mätt som inte är mätt. Allt antaget markeras `ANTAGET`.

## Funktioner (bara dessa)
1. ESP32-modul, JLC-monterbar (Fredrik styr via ESPHome/Home Assistant).
2. MITM på **vit linje** (panel -> aggregat): panel -> ESP RX; ESP TX -> 5 V-buffert -> aggregat. Definierad vilonivå (hög = UART idle) när ESP inte sänder / är i reset.
3. Avlyssning av **grön linje** (aggregat -> panel): passerar rakt igenom, ESP lyssnar via nivådelare.
4. NC-bypassrelä: strömlöst/reset/krasch => panel och aggregat direkt förbundna (vit linje). 12 V, GND och grön går alltid rakt igenom.
5. Regulator från 12 V: ingång tål >= 30 V (transient/varaktigt enligt datablad), keramikstabil LDO/buck.
6. Skydd: TVS, polaritetsskydd, PTC, ESD-diod på signallinjerna.
7. USB-C för programmering (native USB på ESP32-S3/C3).
8. Status-LED. BOOT/RESET (eller motsvarande) för första flashning.
INGET ljud, RGB, IR, skärm, Grove, DNP-optioner utöver pull-up-option på vit panelsida.

## Fysisk koppling (Fredriks foton + mätning 2026-11-23)
- Kabel "Control", svart rund kabel, 4 enkelledare. Vit 4-polig wire-to-wire-kontakt (hane+hona) med spärrhake på ovansidan, liten präglad text, huset ungefär en tumme brett.
- Färger (PROTOCOL.md, uppmätt med multimeter 2026-11-23): **brun = GND** (verifierad), **gul = +12 V** (verifierad), **grön = 5 V UART box->panel** (nivå ja, riktning gissning), **vit = 5 V UART panel->box** (nivå ja, riktning gissning). Logik: 5 V, idle hög, 9600 8N1, 6-byte-ramar, checksumma = summa av byte1..5 & 0xFF.
- *(Ersatt i steg 11: inga skruvplintar, i stället två JST VH-stiftlister + pigtails, se CONNECTORS.md.)* Ursprunglig text: Stiftavstånd/kontakttyp är INTE uppmätt. Därför: dongeln har **två 4-poliga skruvplintar** (eller löddynor) för korta pigtails. Fredrik köper/crimpar pigtails med rätt hane/hona när han har mätt. Kortet är oberoende av kontakttypen.
- Dongelns sida "PANEL" ansluts till kabeländen som kommer från panelen, sida "AGGREGAT" till kabeländen som kommer från aggregatet. Samma färgordning på båda plintarna, så pigtailen kan färgmatchas rakt av.
- Plintordning (båda sidor): 1 = gul +12 V, 2 = brun GND, 3 = vit, 4 = grön (samma som controller-kortet J1/J2).
- Okänt: vilken kontakthalva (hane/hona) som sitter på vilken sida, pitch, kontaktfamilj, strömtålighet. Dokumentera kandidater (JST VH 3.96, Molex KK 396, JST XH 2.5, JST SM, Molex Mini-Fit Jr 4.2, ...) i `CONNECTORS.md` med exakt vad som ska mätas (pitch med skjutmått över 2 stift => /1, husbredd, höjd, låsets läge, stiftstorlek, kontakthusets text, ev. färg på stiftmetall).

## Återanvänd från ../controller (beprövat i simulering, inte på hårdvara)
- K1 Omron G6K-2F-Y-5V DPDT (NC_A -> panel, COM_A -> aggregat, NO_A -> TX; kontakt B som återkoppling RELAY_FB + OE#-grind). Break-before-make.
- 74AHCT1G125 + 100R TX-buffert, OE# pull-up (R8), R7 pull-up TX-ingång, R11 47k vilopull-up på aggregatsidan, RX-delare 10k/18k, PESD5V0S1BA.
- Kraft: SS34 -> SMAJ15A -> AP63205WU-7 (5 V) -> AP2114H-3.3TRG1 (3,3 V, keramikstabil). PTC 1,1 A. Relädrivning AO3400A + 1N4148W + pull-down.
- Beprövade LCSC-nummer finns i ../controller/scripts/design.py. Byt bara om det ger ett tydligt mindre/enklare kort, och motivera.
- Genereringsarbetsflödet (design.py -> gen_sch.py -> gen_pcb.py + Freerouting -> check_netlist.py -> export_jlcpcb.py -> make_bom.py -> make_case.py) är kopierat till scripts/. Anpassa det.

## Lärdomar från Claude-granskningen av controller-kortet (reviews/claude-review-triage.md)
- Lägg en **DNP-pull-up (10k till +5 V) på VIT_PANEL** som option (panelens vita utgång kan vara open-collector).
- Keramisk ingångskondensator + lång kabel => hot-plug-ringning; lägg elektrolyt/tantal eller seriemotstånd, eller motivera varför det inte behövs. Simulera 24 V-transient.
- RELAY_FB läser bara kontakt B. Dokumentera begränsningen.
- Antennzon (keepout) vid modulen måste vara fri från koppar/spår. Modulantennen ska sticka ut/ligga vid kortkant.
- Ingen hårdvarudriven relä-watchdog (dokumentera). Valfritt: förenkla.

## Krav på resultat (allt under hardware/dongle/)
`vita-sauna-dongle.kicad_sch/.kicad_pcb/.kicad_pro`, ERC 0, DRC 0 (inkl. schematic parity), nätlistkontroll mot handskriven `sim/expected_connections.csv` (skriv den för hand, ej genererad), ngspice-simuleringar i `sim/` + `sim/SIM.md`, `BOM.md`, `ORDER.md` (live JLC-pris 5 st, frakt/moms okänt, ingenting beställt), `case/` (FDM, STL+STEP), `renders/`, `../../firmware/sauna-dongle.yaml`, `CONNECTORS.md`, `README.md` (svenska, korta meningar, ANTAGET/BEKRÄFTAT tydligt, risker, vad som inte är verifierat).
Språk i dokument: svenska. Hitta inte på siffror: allt som saknar källa märks ANTAGET.
