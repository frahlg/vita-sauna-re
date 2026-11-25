# Låda – vita-sauna-dongle

FDM-låda i två delar för kortet **50 × 34 mm** (steg 11, JST S4P-VH). Skrivs ut hemma (PETG eller PLA).
Genereras av `scripts/make_case.py` (CadQuery). Måtten läses ur PCB-filen, kortets STEP och `design.CONNECTORS` (VHR-4N-hus ur JST eVH.pdf).
ANTAGET: USB-C-kontaktens gjutna hölje 12,4 × 6,5 mm, och hur högt VHR-4N sitter relativt stiftaxeln (fönstret är gjort med marginal).

Renders: `scripts/render_case.py` → `../renders/case-*.png` och `/workspace/sauna/dongle-case-*.png`.

**Ingenting är provskrivet. Passformen är overifierad.**

## Filer
| Fil | Innehåll |
|---|---|
| `vita-sauna-dongle-case-bottom.stl/.step` | Botten: 2 skruvstolpar (H1, H2) med mutterficka, stödpinnar, fönster för J1/J2, kåpor över stiften, USB-C-fönster |
| `vita-sauna-dongle-case-lid.stl/.step` | Lock, redan vänt för utskrift (taket mot bädden). Skruvrör, ljusrör för LED, stifthål för RST/BOOT |
| `vita-sauna-dongle-case-assembly.stl/.step` | Botten + lock monterade (bara för visning) |
| `dimensions.json` | Alla mått, öppningar och kollisionskontroll |

## Mått (mm)
- Låda: **54,6 × 38,4 × 19,2**. Med stiftkåporna: **66,6 × 38,4 × 19,2**.
- Insida: 50,6 × 34,4 × 15,2. Väggar och botten 2,0. Tak 2,0. Passning 0,2.
- Kort 50,0 × 34,0 × 1,6. S4P-VH sticker ut förbi kortkanten (stift ≈ 7,4 mm utanför). USB-C sticker ut 0,23 mm.

## Öppningar
| Öppning | Var | Mått (z = höjd över bordet) |
|---|---|---|
| J1 PANEL | Västra väggen, fönster | 16,6 brett (VHR-4N 15,78 + 2 × 0,4), kortets y 17,3…33,9, z 5,1 (1,5 under kortets ovansida) upp till taket 17,15. Kjolen på locket har samma urtag, taket stänger ovanifrån. |
| J2 AGGREGAT | Östra väggen | samma |
| Stiftkåpor | utanför varje fönster | 6,0 ut från väggen (täcker stiftspetsarna, som sticker 7,4 mm förbi kortkanten), golv massivt från bädden upp till fönstrets underkant (z 5,1), sidoväggar 1,6 upp till stiftaxeln (z 11,4). Öppen upptill (spärren på VHR-huset ska kunna tryckas) och i änden. |
| USB-C J3 | Östra väggen, ovanför J2 | 12,8 × 7,0, radie 1,5 |
| Status-LED D8 | Locket, rör ner till 1,7 över LED:n | hål 2,2. En bit klar 1,75 mm-filament kan stickas i som ljusledare |
| RST (SW2), BOOT (SW1) | Locket, rör ner till 0,8 över knappen | hål 1,6, tryck med gem |

Trådslitsarna och buntbandsklackarna från steg 10 (plintar) är borttagna. Pigtailen hålls av VH-spärren.

## Inkoppling (utan verktyg)
1. Bastun avstängd. Dra isär den vita skarven.
2. Koppla pigtail PANEL:s kabelände till kabeln från panelen och pigtail AGGREGAT:s kabelände till kabeln från aggregatet.
3. Skjut in respektive VHR-4N-hus genom fönstret: PANEL i västra väggen (J1, märkt PANEL), AGGREGAT i östra (J2). Huset är polariserat och går bara in åt ett håll. Tryck tills spärren klickar.
4. Ur: tryck ner spärren på husets ovansida (kåpan är öppen upptill) och dra rakt ut.

## Montering av lådan
1. Tryck in 2 st M2-muttrar i sexkantsfickorna under botten (vid behov en droppe lim).
2. Lägg kortet på stolparna. Listorna går ut genom fönstren. Hålen H1 och H2 ska ligga över stolparna.
3. Sätt på locket. Skruva 2 st **M2×8** genom skruvrören, kortet och stolparna in i muttrarna.

## Kontroller som är gjorda (steg 11)
- Kollision i CadQuery: varje solid i kortets STEP (369 st, med stift och S4P-VH-modellen från LCSC) mot botten och lock: **ingen överlappning**.
- Inkopplat hus: en schablonkloss 15,78 × 10,5 × 13,3 mm (VHR-4N enligt JST), centrerad på stiftaxeln och med framsidan vid kortkanten, mot botten och lock: **ingen överlappning** (`dimensions.json` → `collisions_mated_housing_dummy`). Kossen är ANTAGEN, inte en riktig modell av huset.
- Renders granskade (`renders/case-with-board.png`, `case-connector.png`, `case-mated.png`): listorna pekar ut genom fönstren, stiften ligger i kåporna.

## Utskrift
- PETG (rekommenderas, reläet tål högst +70 °C) eller PLA. 0,4 mm munstycke, 0,2 mm lager, cirka 2 mm väggar.
- Inga stöd: botten med öppningen uppåt, locket med taket mot bädden (STL:en är redan vänd).
- 2 × M2×8 skruv + mutter genom lock, kort (H1/H2) och stolpe.
- Kåpornas golv är massivt ner till bädden, så de skrivs utan stöd.

## Inte verifierat
- Inget är utskrivet. Kjolen, fönstret och att VHR-4N verkligen går i och ur utan att fastna är overifierat.
- USB-C-kabelns hölje (ANTAGET 12,4 × 6,5 mm).
- Wi-Fi genom 2 mm plast är inte mätt.
- Reläet tål högst +70 °C: montera dongeln **utanför bastun**. Lådan är inte tät.

