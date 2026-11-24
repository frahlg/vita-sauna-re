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


def test_vita_white_idle_and_fields():
    # idle frame from PROTOCOL.md, real capture 2026-11-24
    d = decode.decode_white(bytes.fromhex("410f00080058"))
    assert d["setpoint_c"] == 65 and d["timer_min"] == 15 and not d["sauna_on"]
    d = decode.decode_white(decode.parse_line("19:08:18 19 0b 87 08 00 b3"))
    assert d["setpoint_c"] == 25 and d["timer_min"] == 11 and d["sauna_on"] and d["light_bits"] == 7


def test_vita_green_and_checksum():
    d = decode.decode_green(bytes.fromhex("a7001c005417"))
    assert d["sauna_on"] and d["heating"] and d["actual_c_guess"] == 28
    assert not decode.decode_green(bytes.fromhex("87001c0054f7"))["heating"]
    try:
        decode.decode_green(bytes.fromhex("a7001c005418"))
        raise AssertionError("bad checksum accepted")
    except ValueError:
        pass


def test_vita_real_logs():
    base = os.path.join(os.path.dirname(__file__), "..", "captures", "2026-11-24")
    for name, dec in (("live-w.log", decode.decode_white), ("live-g.log", decode.decode_green)):
        p = os.path.join(base, name)
        if os.path.exists(p):
            frames = decode.load_frames(p)
            assert frames and all(decode.vita_checksum_ok(f) for f in frames), name
            for f in frames:
                dec(f)


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
