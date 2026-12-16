# SPDX-License-Identifier: Apache-2.0
"""Run on a pinned Linux core with a full Git checkout and prepared frames."""
import hashlib
import json
from pathlib import Path
import os
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FLAGS = ["-std=c99", "-O3", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
         "-DNZR_CRC_SLICE4=1"]
CC = os.environ.get("CC", "cc")


def output(*args):
    return subprocess.check_output(args, cwd=ROOT)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(work, frames):
    cpu = next(line.split(":", 1)[1].strip() for line in
               Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith(("model name", "CPU part")))
    seed = 8342
    print(json.dumps(dict(cpu=cpu, affinity=sorted(os.sched_getaffinity(0)),
                          compiler=output(CC, "--version").decode().splitlines()[0],
                          flags=FLAGS, seed=seed, harness=digest(ROOT / "benchmarks/nzr_decode_bench.c"))))
    cases = []
    for version in ("c0b9e8b", "29aa95f", "candidate"):
        src = ROOT / "research"
        if version != "candidate":
            src = work / version
            src.mkdir()
            for name in ("nzr_decode.h", "nzr_decode.c", "nzr_crc_slice4.inc"):
                (src / name).write_bytes(output("git", "show", f"{version}:research/{name}"))
        exe = work / (version + ".exe")
        output(CC, *FLAGS, "-I", src, src / "nzr_decode.c",
               "benchmarks/nzr_decode_bench.c", "-lzstd", "-o", exe)
        for corpus in ("genesis", "sdo"):
            for parser in ("cost", "compact", "refine"):
                if version == "c0b9e8b" and parser != "cost":
                    continue
                cases.append((version, exe, corpus, parser, digest(src / "nzr_decode.c")))
    random.Random(seed).shuffle(cases)
    for version, exe, corpus, parser, decoder in cases:
        raw = frames / f"{corpus}.bin"
        wire = frames / f"{corpus}-{parser}.nzr"
        result = json.loads(output(exe, raw, wire).splitlines()[0])
        result.update(version=version, corpus=corpus, parser=parser,
                      decoder=decoder, raw=digest(raw), wire=digest(wire))
        print(json.dumps(result))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp), Path(sys.argv[1]).resolve())
