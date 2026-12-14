# How the Vita 1 protocol was reverse-engineered

This is the story of how the link between the panel and the control box of a Vita 1 IR sauna was decoded, in the order it happened (23–24 November 2026). It sticks to what the repo records. Where something was planned but the repo doesn't say it was done that way, the text says so.

> **Safety.** The control box on the roof panel switches 230 V to the heaters. Work only on the low-voltage panel cable, unplug the mains before you open or rewire anything, and leave the thermal cut-off, the NTC sensor connector and the 20 A fuse alone.

## 1. Starting point: what the manual and product page say

From the Sparmax product page, the Vita 1 is an infrared cabin with 6 carbon-fibre panels, 1300 W plus a 350 W heat lamp (1650 W max), running on 230 V / 10 A.

The control manual (`docs/refs/C6_manual.pdf`) describes the control box on the roof panel. It has the mains inlet, heater outputs HT1–HT8, 12 V and 24 V outputs, an NTC sensor input, the panel connector and a resettable 20 A fuse. The panel has TEMP ±, TIME ± (5–90 min), light, music and USB, and shows error codes Er1–Er4. **The manual says nothing about the connector pinout or the protocol.**

Photos of the installed box showed a white multi-pin JST connector with yellow, green and white wires, probably the panel cable, plus a 2-pin "Temp" (NTC) connector and heater outputs. A red loop glued to a wooden block in the ceiling is probably a thermal cut-off, but that is a guess.

The first guess about the protocol came from similar generic boxes. Some JCKZ-03 sauna controllers use 12 V plus two 5 V UART lines at 9600 baud, in ASCII ([Home Assistant community thread](https://community.home-assistant.io/t/integrating-supersauna-infraplus-sauna-or-other-jckz-03-controlled-sauna/1020432)). The plan was to measure rather than assume. The guess turned out to be half right: the baud rate and the two UART lines matched, but the frames are binary, not ASCII.

The plan had five phases, each with its own note:

| Phase | Goal | Note |
|---|---|---|
| 1 | Measure: identify every wire on the panel connector | [`docs/01-matning.md`](01-matning.md) |
| 2 | Passive capture with a logic analyser | [`docs/02-logikanalysator.md`](02-logikanalysator.md) |
| 3 | Decode frames, baud rate and checksum | [`../tools/decode.py`](../tools/decode.py), [`../PROTOCOL.md`](../PROTOCOL.md) |
| 3b | ESP32 sniffer (receive only) | [`docs/03-esp32-sniffer.md`](03-esp32-sniffer.md), [`docs/05-hardvara.md`](05-hardvara.md) |
| 4 | Send commands alongside the original panel | [`docs/04-injektion.md`](04-injektion.md) |

## 2. Identifying the cable and its wires (23 November)

The panel cable is labelled "Control". It has a 4-pin white connector, probably JST XH 2.5 mm. The repo doesn't record the exact connector series or gender as measured. The later dongle design still lists the connector type as unmeasured.

Each wire was measured with a multimeter against the others ([PROTOCOL.md](../PROTOCOL.md), [docs/05-hardvara.md](05-hardvara.md)):

| Colour | Measured | Interpretation |
|---|---|---|
| Brown | Ground | GND |
| Yellow | +12 V | Power for the panel |
| Green | 5 V, idle high | UART, box → panel (status) |
| White | 5 V, idle high | UART, panel → box (commands) |

Both signal wires sit at 5 V when idle, which points to TTL UART rather than RS485. The levels are confirmed. Which direction each wire carries was only settled later, from the traffic, and it is still marked as a strong guess rather than proven.

## 3. Tapping the cable without cutting it

The goal was to listen while the original panel stayed connected, without cutting the cable. The plan in the repo is a **T/Y breakout cable**: matching 4-pin connectors plug in between the box and the panel cable, and a branch lead brings the four wires out to the logger ([docs/05-hardvara.md](05-hardvara.md), [docs/01-matning.md](01-matning.md)). The repo doesn't record exactly which breakout was used for the capture.

The logger was a **Raspberry Pi 4**. Its hardware UARTs read the two signal wires:

- white line → Pi `ttyAMA3`
- green line → Pi `ttyAMA0`

The repo doesn't record how the 5 V signals were level-shifted to the Pi's 3.3 V inputs. If you repeat this, use a divider, as described in the [guide](guide-sniff-and-control.md).

## 4. Sniffing on the Pi (24 November, 18:58–19:10)

[`tools/saunalog.py`](../tools/saunalog.py) is the read-only logger that ran on the Pi. It opens both UARTs with `O_RDONLY`, so it can never write to the bus. It reads the byte stream, syncs on 6-byte frames whose checksum is valid, and writes a line with a timestamp whenever a frame changes:

```
19:04:17 1d 0f 87 08 00 bb
```

During the session, buttons were pressed on the panel: TEMP down, the lamp on and off, and TIME up. The resulting logs are in [`captures/2026-11-24/`](../captures/2026-11-24/): `live-w.log` for the white line and `live-g.log` for the green line.

## 5. Decoding, field by field

**Framing and baud rate.** Both lines carry a continuous stream of 6-byte frames at 9600 8N1. There are no start or stop markers.

**Checksum.** The last byte is the sum of the first five, modulo 256:

```
1E 0F 87 08 00 BC     0x1E+0x0F+0x87+0x08+0x00 = 0xBC  ✓
```

This held for every logged frame. Because the frames have no markers, the checksum is also how you find the frame boundaries in the stream. [`tools/decode.py check`](../tools/decode.py) tests checksum hypotheses (sum, XOR, two's complement, several CRC-8 variants).

**Direction.** The white line changes immediately when a button is pressed. The green line mirrors it. So white is most likely panel → box (commands and settings) and green is box → panel (status). This is a strong guess.

### White line: panel → box

Idle, sauna off: `41 0F 00 08 00 58`

| Byte | Meaning | Evidence |
|---|---|---|
| 1 | Setpoint in °C, 1 °C per step | Confirmed. `1E` → `19` is 30 → 25 °C as TEMP− was pressed. Minimum `0x19` = 25 °C, maximum `0x41` = 65 °C |
| 2 | Timer in minutes | Confirmed for 11–40 min (`0x0B`–`0x28`). The log shows it stepping up one minute at a time from 11 to 40. The upper limit was not tested (the manual says 5–90 min) |
| 3 | Control bits | Confirmed: `0x80` = sauna on. With the lamp on it is `0x87`, with the lamp off `0x80`. Whether bits 0–2 mean lamp on/off or a lamp level 0–7 is unknown |
| 4 | Unknown | Constant `0x08` throughout |
| 5 | Unknown | Constant `0x00` throughout |
| 6 | Checksum | Confirmed |

From the white-line log, stepping the setpoint down:

```
19:04:11 1e 0f 87 08 00 bc   setpoint 30 °C, timer 15 min, on, lamp on
19:04:17 1d 0f 87 08 00 bb   29 °C
19:04:17 1c 0f 87 08 00 ba   28 °C
19:04:18 1b 0f 87 08 00 b9   27 °C
19:04:18 1a 0f 87 08 00 b8   26 °C
19:04:19 19 0f 87 08 00 b7   25 °C
19:04:56 19 0f 80 08 00 b0   lamp off
19:05:02 19 0f 87 08 00 b7   lamp on
```

### Green line: box → panel

Idle: `00 00 1D 00 55 72`

| Byte | Meaning | Evidence |
|---|---|---|
| 1 | Mirrors white byte 3, plus `0x20` while the heating elements are on | Confirmed in the test: `A7` = on + lamp + heating, `87` = on + lamp, not heating (setpoint below actual), `80` = on, lamp off |
| 2 | Unknown | Constant `0x00` |
| 3 | Probably the measured temperature in °C | Guess: it went `0x1D` → `0x1C` (29 → 28 °C) as the cabin cooled |
| 4 | Unknown | Constant `0x00` |
| 5 | Unknown | Changed `0x55` → `0x54` during the test. Could be another temperature or sensor, a voltage or a counter |
| 6 | Checksum | Confirmed |

From the green-line log:

```
19:04:11 a7 00 1c 00 54 17   on, lamp on, heating
19:04:17 87 00 1c 00 54 f7   on, lamp on, not heating
19:04:56 80 00 1c 00 54 f0   on, lamp off
19:05:02 87 00 1c 00 54 f7   on, lamp on
```

`python3 tools/decode.py vita captures/2026-11-24/live-w.log` prints these frames with the fields decoded. `tools/test_decode.py` checks the decoder against the real logs.

## 6. What is and isn't on the bus

**On the bus:** on/off, setpoint 25–65 °C, timer in minutes, lamp on/off, the heating state, and probably the measured temperature.

**Not on the bus:** LED colour and brightness (set with the remote control), radio and Bluetooth music don't appear in any frame. The guess is that they are controlled separately, through an IR/RF receiver and an audio module. That is why the controller board adds its own RGB strip output, IR receiver and audio amplifier instead of trying to drive the original light ([hardware guide](hardware.md)).

## 7. Still open

- White bytes 4 and 5, and green bytes 2, 4 and 5.
- Whether the lamp bits mean on/off or a level.
- The timer's upper limit, and what happens when the timer runs out.
- What the box does if the white line goes silent (failsafe?).
- Where the error codes Er1–Er4 show up.
- Sending commands (injection) has not been started on the real sauna. See [`docs/04-injektion.md`](04-injektion.md).
