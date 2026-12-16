# SPDX-License-Identifier: Apache-2.0
"""Independent bit oracle plus generated native code and malformed input."""
import ctypes as ct
import os
import shlex
import itertools
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import spill64 as sp


def oracle(base, lengths, digits):
    stream = pos = index = 0
    for length in lengths:
        bits, spill = sp.choose(base, length)
        value, bound, used = 0, 1, 0
        for i in range(length):
            value = base * value + digits[index]
            index += 1
            bound *= base
            if i + 1 < length and base * bound > 2**64:
                value, lo = divmod(value, 2**spill)
                stream |= lo << pos
                pos += spill
                used += spill
                bound = -(-bound // 2**spill)
        assert used + (bound - 1).bit_length() == bits
        stream |= value << pos
        pos += bits - used
    return stream.to_bytes((pos + 7) // 8, "little")


def check(base, n, lanes, work, asm=False):
    result = sp.plan(base, n, lanes)
    path = work / f"s{base}_{n}_{lanes}_{asm}.so"
    subprocess.run(shlex.split(os.environ.get("CC", "cc")) + [
                    "-DSP_ASM" if asm else "-DSP_C", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-DSP_INTERLEAVE", "-fPIC", "-shared", "-x", "c", "-",
                    "-o", str(path)], input=sp.generate(base, n, lanes), text=True, check=True)
    lib = ct.CDLL(str(path))
    span = [ct.c_void_p, ct.c_size_t]
    decoders = [lib.sp_decode]
    if n <= 512:
        decoders.append(lib.sp_parallel)
    for func in [lib.sp_encode, *decoders]:
        func.argtypes = span * 2
    lib.sp_sum.argtypes = span + [ct.c_void_p]
    size = (result.bits + 7) // 8
    buf = (ct.c_uint8 * size)()
    array = ct.c_uint32 * n
    out = array()
    total = ct.c_uint64()
    rng = random.Random(42)
    trials = [[0] * n, [base - 1] * n]
    trials += [[rng.randrange(base) for _ in range(n)] for _ in range(32)]
    for digits in trials:
        src = array(*digits)
        assert not lib.sp_encode(src, n, buf, size)
        assert bytes(buf) == oracle(base, result.lengths, digits)
        for decode in decoders:
            assert not decode(buf, size, out, n) and list(out) == digits, (base,n,decode.__name__,list(out)[:5],digits[:5])
        assert not lib.sp_sum(buf, size, ct.byref(total)) and total.value == sum(digits)
    assert lib.sp_encode(src, n, buf, size - 1)
    if base < 2**32:
        src[0] = base
        assert lib.sp_encode(src, n, buf, size)
    for decode in decoders:
        assert decode(buf, size - 1, out, n)
        assert decode(buf, size, out, n - 1)
    # Every accepted code must be a fixed point of decode/re-encode.
    codes = range(256) if size == 1 else [rng.getrandbits(size * 8) for _ in range(300)]
    valid = 0
    for code in codes:
        raw = code.to_bytes(size, "little")
        statuses = [decode(raw, size, out, n) for decode in decoders]
        assert len(set(statuses + [lib.sp_sum(raw, size, ct.byref(total))])) == 1
        if not statuses[0]:
            valid += 1
            assert total.value == sum(out)
            assert not lib.sp_encode(out, n, buf, size) and bytes(buf) == raw
    if size == 1:
        assert valid == base**n


def main():
    for lanes in (1, 2, 4, 8):
        result = sp.plan(5376, 256, lanes)
        assert result.bits == result.minimum == 3173
    for base in (3, 21, 5376):
        result = sp.plan(base, 12, 3)
        exhaustive = min((sum(sp.choose(base, k)[0] for k in ks), sum(k*k for k in ks), ks)
                         for ks in itertools.product(range(1, 11), repeat=3) if sum(ks) == 12)
        assert result.lengths == exhaustive[-1]
    misses = []
    for base in range(2, 65537):
        goal = (base**256 - 1).bit_length()
        if sp.width(base, 256) != goal:
            misses.append(base)
            assert sp.choose(base, 256) == (goal, 24)
    assert misses == [20073, 40146, 41697, 58650]
    with tempfile.TemporaryDirectory() as tmp:
        for case in [(3, 5, 1), (2, 64, 1), (2**32, 4, 1), (21, 256, 4),
                     (5376, 256, 8), (5376, 256, 1), (20073, 256, 1),
                     (33664512, 1000, 1), (5376, 4096, 1)]:
            check(*case, Path(tmp))
        check(5376, 256, 8, Path(tmp), asm=True)
    print("spill64: 65535 bases, native oracle, padding and overflow checks passed")


if __name__ == "__main__":
    main()
