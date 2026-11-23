# Thread 1 (ABRIDGED, not verbatim) https://chatgpt.com/share/6b043960-6f64-83eb-b92b-a05c09eeef03
Title: Planera fjärrstyrning av bastu (Sun Aug 30)
User: wants remote start of Vita 1 IR sauna (sparmax.se vita-1-sauna-vanster-1-person); it starts from zero on power-up.
Assistant: possible, but must remote-control the panel + program a start sequence; a smart plug alone is not enough.
- Vita 1: 230V, 10A, max ~1650W, touch panel with Power/Temp/Time buttons, timer 5-90 min; control box on top with panel connector, temp sensor, 12/24V, separate heater outputs. Manual says unplug after use.
- Standard IEC/EN 60335-2-53: need door sensor interlock + local arming before remote start.
- Plan: (1) Shelly Plug S Gen3 outside sauna for hard cut-off, power metering (12A rating vs ~7.2A), confirmation heaters started. (2) Emulate panel button sequence with small controller: plug on, wait 2-3s, Power, hold Time+ to ~45 min, Temp+, verify 1300-1650W. Contact buttons -> potential-free relays; capacitive -> emulate touch on PCB or sniff panel-to-box comms. ESP32 w/ isolated outputs; Shelly Plus Uni maybe. (3) Safety: local arming, door closed, separate temp sensor stop >65C, hard max runtime 45-60 min, after power loss off+disarmed, abort + alert if expected power doesn't appear; leave original sensor/relays/timer intact.
- Next: unplug and send photos: panel (off and on), control box + label, panel connector/cable.
User: wants ESP32 control of the panel.
Assistant: ESP32-C3/S3 panel emulator; original box keeps handling 230V/regulation/timer. Emulate Power, Time+, Temp+. Wired door contact, local arm button, DS18B20, Shelly plug for power feedback/e-stop. Panel types: plain buttons -> reed relays across buttons; capacitive -> reed relay adding small capacitance to panel ground; serial bus -> sniff and replay key packets (logic analyzer). Never GPIO direct. Local state machine + watchdog, off/disarmed after reboot; Home Assistant only UI. Asked for photos (panel, box labels, connector close-up, PCB front/back, video of sequence) and whether user runs Home Assistant.
(No controller model, pinout or protocol concluded yet.)
