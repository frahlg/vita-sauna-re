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
- **J1 väst / J2 öst:** fönster för VHR-4N-huset, öppet upp till taket. Huset pluggas in utifrån, utan verktyg. En U-formad kåpa (öppen upptill så att spärren kan tryckas) skyddar de utstickande stiften.
- **USB-C** i östra väggen, ovanför/bredvid J2.
- LED-ljusrör (D8) och stifthål för RST/BOOT i locket.
- Antennzonen (kortets norra kant) har bara plast, 2 mm vägg + 2 mm tak.

## Utskrift
- PETG (rekommenderas, reläet tål högst +70 °C) eller PLA. 0,4 mm munstycke, 0,2 mm lager, cirka 2 mm väggar.
- Inga stöd: botten med öppningen uppåt, locket med taket mot bädden (STL:en är redan vänd).
- 2 × M2×8 skruv + mutter genom lock, kort (H1/H2) och stolpe.

## Inte verifierat
- Inget är utskrivet. Kjolen, fönstret och att VHR-4N verkligen går i och ur utan att fastna är overifierat.
- USB-C-kabelns hölje (ANTAGET 12,4 × 6,5 mm).
- Wi-Fi genom 2 mm plast är inte mätt.
- Reläet tål högst +70 °C: montera dongeln **utanför bastun**. Lådan är inte tät.

Kollision mot kortets STEP: **0** (CadQuery, `dimensions.json`).
