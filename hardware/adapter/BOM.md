# BOM — Vita 1 / M5Stack Dial-adapter

Hämtad 2026-11-25 (Europe/Stockholm) från JLCPCB `getComponentDetail` (lager och styckpris i USD) och från Electrokit (lösa delar, SEK inkl. 25 % moms). Enhetspriser är JLC:s första prismenal (gäller de antal vi behöver). Inga priser är påhittade. Tom cell = inte hämtat.

R2 (100 Ω, 3,3 V-väg) är DNP och ingår inte. H1–H4 och fiducialer är bara mekanik på kortet.

Antal JLC är **beställningsantal för 5 kort**, alltså `max(leastNumber, 5 × antal/kort + lossNumber)`.

## Delar som JLCPCB monterar (5 kort)

| Referens | Del | Värde / kapsel | Antal/kort | Beställs | LCSC | JLC-klass | Styckpris USD | Leverantör |
| --- | --- | --- | ---: | ---: | --- | --- | ---: | --- |
| C1 | Samsung CL21A106KAYNNNE | 10 µF 25 V 0805 | 1 | 20 | C15850 | Basic | 0,0310 | JLCPCB |
| C2 | Samsung CL21A226MAQNNNE | 22 µF 16 V 0805 | 1 | 9 | C45783 | Basic | 0,1085 | JLCPCB |
| C3, C4 | YAGEO CC0603KRX7R9BB104 | 100 nF 0603 | 2 | 25 | C14663 | Basic | 0,0052 | JLCPCB |
| R1, R3, R7 | UNI-ROYAL 0603WAF1000T5E | 100 Ω 0603 | 3 | 25 | C22775 | Basic | 0,0017 | JLCPCB |
| R4–R6, R8–R10 | UNI-ROYAL 0603WAF1002T5E | 10 kΩ 0603 | 6 | 40 | C25804 | Basic | 0,0017 | JLCPCB |
| D1 | MDD SS34 | SMA, 3 A 40 V Schottky | 1 | 13 | C8678 | Basic | 0,0345 | JLCPCB |
| D2 | MDD SMAJ15A | SMA, 15 V TVS enkelriktad | 1 | 9 | C113958 | Extended | 0,0423 | JLCPCB |
| D3, D4, D5 | Nexperia PESD5V0S1BA,115 | SOD-323, 5 V ESD, bidirektionell | 3 | 21 | C19224 | Extended | 0,0695 | JLCPCB |
| F1 | Littelfuse 1812L050/30PR | PTC 0,5 A 30 V 1812 | 1 | 7 | C151168 | Extended | 0,1213 | JLCPCB |
| U1 | AMS AMS1117-5.0 | SOT-223, 5 V LDO | 1 | 7 | C6187 | Basic | 0,2577 | JLCPCB |
| U2 | TI SN74AHCT1G125DBVR | SOT-23-5, 5 V buffer | 1 | 7 | C7484 | Extended | 0,1100 | JLCPCB |
| J1, J2 | DORABO DB128L-5.08-4P-GN-S | THT skruvplint 5,08 mm 4P | 2 | 10 | C2827883 | Extended | 0,3873 | JLCPCB |
| J3 | DORABO DB128L-5.08-2P-GN-S | THT skruvplint 5,08 mm 2P | 1 | 5 | C395868 | Extended | 0,2065 | JLCPCB |
| J4, J5 | Megastar ZX-PH2.0-4PWT | SMD PH 2,0 mm 4P (Grove-kompatibel) | 2 | 10 | C46533591 | Extended | 0,0618 | JLCPCB |

Komponentradernas summa för de fem korten (inklusive JLC:s loss/minsta antal): **13,07 USD**.

### Anmärkningar till monterade delar

- **D1** är SS34 (3 A), inte SS14. Samma SMA-kapsel, elektriskt minst lika bra som polaritetsskydd på 12 V.
- **D3–D5** är PESD5V0S1BA (bidirektionell SOD-323) i stället för PESD5V0S1UL (SOD-882). Footprintet var redan SOD-323. Bidirektionell diod passar UART och tar bort polaritetsfelet som granskningen hittade.
- **J4/J5:** officiell JST S4B-PH-SM4-TB (C265102, samma footprint) hade **0 i lager** 2026-11-25. ZX-PH2.0-4PWT är PH-serie, 2,0 mm, 4P, med extra lödöron, kropp 12 mm — avsedd som drop-in. Om C265102 kommer tillbaka i lager kan den väljas i JLC:s preview utan att kortet ändras.
- **J1–J3** monteras med JLC Economic THT (manual/våg). Hålen är 1,60 mm enligt DORABO-databladet. Kropp 10,1 × (n × 5,08) × 14,1 mm.
- **R2** medföljer inte och ska inte lödas.

## Lösa delar (köps separat, monteras hemma)

| Referens | Del | Värde / förpackning | Antal | LCSC | JLC-klass | Styckpris | Leverantör |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| — | Anslutningskabel Grove 4-pol 200 mm | HY2.0-4P, 1:1 | 2 | — | — | 29,00 SEK/st inkl. moms | [Electrokit](https://www.electrokit.com/labbsladd-grove-4-pol-200mm) (32 st i lager 2026-11-25) |
| — | Insexskruv MC6S M2×8 A2 | skruvar genom kortet till stativen | 4 | — | — | 1,35 SEK/st inkl. moms | [Electrokit](https://www.electrokit.com/insexskruv-mc6s-m2x8-rostfri-a2) (513 st i lager) |
| — | Mutter M2 A2 | i stativens mutterfällor | 4 | — | — | 0,50 SEK/st inkl. moms | [Electrokit](https://www.electrokit.com/mutter-m2) (2165 st i lager) |
| — | 3D-utskriven låda, botten + lock | FDM, se `case/` | 1 set | — | — | — (skrivs ut hemma) | Egen skrivare |

Lösa Electrokit-delar: **2 × 29 + 4 × 1,35 + 4 × 0,50 = 65,40 SEK inkl. 25 % moms**, plus Electrokit-frakt som inte är hämtad här.

Klipp eller tejpa den **röda (5 V)** ledaren i båda ändar av Grove-kablarna. En vanlig rak 1:1-kabel ska ge svart = stift 1 = GND. Kontrollera mot Dialens märkning innan den sitter i för första gången.

M5Stack säljer också Grove-kabel ([Unbuckled Grove Cable](https://shop.m5stack.com/products/4pin-buckled-grove-cable), flera längder, 5-pack för 20 cm). Styckpriset varierar med varianten och frakt till Sverige är inte hämtad — Electrokit är den prissatta lokala källan.
