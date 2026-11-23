#!/usr/bin/env python3
"""Self-test with SYNTHETIC data (not from the real sauna)."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
import decode


def make(payload):
    return bytes(payload) + bytes([sum(payload) & 0xFF])


def test_parse_esphome_line():
    line = "[12:00:01][D][uart_debug:114]: <<< 0A 0B 0C"
    assert decode.parse_line(line) == [0x0A, 0x0B, 0x0C]
    assert decode.parse_line("0xAA 0x01 0x02") == [0xAA, 1, 2]


def test_diff_and_checksum():
    idle = [make([0xAA, 0x01, 0x28, 0x1E]), make([0xAA, 0x01, 0x28, 0x1E])]
    plus = [make([0xAA, 0x01, 0x29, 0x1E])]
    d = decode.diff_frames(idle, plus)
    assert len(d) == 1 and d[0][2] == [2, 4], d  # temp byte and checksum changed
    res = decode.check_checksums(idle + plus)
    assert res[0][3].startswith("sum8") and res[0][0] == 1.0, res[0]


def test_files():
    with tempfile.TemporaryDirectory() as t:
        pa, pb = os.path.join(t, "a.log"), os.path.join(t, "b.log")
        open(pa, "w").write("[panel->box] AA 01 28 1E 9B\n")
        open(pb, "w").write("[panel->box] AA 01 29 1E 9C\n")
        assert decode.load_frames(pa) == [bytes([0xAA, 1, 0x28, 0x1E, 0x9B])]
        decode.main(["diff", pa, pb])
        decode.main(["check", pb])


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
