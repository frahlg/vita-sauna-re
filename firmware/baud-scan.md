# Baud-skanning

Snabbast: logikanalysatorn (se `docs/02`). Med ESP32:
1. Kopiera `sniffer.yaml`, ändra `baud_panel` i `substitutions:` till nästa kandidat och kör om medan du trycker på knappar:
   2400, 4800, 9600, 14400, 19200, 38400, 57600, 115200.
2. Rätt baud ger återkommande ramar med lågt antal olika byte-värden och inga ramfel. Fel baud ger slumpmässiga byte och UART-varningar.
3. Prova också paritet: ändra `parity: NONE` → `EVEN`/`ODD`, och `invert: true` om signalen verkar inverterad.
4. Notera resultatet i `PROTOCOL.md`.
