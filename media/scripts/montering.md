# Monteringsfilm – manus

## 1. Smart bastu med ESP32-S3 (bild: title)

Hej, jag heter Fredrik. Idag bygger vi en styrning till bastun Vita ett. Ett litet kort med en ESP32-S3 sitter mellan panelen och aggregatet, så styr du bastun från Home Assistant. Panelen fungerar som vanligt. Kortet är ritat och simulerat men inte provat på bastun än, så gå försiktigt fram.

## 2. Så funkar det (bild: diagram)

Den vita linjen är panelens kommando. Den går in i kortet och ut till aggregatet. Den gröna, aggregatets status, lyssnar kortet bara på. Tolv volt kommer från panelkabeln. Och ett relä kopplar panelen direkt till aggregatet när kortet inte styr.

## 3. Vad kortet har (bild: cards)

Kortet har också en förstärkare till en högtalare, en plint för en RGB-list, en IR-mottagare, USB-C och en Grove-kontakt. En M5Stack Dial kan fungera som trådlös fjärr via Home Assistant.

## 4. Verktyg och delar (bild: cards)

Du behöver en 3D-skrivare, skruvmejsel, multimeter, avbitare och en USB-C-kabel. Plus kortet och fyra M två-skruvar med muttrar. Högtalare och RGB-list är valfria.

## 5. Skriv ut lådan (bild: print)

Börja med lådan, för den tar längst. Skriv ut botten med öppningen uppåt och locket med utsidan nedåt. Inga stöd behövs. Jag kör noll komma två millimeters lager. Passformen är inte provad än.

## 6. Beställ hos JLCPCB (bild: order)

Medan lådan skrivs ut beställer du kortet hos JLCPCB. Ladda upp tre filer ur mappen jlcpcb: gerberfilen, BOM-filen och CPL-filen. Kolla rotationen på delarna i förhandsvisningen innan du betalar. Priset och frakten ser du först i kassan.

## 7. Flasha ESPHome (bild: cards)

Flasha kortet innan du monterar något. Koppla USB-C till datorn. Kopiera secrets.example.yaml till secrets.yaml och fyll i WiFi och nycklar. Kör sen esphome run på sauna-controller.yaml. USB är bara för programmering, kör aldrig bastun på USB-matning.

## 8. Kortet i lådan (bild: case_mount)

Nu kortet i lådan. Lägg en mutter i varje fäste, lägg i kortet och skruva fast det med fyra M två-skruvar. Locket väntar vi med.

## 9. Bryt kabeln (bild: cut_wire)

Gör bastun strömlös först. Dra ur nätkabeln och mät att Control-kabeln är död. Klipp sen kabeln mellan panel och aggregat, så har du en ände från vardera.

## 10. Mät brun mot PE (bild: safety)

Innan du kopplar in kortet mäter du brun mot skyddsjord, PE. Först resistans med nätkabeln ur, sen växelspänning med nätkabeln i, försiktigt. Får du kontakt eller spänning är jorden inte isolerad, och då kopplar du inte in kortet.

## 11. Panel och aggregat (bild: terminals)

Panelens ände går i J ett, aggregatets i J två, i samma ordning. Stift ett är gul, tolv volt. Stift två är brun, jord. Stift tre är vit, och stift fyra är grön.

## 12. Högtalare och RGB-list (bild: power)

Vill du ha ljud kopplar du en högtalare, fyra till åtta ohm, till J sex. En RGB-list med gemensam plus går i J nio. Listen delar tolv volt med panelkabeln och vi vet inte hur mycket den tål, så börja med en liten list. Listvägen har heller inget polaritetsskydd.

## 13. Första testet: panelen (bild: safety)

Första testet är panelen. Kortet startar alltid med reläet släppt, så panelen ska fungera som vanligt direkt. Ändra börvärdet på panelen och se att aggregatet följer.

## 14. Home Assistant (bild: startup)

Sen Home Assistant. Kortet ska dyka upp med bland annat Bastu, Styrning via ESP och Panelram färsk. Slå på Styrning via ESP och sätt ett lågt börvärde. Stå kvar vid bastun första gången. Ser något fel ut släpper du Styrning via ESP, så tar panelen över.

## 15. Locket på (bild: outro)

Fungerar allt trär du på locket. Skruva sen fast lådan på väggen med öronen.

## 16. Klart! (bild: outro)

Klart. Nu styr du bastun från Home Assistant, och panelen fungerar som vanligt. Allt ligger öppet på GitHub, under frahlg, vita-sauna-re. Du bygger på eget ansvar.

