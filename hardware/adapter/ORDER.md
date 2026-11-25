# Beställningsförslag — 5 kort, JLCPCB PCBA

**Ingenting är beställt härifrån.** Detta är underlag. Alla JLC-priser är USD, hämtade 2026-11-25 (Europe/Stockholm) från publicerad avgiftstabell och från `cart.jlcpcb.com` `getComponentDetail`. Frakt till Kalmar och svensk moms/tull på JLC-sändningen är **okända** utan en live-offert i kassan — de gissas inte.

Kapslingen skrivs ut hemma på egen FDM-skrivare. **JLC3DP ingår inte.**

## 1. PCB + PCBA hos JLCPCB, 5 st, alla listade delar monterade

Kort: 70 × 50 mm, 2 lager, 1,6 mm, SMT en sida, THT-plintar i samma order (Economic, våg/manuell).

Ladda upp:

- `jlcpcb/gerber-vita-sauna-adapter.zip`
- `jlcpcb/BOM-vita-sauna-adapter.csv`
- `jlcpcb/CPL-vita-sauna-adapter.csv` (inklusive J1–J3)

I förhandsvisningen: kontrollera rotation på SOT-23-5, SOT-223, SMA (D1 katod mot `12V_SAFE`, D2 katod mot `12V_SAFE`), SOD-323 och Grove. R2 ska inte ligga i BOM:en.

### Publicerade / beräknade poster (5 kort)

| Post | Underlag | USD |
| --- | --- | ---: |
| PCB, 5 st, 2 lager ≤ 10 × 10 cm | JLCPCB help «How do I place an order?», uppdaterad 2026-11-10, billigaste publicerade alternativet «$2 for 5pcs» | 2,00 |
| Economic PCBA setup | JLCPCB help, uppdaterad 2026-10-22 | 8,18 |
| Stencil | samma tabell | 1,53 |
| SMT-lodfog, 59 fog/kort × 5 = 295 | 0,0016 USD/fog (samma tabell) | 0,47 |
| Manuell/THT-fog, 10 fog/kort × 5 = 50 | 0,0164 USD/fog | 0,82 |
| Handlödning, arbetsavgift per order | samma tabell | 3,58 |
| Extended feeder | 3,07 USD per unik Extended-del som **inte** är Preferred; API-fältet `preferredPart` var tomt för de sju Extended-raderna (C113958, C19224, C151168, C7484, C2827883, C395868, C46533591). Basic är gratis. **Om JLC tar ut avgiften blir det 7 × 3,07 = 21,49. Om någon rad räknas som Preferred Extended blir raden 0.** Bekräfta i kassan. | 21,49 eller 0 |
| Komponenter, inkl. loss/minsta antal | se `BOM.md`, API 2026-11-25 | 13,07 |
| Packning | «packing free on Economic» enligt samma tabell | 0 |
| **Delsumma utan frakt och moms** | med feeder / utan feeder | **51,14 / 29,65** |
| Frakt till Sverige (Kalmar) | beräknas på offertsidan, help uppdaterad 2026-11-10 | **okänd** |
| Moms, tull, IOSS, hanteringsavgift | se nedan | **okänd** |
| **Totalsumma landad i Kalmar** | kan inte anges utan live-offert | **okänd** |

Lager vid API-anropet räckte för alla valda C-nummer (Grove-klonen C46533591: 10 539; officiell JST C265102: 0).

### Moms och tull (regler, inte ett belopp)

Beloppet som faktiskt tas ut beror på hur JLC klassar försändelsen och måste läsas i kassan. Publicerade ramar att känna till, inte att räkna ihop här:

- JLC har IOSS-moms för vissa konsumentorder upp till cirka 170 USD (tredjepartssammanfattning 4 nov 2026 — bekräfta mot JLC:s egen customs-FAQ när du beställer).
- EU-regler för B2C-paket under 150 EUR: schablontull 3 EUR per tullrad från 1 jul 2026, och från 1 nov 2026 en avgift på 2 EUR per vara. Om och hur det faller ut på just den här sändningen är inte beräknat här.
- Svensk moms är 25 % om den tas ut.

## 2. Kapsling

Ingen JLC3DP-rad. Skriv ut `case/vita-sauna-adapter-case-bottom.stl` och `case/vita-sauna-adapter-case-lid.stl` enligt `case/README.md` (0,2 mm lager, ca 2 mm vägg, utan stöd).

## 3. Lösa delar som JLC inte monterar

Från Electrokit, priser inkl. 25 % moms, lager kontrollerat 2026-11-25:

| Del | Antal | Styck | Summa | Länk |
| --- | ---: | ---: | ---: | --- |
| Grove-kabel 4-pol 200 mm | 2 | 29,00 SEK | 58,00 SEK | https://www.electrokit.com/labbsladd-grove-4-pol-200mm |
| Insexskruv M2×8 A2 | 4 | 1,35 SEK | 5,40 SEK | https://www.electrokit.com/insexskruv-mc6s-m2x8-rostfri-a2 |
| Mutter M2 A2 | 4 | 0,50 SEK | 2,00 SEK | https://www.electrokit.com/mutter-m2 |
| **Varor** |  |  | **65,40 SEK** | |
| Electrokit-frakt |  |  | **okänd** | visas i kassan |

## Summering

- JLC PCB+PCBA+delar, 5 st, utan frakt och moms: **29,65 USD**, eller **51,14 USD** om alla sju Extended-feeder-avgifter tas ut.
- Frakt till Kalmar, JLC-moms/tull: **okänt**.
- Electrokit lösa delar: **65,40 SEK** inkl. moms, frakt **okänd**.
- Låda: ingen kostnad i den här ordern (egen skrivare).
- **Landad totalsumma kan inte anges** utan JLC-offert och ev. frakt i Electrokit-kassan.

Beställ inte från detta dokument. Kontrollera lager och rotation i JLC:s preview samma dag du lägger ordern.
