# SPDX-License-Identifier: Apache-2.0
"""Small finite exact oracle, generated C99 compile, malformed input checks."""
import ctypes
from itertools import product
import os
from pathlib import Path
import random
import shlex
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
from cadc_oracle import Model


def check(schema, samples=None):
    model = Model(schema)
    # Independent legality check; never use the implementation under test
    # to decide which states belong to the oracle.
    fields = schema["fields"]
    indices = {f["name"]: i for i, f in enumerate(fields)}
    valid = []
    if samples is not None:
        # Large unconstrained schema: independent mixed-radix rank.
        for digits in samples:
            rank = 0
            for d, f in zip(digits, fields):
                rank = rank * f["radix"] + d
            assert model.rank(digits) == rank
            valid.append((digits, rank))
    else:
        for digits in product(*(range(f["radix"]) for f in fields)):
            legal = all(
                f.get("when") is None
                or digits[indices[f["when"]["field"]]] != f["when"]["eq"]
                or digits[i] in f["when"]["allowed"]
                for i, f in enumerate(fields)
            )
            if legal:
                expected = len(valid)
                assert model.rank(digits) == expected
                valid.append((digits, expected))
            else:
                try:
                    model.rank(digits)
                except ValueError:
                    pass
                else:
                    raise AssertionError("accepted forbidden state")
        assert len(valid) == model.count
        assert [rank for _, rank in valid] == list(range(model.count))
    assert all(model.unrank(rank) == digits for digits, rank in valid)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "cadc.h").write_text(model.header(), encoding="utf-8")
        (tmp / "wrapper.c").write_text(
            '#include "cadc.h"\n'
            'int rank(const uint32_t*p,size_t n,uint64_t*r){return cadc_rank(p,n,r);}\n'
            'int unrank(uint64_t r,uint32_t*p,size_t n){return cadc_unrank(r,p,n);}\n'
            'int encode(const uint32_t*p,size_t n,uint8_t*w,size_t m){return cadc_encode(p,n,w,m);}\n'
            'int decode(const uint8_t*w,size_t m,uint32_t*p,size_t n){return cadc_decode(w,m,p,n);}\n'
            'int pack(const uint32_t*p,size_t n,size_t c,uint8_t*w,size_t m){return cadc_batch_encode(p,n,c,w,m); }\n'
            'int unpack(const uint8_t*w,size_t m,size_t c,uint32_t*p,size_t n){return cadc_batch_decode(w,m,c,p,n); }\n'
            'int count_equal(const uint8_t*w,size_t m,size_t c,size_t f,uint32_t v,size_t*r){return cadc_count_equal(w,m,c,f,v,r); }\n'
            'int packed_size(size_t c,size_t*r){return cadc_batch_size(c,r); }\n'
            'size_t bytes(void){return CADC_BYTES;}\n', encoding="utf-8")
        subprocess.run(
            shlex.split(os.environ.get("CC", "cc")) +
            ["-std=c99", "-O2", "-fPIC", "-shared", "-pedantic", "-Wall",
             "-Wextra", "-Werror", "-I", str(tmp), str(tmp / "wrapper.c"),
             "-o", str(tmp / "test.so")], check=True)
        lib = ctypes.CDLL(str(tmp / "test.so"))
        lib.rank.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
        lib.unrank.argtypes = [ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t]
        lib.encode.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p,
                               ctypes.c_size_t]
        lib.decode.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p,
                               ctypes.c_size_t]
        P, Z, U = ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32
        lib.pack.argtypes = [P, Z, Z, P, Z]
        lib.unpack.argtypes = [P, Z, Z, P, Z]
        lib.count_equal.argtypes = [P, Z, Z, Z, U, P]
        lib.packed_size.argtypes = [Z, P]
        lib.bytes.restype = ctypes.c_size_t
        n = len(schema["fields"])
        width = lib.bytes()
        assert width == (model.bits + 7) // 8
        for digits, expected in valid:
            src = (ctypes.c_uint32 * n)(*digits)
            rank = ctypes.c_uint64(999)
            assert lib.rank(src, n, ctypes.byref(rank)) == 0
            assert rank.value == expected
            wire = (ctypes.c_ubyte * (width + 2))()
            wire[width:] = [0xa5, 0xa5]
            assert lib.encode(src, n, wire, width) == 0
            assert bytes(wire[:width]) == expected.to_bytes(width, "little")
            assert bytes(wire[width:]) == b"\xa5\xa5"
            out = (ctypes.c_uint32 * (n + 1))(*([0xdead] * (n + 1)))
            assert lib.decode(wire, width, out, n) == 0
            assert tuple(out[:n]) == digits and out[n] == 0xdead
            assert lib.unrank(expected, out, n) == 0
            assert tuple(out[:n]) == digits
        bad = (ctypes.c_uint32 * n)(*([0xffffffff] * n))
        rank = ctypes.c_uint64(0xbeef)
        assert lib.rank(bad, n, ctypes.byref(rank)) != 0
        assert rank.value == 0xbeef
        out = (ctypes.c_uint32 * n)(*([0xeeee] * n))
        assert lib.unrank(model.count, out, n) != 0
        for length in ({max(0, width - 1), width + 1} - {width}):
            buffer = (ctypes.c_ubyte * max(1, length))()
            assert lib.decode(buffer, length, out, n) != 0
        for rank_value in range(model.count, min(1 << (width * 8), model.count + 4)):
            buffer = (ctypes.c_ubyte * max(1, width)).from_buffer_copy(
                rank_value.to_bytes(width, "little") or b"\0")
            assert lib.decode(buffer, width, out, n) != 0
        assert list(out) == [0xeeee] * n

        # Independent little-endian bitstream, crossing byte boundaries.
        for records in ([], valid[:1], valid[:7], valid[::-1]):
            count = len(records)
            expected = sum(rank << (i * model.bits) for i, (_, rank) in enumerate(records))
            size = (count * model.bits + 7) // 8
            reported = ctypes.c_size_t()
            assert lib.packed_size(count, ctypes.byref(reported)) == 0
            assert reported.value == size
            flat = [digit for digits, _ in records for digit in digits]
            src = (U * len(flat))(*flat)
            wire = (ctypes.c_ubyte * (size + 1))(*([0xa5] * (size + 1)))
            assert lib.pack(src, len(flat), count, wire, size) == 0
            assert bytes(wire[:size]) == expected.to_bytes(size, "little")
            assert wire[size] == 0xa5
            out = (U * (len(flat) + 1))(*([0xdead] * (len(flat) + 1)))
            assert lib.unpack(wire, size, count, out, len(flat)) == 0
            assert list(out) == flat + [0xdead]
            result = Z(999)
            for field, info in enumerate(fields):
                for value in range(info["radix"] + 1):
                    assert lib.count_equal(wire, size, count, field, value, ctypes.byref(result)) == 0
                    assert result.value == sum(digits[field] == value for digits, _ in records)
            result.value = 999
            assert lib.count_equal(wire, size + 1, count, 0, 0, ctypes.byref(result)) != 0
            assert result.value == 999
            if count and model.bits:
                out[:] = [0xdead] * len(out)
                # Invalid rank or dirty padding must leave all outputs untouched.
                malformed = []
                if model.count < (1 << model.bits):
                    malformed.append(expected | ((1 << model.bits) - 1) << ((count - 1) * model.bits))
                if (count * model.bits) % 8:
                    malformed.append(expected | 1 << (count * model.bits))
                for value in malformed:
                    bad_wire = (ctypes.c_ubyte * size).from_buffer_copy(value.to_bytes(size, "little"))
                    assert lib.unpack(bad_wire, size, count, out, len(flat)) != 0
                    assert list(out) == [0xdead] * len(out)
                    assert lib.count_equal(bad_wire, size, count, 0, 0, ctypes.byref(result)) != 0
                    assert result.value == 999
            if count:
                src[-1] = 0xffffffff
                prev = bytes(wire)
                assert lib.pack(src, len(flat), count, wire, size) != 0
                assert bytes(wire) == prev
        if model.bits > 1:
            reported = Z(99)
            assert lib.packed_size(Z(-1).value, ctypes.byref(reported)) != 0
            assert reported.value == 99


def main():
    examples = [
        {"fields": [
            {"name": "health", "radix": 4},
            {"name": "action", "radix": 21,
             "when": {"field": "health", "eq": 0, "allowed": [0]}}]},
        {"fields": [
            {"name": "health", "radix": 3},
            {"name": "alive", "radix": 2,
             "when": {"field": "health", "eq": 0, "allowed": [0]}},
            {"name": "action", "radix": 5,
             "when": {"field": "alive", "eq": 0, "allowed": [0]}}]},
        {"fields": [{"name": "a", "radix": 1}, {"name": "b", "radix": 1}]},
        {"fields": [{"name": "a", "radix": 7}, {"name": "b", "radix": 11}]},
        {"fields": [
            {"name": "a", "radix": 2},
            {"name": "b", "radix": 3,
             "when": {"field": "a", "eq": 1, "allowed": [0, 2]}},
            {"name": "c", "radix": 4,
             "when": {"field": "b", "eq": 2, "allowed": [1, 3]}}]},
    ]
    for schema in examples:
        check(schema)
    for seed in range(40):
        rng = random.Random(seed)
        fields = [{"name": "f0", "radix": rng.randint(1, 4)}]
        for i in range(1, rng.randint(2, 5)):
            radix = rng.randint(1, 4)
            field = {"name": f"f{i}", "radix": radix}
            if rng.randrange(3):
                j = rng.randrange(i)
                field["when"] = {
                    "field": fields[j]["name"],
                    "eq": rng.randrange(fields[j]["radix"]),
                    "allowed": rng.sample(range(radix), rng.randint(1, radix)),
                }
            fields.append(field)
        check({"fields": fields})
    for schema in (
        {"fields": []},
        {"fields": [{"name": "x", "radix": 0}]},
        {"fields": [{"name": "x", "radix": 2, "unexpected": True}]},
        {"fields": [{"name": "x", "radix": 2,
                     "when": {"field": "x", "eq": 0, "allowed": [1]}}]},
        {"fields": [{"name": "x", "radix": 2}, {"name": "x", "radix": 2}]},
        {"fields": [{"name": "x", "radix": 2},
                    {"name": "y", "radix": 2,
                     "when": {"field": "x", "eq": 0, "allowed": []}}]},
    ):
        try:
            Model(schema)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted invalid schema")
    try:
        Model({"fields": [
            {"name": f"f{i}", "radix": 256} for i in range(3)
        ]}, max_prefixes=2)
    except ValueError:
        pass
    else:
        raise AssertionError("offline context limit ignored")
    # 2**56 independent states used to exceed the prefix limit.
    large = Model({"fields": [{"name": f"f{i}", "radix": 256} for i in range(7)]})
    assert large.count == 1 << 56 and large.bits == 56 and large.contexts == 8
    for rank in (0, 1, (1 << 55) + 123, large.count - 1):
        assert large.rank(large.unrank(rank)) == rank
    check({"fields": [{"name": f"f{i}", "radix": 256 if i < 7 else 255}
                      for i in range(8)]},
          samples=[(0,)*8, (1,)*8, (128,)*8, (255,)*7+(254,)])
    # Exactly 2**64 cannot be represented by the uint64 state-count ABI.
    try:
        Model({"fields": [{"name": f"f{i}", "radix": 256} for i in range(8)]})
    except ValueError:
        pass
    else:
        raise AssertionError("state count overflow accepted")
    # Two distinct guards on one source, at nonconsecutive depths.
    wide = Model({"fields": [
        {"name": "a", "radix": 256},
        {"name": "b", "radix": 256},
        {"name": "c", "radix": 256,
         "when": {"field": "a", "eq": 1, "allowed": [0]}},
        {"name": "d", "radix": 256,
         "when": {"field": "a", "eq": 2, "allowed": [0, 1]}},
    ]})
    assert wide.count == 254 * 256**3 + 256**2 * 3
    assert wide.contexts < 16
    for rank in (0, 256**3, wide.count - 1):
        assert wide.rank(wide.unrank(rank)) == rank
    print("CADC exhaustive oracle and generated checked C99 agree")


if __name__ == "__main__":
    main()

