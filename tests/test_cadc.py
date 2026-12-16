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


def check(schema):
    model = Model(schema)
    valid = []
    for digits in product(*(range(f["radix"]) for f in schema["fields"])):
        try:
            rank = model.rank(digits)
        except ValueError:
            continue
        valid.append((digits, rank))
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
        ]}, max_prefixes=10)
    except ValueError:
        pass
    else:
        raise AssertionError("offline enumeration limit ignored")
    print("CADC exhaustive oracle and generated checked C99 agree")


if __name__ == "__main__":
    main()
