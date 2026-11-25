# Case – vita-sauna-controller

Skrivs ut hemma i FDM (ingen JLC3DP). Genereras av `scripts/make_case.py` (CadQuery) ur kortets mått.

| Fil | Innehåll |
|---|---|
| `vita-sauna-controller-case-bottom.stl/.step` | Botten med 4 stolpar, öron för skruv, öppningar för plintar |
| `vita-sauna-controller-case-lid.stl/.step` | Lock med hål för IR-mottagaren, knappar och LED samt tunn vägg över antennen |
| `vita-sauna-controller-case-assembly.stl/.step` | Båda delarna ihop (bara för visning) |
| `dimensions.json` | Mått och öppningarnas lägen |

- Ytterbotten 90,4 × 66,4 × 23,6 mm, med öron 112,4 mm, ihop 25,6 mm. Väggar 2 mm, passning 0,2 mm.
- Inga stöd behövs: botten skrivs med öppningen uppåt, locket med utsidan nedåt.
- Östra väggen har en gemensam öppning för **J9 (RGB-list)** och J2 (aggregat), västra för J1 (panel), södra för J3, USB-C, J6 och J8.
- Locket har ett 10 mm hål över IR-mottagaren U7 (den är en top-view-modell) och ett sidofönster i norra väggen.
- Antennfönstret över ESP32-modulen är 1,0 mm tunt, plast som kan vara för dämpande: **ej mätt**.
- 4 × M2×8 skruv + mutter (se `ORDER.md`). Ingen del är provskriven; passformen är **overifierad** tills första utskriften.
- Renders finns i `../renders/` (`case-*.png`).
