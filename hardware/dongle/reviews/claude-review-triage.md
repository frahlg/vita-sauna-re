# Triage av Claude CLI-granskningen (2026-11-25)

Rå granskning: `claude-review-raw.md`. Granskaren fick läsa hela dongle-mappen, PCB-filen och firmware. [K] = granskaren körde verktyg, [L] = bara läst.

| # | Påstående | Bedömning | Åtgärd |
|---|---|---|---|
| 1 | Ramsynk kan låsa fel (48 felaktiga träffar av 6 888 realistiska ramar) och skicka okända bytes | Riktigt, allvarligt (firmware) | Åtgärdas i firmware (steg 9a): kräv byte4=0x08, byte5=0x00, börvärde i intervall, två lika ramar, bygg utgående ram av kända fält |
| 2 | Panelens av-knapp vinner inte i ESP-läge | Riktigt (firmware) | Steg 9a: panel-av släpper reläet |
| 3 | CPL-rotationer okontrollerade | Riktigt, redan känt | Kvar: kontrollera polariserade delar i JLC:s preview före beställning (ORDER.md) |
| 4 | Relä slår om mitt i en ram | Riktigt (firmware) | Steg 9a |
| 5 | Grön linje färskhet ej i övervakning | Riktigt (firmware) | Steg 9a |
| 6 | Relä hålls under OTA | Riktigt (firmware) | Steg 9a: släpp i ota on_begin |
| 7 | Fastnat relä upptäcks inte | Riktigt (firmware) | Steg 9a: larm |
| 8 | SMAJ15A vs. oreglerad 12 V | Rimligt | Steg 9b: SMAJ18A om JLC-lager/sim stämmer; mät tomgångsspänning |
| 9 | Open-collector med svag upp-pull + strömlöst bypass | Riktigt, handräkning | Dokumenteras i README, mät panelutgången före installation |
| 10 | ESD-dioder långt från plintarna | Riktigt [K] | Steg 9b: flytta D3–D5 intill plintpaddarna, ny routing, DRC 0 |
| 11 | Två omslagskontroller för snälla | Riktigt | Dokumenteras i SIM.md (bevisar inte break-before-make, det gör databladets DPDT-växlande kontakt) |
| 12 | K1-stiftning ej oberoende kontrollerad | Riktigt | Steg 9a: kontroll mot Omron-datablad, `reviews/k1-verify.md` |
| 13–14 | 12V/GND-spår och antennzon | Ok [K] | Ingen ändring |
| 15 | Felkoppling | Riktigt | README: kontrollera färger innan spänning |
| 16 | USB utan 12 V | Ej simulerat | README |
| 17 | HA-reglage vilseledande utan relä | Riktigt (firmware) | Steg 9a |
| 18 | Aktivera inte ESP-läge före bekräftad riktning | Riktigt | README: lyssna i bypass först |

## Status efter steg 9–11 (2026-11-25)

| # | Punkt | Status |
|---|---|---|
| 1 | Ramsynk | Åtgärdad i firmware (steg 9a). Självtest 0 felaktiga ramar. |
| 2 | Panel-av vinner inte | Åtgärdad i firmware (steg 9a): paneländring släpper reläet. |
| 3 | CPL-rotationer | **Dokumenterad.** Kontrollera polariserade delar och K1 i JLC:s preview före beställning. Inte åtgärdad i data. |
| 4–7, 17 | Relä mitt i ram, grön färskhet, OTA, fastnat relä, HA-reglage | Åtgärdade i firmware (steg 9a). |
| 8 | SMAJ15A vs oreglerad 12 V | D2 bytt till SMAJ18A. Mät tomgångsspänning före inkoppling. |
| 9 | OC + strömlös bypass | Dokumenterad i SIM.md/README. Mät panelutgången. |
| 10 | ESD-dioder långt från plint | Åtgärdad (steg 10): D3–D5 vid kontaktpaddarna. ESD-ström in i 74AHCT är kvar som begränsning. |
| 11 | Omslagskontroller för snälla | Dokumenterad i SIM.md. |
| 12 | K1-stiftning | Åtgärdad och verifierad mot Omron-datablad (steg 10). Mät ett löst relä före montering. |
