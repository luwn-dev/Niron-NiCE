#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Call with a directory from NZR_MATCHED_DIR and the Genesis checkout.
set -eu
frames=$(cd "$1" && pwd)
genesis=$(cd "$2" && pwd)
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' 0
export PYTHONDONTWRITEBYTECODE=1
python3 - "$genesis" "$work" <<'PY'
from pathlib import Path
import runpy
import sys
convert = runpy.run_path("examples/nas0_records.py")["to_records"]
root = Path(sys.argv[1])
seen = {bytes(convert(p.read_bytes())) for p in root.rglob("*.nas0")
        if "archive" not in p.relative_to(root).parts}
out = bytearray()
for p in sorted((root / "archive").rglob("*.nas0")):
    data = bytes(convert(p.read_bytes()))
    if data not in seen:
        seen.add(data)
        out.extend(data)
Path(sys.argv[2], "archive.bin").write_bytes(out)
PY
for profile in base block16 block32 block64 small8 small16; do
    block=0
    small=0
    case "$profile" in
      block*) block=${profile#block} ;;
      small*) small=${profile#small} ;;
    esac
    "${CC:-cc}" -std=c99 -O3 -Wall -Wextra -Wpedantic -Werror -DNZX_EXPERIMENT \
        -DNZR_COMPACT_TABLES=1 -DNZR_CRC_SLICE4=1 -DNZX_RECENCY_BLOCK="$block" -DNZX_RECENCY_SMALL="$small" \
        -Iresearch research/nzr_decode.c benchmarks/nzr_decode_bench.c \
        -lzstd -o "$work/bench-$profile"
    if command -v size >/dev/null 2>&1; then
        "${CC:-cc}" -std=c99 -O3 -DNZX_EXPERIMENT -DNZR_COMPACT_TABLES=1 \
            -DNZR_CRC_SLICE4=1 -DNZX_RECENCY_BLOCK="$block" -DNZX_RECENCY_SMALL="$small" -Iresearch \
            -c research/nzr_decode.c -o "$work/decoder-$profile.o"
        size "$work/decoder-$profile.o"
    fi
done
for corpus in genesis sdo archive; do
    raw="$frames/$corpus.bin"
    if [ "$corpus" = archive ]; then raw="$work/archive.bin"; fi
    if [ ! -s "$raw" ]; then echo "Missing corpus: $corpus" >&2; exit 1; fi
    for mode in fast ranked; do
        echo "NZX1 $corpus $mode"
        option=""
        if [ "$mode" = ranked ]; then option=--ranked; fi
        python3 research/nzx.py "$raw" --output "$work/$corpus.nzx" $option
        sha256sum "$raw" "$work/$corpus.nzx"
        # Encode once; all decoders receive the exact same frame.
        for profile in base block16 block32 block64 small8 small16; do
            echo "NZX1 $corpus $mode recency_profile=$profile"
            "$work/bench-$profile" "$raw" "$work/$corpus.nzx"
        done
    done
done
