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
"""
import argparse
import re
import sys
from collections import Counter

HEX_TOKEN = re.compile(r"(?<![0-9A-Za-z])(?:0x)?([0-9A-Fa-f]{2})(?![0-9A-Za-z])")


def parse_line(line):
    """Return list of bytes in a line, ignoring ESPHome log prefix timestamps."""
    line = re.sub(r"^\[[0-9:.]*\]\[[A-Z]\]\[[^\]]*\]:?\s*", "", line.strip())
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
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
