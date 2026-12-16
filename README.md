# Niron-NiCE

**Niron Cardinality Encoding — bounded, allocation-free encoding for structured records.**

[![Codec CI](https://github.com/luwn-dev/Niron-NiCE/actions/workflows/ci.yml/badge.svg)](https://github.com/luwn-dev/Niron-NiCE/actions/workflows/ci.yml) · [Русский](README.ru.md) · [Apache-2.0](LICENSE)

Experimental portable C99 library for pairs of a payload byte and category rank 0–20. Compatible with the experimental Genesis A0/A2 frame; not a general-purpose byte compressor.

| Mode | Payload bytes (n records, s nonzero ranks) |
|---|---|
| Raw8 | n, if s=0 |
| Dense16 | 2n |
| Prefix | ceil((9n+5s)/8) |
| Mask M8 | n+ceil(n/8)+s |
| B5/64 | 8 ceil(n/5) |
| Adaptive A2 | Smallest allowed global representation or fixed 256-record block plan |

No allocation, external runtime calls, input-sized scratch, or guard bytes. Caller owns the buffers. The checked decoder validates before writing. Canonical encoding is not integrity protection; authenticate untrusted transport separately. Maximum 21845 records per frame, inherited from Genesis. Five C API functions are declared in [niron_nice.h](include/niron_nice.h).

## Build

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

Or compile src/niron_nice.c directly with your C99 toolchain and include directory. For freestanding WebAssembly use `sh scripts/build-wasm.sh` (Clang + LLD), then `node tests/test_wasm.mjs`.

The build also produces `niron-nice` (`niron-nice.exe` on Windows). Install it with `cmake --install build --prefix dist --config Release` or download the platform artifact from a successful [CI run](https://github.com/luwn-dev/Niron-NiCE/actions/workflows/ci.yml). The installed binary is under `bin/`. From a shell with the executable on PATH (use Command Prompt on Windows):

```sh
niron-nice pack < records.bin > records.nice
niron-nice verify < records.nice
niron-nice unpack < records.nice > restored.bin
```

`records.bin` contains consecutive `[value, rank]` byte pairs with ranks 0–20. The CLI handles any number of records in bounded chunks and checks each frame's CRC-32. The [experimental stream format](docs/FORMAT.md#cli-stream-version-1) defines how to use the result and handle failures.

To try actual Genesis data, run `python examples/nas0_records.py encode path/to/source.nas0 > records.bin` first. Use the same script with `decode restored.bin` to reconstruct canonical NAS0 tokens. This example preserves the assembled result and normalizes whitespace and comments.

```c
#include "niron_nice.h"
uint8_t records[] = {42, 0, 17, 3};
uint8_t frame[32], decoded[4];
size_t encoded = 0, written = 0;
int status = niron_nice_encode(records, sizeof records, NIRON_NICE_ALL,
                               frame, sizeof frame, &encoded);
if (!status)
    status = niron_nice_decode(frame, encoded, decoded, sizeof decoded, &written);
```

## Format and research

The exact frame contract and upstream provenance are in [FORMAT.md](docs/FORMAT.md). Original 602-byte SysV x86-64 kernels and A2 binaries are preserved in [reference/genesis](reference/genesis/README.md) for independent comparison; the trusted kernels are not exposed as safe public decoders. B5 uses reciprocal multiply with exact correction. The separate static schema compiler provides mixed radix and SIMD; public container versioning remains planned. [Roadmap](docs/ROADMAP.md).

Use **Niron-NiCE**, package candidate **niron-nice**, C prefix **niron_nice_**; no affiliation with the ICE networking library libnice. The proposed .nice extension is provisional, not a registered media type or trademark claim.

## Exact finite-schema encoding

[MR64 and sparse8](include/niron_nice_exact.h) attain exact fixed-width cardinality bounds under known schemas/counts. MR64 supports products up to 2^64, including zero-bit singleton fields and unaligned bit output; reciprocal decoding. Separate from A0/A2. [Omega mathematical model and research limits](docs/OMEGA.md). New kernels are scalar; no SIMD or universal compression claim.

## Static schema compiler

`python3 generator/schema.py examples/radices.json codec.h --word 32 --name game` produces a standalone C99 header with exact contiguous bucket planning, independent prefix quotients, scalar MR32/MR64, and MR32 AVX2/NEON batch decoding when built for those ISAs. See [schema contract](docs/SCHEMA.md). Includes canonical dense bitstream pack/unpack and aligned MR32/MR64 AVX2/NEON batch decoding; see [dense schema](docs/DENSE_SCHEMA.md). No runtime generator required.

[Factor-tree graph optimizer](docs/FACTOR_TREE.md) adds a separate scalar profile with provably minimal structural cost among contiguous binary split trees. [Measured rank-word comparisons](benchmarks/results/2026-12-01-rank-word.md) include slower variants and exact limitations.

[Narrowed SIMD factor trees and checked dense-wire profiles](docs/NARROW_SIMD.md) retain the wire contract and expose direct, scalar-tree and SIMD-tree decoding. [Matched benchmark results](benchmarks/results/2026-12-01-narrowed-wire.md) report both improvements and losing cases. Optimization targets the measured code/data/memory/speed Pareto frontier, not a fixed 2 KiB limit.

[Measured offline profile selection](generator/select_profile.py) chooses a same-wire decoder under explicit code-size or timing budgets using JSON from the wire benchmark. The separate [adaptive schema generator](docs/ADAPTIVE_SCHEMA.md) chooses dense, run-length, sparse-mask or conditional support block encoding without input-sized scratch. [External LZ4/Zstandard and adaptive measurements](benchmarks/results/2026-12-01-external-adaptive.md) include all distributions and losing cases.

[Conditional-support measurements](benchmarks/results/2026-12-01-conditional-support.md) include explicit encoder mode budgets, exhaustive 16-position support tests, encode timings, and isolated code/stack reports. The experimental mode 3 extension is backward-readable by the new decoder, not forward-compatible with old decoders.

Generate a restricted adaptive header with `--modes 1`, `3`, `7` or `15` (any odd mask 1..15). Excluded modes are rejected. [Matched bit-window and restricted object measurements](benchmarks/results/2026-12-01-conditional-window.md) preserve exact wire bytes and quantify both speed and code-size tradeoffs.

Adaptive `--consumer u8|u16|u32|u64|sum` specializes output without changing the wire. [Matched consumer benchmarks](benchmarks/results/2026-12-01-consumers.md).

[Independent support SIMD, reversible causal delta and bounded symbol dictionary](docs/CAUSAL_KERNELS.md) provide separately checked kernels. Adaptive `--support-profile scalar|compact|pair|tiled|hybrid` selects same-wire reconstruction; [full-wire measured selector](generator/select_adaptive_support.py) applies explicit latency and object-size constraints. [Support profile measurements](benchmarks/results/2026-12-01-support-profiles.md) include losing cases. Scalar remains the default.

[Adaptive encoder and Genesis corpus results](benchmarks/results/2026-12-11-alpha-cli-encoder.md) record matched encoder timings and the CLI's actual compressed size against LZ4 and Zstd on canonical NAS0 sources.

## Relationship to Niron SDO

NiCE is independent of the compiler and remains a bounded, allocation-free codec with its own wire contracts. The [SDO roadmap](https://github.com/luwn-dev/Niron-SDO/blob/main/docs/DEVELOPMENT_ROADMAP.md) considers future bounded network channels and replay as potential consumers of measured encoding profiles; no codec integration, causal guarantee or proof format is claimed. Keep caller-owned buffers and versioned checked decoders; canonical encoding is not authentication.
