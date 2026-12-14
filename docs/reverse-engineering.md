# How the Vita 1 protocol was reverse-engineered

*The story of two evenings in November 2026, when the link between the panel and the control box of a Vita 1 infrared sauna gave up its protocol. It follows the repo, the saved captures and the project timeline. Anything that is a guess is marked as a guess.*

> **Safety.** The control box switches 230 V to the heaters. Everything below only touches the low-voltage control cable. Unplug the mains before you open or rewire anything, and leave the thermal cut-off, the NTC sensor connector and the 20 A fuse alone.

## 23 November: a temperature limit, and a cable with four wires

It started with the temperature. The Vita 1 panel stops at 65 °C, and on 23 November the temperature reading was fixed by moving the sensor slightly so it no longer hung down. The bigger question was whether the sauna could be controlled from outside the panel at all, for example from Home Assistant.

The control manual (`docs/refs/C6_manual.pdf`) describes the control box on the roof panel: mains inlet, heater outputs HT1–HT8, 12 V and 24 V outputs, an NTC sensor input, the panel connector and a resettable 20 A fuse. It says **nothing** about the connector pinout or the protocol. Similar generic sauna controllers (JCKZ-03) use 12 V plus two 5 V UART lines at 9600 baud, in ASCII ([Home Assistant community thread](https://community.home-assistant.io/t/integrating-supersauna-infraplus-sauna-or-other-jckz-03-controlled-sauna/1020432)). That was a hint, not evidence. The plan was to measure.

![Cables behind the sauna, labelled Control and Temp](photos/control-cable-connectors-temp-and-control.jpg)
*Behind the sauna: the 4-wire cable labelled "Control" with its white connector, and the "Temp" sensor cable.*

The panel connects to the control box through a cable labelled "Control". It has four wires and a white connector, probably JST XH 2.5 mm. Fredrik measured each wire with a multimeter:

| Colour | Measured | What it turned out to be |
|---|---|---|
| Brown | Ground | GND |
| Yellow | +12 V | Power for the panel |
| Green | 5 V, idle high | UART, box → panel (status). Direction is a strong guess |
| White | 5 V, idle high | UART, panel → box (commands). Direction is a strong guess |

![Close-up of the 4-pin connector with green, white, brown and yellow wires](photos/control-cable-4pin-connector-wire-colours.jpg)
*The 4-pin white connector on the Control cable, with the green, white, brown and yellow wires.*

Two wires sitting at 5 V when idle looked like two TTL UART lines, one in each direction, rather than RS485. So the cable was a serial link. What it said was still unknown.

![Caliper measuring a white connector](photos/caliper-measuring-connector.jpg)
*Measuring a connector with a caliper. The connector series and pitch were never confirmed; later designs still list them as unmeasured.*

## 24 November, about 18:13: a Raspberry Pi becomes a listener

To hear the traffic, a **Raspberry Pi 4** was set up with two of its hardware UARTs, `ttyAMA0` and `ttyAMA3`, one for each signal wire. The setup was **listen-only**: nothing would be sent to the bus.

![Raspberry Pi on a breadboard with jumper wires](photos/raspberry-pi-breadboard-uart-tap.jpg)
*The Raspberry Pi 4 and breadboard used to tap the two signal wires.*

![Raspberry Pi sitting on top of the heater control box](photos/raspberry-pi-tap-on-heater-control-box.jpg)
*The Pi on top of the heater control box, wired to the Control cable. The white connector at the bottom is the Control cable joint.*

The goal was to keep the original panel connected and not cut the cable. The repo's plan for this is a T/Y breakout made from matching 4-pin pigtails ([docs/05-hardvara.md](05-hardvara.md)). The repo does not record exactly which breakout was used, or how the 5 V signals were brought down to the Pi's 3.3 V inputs.

## 18:58: connected, and the frames appear

At 18:58 the Pi was connected and listening. Both lines turned out to speak **9600 baud, 8N1**, not inverted, in **6-byte frames**. There is no start or end byte. Instead, the last byte is the checksum:

```
byte6 = (byte1 + byte2 + byte3 + byte4 + byte5) & 0xFF
```

That held for every logged frame, and it is also how the frame boundaries are found in the continuous stream. Both lines repeat the same frame over and over until something changes.

The logger used for the session is [`tools/saunalog.py`](../tools/saunalog.py). It opens both UARTs read-only, syncs on frames with a valid checksum, and writes a timestamped line whenever a frame changes. The saved logs in [`captures/2026-11-24/`](../captures/2026-11-24/) start at 19:04, because they only record changes.

## 19:02: on/off

The first button gave the first answer. When the sauna was switched on, **white byte 3 went from `00` to `87`**, and **green byte 1 went from `00` to `A7`**. So byte 3 of the white line carries the on/off state, with `0x80` meaning on.

## 19:05: the setpoint, and hints from the green line

Stepping the temperature down showed that **white byte 1 is the setpoint in °C**, one degree per step, from `0x41` (65 °C) down to `0x19` (25 °C). The saved white-line log shows the last part of that descent:

```
19:04:11 1e 0f 87 08 00 bc   setpoint 30 °C, timer 15 min, on, lamp on
19:04:17 1d 0f 87 08 00 bb   29 °C
19:04:17 1c 0f 87 08 00 ba   28 °C
19:04:18 1b 0f 87 08 00 b9   27 °C
19:04:18 1a 0f 87 08 00 b8   26 °C
19:04:19 19 0f 87 08 00 b7   25 °C
```

The green line changed too:

- **Green byte 3** went from `1D` to `1C` (29 to 28 °C) as the cabin cooled. It is **probably** the measured temperature.
- **Green bit `0x20`** in byte 1 dropped when the setpoint fell below the room temperature. It is **probably** "heater on". In the log, `A7` means on, lamp on and heating, and `87` means on, lamp on and not heating.

The white line changed immediately on button presses, and the green line mirrored it. So white is most likely panel → box and green box → panel. That is a strong guess, not proven.

## 19:06: the lamp

Toggling the lamp changed the **low bits of white byte 3**: `0x87` with the lamp on, `0x80` with it off.

```
19:04:56 19 0f 80 08 00 b0   lamp off
19:05:02 19 0f 87 08 00 b7   lamp on
```

Whether those bits mean lamp on/off or a lamp level from 0 to 7 is still unknown.

## 19:07: the remote's colours are not on the bus

Changing LED colour and brightness with the remote control did **not** change any frame. The guess is that the light is controlled separately, through an IR or RF receiver.

## 19:09: the timer

**White byte 2 is the timer in minutes.** The log shows it stepping up one minute at a time:

```
19:08:18 19 0b 87 08 00 b3   timer 11 min
19:08:19 19 0d 87 08 00 b5   13 min
...
19:09:28 19 25 87 08 00 cd   37 min
19:09:30 19 28 87 08 00 d0   40 min
```

This is confirmed for 11–40 minutes. The upper limit was not tested; the manual says 5–90 minutes.

## 19:10: the radio is not on the bus either

The radio, like the LED colour and brightness and the Bluetooth music, does not appear in any frame.

## After the decoding: build in, don't cut

With the protocol understood, the next decision was how to use it. Instead of cutting cables or replacing the panel, the plan became an **inline pass-through board**: a small board that sits in the Control cable, listens to both lines, and can send commands to the box, while a relay keeps the original panel connected straight through whenever the board is unpowered or not in control. That idea became the three hardware variants in [hardware/](../hardware/): the M5Stack Dial adapter, the inline dongle and the ESP32-S3 controller. None of them has been built or tested yet.

## What is and isn't on the bus

| On the bus | Not seen on the bus |
|---|---|
| On/off | LED colour and brightness (remote control) |
| Setpoint, 25–65 °C | Radio |
| Timer in minutes | Bluetooth music |
| Lamp | |
| Heating state (probably, green bit `0x20`) | |
| Measured temperature (probably, green byte 3) | |

## Frame reference

**White line, panel → box.** Idle, sauna off: `41 0F 00 08 00 58`

| Byte | Meaning | Status |
|---|---|---|
| 1 | Setpoint °C | Confirmed, 25–65 °C |
| 2 | Timer, minutes | Confirmed 11–40 min |
| 3 | `0x80` = on; low bits = lamp | On/off and lamp confirmed; on/off vs level for the lamp unknown |
| 4 | Unknown | Constant `0x08` |
| 5 | Unknown | Constant `0x00` |
| 6 | Checksum | Confirmed |

**Green line, box → panel.** Idle: `00 00 1D 00 55 72`

| Byte | Meaning | Status |
|---|---|---|
| 1 | Mirrors white byte 3, plus `0x20` while heating | Heating bit is probable |
| 2 | Unknown | Constant `0x00` |
| 3 | Probably measured temperature °C | Guess |
| 4 | Unknown | Constant `0x00` |
| 5 | Unknown | Changed `0x55` → `0x54` during the test |
| 6 | Checksum | Confirmed |

`python3 tools/decode.py vita captures/2026-11-24/live-w.log` prints the frames with the fields decoded, and `tools/test_decode.py` checks the decoder against the real logs. Full details: [PROTOCOL.md](../PROTOCOL.md).

## Open questions

- White bytes 4 and 5, and green bytes 2, 4 and 5.
- Whether the lamp bits mean on/off or a level.
- The timer's upper limit, and what happens when the timer runs out.
- What the box does if the white line goes silent (failsafe?).
- Where the error codes Er1–Er4 show up.
- The connector series, pitch and gender.
- Sending commands has not been tried on the real sauna. See [`docs/04-injektion.md`](04-injektion.md).
