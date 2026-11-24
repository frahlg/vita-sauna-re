#!/usr/bin/env python3
"""Decode/diff UART captures for the Vita sauna reverse engineering.

Inputs (auto-detected):
  * ESPHome log lines containing hex bytes, e.g. "[12:00:00][D][uart_debug:114]: <<< 0A 0B 0C"
    or "[panel->box] 0A 0B"  -> one frame per line
  * sigrok-cli UART CSV / plain text: one frame per line, hex or "0x0A" tokens
  * Plain files with one hex frame per line

Commands:
  frames FILE              print frames
  diff A B                 compare unique frames of A and B, highlight changing bytes
  check FILE [-n N]        test checksum hypotheses on the frames of FILE
  vita FILE [--line w|g]   decode Vita 1 frames (see PROTOCOL.md); line auto-detected from file name
"""
import argparse
import re
import sys
from collections import Counter

HEX_TOKEN = re.compile(r"(?<![0-9A-Za-z])(?:0x)?([0-9A-Fa-f]{2})(?![0-9A-Za-z])")


def parse_line(line):
    """Return list of bytes in a line, ignoring ESPHome log prefix timestamps."""
    line = re.sub(r"^\[[0-9:.]*\]\[[A-Z]\]\[[^\]]*\]:?\s*", "", line.strip())
    line = re.sub(r"^\d{1,2}:\d{2}(:\d{2}(\.\d+)?)?\s+", "", line)  # saunalog.py "HH:MM:SS" prefix
    line = re.sub(r"^\[[^\]]*\]\s*", "", line)
    line = re.sub(r"^(<<<|>>>)\s*", "", line)
    return [int(m.group(1), 16) for m in HEX_TOKEN.finditer(line)]


def load_frames(path):
    frames = []
    with open(path, errors="replace") as f:
        for line in f:
            b = parse_line(line)
            if b:
                frames.append(bytes(b))
    return frames


def fmt(frame):
    return " ".join(f"{b:02X}" for b in frame)


def crc8(data, poly, init=0x00, refin=False, refout=False, xorout=0x00):
    crc = init
    for byte in data:
        if refin:
            byte = int(f"{byte:08b}"[::-1], 2)
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ poly) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    if refout:
        crc = int(f"{crc:08b}"[::-1], 2)
    return crc ^ xorout


# (name, function over payload bytes) - the checksum byte is assumed to be the last byte of the frame
HYPOTHESES = {
    "sum8": lambda d: sum(d) & 0xFF,
    "sum8_neg": lambda d: (-sum(d)) & 0xFF,
    "sum8_inv": lambda d: (~sum(d)) & 0xFF,
    "xor": lambda d: __import__("functools").reduce(lambda a, b: a ^ b, d, 0),
    "crc8_07": lambda d: crc8(d, 0x07),
    "crc8_31_maxim": lambda d: crc8(d, 0x31, 0x00, True, True),
    "crc8_1d": lambda d: crc8(d, 0x1D, 0xFF),
    "crc8_9b": lambda d: crc8(d, 0x9B),
    "crc8_d5": lambda d: crc8(d, 0xD5),
}


def check_checksums(frames):
    """For each hypothesis x start offset, count frames where it matches the last byte."""
    frames = [f for f in frames if len(f) >= 3]
    results = []
    for name, fn in HYPOTHESES.items():
        for start in range(0, 4):
            ok = sum(1 for f in frames if len(f) > start + 1 and fn(f[start:-1]) == f[-1])
            if frames:
                results.append((ok / len(frames), ok, len(frames), name, start))
    results.sort(reverse=True)
    return results


# --- Vita 1 protocol (PROTOCOL.md, 2026-11-24). Fields marked guess=True are not confirmed. ---
def vita_checksum_ok(fr):
    return len(fr) == 6 and (sum(fr[:5]) & 0xFF) == fr[5]


def decode_white(fr):
    """White line, panel -> box (command). Direction itself is a strong guess."""
    if not vita_checksum_ok(fr):
        raise ValueError("bad frame/checksum: " + fmt(fr))
    ctrl = fr[2]
    return {
        "setpoint_c": fr[0],               # confirmed, 25..65
        "timer_min": fr[1],                # confirmed 11..40
        "sauna_on": bool(ctrl & 0x80),     # confirmed
        "light_bits": ctrl & 0x07,         # confirmed 7=on 0=off; on/off vs level 0-7 unknown
        "ctrl_unknown_bits": ctrl & 0x78,  # never seen set
        "b4_unknown": fr[3],               # constant 0x08
        "b5_unknown": fr[4],               # constant 0x00
    }


def decode_green(fr):
    """Green line, box -> panel (status)."""
    if not vita_checksum_ok(fr):
        raise ValueError("bad frame/checksum: " + fmt(fr))
    st = fr[0]
    return {
        "sauna_on": bool(st & 0x80),          # mirrors white byte 3
        "heating": bool(st & 0x20),           # confirmed in test: heater element on
        "light_bits": st & 0x07,
        "actual_c_guess": fr[2],              # GUESS: actual temperature degC
        "b2_unknown": fr[1],
        "b4_unknown": fr[3],
        "b5_unknown": fr[4],                  # 0x55 -> 0x54 seen, unknown
    }


def detect_line(path):
    name = path.rsplit("/", 1)[-1].lower()
    if "-w" in name or "white" in name or "vit" in name:
        return "w"
    if "-g" in name or "green" in name or "gron" in name:
        return "g"
    return None


def cmd_vita(a):
    line = a.line or detect_line(a.file)
    if line not in ("w", "g"):
        sys.exit("cannot detect line from file name; use --line w|g")
    dec = decode_white if line == "w" else decode_green
    with open(a.file, errors="replace") as f:
        for raw in f:
            fr = bytes(parse_line(raw))
            if not fr:
                continue
            ts = raw.split()[0] if re.match(r"^\d{1,2}:\d{2}", raw) else ""
            try:
                d = dec(fr)
            except ValueError as e:
                print(ts, "!", e)
                continue
            print(ts, fmt(fr), " ".join(f"{k}={v}" for k, v in d.items()))


def cmd_frames(a):
    for fr in load_frames(a.file):
        print(fmt(fr))


def diff_frames(fa, fb):
    """Return list of (frame_a, frame_b, changed_positions) pairing same-length frames."""
    ua = list(dict.fromkeys(fa))
    ub = list(dict.fromkeys(fb))
    out = []
    for x in ub:
        if x in ua:
            continue
        same_len = [y for y in ua if len(y) == len(x)]
        if not same_len:
            out.append((None, x, []))
            continue
        best = min(same_len, key=lambda y: sum(p != q for p, q in zip(x, y)))
        out.append((best, x, [i for i, (p, q) in enumerate(zip(best, x)) if p != q]))
    return out


def cmd_diff(a):
    for before, after, pos in diff_frames(load_frames(a.a), load_frames(a.b)):
        if before is None:
            print("NY RAM (ingen jämförbar):", fmt(after))
            continue
        marked = " ".join(f"[{b:02X}]" if i in pos else f"{b:02X}" for i, b in enumerate(after))
        print("före: ", fmt(before))
        print("efter:", marked, " ändrade positioner:", pos)
        print()


def cmd_check(a):
    frames = load_frames(a.file)
    print(f"{len(frames)} ramar; längdfördelning: {dict(Counter(len(f) for f in frames))}")
    for frac, ok, n, name, start in check_checksums(frames)[: a.n]:
        print(f"{name:14s} start={start} träff {ok}/{n} ({frac:.0%})")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("frames"); s.add_argument("file"); s.set_defaults(fn=cmd_frames)
    s = sub.add_parser("diff"); s.add_argument("a"); s.add_argument("b"); s.set_defaults(fn=cmd_diff)
    s = sub.add_parser("check"); s.add_argument("file"); s.add_argument("-n", type=int, default=5); s.set_defaults(fn=cmd_check)
    s = sub.add_parser("vita"); s.add_argument("file"); s.add_argument("--line", choices=["w", "g"]); s.set_defaults(fn=cmd_vita)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
