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

profiles="0-0-0 0-1-0 1-0-0 1-1-0 0-1-1 1-1-1 stages intervals"
if [ "$(uname -m)" = aarch64 ] && grep -qw crc32 /proc/cpuinfo; then
    profiles="$profiles arm-crc"
fi
if [ "$(uname -m)" = x86_64 ] && grep -qw pclmulqdq /proc/cpuinfo; then
    profiles="$profiles pclmul pclmul-stages"
    python3 "$root/tests/test_nzr_crc.py"
fi
for profile in $profiles; do
        flags=""
        label=$profile
        case "$label" in
            intervals) flags="-DNZR_INTERVALS=1"; profile=0-1-0 ;;
            stages) flags="-DNZR_PROFILE_STAGES"; profile=0-1-0 ;;
            pclmul) flags="-mpclmul -DNZR_PCLMUL=1"; profile=0-0-0 ;;
            pclmul-stages) flags="-mpclmul -DNZR_PCLMUL=1 -DNZR_PROFILE_STAGES"; profile=0-0-0 ;;
            arm-crc) flags="-march=armv8-a+crc -DNZR_ARM_CRC=1"; profile=0-0-0 ;;
        esac
        compact=${profile%%-*}
        rest=${profile#*-}
        slice4=${rest%%-*}
        renorm=${rest#*-}
        "${CC:-cc}" $flags -std=c99 -O3 -Wall -Wextra -Wpedantic -Werror -I"$root/research" \
            -DNZR_COMPACT_TABLES="$compact" -DNZR_CRC_SLICE4="$slice4" -DNZR_BOUNDED_RENORM="$renorm" \
            "$root/research/nzr_decode.c" "$root/benchmarks/nzr_decode_bench.c" \
            -lzstd -o "$work/benchmark-$label"
        if command -v size >/dev/null 2>&1; then
            "${CC:-cc}" $flags -std=c99 -O3 -I"$root/research" \
                -DNZR_COMPACT_TABLES="$compact" -DNZR_CRC_SLICE4="$slice4" -DNZR_BOUNDED_RENORM="$renorm" \
                -c "$root/research/nzr_decode.c" -o "$work/decoder-$label.o"
            size "$work/decoder-$label.o"
        fi
done
for corpus in genesis sdo; do
    python3 "$root/research/nzr_model.py" "$work/$corpus.bin" --output "$work/$corpus.nzr"
    python3 "$root/research/nzr_model.py" "$work/$corpus.bin" --parser cost --output "$work/$corpus-cost.nzr"
    python3 "$root/research/nzr_model.py" "$work/$corpus.bin" --parser compact --output "$work/$corpus-compact.nzr"
    python3 "$root/research/nzr_model.py" "$work/$corpus.bin" --parser refine --output "$work/$corpus-refine.nzr"
    python3 "$root/research/nzr_precision.py" "$work/$corpus.bin"
    if [ -n "${NZR_MATCHED_DIR:-}" ]; then
        mkdir -p "$NZR_MATCHED_DIR"
        cp "$work/$corpus.bin" "$work/$corpus-"*.nzr "$NZR_MATCHED_DIR/"
    fi
    for parser in greedy cost compact refine; do
        coded="$work/$corpus.nzr"
        if [ "$parser" != greedy ]; then coded="$work/$corpus-$parser.nzr"; fi
        sha256sum "$work/$corpus.bin" "$coded"
        for profile in $profiles; do
            printf '%s: parser=%s profile=%s (compact-crc-renorm)\n' "$corpus" "$parser" "$profile"
            "$work/benchmark-$profile" "$work/$corpus.bin" "$coded"
        done
    done
done

# Extended experiments on the Linux benchmark runners only by default.
if [ "${NICE_EXPERIMENTS:-${GITHUB_ACTIONS:-false}}" = true ]; then
    python3 "$root/tests/test_spill64.py"
    python3 "$root/tests/test_nzx.py"
    sh "$root/benchmarks/run_spill64.sh"
    sh "$root/benchmarks/run_nzx.sh" "$work" "$1"
fi
