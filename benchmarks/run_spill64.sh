#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' 0
for lanes in 1 2 4 8; do
    python3 research/spill64.py 5376 256 "$lanes" > "$work/spill.h"
    for mode in C ASM; do
        printf 'lanes=%s %s ' "$lanes" "$mode"
        "${CC:-cc}" -std=c99 -O3 -Wall -Wextra -Wpedantic -Werror -I"$work" \
            -DSP_INTERLEAVE -DSP_"$mode" benchmarks/spill64_bench.c -o "$work/bench"
        "$work/bench"
        nm -S "$work/bench" | grep ' T sp_'
    done
done
