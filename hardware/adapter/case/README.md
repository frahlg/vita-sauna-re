# Kapsling (FDM)

Tvådelad låda för adapterkortet, ritad i CadQuery: botten + lock. Fredrik skriver ut den själv — den ingår inte i JLCPCB-beställningen.

## Filer

| Fil | Vad |
| --- | --- |
| `vita-sauna-adapter-case-bottom.stl` / `.step` | Botten med stativ, kabelöppningar och väggöron |
| `vita-sauna-adapter-case-lid.stl` / `.step` | Lock (bricka som träs över kanten) |
| `vita-sauna-adapter-case-assembly.stl` / `.step` | Ihopmonterat (endast för visning) |
| `vita-sauna-adapter-case-with-board.stl` / `.step` | Visning med kortet i lådan |
| `dimensions.json` | Mått som scriptet använde |
| `scripts/make_case.py` | Källan (körs med CadQuery 2.8 i en venv) |

## Utskrift (utan stödmaterial)

- Material: PETG eller PLA, munstycke 0,4 mm, lagerhöjd **0,2 mm**.
- Väggar **cirka 2 mm** (fyra–fem perimetrar). Fyllning 20–30 % räcker.
- **Botten** skrivs med öppningen uppåt (stativen upp). Öronen ligger i byggplattans plan.
- **Lock** skrivs som en bricka, sidorna uppåt, taket mot byggplattan.
- Inga överhäng som kräver stöd: alla kabelöppningar är öppna spår från kanten.
- Tolerans **0,2 mm** i passningar (kortficka och lock).

## Montering

1. Lägg M2-muttrar i fällorna i stativen (öppna uppåt).
2. Lägg i kortet, skruva med M2×8 genom monteringshålen.
3. Trä på locket. Kabelspåren i locket ska linjera med botten.
4. Väggöronen har 4,5 mm hål (vanlig småskruv mot vägg eller list). Öronen sitter på J3-sidan (Dial 12 V).

Ytterått: botten ca 74 × 54 × 24 mm, plus öron 12 mm ut från J3-sidan. Inre höjd räcker för DB128L (14,1 mm) och THT-stift under kortet.
