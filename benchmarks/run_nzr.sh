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

for profile in 0-0-0 0-1-0 1-0-0 1-1-0 0-1-1 1-1-1; do
        compact=${profile%%-*}
        rest=${profile#*-}
        slice4=${rest%%-*}
        renorm=${rest#*-}
        "${CC:-cc}" -std=c99 -O3 -Wall -Wextra -Wpedantic -Werror -I"$root/research" \
            -DNZR_COMPACT_TABLES="$compact" -DNZR_CRC_SLICE4="$slice4" -DNZR_BOUNDED_RENORM="$renorm" \
            "$root/research/nzr_decode.c" "$root/benchmarks/nzr_decode_bench.c" \
            -lzstd -o "$work/benchmark-$profile"
        if command -v size >/dev/null 2>&1; then
            "${CC:-cc}" -std=c99 -O3 -I"$root/research" \
                -DNZR_COMPACT_TABLES="$compact" -DNZR_CRC_SLICE4="$slice4" -DNZR_BOUNDED_RENORM="$renorm" \
                -c "$root/research/nzr_decode.c" -o "$work/decoder-$profile.o"
            size "$work/decoder-$profile.o"
        fi
done
for corpus in genesis sdo; do
    python3 "$root/research/nzr_model.py" "$work/$corpus.bin" --output "$work/$corpus.nzr"
    python3 "$root/research/nzr_model.py" "$work/$corpus.bin" --parser cost --output "$work/$corpus-cost.nzr"
    python3 "$root/research/nzr_model.py" "$work/$corpus.bin" --parser compact --output "$work/$corpus-compact.nzr"
    for parser in greedy cost compact; do
        coded="$work/$corpus.nzr"
        if [ "$parser" != greedy ]; then coded="$work/$corpus-$parser.nzr"; fi
        for profile in 0-0-0 0-1-0 1-0-0 1-1-0 0-1-1 1-1-1; do
            printf '%s: parser=%s profile=%s (compact-crc-renorm)\n' "$corpus" "$parser" "$profile"
            "$work/benchmark-$profile" "$work/$corpus.bin" "$coded"
        done
    done
done
