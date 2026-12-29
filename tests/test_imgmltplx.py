#!/usr/bin/env python3
"""Integration tests for imgmltplx.

Uses only the Python standard library so it can run on any machine with Python 3.
Generates small PNG fixtures, runs the executable and reads the written PNG back.
"""

import os
import struct
import subprocess
import sys
import tempfile
import zlib


def _chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path, width, height, channels, rows):
    color_type = {1: 0, 3: 2, 4: 6}[channels]
    raw = b"".join(b"\x00" + bytes(row) for row in rows)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw)) + _chunk(b"IEND", b""))


def read_png(path):
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos = 8
    idat = b""
    width = height = channels = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, bit_depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", chunk)
            assert bit_depth == 8, "expected 8-bit output, got %d-bit" % bit_depth
            channels = {0: 1, 2: 3, 6: 4}[color_type]
        elif tag == b"IDAT":
            idat += chunk
        elif tag == b"IEND":
            break
    raw = zlib.decompress(idat)
    stride = width * channels
    rows = []
    prev = bytearray(stride)
    pos = 0
    for _ in range(height):
        filt = raw[pos]
        pos += 1
        row = bytearray(raw[pos:pos + stride])
        pos += stride
        if filt == 1:
            for i in range(channels, stride):
                row[i] = (row[i] + row[i - channels]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                left = row[i - channels] if i >= channels else 0
                row[i] = (row[i] + (left + prev[i]) // 2) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = row[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pred) & 0xFF
        elif filt != 0:
            raise ValueError("unsupported PNG filter %d" % filt)
        rows.append(row)
        prev = row
    return width, height, channels, rows


def pixel_rows(width, height, channels, fn):
    rows = []
    for y in range(height):
        row = bytearray()
        for x in range(width):
            row.extend(fn(x, y))
        assert len(row) == width * channels
        rows.append(row)
    return rows


def run(exe, args, cwd):
    return subprocess.run([exe] + args, cwd=cwd, capture_output=True, text=True)


def main():
    if len(sys.argv) < 2:
        print("usage: test_imgmltplx.py <path-to-imgmltplx>", file=sys.stderr)
        return 2
    exe = os.path.abspath(sys.argv[1])
    failures = []

    def check(name, condition, detail=""):
        if condition:
            print("ok   - " + name)
        else:
            print("FAIL - " + name + ((": " + detail) if detail else ""))
            failures.append(name)

    with tempfile.TemporaryDirectory() as d:
        w, h = 4, 3

        # PNMA: dest R <- a.R, dest G <- b.G, dest B <- c.B (c is grayscale -> replicated), dest A <- d.A (d has no alpha -> 255)
        a_vals = pixel_rows(w, h, 4, lambda x, y: (10 + x, 20 + y, 30, 40))
        b_vals = pixel_rows(w, h, 4, lambda x, y: (100, 101 + x, 102 + y, 103))
        c_vals = pixel_rows(w, h, 1, lambda x, y: (150 + x + y,))
        d_vals = pixel_rows(w, h, 3, lambda x, y: (1, 2, 3))
        write_png(os.path.join(d, "a.png"), w, h, 4, a_vals)
        write_png(os.path.join(d, "b.png"), w, h, 4, b_vals)
        write_png(os.path.join(d, "c.png"), w, h, 1, c_vals)
        write_png(os.path.join(d, "d.png"), w, h, 3, d_vals)

        # 1) Base combination: channels come from the matching image, missing alpha is 255.
        r = run(exe, ["RGBA", "a.png", "b.png", "c.png", "d.png"], d)
        check("exits 0 for valid RGBA combination", r.returncode == 0, r.stderr)
        out = os.path.join(d, "result_combined.png")
        check("default output is created as result_combined.png", os.path.exists(out), os.listdir(d))
        if os.path.exists(out):
            ow, oh, oc, orows = read_png(out)
            check("output is 4x3 RGBA", (ow, oh, oc) == (w, h, 4), (ow, oh, oc))
            expected = pixel_rows(w, h, 4, lambda x, y: (10 + x, 101 + x, 150 + x + y, 255))
            check("RGBA combination picks the requested channels", orows == expected)
        # A dot-backslash default would be a Windows-only file name, never the portable default.
        check("no Windows-style output file is created", not os.path.exists(os.path.join(d, ".\\result_combined.png")))

        # 2) Optional output argument is honoured.
        out2 = os.path.join(d, "chosen.png")
        r = run(exe, ["RGBA", "a.png", "b.png", "c.png", "c.png", out2], d)
        check("optional output path exits 0", r.returncode == 0, r.stderr)
        check("optional output path is written", os.path.exists(out2))
        if os.path.exists(out2):
            check("optional output has expected pixels", read_png(out2)[3] == pixel_rows(w, h, 4, lambda x, y: (10 + x, 101 + x, 150 + x + y, 255)))

        # 3) Three-channel pattern leaves alpha at 255 and skips a 4th image.
        r = run(exe, ["RGB", "a.png", "b.png", "c.png"], d)
        check("three-channel pattern exits 0", r.returncode == 0, r.stderr)
        check("three-channel output alpha is 255", read_png(out)[3] == pixel_rows(w, h, 4, lambda x, y: (10 + x, 101 + x, 150 + x + y, 255)))

        # 4) Requesting G/B from grayscale and A from an image without alpha must not read out of bounds.
        r = run(exe, ["GBA", "c.png", "c.png", "d.png"], d)
        check("grayscale source for G/B and RGB source for A exits 0", r.returncode == 0, r.stderr)
        check("grayscale replicates to G/B and missing alpha becomes 255",
              read_png(out)[3] == pixel_rows(w, h, 4, lambda x, y: (150 + x + y, 150 + x + y, 255, 255)))

        # 5) Mismatched image sizes are rejected cleanly.
        write_png(os.path.join(d, "small.png"), w, h, 3, pixel_rows(w, h, 3, lambda x, y: (1, 2, 3)))
        write_png(os.path.join(d, "big.png"), w + 1, h + 1, 3, pixel_rows(w + 1, h + 1, 3, lambda x, y: (1, 2, 3)))
        r = run(exe, ["RGB", "a.png", "big.png", "small.png"], d)
        check("mismatched sizes exit non-zero", r.returncode != 0)
        check("mismatched sizes explain the problem on stderr", "same size" in r.stderr, r.stderr)

        # 6) A missing image in any position is reported, never dereferenced.
        for args in (["RGB", "missing.png", "a.png", "b.png"], ["RGB", "a.png", "missing.png", "b.png"], ["RGB", "a.png", "b.png", "missing.png"]):
            r = run(exe, args, d)
            check("missing %s exits non-zero" % args[1:4], r.returncode != 0)
            check("missing image is reported on stderr", "couldn't be found or is invalid" in r.stderr, r.stderr)

        # 7) Extra arguments are rejected instead of silently ignored.
        r = run(exe, ["RGB", "a.png", "a.png", "a.png", "x.png", "y.png"], d)
        check("extra arguments exit non-zero", r.returncode != 0)
        check("extra arguments report an error", "Too many" in r.stderr, r.stderr)

        # 8) Invalid pattern is rejected and help goes to stderr with a trailing newline.
        r = run(exe, ["RXB", "a.png", "a.png", "a.png"], d)
        check("invalid channel exits non-zero", r.returncode != 0)
        check("invalid channel is reported on stderr", "Invalid channel" in r.stderr, r.stderr)
        check("usage text ends with a newline", r.stderr.endswith("\n"))
        check("nothing written to stdout on errors", r.stdout == "", r.stdout)

        # 9) A failed write is an error, not success.
        r = run(exe, ["RGB", "a.png", "a.png", "a.png", "no_such_dir/out.png"], d)
        check("unwritable output exits non-zero", r.returncode != 0)
        check("unwritable output is reported on stderr", "Failed to write" in r.stderr, r.stderr)

        # 10) Overwriting an existing file warns on stderr.
        r = run(exe, ["RGB", "a.png", "a.png", "a.png"], d)
        check("overwrite run exits 0", r.returncode == 0, r.stderr)
        check("overwrite prints a warning on stderr", "overwriting existing file" in r.stderr, r.stderr)

        # 11) Too few arguments.
        r = run(exe, ["RGB", "a.png", "a.png"], d)
        check("too few arguments exit non-zero", r.returncode != 0)

    if failures:
        print("%d test(s) failed" % len(failures), file=sys.stderr)
        return 1
    print("all tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
