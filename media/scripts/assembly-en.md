# Assembly film – English script

## 1. A smart Vita 1 sauna

Hi, I'm Fredrik. Today we build a controller for a Vita 1 sauna. An ESP32-S3 board sits between the panel and the heater, so you run it from Home Assistant. The original panel still works. The board is designed and simulated, but not yet tested on a sauna, so take it carefully.

## 2. How it works

The white line is the panel command, into the board and out to the heater. The green status line, the board only listens to. Twelve volts come from the panel cable. A relay puts the panel straight through when the board is not in control.

## 3. What's on the board

There's an amplifier for a speaker, a terminal for an RGB strip, an IR receiver, USB-C, and a Grove connector. An M5Stack Dial can act as a wireless remote through Home Assistant.

## 4. Tools and parts

You need a 3D printer, screwdriver, multimeter, cutters, and a USB-C cable. Plus the board and four M2 screws with nuts. A speaker and an RGB strip are optional.

## 5. Print the case

Start with the case, it takes the longest. Print the bottom open side up, and the lid outside down. No supports. I use 0.2 millimeter layers. The fit has not been tested yet.

## 6. Order from JLCPCB

While it prints, order the board from JLCPCB. Upload the gerber, the BOM, and the CPL from the jlcpcb folder. Check part rotation in the preview before you pay. Price and shipping show up in the cart.

## 7. Flash ESPHome

Flash the board before you mount anything. Connect USB-C, copy secrets.example.yaml to secrets.yaml, and fill in Wi-Fi and keys. Then run esphome run on sauna-controller.yaml. USB is for programming only. Never run the sauna from USB power.

## 8. Board in the case

Put a nut in each standoff, drop the board in, and fasten it with four M2 screws. We'll leave the lid for last.

## 9. Cut the cable

Power the sauna down first. Unplug the mains and check that the Control cable is dead. Then cut the cable between panel and heater, so you have one end from each.

## 10. Measure brown to PE

Before you hook the board up, measure brown to protective earth, PE. First resistance with the mains unplugged, then AC voltage with the mains in, carefully. If you get continuity or voltage, the ground is not isolated, and you do not connect the board.

## 11. Panel and heater

The panel end goes in J1, the heater end in J2, same pin order. Pin 1 is yellow, twelve volts. Pin 2 is brown, ground. Pin 3 is white, and pin 4 is green.

## 12. Speaker and RGB strip

For sound, a four-to-eight ohm speaker goes on J6. An RGB strip with common anode goes on J9. The strip shares twelve volts with the panel cable, and we don't know how much that can supply, so start with a small strip. The strip path has no reverse-polarity protection.

## 13. First test: the panel

First test is the panel. The board always boots with the relay released, so the panel should work as usual right away. Change the setpoint and check that the heater follows.

## 14. Home Assistant

Then Home Assistant. The board should show up with Sauna, Control via ESP, and Panel frame fresh. Turn on Control via ESP and set a low setpoint. Stay by the sauna the first time. If anything looks wrong, turn Control via ESP off, and the panel takes over.

## 15. Lid on

If it all works, snap the lid on and screw the case to the wall with the ears.

## 16. Done

Done. You now control the sauna from Home Assistant, and the panel still works as usual. Everything is open on GitHub, under frahlg, vita-sauna-re. You build at your own risk.

