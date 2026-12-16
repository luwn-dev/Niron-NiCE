# SPDX-License-Identifier: Apache-2.0
"""Same-wire NZR1 profile oracle, including CRC-valid malformed input."""
import ctypes
import os
from pathlib import Path
import random
import runpy
import shlex
import struct
import subprocess
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
MODEL = runpy.run_path(str(ROOT / "research/nzr_model.py"))
HEADER = 51


def checksum(body):
    body = bytes(body)
    return body + struct.pack("<I", zlib.crc32(body))


def frame(fields, count, raw=False):
    packed = [b"\0" + f if raw else MODEL["encode_stream"](f) for f in fields]
    head = struct.pack("<4sBBIB", b"NZR1", 8, 0, count, 5)
    head += b"".join(struct.pack("<II", len(f), len(p))
                     for f, p in zip(fields, packed))
    return checksum(head + b"".join(packed))


def build(work, compact, slice4, renorm=0, intervals=0):
    path = work / f"profile-{compact}-{slice4}-{renorm}-{intervals}.so"
    wrapper = work / "wrapper.c"
    wrapper.write_text(
        '#include "nzr_decode.h"\n'
        'static nzr_workspace w;\n'
        'size_t workspace_size(void) { return sizeof(w); }\n'
        'int check(const uint8_t *p, size_t n, uint8_t *o, size_t m) '
        '{ return nzr_decode(&w,p,n,o,m); }\n',
        encoding="utf-8",
    )
    subprocess.run(
        shlex.split(os.environ.get("CC", "cc")) +
        ["-std=c99", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
         "-shared", "-fPIC", f"-DNZR_COMPACT_TABLES={compact}", f"-DNZR_INTERVALS={intervals}",
         f"-DNZR_CRC_SLICE4={slice4}", f"-DNZR_BOUNDED_RENORM={renorm}", "-I", str(ROOT / "research"),
         str(ROOT / "research/nzr_decode.c"), str(wrapper), "-o", str(path)],
        check=True,
    )
    lib = ctypes.CDLL(str(path))
    lib.workspace_size.restype = ctypes.c_size_t
    lib.check.argtypes = [ctypes.c_void_p, ctypes.c_size_t,
                          ctypes.c_void_p, ctypes.c_size_t]
    lib.check.restype = ctypes.c_int
    assert lib.workspace_size() == (2560 if intervals else 25600 if compact else 81920)
    return lib


def decode(lib, data, count):
    src = ctypes.create_string_buffer(data, len(data))
    # Exact-sized buffers, with a suffix canary for non-sanitized runs.
    out = (ctypes.c_ubyte * (count + 16))()
    out[count:] = [0xA5] * 16
    status = lib.check(src, len(data), out, count)
    assert bytes(out[count:]) == b"\xA5" * 16
    return status, bytes(out[:count]) if status == 0 else None


def main():
    rng = random.Random(0x4E5A5231)
    with tempfile.TemporaryDirectory() as tmp:
        libs = [build(Path(tmp), c, s) for c in (0, 1) for s in (0, 1)]

        libs.append(build(Path(tmp), 0, 0, intervals=1))

        def verify(data, n, expected=None, invalid=False):
            results = [decode(lib, data, n) for lib in libs]
            assert all(r == results[0] for r in results), "profile divergence"
            if invalid:
                assert results[0][0] != 0, "accepted malformed frame"
            elif expected is not None:
                assert results[0] == (0, expected), "oracle mismatch"

        valid = []
        for n in (0, 1, 2, 3, 7, 16, 31, 64, 127, 256, 511, 1024):
            for pattern in range(4):
                if pattern == 0:
                    records = [(rng.randrange(256), rng.randrange(21))
                               for _ in range(n)]
                elif pattern == 1:
                    records = [(0, 0)] * n
                elif pattern == 2:
                    records = [(i % 7, i % 3) for i in range(n)]
                else:
                    records = [(rng.randrange(8), rng.randrange(2))
                               for _ in range(n)]
                plain = bytes(v for pair in records for v in pair)
                fields = MODEL["factor"](
                    list(MODEL["tokens_from_pairs"](plain)), 8, False)
                for raw in (False, True):
                    data = frame(fields, n, raw)
                    verify(data, len(plain), plain)
                    valid.append((data, len(plain)))

        # Force full 256-symbol model and a full-frequency single-symbol
        # model in the stream decoder independently of the parser.
        values = bytes(range(256)) * 8 + b"\0" * 4096
        ranks = b"\x05" * len(values)
        plain = bytes(v for pair in zip(values, ranks) for v in pair)
        data = frame([b"\0" * len(values), b"", b"", ranks, values],
                     len(values))
        verify(data, len(plain), plain)
        valid.append((data, len(plain)))

        # CRC-valid but invalid literal, out-of-history match, and overrun.
        for fields, n in (
            ([b"\0", b"", b"", b"\x15", b"\0"], 1),
            ([b"\x01", b"\0", b"\0", b"", b""], 2),
            ([b"\0\x02", b"\0", b"\0", b"\0", b"\0"], 2),
            ([b"\0", b"", b"", b"\0", b""], 1),
        ):
            verify(frame(fields, n, True), 2 * n, invalid=True)

        # Truncation, checksum corruption, and repaired-CRC mutations.
        # Repaired mutations can legitimately describe another valid frame;
        # require identical acceptance and decoded bytes across all profiles.
        for data, n in valid:
            verify(data[:-1], n, invalid=True)
            body = bytearray(data[:-4])
            for _ in range(12):
                i = rng.randrange(len(body))
                bit = 1 << rng.randrange(8)
                body[i] ^= bit
                verify(bytes(body) + data[-4:], n, invalid=True)
                verify(checksum(bytes(body)), n)
                body[i] ^= bit

        # Exact trailing-byte and wrong output-size rejection.
        for data, n in valid:
            verify(checksum(data[:-4] + b"\0"), n, invalid=True)
            verify(data, n + 2, invalid=True)
    print("NZR1: five profiles match the Python oracle and malformed-frame checks")


if __name__ == "__main__":
    main()
