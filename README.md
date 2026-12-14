# Vita 1 sauna: reverse engineering and ESPHome control

This repo documents how the control link in a **Vita 1 infrared sauna** (sold by Sparmax, SKU 380025, left-hand version) was reverse-engineered, and three hardware variants designed to control it from **Home Assistant via ESPHome** while the original panel keeps working.

> **Safety: read this first.** The sauna is a 230 V appliance. Everything here only touches the low-voltage control cable between the panel and the control box. The original control box keeps switching the 230 V heaters and keeps its own timer and temperature regulation. The thermal cut-off and the resettable 20 A fuse stay in place, untouched, and the original 65 °C limit and timer limit are never bypassed. Unplug the mains before you change any wiring. **You do this at your own risk.**
>
> **Status:** the protocol was decoded from a real, listen-only capture on the sauna. The circuit boards, firmware and cases are designed, simulated and checked in KiCad, but **none of them has been built or tested on a sauna yet**. Nothing has been ordered.

![The Control cable and its connector behind the sauna](docs/photos/control-cable-connectors-temp-and-control.jpg)
*The 4-wire "Control" cable between the panel and the heater control box, and the "Temp" sensor cable.*

## Hardware variants

Three boards were designed. All sit inline in the Control cable. Details and a longer comparison: [hardware/README.md](hardware/README.md).

| | A: [M5Stack Dial adapter](hardware/adapter/) | B: [Inline dongle](hardware/dongle/) | C: [ESP32-S3 controller](hardware/controller/) |
|---|---|---|---|
| Brain | M5Stack Dial v1.1, plugged into the adapter | ESP32-C3 on the board | ESP32-S3 on the board |
| Connection | Inline, screw terminals | Inline, plugs into the cable joint with pigtails | Inline, screw terminals |
| Panel pass-through when not controlling | No bypass relay; the command line goes through the Dial | Bypass relay | Bypass relay |
| Extras | Dial screen and knob | Smallest board (50 × 34 mm) | RGB strip, audio amplifier, IR receiver |
| Firmware | None in this repo | [`firmware/sauna-dongle.yaml`](firmware/sauna-dongle.yaml) | [`firmware/sauna-controller.yaml`](firmware/sauna-controller.yaml) |
| Status | Not built or tested | Not built or tested | Not built or tested |

| | A: Dial adapter | B: Dongle | C: Controller |
|---|---|---|---|
| Board | ![Dial adapter](hardware/adapter/renders/board-iso-front.png) | ![Dongle](hardware/dongle/renders/board-iso-front.png) | ![Controller](hardware/controller/renders/board-iso-front.png) |

- **A** if you have an M5Stack Dial and want its screen and knob as the control in the cable.
- **B** if you want the smallest board, plugged into the existing cable joint.
- **C** if you also want lighting, sound or IR on the same board.

## The reverse-engineering story, in short

On **23 November 2026** the temperature reading was fixed by moving the sensor, and Fredrik measured the 4-pin Control cable: brown is GND, yellow is +12 V, and green and white both sit at 5 V when idle, so they are two UART lines.

On **24 November**, around 18:13, a Raspberry Pi 4 was set up with two UARTs as a listen-only sniffer. At 18:58 it was connected: both lines run at 9600 8N1 with 6-byte frames, and the last byte is the sum of the first five. Over the next twelve minutes, pressing buttons on the panel gave away the rest:

| Time | Found |
|---|---|
| 19:02 | On/off: white byte 3 went `00` → `87`, green byte 1 went `00` → `A7` |
| 19:05 | Setpoint: white byte 1 = °C, from `0x41` (65) down to `0x19` (25). Green byte 3 is probably the actual temperature, green bit `0x20` probably heater on |
| 19:06 | Lamp: low bits of white byte 3 |
| 19:07 | The remote's LED colour and brightness are **not** on the bus |
| 19:09 | Timer: white byte 2 = minutes |
| 19:10 | Radio is **not** on the bus |

After that came the decision to build an inline pass-through board instead of cutting cables. The full story, with photos: [docs/reverse-engineering.md](docs/reverse-engineering.md).

## What was found

| Wire | Function | Status |
|---|---|---|
| Brown | GND | Measured with a multimeter |
| Yellow | +12 V | Measured with a multimeter |
| White | 5 V UART, panel → box (commands) | Level measured; direction is a strong guess |
| Green | 5 V UART, box → panel (status) | Level measured; direction is a strong guess |

- **9600 baud, 8N1**, not inverted. Both lines send **6-byte frames** over and over, repeating the same frame until something changes.
- There is no start or end byte. Frames are found by the checksum: `byte6 = (byte1 + byte2 + byte3 + byte4 + byte5) & 0xFF`.
- The white line carries the setpoint (25–65 °C), the timer in minutes, on/off and the lamp.
- The green line carries the status (on, lamp, heating) and what is probably the measured temperature.
- LED colour and brightness, radio and Bluetooth music do **not** appear on the bus.

Full details: [PROTOCOL.md](PROTOCOL.md).

## Guides

| Guide | Contents |
|---|---|
| [How the protocol was reverse-engineered](docs/reverse-engineering.md) | The story, step by step, with photos: the cable, the Pi tap, the decoding evening, and what is and isn't on the bus |
| [Sniff, wire and control a Vita 1 with ESPHome](docs/guide-sniff-and-control.md) | For owners of this sauna model: how to tap the cable without cutting it, listen safely, decode, and use the ESPHome configs |
| [Hardware variants](hardware/README.md) | Comparison of the three variants, linking to each variant's README |
| [Hardware: boards and cases](docs/hardware.md) | The three boards and their 3D-printed cases, with renders |

## Repository layout

- [`PROTOCOL.md`](PROTOCOL.md): the decoded protocol, byte by byte, with what is confirmed and what is a guess.
- [`docs/`](docs/): the story, the guides, and the original step-by-step notes (in Swedish) for measuring, logic-analyser capture, the ESP32 sniffer, injection and the shopping list. [`docs/photos/`](docs/photos/) holds photos from the project. [`docs/refs/`](docs/refs/) holds the C6 control manual and notes.
- [`captures/2026-11-24/`](captures/2026-11-24/): the listen-only logs from the Raspberry Pi session that cracked the protocol.
- [`tools/`](tools/): `decode.py` (frame splitting, diff, checksum guessing, `vita` field decoding), `test_decode.py`, and `saunalog.py`, the read-only logger used on the Pi.
- [`firmware/`](firmware/): ESPHome configs. `sniffer.yaml` and `sniffer-waveshare-s3.yaml` are receive-only sniffers. `sauna-dongle.yaml` and `sauna-controller.yaml` are drafts for the dongle and the controller. `secrets.yaml.example` holds placeholders only.
- [`hardware/`](hardware/README.md): the three variants, `adapter/`, `dongle/` and `controller/`.
- [`media/`](media/): assembly and promo videos (Swedish and English) for the controller board.

## Safety principles used throughout

1. The original box keeps the 230 V switching, heater relays, timer and temperature regulation. Nothing in the high-voltage part is replaced.
2. The thermal cut-off and the resettable 20 A fuse stay untouched. Raising the 65 °C cap or the timer limit is not a goal.
3. The ESP32 connects only to the low-voltage bus between panel and box, never to mains. Unplug the mains for any wiring change.
4. Measure logic levels first and never assume 3.3 V. The UART lines here are 5 V, so they go through dividers.
5. Check that the box's logic GND is isolated from mains and protective earth before sharing ground.
6. Start by listening only (RX, no TX). Transmit only once the protocol is known.
7. Software never replaces a safety device.

## License

MIT. See [LICENSE](LICENSE). Building and using it is at your own risk.
