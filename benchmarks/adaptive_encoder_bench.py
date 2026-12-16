#!/usr/bin/env python3
"""Compare checked encoder profiles in one process with exact wire equality."""
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "generator"))
from adaptive import generate_adaptive

BASE = "fe6feadf1fadec03362896e4ddfc613150255bf0"
CASES = {
    "base21x7": [21] * 7,
    "ternary40": [3] * 40,
    "mixed": [1, 257, 21, 1, 3, 5, 65, 2],
}

SOURCE = r'''
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "baseline.h"
#include "current.h"

#define CHECK(condition) do { if (!(condition)) { \
    fprintf(stderr, "check failed at line %d\n", __LINE__); exit(1); } } while (0)

static uint64_t state = UINT64_C(0xb3729a89132);
static volatile unsigned sink;

static uint64_t next(void) {
    state ^= state << 13;
    state ^= state >> 7;
    state ^= state << 17;
    return state;
}

static uint64_t now(void) {
    struct timespec time;
    CHECK(clock_gettime(CLOCK_MONOTONIC, &time) == 0);
    return (uint64_t)time.tv_sec * UINT64_C(1000000000) + (uint64_t)time.tv_nsec;
}

static int compare(const void *p, const void *q) {
    double a = *(const double *)p, b = *(const double *)q;
    return (a > b) - (a < b);
}

typedef int (*encoder)(const uint64_t *, size_t, size_t, uint8_t *, size_t, size_t *);

int main(void) {
    enum { rows = 16384, reps = 8, samples = 9 };
    const uint64_t radices[] = {RADICES};
    const char *names[] = {"uniform", "sparse90", "sparse50", "runs32"};
    const encoder pack[] = {baseline_a_adaptive_pack, current_a_adaptive_pack};
    size_t capacity = 0, bytes[2], elements = rows * FIELDS;
    CHECK(baseline_a_adaptive_bound(rows, &capacity) == 0);
    uint64_t *input = malloc(elements * sizeof *input);
    uint8_t *output[] = {malloc(capacity), malloc(capacity)};
    CHECK(input && output[0] && output[1]);

    for (unsigned dist = 0; dist < 4; ++dist) {
        for (size_t i = 0; i < elements; ++i) {
            uint64_t radix = radices[i % FIELDS];
            uint64_t value = dist == 3 ? (i / FIELDS / 32 + i % FIELDS) % radix : next() % radix;
            if ((dist == 1 && next() % 100 < 90) || (dist == 2 && next() % 100 < 50))
                value = 0;
            input[i] = value;
        }
        for (unsigned k = 0; k < 2; ++k)
            CHECK(pack[k](input, rows, elements, output[k], capacity, &bytes[k]) == 0);
        CHECK(bytes[0] == bytes[1] && memcmp(output[0], output[1], bytes[0]) == 0);

        double times[2][samples];
        for (unsigned s = 0; s < samples; ++s) {
            for (unsigned j = 0; j < 2; ++j) {
                unsigned k = (s + j) % 2;
                uint64_t start = now();
                for (unsigned r = 0; r < reps; ++r) {
                    CHECK(pack[k](input, rows, elements, output[k], capacity, &bytes[k]) == 0);
                    sink += output[k][r % bytes[k]];
                }
                times[k][s] = (double)(now() - start) / (rows * reps);
            }
        }
        for (unsigned k = 0; k < 2; ++k)
            qsort(times[k], samples, sizeof(double), compare);
        printf("%s %zu bytes %.3f -> %.3f ns/row\n", names[dist], bytes[0],
               times[0][samples / 2], times[1][samples / 2]);
    }

    free(input);
    free(output[0]);
    free(output[1]);
    return 0;
}
'''


def main():
    baseline = {}
    source = subprocess.check_output(
        ["git", "show", f"{BASE}:generator/adaptive.py"], cwd=ROOT, text=True
    )
    exec(compile(source, "baseline_adaptive.py", "exec"), baseline)
    cc = os.environ.get("CC", "cc")
    flags = ["-std=c99", "-O3"]
    version = subprocess.check_output([cc, "--version"], text=True).splitlines()[0]
    print(platform.machine(), version, *flags, flush=True)
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)
        for name, radices in CASES.items():
            width = 32 if math.prod(radices) <= 2**32 else 64
            for tag, generate in (("baseline", baseline["generate_adaptive"]),
                                  ("current", generate_adaptive)):
                (path / f"{tag}.h").write_text(generate(radices, width, tag), encoding="utf-8")
            radix_list = ",".join(map(str, radices))
            macros = f"#define FIELDS {len(radices)}u\n#define RADICES {radix_list}\n"
            (path / "bench.c").write_text(macros + SOURCE, encoding="utf-8")
            subprocess.run([cc, *flags, "bench.c", "-o", "bench"], cwd=path, check=True)
            print(name, flush=True)
            subprocess.run([path / "bench"], check=True)


if __name__ == "__main__":
    main()
