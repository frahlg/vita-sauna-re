# Låda – vita-sauna-dongle

FDM-låda i två delar för kortet 48 × 34 mm. Skrivs ut hemma (PETG eller PLA).
Genereras av `scripts/make_case.py` (CadQuery). Måtten läses ur `vita-sauna-dongle.kicad_pcb` (pcbnew) och `3d/vita-sauna-dongle.step`. Inget mått är gissat, utom USB-C-kontaktens gjutna hölje (ANTAGET 12,4 × 6,5 mm).
Renders: `scripts/render_case.py` → `../renders/case-*.png`.

**Ingenting är provskrivet. Passformen är overifierad.**

## Filer
| Fil | Innehåll |
|---|---|
| `vita-sauna-dongle-case-bottom.stl/.step` | Botten: 2 skruvstolpar (H1, H2) med mutterficka under, 5 stödpinnar, slitsar för J1/J2, fönster för USB-C, buntbandsklackar |
| `vita-sauna-dongle-case-lid.stl/.step` | Lock, redan vänt för utskrift (taket mot bädden). Skruvrör, ljusrör för LED, stifthål för RST/BOOT |
| `vita-sauna-dongle-case-assembly.stl/.step` | Botten + lock monterade (bara för visning). STEP har två färgade delar |
| `dimensions.json` | Alla mått, öppningar och resultatet av kollisionskontrollen |

## Mått (mm)
- Låda: **52,7 × 38,7 × 18,1**. Med buntbandsklackarna: 62,7 × 38,7 × 18,1.
- Insida: 48,7 × 34,7. Väggar och botten 2,0. Tak 2,0. Passning 0,2 mot kortets fysiska ytterkant.
- Kortets fysiska ytterkant (ur STEP): x −0,05…48,23 (USB-C sticker ut 0,23), y 0…34,30 (J2 sticker ut 0,30 nedåt). Stift under kortet 1,9. Högsta del 10,1 över kortets underkant (plintskruvarna).
- Kortets underkant ligger 5,0 över bordet (3,0 mm stolpar). Stiften går 1,1 mm fritt från botten. Taket ligger 1,0 över plintarna.
- Locket: 2,0 tak + 0,8 kjol. Kjolen träs över en 1,0 mm fals i bottens vägg (3,0 hög). Utsidan blir plan, locket sticker inte ut.

## Öppningar
| Öppning | Var | Mått |
|---|---|---|
| J1 PANEL | Västra väggen, slits öppen uppåt | 13,9 bred, från 7,6 över bordet upp till locket (≈ 5,7 fritt) |
| J2 AGGREGAT | Östra väggen, samma | samma |
| USB-C J3 | Östra väggen | 12,8 × 7,0, radie 1,5, centrum 7,8 över bordet |
| Status-LED D8 | Locket, rör ner till 1,7 över LED:n | hål 2,2. En bit klar 1,75 mm-filament kan stickas i som ljusledare |
| RST (SW2), BOOT (SW1) | Locket, rör ner till 0,8 över knappen | hål 1,6, tryck med gem eller SIM-nål |
| Buntband | Kloss under varje kabelslits, tunnel 3,0 × 1,6 | för 2,5 mm buntband runt ledarna |

Kablarna läggs ner i slitsen uppifrån och går rakt in i plinten. Plintarnas kabelhål pekar utåt (kontrollerat i KiCad-sidovy). Locket stänger slitsens översta 3 mm.

## Antenn
C3-modulens antenn sitter vid kortets norra kant (keepout x 15,4…32,6, y 0…5,65). Där finns bara plast: 2 mm vägg och 2 mm tak. Ingen skruv, mutter eller metall. Närmaste skruv (H2) sitter vid x 45,4. Skruvhuvudet (Ø 3,8) ligger ca 11 mm utanför keepout-zonen. Hur mycket 2 mm PETG/PLA dämpar är **inte mätt**.

## Montering
1. Tryck in 2 st M2-muttrar i sexkantsfickorna under botten (vid behov en droppe lim).
2. Lägg kortet på stolparna. Hålen H1 och H2 ska ligga över stolparna. Kortet ligger fast mellan väggarna (0,2 mm spel).
3. Skruva fast ledarna i plintarna. Lägg ledarna i slitsarna och dra buntband genom tunnlarna.
4. Sätt på locket. Skruva 2 st **M2×8** (insexskruv DIN 912 eller ISO 7380) genom skruvrören. Skruven går genom rörets botten, kortet och stolpen och tar i muttern. Locket, kortet och botten hålls ihop av samma två skruvar.

## Utskrift (inga stöd)
- PETG (rekommenderas, tål mer värme) eller PLA. 0,4 mm munstycke, 0,2 mm lager, 3 perimetrar (väggen blir solid), 20–30 % fyllnad.
- Botten: öppningen uppåt. Mutterfickorna ligger mot bädden. Deras tak och USB-fönstrets överkant är korta broar (≤ 12,8 mm).
- Locket: STL:en är redan vänd, taket mot bädden. Skruvrörens botten (ring 2,4 → 4,2 mm) blir en liten bro.
- Kjolen är 0,8 mm = två perimetrar. Om den blir för trång eller för lös: ändra `FIT`/`SKIRT_T` i `scripts/make_case.py` och kör om.

## Var lådan får sitta (temperatur)
Reläet K1 (G6K-2F-Y) klarar **−40 till +70 °C** enligt databladet. Det är den lägsta gränsen på kortet (modulen klarar 85 °C). PLA mjuknar redan runt 55–60 °C (allmän materialdata, inte provat). Därför:
- Montera dongeln **utanför bastun**, vid kabelskarven på den kalla sidan, till exempel bakom panelen eller vid aggregatets elanslutning utanför bastuväggen. Inte inne i bastun och inte ovanpå aggregatet.
- Använd PETG om platsen kan bli varm.
- Låt inte lådan ligga mot varma ytor eller i direkt ånga. Lådan är **inte tät** (öppna slitsar, ingen packning).
- Fäst med dubbelhäftande tejp eller buntband genom tunnlarna.

## Kontroller som är gjorda
- Kollisionskontroll i CadQuery: varje solid i kortets STEP (138 st, med stift) mot botten och lock. Resultat: **ingen överlappning** (`dimensions.json` → `collisions_with_board_step`).
- Renders granskade: kortet ligger inne i lådan, plintarna går inte genom väggen, LED/knapp-rören står över rätt komponent, USB-C syns mitt i fönstret.

## Overifierat
- Ingen del är provskriven. Passning 0,2 mm, falsen och kjolen 0,8 mm är inte provade.
- M2-skruv i FDM-rör och mutterficka: inte provat.
- USB-C: att alla kablars hölje går in i fönstret och når uttaget (2,2 mm vägg + spel framför uttaget) är inte provat. Höljets mått är ANTAGET.
- Ljusrörets och knapphålens läge följer KiCad. Att LED:n syns bra genom 2,2 mm-hålet är inte provat.
- Plastens dämpning av WiFi: inte mätt.
- Temperaturen där dongeln ska sitta är inte mätt.
- **Fel i kortets 3D-modell (inte i lådan):** ESP32-C3-MINI-1:s STEP-modell ligger ca 2,7 mm söderut jämfört med fotavtrycket (Fab-kontur y 0…16,6, modell y 2,75…19,35). Det syns i renders. Lådan är dimensionerad efter kortets kant, så den påverkas inte. LED-röret slutar ovanför modellens överkant, så det krockar inte heller med den felplacerade modellen.
