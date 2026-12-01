# Narrowed SIMD and matched dense-wire results — 2026-12-01

## Provenance and methodology

Rank-word experiment: [run 46576576436](https://github.com/luwn-dev/Niron-NiCE/actions/runs/46576576436), commit 8483fbf7699b81eb93da83cdc68fabc5e0da5f77. GCC 13.3.0, GitHub-hosted Linux x86-64 AVX2 and AArch64 NEON. 262144 records, 8 repetitions, median of nine samples. Identical checked field-major output. Rank input is already unpacked; this is not byte-stream decoding. Symbol sizes exclude other linked code. CPU models were not recorded.

| ISA | Schema | Sequential ns/row | Direct scalar | Direct SIMD | Tree scalar | Tree SIMD | Direct SIMD symbol B | Tree SIMD symbol B |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| x64 | base21x7 | 3.740 | 5.340 | 1.825 | 3.323 | 1.702 | 1467 | 999 |
| x64 | records5 | 2.593 | 6.094 | 3.055 | 2.584 | 3.487 | 1461 | 1653 |
| x64 | ternary40 | 122.855 | 112.895 | 47.121 | 124.789 | 32.774 | 8303 | 4480 |
| x64 | game | 2.699 | 3.938 | 1.464 | 2.394 | 1.448 | 1149 | 897 |
| ARM64 | base21x7 | 3.713 | 4.671 | 2.789 | 3.712 | 2.562 | 1016 | 704 |
| ARM64 | records5 | 3.066 | 6.568 | 10.871 | 2.971 | 9.275 | 1248 | 1080 |
| ARM64 | ternary40 | 62.366 | 77.640 | 97.978 | 63.785 | 27.517 | 6544 | 2900 |
| ARM64 | game | 3.240 | 3.445 | 2.343 | 3.240 | 2.096 | 856 | 668 |

## Dense wire

Earlier scalar-wire experiment: [run 46576714924](https://github.com/luwn-dev/Niron-NiCE/actions/runs/46576714924), commit 54cf0c16598c4b708a1ac0b174891d5f93ba4a5a. The earlier object extraction included an 8-byte benchmark sink in BSS. The later extraction removes the harness. Preserve this run as historical evidence; do not compare across runner instances as controlled speedups.

Final experiment: [run 46577061802](https://github.com/luwn-dev/Niron-NiCE/actions/runs/46577061802), commit d6f8e454ca6233fd0f44d59e6ce3493bcdd4feda. GCC 13.3.0, 65536 synthetic rows per schema, 8 repetitions, median of nine interleaved samples. All variants validate lengths, padding and fields/ranks and write identical row-major u64 values. External known schema/count; no container metadata in either format. Packing excluded. Benchmark uses -O3 -fno-tree-vectorize and explicit AVX2/NEON where supported. Isolated decoder objects use -Os -ffreestanding -fno-builtin -fno-stack-protector -fno-tree-vectorize. GNU size text includes counted read-only data/unwind sections; data and BSS zero in these objects. Object size is not a full linked application measurement. Throughput is decoded output, not compressed input. CPU models were not recorded.

| Schema | Bitpack bits/row | NiCE bits/row | Bitpack bytes | NiCE bytes |
|---|---:|---:|---:|---:|
| base21x7 | 35 | 31 | 286720 | 253952 |
| records5 | 65 | 62 | 532480 | 507904 |
| ternary40 | 80 | 64 | 655360 | 524288 |
| game | 28 | 26 | 229376 | 212992 |
| telemetry | 43 | 42 | 352256 | 344064 |

| ISA | Schema | Bitpack ns/row | Direct MR | Tree scalar | Tree SIMD | Bitpack text B | Direct MR text B | Tree scalar text B | Tree SIMD text B |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| x64 | base21x7 | 11.015 | 11.859 | 8.346 | 7.286 | 587 | 828 | 682 | 1231 |
| x64 | records5 | 9.532 | 20.822 | 15.637 | 17.284 | 588 | 927 | 690 | 1890 |
| x64 | ternary40 | 28.831 | 98.584 | 47.269 | 38.979 | 1641 | 3663 | 1445 | 4725 |
| x64 | game | 9.499 | 8.988 | 7.348 | 6.093 | 587 | 739 | 635 | 1163 |
| x64 | telemetry | 7.663 | 11.237 | 6.787 | 8.501 | 693 | 892 | 641 | 1497 |
| ARM64 | base21x7 | 10.090 | 6.224 | 4.817 | 7.457 | 616 | 840 | 596 | 1012 |
| ARM64 | records5 | 8.815 | 19.466 | 13.860 | 22.101 | 548 | 840 | 560 | 1184 |
| ARM64 | ternary40 | 24.595 | 76.946 | 40.066 | 39.299 | 1732 | 3040 | 1136 | 2984 |
| ARM64 | game | 7.004 | 5.464 | 4.220 | 6.616 | 600 | 772 | 580 | 980 |
| ARM64 | telemetry | 7.133 | 7.810 | 4.063 | 5.919 | 600 | 812 | 532 | 1112 |

All five schemas reduce payload size relative to independent fixed-width fields. Scalar tree on ARM64 simultaneously reduces payload, measured time and isolated object text for base21x7, game and telemetry; on x64 it does so for telemetry. This is measured dominance on these specific metrics, schemas, compiler and runners, not universal dominance. records5 and ternary40 remain slower than bitpacking even with the fastest measured NiCE wire profile. The reference is schema-specialized scalar bitpacking, not the best available SIMD bitpacking library. External codec comparisons, real data, RAM/stack measurements and target-specific dispatch remain open. No arbitrary 2 KiB ceiling: optimize the Pareto frontier of code, payload, working memory and latency/throughput.
