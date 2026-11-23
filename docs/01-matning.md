# 01 – Mätning med multimeter (fas 1)

Mål: veta vilken ledare i panelkabeln som är GND, matning och data, och vilka nivåer de har. Ingen kodning än.

## Steg 0 – Säkerhet
- Dra ur bastuns nätkabel innan du öppnar något. Vänta några minuter.
- Boxen på taket har 230 V-delar. Mät bara på **panelkontakten (lågspänning)**. Starta med nätkabeln ur och verifiera med multimeter
  att kontakten är spänningslös innan du för in sonder.
- Ta bort **inte** den röda slingan (termisk säkring), NTC-kontakten eller 20 A-säkringen.
- Tryck inte på den återställbara säkringen eller ändra HEATER OUTPUT-kablarna.

## Steg 1 – Dokumentera (foto-checklista)
Ta skarpa foton (macro, bra ljus) och lägg i `docs/photos/` (valfritt, privat repo):
- [ ] Hela boxen ovanifrån, alla kontakter märkta.
- [ ] Typskylt/etiketter (Ser No 119832, A2YFX50711243, sidoetikett med PCB-kod, 20 A).
- [ ] Panelkontakten på boxen (vit JST): antal stift, ledarfärger, ev. tryckta stiftnamn.
- [ ] Panelens baksida: kortets märkning, MCU, kontaktens markering för stift 1.
- [ ] Panelkabeln i hela sin längd (längd, eventuell skärm).
- [ ] NTC-kontakten (2 poler), röda slingan (var den sitter, hur den är kopplad).
- [ ] Video: starta bastun, tryck TEMP+/TEMP−, TIME+, ljus, ström (för att senare para ihop med loggar).

## Steg 2 – Hitta JST-typen
Mät stiftavstånd (pitch) med skjutmått: 1,25 / 1,5 / 2,0 / 2,54 mm. Vanliga: JST-XH (2,5), PH (2,0), ZH (1,5), SH (1,0).
Beställ en matchande hylsa+stiftlist och förbered en **Y-kabel/breakout**, så att du kan mäta utan att klippa originalkabeln.
Alternativ utan lösa delar: bakåtprobning med nålprobar (nålar i kabelsidan av kontakten, alltså genom isoleringen längs ledaren, eller
tunna probspetsar vid kontaktens baksida). Skada inte ledaren och undvik kortslutning mellan intilliggande stift.

## Steg 3 – Mät (nätkabel i, panel ansluten, bastun av/standby)
Använd en jordad multimeter, svart sond på boxens logik-GND (hitta GND i steg 4), röd på respektive stift.
Fyll i tabellen. Mät i tre lägen: **A** standby (bastun av), **B** bastu på (Power tryckt), **C** medan du trycker på TEMP+/−.

| Stift | Färg | DC A (V) | DC B (V) | AC-del? | Under knapptryck | Hypotes |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| 4 | | | | | | |
| 5 | | | | | | |
| 6 | | | | | | |
| 7 | | | | | | |

## Steg 4 – Hitta GND och matning
- Nätkabel ur. Mät kontinuitet (summer) mellan stiften och minuspol/chassi på boxens lågspänningsdel (t.ex. NTC-kontaktens ena ben, om det är gemensam GND)
  för att hitta GND-stiftet. Flera stift kan vara GND.
- Matning: ett stift som visar stabil 5 V eller 12 V (ev. 3,3 V) mot GND. Notera om den ligger kvar i standby.
- Data: stift som ligger på hög nivå (idle ~3,3/5 V) eller låg (0 V) och ändrar sig när panelen/boxen "pratar". Multimetern visar ofta ett
  mellanvärde (t.ex. 2,5 V) på en snabbt växlande linje. Det är ett bra tecken.

## Steg 5 – Verifiera isoleringen
Mät mellan boxens logik-GND och skyddsjord (PE) och mellan logik-GND och nätfas/nolla (nätkabel ur, resistans; sedan nätkabel i, AC-spänning,
försiktigt). Om logik-GND inte är isolerad från nätet (transformatorlös matning) ska ESP32 **inte** kopplas gemensamt – använd då optokopplare/isolerad
UART-brygga eller USB-isolator och mät bara med batteridrivet instrument. Notera resultatet i `PROTOCOL.md`.

## Steg 6 – Notera
Fyll i tabellen och `PROTOCOL.md`. Ta ett foto på ifylld tabell. Gå vidare till `02-logikanalysator.md`.
