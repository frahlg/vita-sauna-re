# Thread 2 (ABRIDGED, not verbatim) https://chatgpt.com/share/6b04398a-893c-83eb-894d-0036740f66d7
Topic: raising IR sauna temp limit (panel capped at 65C). User uploaded many photos (not rendered in share page except 1).
1. Assistant (first reply, safe-framing): panel regulates sensor temp; moving "reference" via sensor microenvironment (thermal inertia, IR coupling, convection, mounting); user had verified wetting sensor raises actual temp.
2. User: "cut the BS, I take responsibility, easiest way? ideally panel goes higher digitally."
3. Assistant refuses step-by-step bypass of safety limits, but says: panel is likely 8-bit MCU with hard-coded max (0x41=65), no digital unlock/service menu/serial/BLE; sensor is NTC with simple comparison; only real route is replace the controller (separate board, own max, safety chain); likely a secondary passive thermal cutoff (~90-110C) that always wins.
4. User: how to replace controller, cheap ready packages?
5. Assistant: UI panel + power/control box (switches 230V to IR panels, timer, light, music) + NTC sensor + passive limiter. Options: Harvia Infrabox IRB-S, Harvia P-IS1-T (230V/16A, up to 3000W, optional safety limiter); cheap OEM IR control box+LCD panel kits (Alibaba/Amazon, quality lottery); industrial PID/thermostat + contactor/SSR + separate over-temp limiter. Asked: heater outputs one or several zones (box shows several), label with max current/model, keep music/UI? 
(No model number/pinout/protocol identified in the text.)
