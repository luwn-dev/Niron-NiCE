#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
if [ "$#" -ne 2 ]; then
    echo "Usage: $0 PATH_TO_GENESIS PATH_TO_SDO" >&2
    exit 1
fi
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' 0
export PYTHONDONTWRITEBYTECODE=1
python3 - "$root" "$work" "$@" <<'PY'
from pathlib import Path
import runpy
import sys

repo, work, genesis, sdo = map(Path, sys.argv[1:])
to_records = runpy.run_path(str(repo / "examples/nas0_records.py"))["to_records"]
seen = set()
for name, root, excluded in (
    ("genesis", genesis, {"archive"}),
    ("sdo", sdo, {"archive", "genesis", "vendor", "target"}),
):
    records = []
    for path in sorted(root.rglob("*.nas0")):
        if excluded.intersection(path.relative_to(root).parts):
            continue
        block = bytes(to_records(path.read_bytes()))
        if block not in seen:
            seen.add(block)
            records.append(block)
    if not records:
        raise SystemExit(f"no unique NAS0 sources for {name}: {root}")
    (work / f"{name}.bin").write_bytes(b"".join(records))
    print(name, len(records), "files")
PY

for compact in 0 1; do
    for slice4 in 0 1; do
        "${CC:-cc}" -std=c99 -O3 -Wall -Wextra -Wpedantic -Werror -I"$root/research" \
            -DNZR_COMPACT_TABLES="$compact" -DNZR_CRC_SLICE4="$slice4" \
            "$root/research/nzr_decode.c" "$root/benchmarks/nzr_decode_bench.c" \
            -lzstd -o "$work/benchmark-$compact-$slice4"
        if command -v size >/dev/null 2>&1; then
            "${CC:-cc}" -std=c99 -O3 -I"$root/research" \
                -DNZR_COMPACT_TABLES="$compact" -DNZR_CRC_SLICE4="$slice4" \
                -c "$root/research/nzr_decode.c" -o "$work/decoder-$compact-$slice4.o"
            size "$work/decoder-$compact-$slice4.o"
        fi
    done
done
for corpus in genesis sdo; do
    python3 "$root/research/nzr_model.py" "$work/$corpus.bin" --output "$work/$corpus.nzr"
    python3 "$root/research/nzr_model.py" "$work/$corpus.bin" --parser cost --output "$work/$corpus-cost.nzr"
    for parser in greedy cost; do
        coded="$work/$corpus.nzr"
        if [ "$parser" = cost ]; then coded="$work/$corpus-cost.nzr"; fi
        for compact in 0 1; do
            for slice4 in 0 1; do
                printf '%s: parser=%s compact=%s crc_slice4=%s\n' "$corpus" "$parser" "$compact" "$slice4"
                "$work/benchmark-$compact-$slice4" "$work/$corpus.bin" "$coded"
            done
        done
    done
done
