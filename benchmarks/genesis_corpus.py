#!/usr/bin/env python3
"""Compare complete NiCE streams, LZ4 blocks and Zstd frames on Genesis NAS0."""
import argparse
import ctypes as c
from ctypes.util import find_library
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from nas0_records import to_records


def load(name):
    path = find_library(name)
    if path is None:
        raise SystemExit(f"install the shared {name} library")
    return c.CDLL(path)


def function(lib, name, result, *args):
    symbol = getattr(lib, name)
    symbol.restype = result
    symbol.argtypes = args
    return symbol


def lz4_size(lib, data):
    bound = function(lib, "LZ4_compressBound", c.c_int, c.c_int)
    signature = (c.c_char_p, c.c_void_p, c.c_int, c.c_int)
    pack = function(lib, "LZ4_compress_default", c.c_int, *signature)
    unpack = function(lib, "LZ4_decompress_safe", c.c_int, *signature)
    buffer = c.create_string_buffer(bound(len(data)))
    size = pack(data, buffer, len(data), len(buffer))
    expected = c.create_string_buffer(len(data))
    if not size or unpack(buffer.raw[:size], expected, size, len(expected)) != len(data):
        raise RuntimeError("LZ4 round trip failed")
    if expected.raw != data:
        raise RuntimeError("LZ4 output differs")
    return size


def zstd_size(lib, data):
    bound = function(lib, "ZSTD_compressBound", c.c_size_t, c.c_size_t)
    pack = function(lib, "ZSTD_compress", c.c_size_t,
                    c.c_void_p, c.c_size_t, c.c_char_p, c.c_size_t, c.c_int)
    unpack = function(lib, "ZSTD_decompress", c.c_size_t,
                      c.c_void_p, c.c_size_t, c.c_char_p, c.c_size_t)
    buffer = c.create_string_buffer(bound(len(data)))
    size = pack(buffer, len(buffer), data, len(data), 3)
    expected = c.create_string_buffer(len(data))
    if size > len(buffer) or unpack(expected, len(expected), buffer.raw[:size], size) != len(data):
        raise RuntimeError("Zstd round trip failed")
    if expected.raw != data:
        raise RuntimeError("Zstd output differs")
    return size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("genesis", type=Path, help="Niron-Genesis checkout")
    parser.add_argument("cli", type=Path, help="built niron-nice executable")
    parser.add_argument("--records", type=Path, help="also save the raw record corpus")
    args = parser.parse_args()
    files = sorted(path for path in args.genesis.rglob("*.nas0")
                   if "archive" not in path.relative_to(args.genesis).parts)
    if not files:
        parser.error("no canonical .nas0 files found outside archive/")
    revision = subprocess.check_output(
        ["git", "-C", str(args.genesis), "rev-parse", "HEAD"], text=True
    ).strip()
    data = b"".join(to_records(path.read_bytes()) for path in files)
    if args.records:
        args.records.write_bytes(data)
    cli = args.cli.resolve()
    packed = subprocess.check_output([cli, "pack"], input=data)
    if subprocess.check_output([cli, "unpack"], input=packed) != data:
        raise RuntimeError("NiCE output differs")
    lz4, zstd = load("lz4"), load("zstd")
    print(f"Genesis {revision}, {len(files)} files, {len(data) // 2} records")
    print(f"Raw pair bytes: {len(data)}\nNiCE v1 stream: {len(packed)}")
    print(f"LZ4 block: {lz4_size(lz4, data)}\nZstd level 3: {zstd_size(zstd, data)}")
    print(f"Zstd level 3 on NiCE stream: {zstd_size(zstd, packed)}")
    print(f"Zstd level 3 on value then rank planes: {zstd_size(zstd, data[::2] + data[1::2])}")
    print(f"LZ4 version: {lz4.LZ4_versionNumber()}, Zstd version: {zstd.ZSTD_versionNumber()}")


if __name__ == "__main__":
    main()
