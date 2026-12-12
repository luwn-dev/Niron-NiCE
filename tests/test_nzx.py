# SPDX-License-Identifier: Apache-2.0
"""Differential trusted vectors and CRC-valid malformed NZX1 checks."""
import ctypes
import itertools
from pathlib import Path
import random
import sys
import tempfile
import os
import shlex
import subprocess

from test_nzr_profiles import ROOT, checksum, decode

sys.path.insert(0, str(ROOT / "research"))
import nzx


def build(path, compact):
    wrapper = path / "check.c"
    wrapper.write_text('''#include "nzr_decode.h"
static nzx_workspace w;
int check(const uint8_t *p, size_t n, uint8_t *o, size_t m) {
    return nzx_decode(&w, p, n, o, m);
}
''')
    target = path / f"nzx{compact}.so"
    subprocess.run(shlex.split(os.environ.get("CC", "cc")) + [
        "-std=c99", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
        "-DNZX_EXPERIMENT", f"-DNZR_COMPACT_TABLES={compact}",
        f"-DNZR_BOUNDED_RENORM={compact}", f"-DNZR_CRC_SLICE4={compact}",
        "-fPIC", "-shared", "-I", ROOT / "research", ROOT / "research/nzr_decode.c",
        wrapper, "-o", target], check=True)
    lib = ctypes.CDLL(str(target))
    lib.check.argtypes = [ctypes.c_void_p, ctypes.c_size_t] * 2
    lib.check.restype = ctypes.c_int
    return lib


def main():
    rng = random.Random(487)
    for k in range(9):
        for i, values in enumerate(sorted(itertools.combinations(range(8), k),
                                          key=lambda x: x[::-1])):
            assert nzx.rank(values) == i and nzx.unrank(8, k, i) == list(values)
    codes = list(range(4096))
    rng.shuffle(codes)
    for window in nzx.WINDOWS:
        mapped = nzx.permute(codes, window)
        assert nzx.permute(mapped, window, True) == codes
        assert nzx.unbucket(*nzx.buckets(mapped)) == mapped
    with tempfile.TemporaryDirectory() as tmp:
        libs = [build(Path(tmp), i) for i in range(2)]

        def verify(block, raw, invalid=False, mutated=False):
            results = [decode(lib, block, len(raw)) for lib in libs]
            assert results[0] == results[1]
            if invalid:
                assert results[0][0]
            elif not mutated:
                assert nzx.unpack(block) == raw and results[0] == (0, raw)

        for n in (0, 1, 257, 2048):
            raw = bytes(v for _ in range(n) for v in (rng.randrange(16), rng.randrange(3)))
            tokens = list(nzx.model.tokens_from_pairs(raw))
            alt = nzx.retarget(raw, tokens)
            assert nzx.model.rebuild(nzx.model.factor(alt, 8, False), 8, False) == raw
            data, _ = nzx.search(raw, alt)
            verify(data, raw)
            verify(data[:-1], raw, invalid=True)
            verify(checksum(data[:-4] + b"\0"), raw, invalid=True)
            for i in range(128):
                broken = bytearray(data[:-4])
                broken[rng.randrange(len(broken))] ^= 1 << rng.randrange(8)
                verify(checksum(broken), raw, mutated=True)
        for k in (1, 2, 4, 17, 128, 243, 256):
            symbols = rng.sample(range(256), k)
            values = bytes(symbols) * 3 + bytes([symbols[0]]) * 4096
            count = len(values)
            raw = bytes(v for x in values for v in (x, 0))
            fields = [nzx.encode(bytes(count)), b"\0", b"", nzx.encode(bytes(count))]
            weights = nzx.model.normalize(values)
            tail = nzx.model.encode_stream(values, force_entropy=True)[3+3*k:]
            parts = [nzx.fast_header(weights)+tail, nzx.encode(values, True)]
            for part in parts:
                data = nzx.frame(count, count, 0, 0, 0, fields+[part])
                verify(data, raw)
                verify(nzx.frame(count, count, 0, 0, 0, fields+[part[:-1]]), raw, True)
                start = len(data)-4-len(part)
                for i in range(20):
                    broken = bytearray(data[:-4])
                    broken[start+rng.randrange(len(part))] ^= 1 << rng.randrange(8)
                    verify(checksum(broken), raw, mutated=True)
        # One literal followed by an overlapping distance-one match.
        for wid in range(len(nzx.WINDOWS)):
            for split in (0, 4, 5, 6, 7, 8):
                parts = [b"\0\0\x05", b"\0\0", b"\0\0" if split else b"",
                         b"\0\x03", b"\0\x09"]
                verify(nzx.frame(7, 2, 1, split, wid, parts), b"\x09\x03"*7)
                parts[1] = b"\0\xff"
                verify(nzx.frame(7, 2, 1, split, wid, parts), bytes(14), True)
    print("NZX1 native and Python vectors, combinadics, windows and mutations passed")


if __name__ == "__main__":
    main()
