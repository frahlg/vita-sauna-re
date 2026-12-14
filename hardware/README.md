# Hardware variants

Three boards were designed to control the Vita 1 from Home Assistant through ESPHome. All three sit in the low-voltage 4-wire "Control" cable between the panel and the heater control box, and all three are meant to leave the original panel working. **None of them has been built, ordered or tested on a sauna.**

| | [M5Stack Dial adapter](adapter/) | [Inline dongle](dongle/) | [ESP32-S3 controller](controller/) |
|---|---|---|---|
| Folder | `hardware/adapter/` | `hardware/dongle/` | `hardware/controller/` |
| Brain | M5Stack Dial v1.1 (ESP32-S3) on its own, plugged into the adapter | ESP32-C3-MINI-1 on the board | ESP32-S3-WROOM-1 on the board |
| How it sits in the cable | Inline, screw terminals on both sides | Inline, plugs into the cable joint with short pigtails | Inline, screw terminals on both sides |
| Pass-through when not controlling | No bypass relay in the design: the white command line is broken and routed through the Dial | Bypass relay: panel connected straight through when unpowered, in reset or not in control | Bypass relay: panel connected straight through when unpowered, in reset or not in control |
| Extras | Dial screen and knob as the local control | Smallest board, 50 × 34 mm | RGB strip output, audio amplifier, IR receiver, IR transmitter option, Grove |
| Firmware | No Dial firmware in this repo | [`firmware/sauna-dongle.yaml`](../firmware/sauna-dongle.yaml) | [`firmware/sauna-controller.yaml`](../firmware/sauna-controller.yaml) |
| Case | [adapter/case/](adapter/case/) | [dongle/case/](dongle/case/) | [controller/case/](controller/case/) |
| Status | Designed, ERC/DRC clean; not built or tested | Designed, simulated, ERC/DRC clean; not built or tested | Designed, simulated, ERC/DRC clean; not built or tested |

**Which one?**
- Pick the **Dial adapter** if you have an M5Stack Dial and want its screen and knob as the control in the cable.
- Pick the **dongle** if you want the smallest board, plugged into the existing cable joint without tools.
- Pick the **controller** if you also want lighting (RGB strip), sound, or an IR receiver on the same board.

Each variant's README describes what it is, when to pick it, its status, files, ordering, case and firmware.

Photos from the reverse engineering are in [docs/photos/](../docs/photos/), and the story is in [docs/reverse-engineering.md](../docs/reverse-engineering.md).
