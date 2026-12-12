# SPDX-License-Identifier: Apache-2.0
"""Explicit x86 PCLMUL and portable IEEE CRC comparisons on exact input spans."""
import ctypes
import os
import platform
from pathlib import Path
import random
import shlex
import subprocess
import tempfile
import zlib


def main():
    info = Path("/proc/cpuinfo")
    if (platform.machine() != "x86_64" or not info.exists()
            or "pclmulqdq" not in info.read_text().split()):
        print("Skipping x86 PCLMUL test on this host")
        return
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as work:
        wrapper = Path(work) / "crc.c"
        wrapper.write_text('''#include "nzr_decode.c"
#ifndef NZR_USE_PCLMUL
#error missing PCLMUL kernel
#endif
uint32_t run(const uint8_t *p, size_t n) { return crc32_bytes(p, n); }
''')
        for slicing in (0, 1):
            target = Path(work) / f"crc{slicing}.so"
            subprocess.run(shlex.split(os.environ.get("CC", "cc")) + [
                "-std=c99", "-O3", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                "-mpclmul", "-DNZR_PCLMUL=1", f"-DNZR_CRC_SLICE4={slicing}",
                "-fPIC", "-shared", "-I", root / "research", wrapper, "-o", target
            ], check=True)
            run = ctypes.CDLL(str(target)).run
            run.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
            run.restype = ctypes.c_uint32
            rng = random.Random(4200)
            for size in [*range(1025), 4095, 4096, 4097, 65535, 65536, 1048577]:
                data = rng.randbytes(size)
                padding = size % 16
                buf = ctypes.create_string_buffer(bytes(padding) + data, padding + size)
                assert run(ctypes.byref(buf, padding), size) == zlib.crc32(data), size
    print("PCLMUL CRC32 matches zlib across tail lengths and alignments")


if __name__ == "__main__":
    main()
