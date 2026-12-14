# Vita 1 sauna: reverse engineering and ESPHome control

This repo documents how the control link in a **Vita 1 infrared sauna** (sold by Sparmax, SKU 380025, left-hand version) was reverse-engineered, and the hardware designed to control it from **Home Assistant via ESPHome** while the original panel keeps working.

> **Safety: read this first.** The sauna is a 230 V appliance. Everything here only touches the low-voltage control cable between the panel and the control box. The original control box keeps switching the 230 V heaters and keeps its own timer and temperature regulation. The thermal cut-off and the resettable 20 A fuse stay in place, untouched, and the original 65 °C limit and timer limit are never bypassed. Unplug the mains before you change any wiring. **You do this at your own risk.**
>
> **Status:** the protocol was decoded from a real, listen-only capture on the sauna. The circuit boards, firmware and cases are designed, simulated and checked in KiCad, but **none of them has been built or tested on a sauna yet**. Nothing has been ordered.

![Controller board](hardware/controller/renders/board-iso-front.png)
*The ESP32-S3 controller board. It sits inline between the panel (J1, left) and the heater control box (J2, right). Render; not built yet.*

## What was found

The panel and the control box talk over the 4-wire "Control" cable:

| Wire | Function | Status |
|---|---|---|
| Brown | GND | Measured with a multimeter |
| Yellow | +12 V | Measured with a multimeter |
| White | 5 V UART, panel → box (commands) | Level measured; direction is a strong guess |
| Green | 5 V UART, box → panel (status) | Level measured; direction is a strong guess |

- **9600 baud, 8N1**, not inverted. Both lines send **6-byte frames** over and over, repeating the same frame until something changes.
- There is no start or end byte. Frames are found by the checksum: `byte6 = (byte1 + byte2 + byte3 + byte4 + byte5) & 0xFF`. It held for every logged frame.
- The white line carries the setpoint (25–65 °C), the timer in minutes, on/off and the lamp.
- The green line carries the status (on, lamp, heating) and what is probably the measured temperature.
- LED colour and brightness, radio and Bluetooth music do **not** appear on the bus.

Full details: [PROTOCOL.md](PROTOCOL.md).

## Guides

| Guide | Contents |
|---|---|
| [How the protocol was reverse-engineered](docs/reverse-engineering.md) | Step by step: identifying the cable, measuring the wires, sniffing on a Raspberry Pi, decoding the frames field by field, and what is and isn't on the bus |
| [Sniff, wire and control a Vita 1 with ESPHome](docs/guide-sniff-and-control.md) | For owners of this sauna model: how to tap the cable without cutting it, listen safely, decode, and use the ESPHome configs |
| [Hardware: boards and cases](docs/hardware.md) | The controller board, the dongle, the earlier M5Stack Dial adapter, and their 3D-printed cases |

## Repository layout

- [`PROTOCOL.md`](PROTOCOL.md): the decoded protocol, byte by byte, with what is confirmed and what is a guess.
- [`docs/`](docs/): the original step-by-step notes (in Swedish) for measuring, logic-analyser capture, the ESP32 sniffer, injection and the shopping list. [`docs/refs/`](docs/refs/) holds the C6 control manual and notes.
- [`captures/2026-11-24/`](captures/2026-11-24/): the listen-only logs from the Raspberry Pi session that cracked the protocol.
- [`tools/`](tools/): `decode.py` (frame splitting, diff, checksum guessing, `vita` field decoding), `test_decode.py`, and `saunalog.py`, the read-only logger used on the Pi.
- [`firmware/`](firmware/): ESPHome configs. `sniffer.yaml` and `sniffer-waveshare-s3.yaml` are receive-only sniffers. `sauna-controller.yaml` and `sauna-dongle.yaml` are drafts for the custom boards. `secrets.yaml.example` holds placeholders only.
- [`hardware/controller/`](hardware/controller/): ESP32-S3 controller board with a bypass relay, RGB strip output, audio amplifier and IR receiver (KiCad, simulation, JLCPCB files, case).
- [`hardware/dongle/`](hardware/dongle/): small ESP32-C3 pass-through dongle (KiCad, simulation, JLCPCB files, case).
- [`hardware/adapter/`](hardware/adapter/): earlier adapter board for an M5Stack Dial, superseded by the controller.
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

MIT. See [LICENSE](LICENSE). This covers the code, docs and hardware files. Building and using it is at your own risk.
