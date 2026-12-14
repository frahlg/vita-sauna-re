# Hardware: boards and cases

Three boards were designed for the Vita 1 control cable. The overview and comparison are in [hardware/README.md](../hardware/README.md). All are KiCad projects made for JLCPCB assembly, with ngspice simulation and netlist checks. **None has been built, ordered or tested on a sauna.** The cases are meant to be printed on your own FDM printer, and none has been test-printed.

| Board | MCU | Role | Status |
|---|---|---|---|
| [Controller](../hardware/controller/) | ESP32-S3 | Inline controller with bypass relay, RGB strip, audio, IR receiver | Variant C |
| [Dongle](../hardware/dongle/) | ESP32-C3 | Small inline pass-through dongle with bypass relay | Variant B |
| [Adapter](../hardware/adapter/) | M5Stack Dial | Adapter for an M5Stack Dial between panel and box | Variant A |

The dongle and the controller follow the same idea:

- They sit **inline** in the 4-wire Control cable. 12 V, GND and the green status line pass straight through, and the ESP only listens to the green line.
- The **white command line** is broken by a relay (K1, Omron G6K-2F-Y, changeover). At rest, meaning unpowered, in reset or crashed, the relay's normally-closed contact connects the panel straight to the box. The ESP's transmitter reaches the box only through the normally-open contact, and only when the relay is energised.
- The board is powered from the cable's 12 V.
- The box keeps its thermal cut-off, timer and 65 °C limit.

## Controller board (ESP32-S3)

![Controller board, isometric](../hardware/controller/renders/board-iso-front.png)
*Controller board. J1 PANEL (left) connects to the panel cable, J2 (right) to the heater control box. Render.*

Details are in [hardware/controller/README.md](../hardware/controller/README.md). In short:

- **Bus:** panel white → ESP RX (GPIO18, through a divider). ESP TX (GPIO17) → 5 V buffer 74AHCT1G125 → K1 → box white. Green → ESP RX (GPIO8), listen only. GPIO4 drives the relay, and GPIO7 reads relay feedback.
- **Power:** 12 V → PTC fuse → reverse-polarity protection → TVS → buck to 5 V → LDO to 3.3 V.
- **Extras:** a MAX98357A I2S amplifier for a 4–8 Ω speaker (J6), a 12 V common-anode RGB strip output (J9, 3 A PTC), an IR receiver (38 kHz) for learning the original remote's codes, an IR transmitter as an unpopulated option, USB-C and a Grove I2C connector.
- **Known limits, from the design notes:** there is no external hardware watchdog. How much current the cable's 12 V can supply is unknown, which matters for the RGB strip and audio. The RGB path has no reverse-polarity protection. Whether the panel's white output is push-pull or open-collector has not been measured.
- Firmware: [`firmware/sauna-controller.yaml`](../firmware/sauna-controller.yaml) (ESPHome draft, compiles, not tested on hardware).

### Controller case

![Controller in its case](../hardware/controller/renders/case-with-board.png)
*Controller board in the bottom half of its case, with the lid left off. Render.*

![Controller case, closed](../hardware/controller/renders/case-assembly-front.png)
*Closed controller case with mounting ears and openings for the terminals. Render.*

The two-part case is generated with CadQuery ([hardware/controller/case/](../hardware/controller/case/)). The bottom measures 90.4 × 66.4 × 23.6 mm, or 112.4 mm with the mounting ears. The lid has a hole over the IR receiver and a thin wall over the ESP32 antenna. It is fixed with 4 × M2 screws and nuts. Print the bottom open side up and the lid outside down, with no supports. The fit is unverified.

## Dongle (ESP32-C3)

![Dongle board, isometric](../hardware/dongle/renders/board-iso-front.png)
*Dongle board, 50 × 34 mm, with JST VH pin headers on both ends. Render.*

![Dongle in its case](../hardware/dongle/renders/case-with-board.png)
*Dongle board in the bottom half of its case. The pin headers stick out through windows in the end walls. Render.*

Details are in [hardware/dongle/README.md](../hardware/dongle/README.md). In short:

- It is meant to plug into the existing cable joint **without tools**: pull the joint apart and put a short pigtail between each cable end and the board. The connector type of that joint has **not been measured**. The board defaults to JST VH 3.96 mm headers, which is an assumption, and other connector variants can be selected in the schematic.
- Both sides use identical headers with the same pin order: 1 yellow (12 V), 2 brown (GND), 3 white, 4 green.
- It reads both UART lines and, when enabled, sends its own frames to the box through a 5 V buffer. The bypass relay keeps the panel connected when the dongle is not in control.
- The relay is rated to +70 °C at most, so mount the dongle outside the sauna cabin.
- The dongle is designed for the sauna's 12 V supply, with a maximum of 18 V continuous. Measure the idle voltage of the 12 V line before connecting.
- Up to step 9 of the design, the relay's NC and NO contacts were swapped. This was found in review and corrected in step 10 against the Omron datasheet ([reviews/k1-verify.md](../hardware/dongle/reviews/k1-verify.md)).
- Firmware: [`firmware/sauna-dongle.yaml`](../firmware/sauna-dongle.yaml) (ESPHome draft, compiles, not tested on hardware).

### Dongle case

![Dongle case with connectors plugged in](../hardware/dongle/renders/case-mated.png)
*Dongle case closed, with the connector housings plugged in at both ends. Render.*

The case measures 54.6 × 38.4 × 19.2 mm, or 66.6 mm long with the pin covers ([hardware/dongle/case/](../hardware/dongle/case/)). It has not been test-printed.

## Adapter for M5Stack Dial (variant A)

![M5Stack Dial adapter board](../hardware/adapter/renders/board-iso-front.png)
*Adapter board for an M5Stack Dial, underside view with the screw terminals. Render.*

This 70 × 50 mm board puts an M5Stack Dial between the panel and the box ([hardware/adapter/](../hardware/adapter/)). Unlike the dongle and the controller, it has no bypass relay: the white command line is broken and routed through the Dial. Pick it if you have a Dial and want its screen and knob as the control in the cable. See [hardware/adapter/README.md](../hardware/adapter/README.md).

## Ordering

Each board folder has `jlcpcb/` (Gerber zip, BOM, CPL), `BOM.md` and `ORDER.md`. The prices there are JLCPCB list and live component prices from 25 November 2026. Nothing has been ordered.
