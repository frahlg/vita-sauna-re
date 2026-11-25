#!/usr/bin/env python3
"""Self-test of the white-line frame parser in firmware/sauna-dongle.yaml (SYNTHETIC data).

Mirrors the C++ lambda `parse` + `valid_w` in the 10 ms interval of sauna-dongle.yaml.
If you change one, change the other. Run: python3 tools/test_dongle_frame_sync.py

Checks:
 1. Reproduces the reviewer's 48 false checksum hits (frame x rotation, 36 distinct frames) out of
    6 888 realistic frames (sp 25..65, timer 5..60, byte3 00/80/87); the OLD parser (checksum only,
    buffer cleared on hit) locks wrong when the stream starts at those rotations.
 2. The NEW parser accepts 0 wrong frames for every start offset, chunking and gap pattern,
    for those 6 888 frames, an extended byte-3 set (A7, 07, 01, ...), all 48 old failures,
    and frame transitions A -> B. It also locks (accepts the right frame) in every case.
 3. Rotation check over ALL 256 byte-3 values: no non-zero rotation of a valid frame is valid.
"""
import random

# ---- constants: keep identical to substitutions in firmware/sauna-dongle.yaml ----
W_BYTE4 = 0x08      # ANTAGET constant (PROTOCOL.md: constant 0x08 during the whole test)
W_BYTE5 = 0x00      # ANTAGET constant
SP_MIN, SP_MAX = 25, 65
FR_TMIN, FR_TMAX = 0, 90
GAP_POLLS = 2       # empty polls in a row = line pause = frame boundary


def mk(sp, tm, b3):
    f = [sp, tm, b3, W_BYTE4, W_BYTE5]
    return bytes(f + [sum(f) & 0xFF])


def valid_w(f):
    return ((f[0] + f[1] + f[2] + f[3] + f[4]) & 0xFF) == f[5] and f[3] == W_BYTE4 and f[4] == W_BYTE5 \
        and SP_MIN <= f[0] <= SP_MAX and FR_TMIN <= f[1] <= FR_TMAX


class NewParser:
    """Same as the C++: 12-byte sliding window, accept only two identical valid frames back to back;
    a line pause (GAP_POLLS empty polls) trims the buffer front so it is aligned to the pause."""

    def __init__(self):
        self.buf = bytearray()
        self.idle = 0

    def poll(self, chunk):
        """One 10 ms poll with the bytes available. Returns list of accepted frames."""
        out = []
        if not chunk:
            if self.idle < 255:
                self.idle += 1
            if self.idle == GAP_POLLS and self.buf:
                del self.buf[: len(self.buf) % 6]
            return out
        self.idle = 0
        for c in chunk:
            self.buf.append(c)
            if len(self.buf) > 12:
                del self.buf[0]
            if len(self.buf) == 12 and valid_w(self.buf) and self.buf[:6] == self.buf[6:]:
                out.append(bytes(self.buf[6:]))
        return out


def old_parser_first(stream):
    """Old firmware: sliding window, checksum only, clear buffer on hit. Returns first accepted frame."""
    buf = []
    for c in stream:
        buf.append(c)
        if len(buf) > 64:
            buf = buf[-6:]
        if len(buf) >= 6 and (sum(buf[-6:-1]) & 0xFF) == buf[-1]:
            return bytes(buf[-6:])
    return None


def chunks(stream, rng, mode, start):
    """Split a byte stream into 10 ms polls of random size.
    mode "cont":  continuous stream, no pauses.
    mode "pause": the panel pauses between frames (1-3 empty polls at frame ends only).
    mode "noise": spurious empty polls anywhere (e.g. bytes held in the UART HW FIFO); a false
                  "pause" mid-frame may cost a frame, but must never give a wrong accept."""
    i = 0
    while i < len(stream):
        n = rng.randint(1, 14)
        if mode == "pause":   # end the chunk at the next frame end if it is inside this chunk
            nxt = (6 - (i + start) % 6) % 6 or 6
            if nxt <= n:
                n = nxt
        yield stream[i:i + n]
        i += n
        at_end = (i + start) % 6 == 0
        if (mode == "pause" and at_end and rng.random() < 0.5) or (mode == "noise" and rng.random() < 0.3):
            for _ in range(rng.randint(1, 3)):
                yield b""


def realistic(byte3s):
    return [mk(sp, tm, b3) for b3 in byte3s for sp in range(25, 66) for tm in range(5, 61)]


def run_stream(frames_seq, start, rng, mode):
    stream = b"".join(frames_seq)[start:]
    p = NewParser()
    acc = []
    for ch in chunks(stream, rng, mode, start):
        acc += p.poll(ch)
    return acc


def main():
    rng = random.Random(1)
    base = realistic([0x00, 0x80, 0x87])
    assert len(base) == 6888

    # 1. reproduce the reviewer's 48 false hits: (frame, rotation k=1..5) where the rotated window
    #    passes the checksum but is not the frame. The old parser locks onto them and stays locked.
    false_hits = []
    for f in base:
        d = f * 2
        for k in range(1, 6):
            w = d[k:k + 6]
            if (sum(w[:5]) & 0xFF) == w[5] and w != f:
                false_hits.append((f, k, w))
    bad_frames = sorted({f for f, _, _ in false_hits})
    old_locks = sum(old_parser_first((f * 4)[k:]) != f for f, k, _ in false_hits)
    print("old parser: %d false hits in %d frames (reviewer: 48), e.g. %s read as %s; "
          "old parser locks wrong in %d of them" % (len(false_hits), len(bad_frames),
          false_hits[0][0].hex(" "), false_hits[0][2].hex(" "), old_locks))
    assert len(false_hits) == 48, len(false_hits)
    assert old_locks == 48

    # 2. new parser: wrong accepts must be 0; it must lock (cont/pause) or at least never accept
    #    garbage (noise). Every start offset 0..5.
    ext = realistic([0x00, 0x80, 0x87, 0xA7, 0x07, 0x01, 0x81, 0x85, 0x20, 0xA0, 0x08, 0x88])
    wrong = runs = nolock = noise_nolock = 0
    for frames, reps in ((base, 3), (ext, 3), ([f for f, _, _ in false_hits], 3)):
        for f in frames:
            for k in range(6):
                for mode in ("cont", "pause", "noise"):
                    acc = run_stream([f] * reps, k, rng, mode)
                    runs += 1
                    wrong += sum(a != f for a in acc)
                    if mode == "noise":
                        noise_nolock += not acc
                    else:
                        nolock += not acc
    # transitions A -> B (button press) incl. the 48 bad frames, random offsets/chunking
    trans_wrong = 0
    pool = base + bad_frames * 20
    for _ in range(20000):
        a, b = rng.choice(pool), rng.choice(pool)
        mode = rng.choice(("cont", "pause", "noise"))
        acc = run_stream([a] * rng.randint(2, 4) + [b] * 3, rng.randint(0, 5), rng, mode)
        trans_wrong += sum(x not in (a, b) for x in acc)
        if mode == "noise":
            noise_nolock += b not in acc
        else:
            nolock += b not in acc
    print("new parser: %d streams + 20000 transitions, wrong accepted = %d + %d, missed lock = %d "
          "(cont/pause), %d (noise mode, short streams: allowed, only costs time)"
          % (runs, wrong, trans_wrong, nolock, noise_nolock))
    assert wrong == 0 and trans_wrong == 0 and nolock == 0

    # 3. all 256 byte-3 values, every timer 0..90: no non-zero rotation passes valid_w
    rot = 0
    for b3 in range(256):
        for sp in range(SP_MIN, SP_MAX + 1):
            for tm in range(FR_TMIN, FR_TMAX + 1):
                d = mk(sp, tm, b3) * 2
                rot += sum(valid_w(d[k:k + 6]) for k in range(1, 6))
    print("rotations of valid frames that pass validation (256 byte-3 values): %d" % rot)
    assert rot == 0
    print("OK")


if __name__ == "__main__":
    main()
