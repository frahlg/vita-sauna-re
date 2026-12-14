# Guide: sniff, wire and control a Vita 1 / Sparmax sauna with ESPHome

This guide is for owners of a Vita 1 infrared sauna (Sparmax) who want to see what their panel and control box say to each other, and eventually control the sauna from Home Assistant. It follows what was actually done and designed in this repo. The ready-made boards are **designed and simulated but not built or tested on a sauna yet**.

> ## ⚠️ Safety
>
> - The control box switches **230 V** to the heaters. Everything in this guide touches only the **low-voltage** 4-wire "Control" cable between the panel and the box.
> - **Unplug the mains** before you open anything or change wiring, and check with a multimeter that the cable is dead.
> - Never remove or bypass the thermal cut-off, the NTC sensor or the resettable 20 A fuse. Do not raise the 65 °C limit or the timer limit.
> - The UART lines are **5 V**. ESP32 and Raspberry Pi inputs are 3.3 V, so use a divider.
> - Before you share ground with the sauna, check that the box's logic GND is isolated from mains and protective earth (step 2).
> - **Start by listening only.** Don't transmit until you understand the traffic.
> - You do this at your own risk.

## 1. Know the cable

The panel connects to the control box with a 4-wire cable marked "Control", through a white 4-pin connector (probably JST XH, 2.5 mm). The wires measured on this sauna:

| Colour | Function |
|---|---|
| Brown | GND |
| Yellow | +12 V |
| Green | 5 V UART, box → panel (status) |
| White | 5 V UART, panel → box (commands) |

Check the colours on your own unit before you connect anything. Other production runs may differ.

## 2. Check isolation first

With the mains unplugged, measure resistance between the brown wire (logic GND) and protective earth. Then, carefully, measure AC voltage between them with the mains plugged in. If logic GND is not isolated from mains or earth, don't connect an ESP32 or Pi with a shared ground. Use an optocoupler or an isolated UART bridge instead. See [`docs/01-matning.md`](01-matning.md), step 5.

## 3. Tap the cable without cutting it

![Control cable connectors](photos/control-cable-connectors-temp-and-control.jpg)
*The Control cable and its white connector, next to the Temp sensor cable.*

Put a breakout between the box connector and the panel cable plug, so the panel stays connected and all four wires are brought out on a branch. The repo plans this as a T/Y cable made from matching 4-pin pigtails (female + male + branch), soldered and covered with heat-shrink ([docs/05-hardvara.md](05-hardvara.md)). The later dongle design uses the same idea: unplug the joint and put short pigtails between each cable end and the board.

Keep the wire colours the same in all branches, or label them.

## 4. Listen

![Raspberry Pi tap](photos/raspberry-pi-tap-on-heater-control-box.jpg)
*The Raspberry Pi 4 used as a listen-only sniffer, on top of the heater control box.*

Two options are in the repo.

**Raspberry Pi (as used to crack the protocol).** Connect each signal wire to a Pi UART RX through a divider, for example 10 kΩ in series and 2 × 10 kΩ to GND, which brings 5 V down to about 3.3 V. Share GND with the brown wire. Then run the read-only logger [`tools/saunalog.py`](../tools/saunalog.py). It opens the ports read-only (the device names are set in the script), syncs on valid 6-byte frames at 9600 8N1 and logs every change.

**ESP32 with ESPHome (receive only).** [`firmware/sniffer.yaml`](../firmware/sniffer.yaml) and [`firmware/sniffer-waveshare-s3.yaml`](../firmware/sniffer-waveshare-s3.yaml) have **no TX pins assigned**, so the device cannot transmit on the bus. They default to GPIO16 and GPIO17 as the two RX inputs at 9600 baud. See [`docs/03-esp32-sniffer.md`](03-esp32-sniffer.md) for wiring and level shifting, and [`firmware/baud-scan.md`](../firmware/baud-scan.md) if the baud rate doesn't match.

```bash
cp firmware/secrets.yaml.example firmware/secrets.yaml   # fill in your own Wi-Fi and keys
esphome run firmware/sniffer.yaml                        # first flash over USB
esphome logs firmware/sniffer.yaml | tee captures/esp32-$(date +%F).log
```

A logic analyser also works. [`docs/02-logikanalysator.md`](02-logikanalysator.md) describes the capture plan: separate recordings for idle, power on, TEMP+, TEMP−, TIME+, light and power off.

## 5. Decode

Press one button at a time and note the time and what the display shows. Then decode:

```bash
python3 tools/decode.py frames captures/<file>        # list frames
python3 tools/decode.py diff before after            # which bytes changed
python3 tools/decode.py check captures/<file>        # test checksum hypotheses
python3 tools/decode.py vita captures/2026-11-24/live-w.log
python3 tools/test_decode.py
```

What you should see on a Vita 1:

- 9600 8N1, 6-byte frames, checksum = sum of the first five bytes modulo 256.
- White line (panel → box): byte 1 = setpoint °C (25–65), byte 2 = timer in minutes, byte 3 = control bits (`0x80` on, `0x87` on with lamp).
- Green line (box → panel): byte 1 = status bits (`0x20` added while heating), byte 3 = probably the measured temperature.

Details and open questions are in [PROTOCOL.md](../PROTOCOL.md) and [reverse-engineering.md](reverse-engineering.md).

## 6. Control with ESPHome

Three custom boards were designed for control. All sit inline in the Control cable; see the [variant comparison](../hardware/README.md):

- **Controller board** (ESP32-S3): [`hardware/controller/`](../hardware/controller/), firmware [`firmware/sauna-controller.yaml`](../firmware/sauna-controller.yaml).
- **Dongle** (ESP32-C3): [`hardware/dongle/`](../hardware/dongle/), firmware [`firmware/sauna-dongle.yaml`](../firmware/sauna-dongle.yaml).
- **M5Stack Dial adapter**: [`hardware/adapter/`](../hardware/adapter/). The Dial sits in the cable; there is no Dial firmware in this repo.

See the [hardware guide](hardware.md) for details.

How the controller firmware behaves, according to its source:

- A bypass relay connects the panel straight to the box when the board is unpowered, in reset, or not in control. The panel then works exactly as it would without the board.
- The ESP takes over the white (command) line only when **all** of these are true: the switch "Styrning via ESP" (control via ESP) is on, fresh valid panel frames are arriving (less than 2 s old), and the relay feedback confirms the contact within 100 ms. If any of these fails, the relay releases and the panel is connected directly.
- The setpoint is clamped to 25–65 °C, the panel's own range. The timer is clamped to 5–60 min, because the upper limit on the bus has not been verified.
- A session watchdog drops the relay if the sauna has been on longer than the timer plus 5 minutes.
- In Home Assistant it exposes a climate entity "Bastu" (sauna), switches for sauna on, lamp and "Styrning via ESP", the timer, the measured temperature, "Bastu värmer" (heating), relay state, and the latest frames.

To flash:

```bash
cp firmware/secrets.yaml.example firmware/secrets.yaml   # your own values; secrets.yaml is git-ignored
esphome run firmware/sauna-controller.yaml
```

Use USB for programming only. Don't run the sauna from USB power.

The assembly video narrates the controller build step by step: [English](../media/video/assembly-en.mp4) ([subtitles](../media/video/assembly-en.srt)), [Swedish](../media/video/montering.mp4). In short: print the case, order the board at JLCPCB with the files in `jlcpcb/`, flash it, mount it in the case, unplug the mains, split the Control cable, check isolation, wire the panel end to J1 and the heater end to J2, then test the panel first and Home Assistant second while staying by the sauna.

**Note:** the assembly narration says to *cut* the Control cable. The dongle is designed to plug into the existing cable joint with pigtails instead. Either way, unplug the mains first.
