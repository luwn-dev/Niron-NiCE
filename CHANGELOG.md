# Changelog

## Unreleased

- Add a portable streaming CLI for Genesis record pairs, with versioned framing, per-frame CRC-32, validation and cross-platform build artifacts.

- Count conditional encoder size without computing support ranks for the planner and reuse the exact planned payload length during emission. Existing adaptive wire bytes are unchanged.

- Use a bounded two-byte refill for legacy 9/14-bit Prefix decoding. Preserve A0/A2 validation and output bytes.

- Checked C99 A0/A2 encoder, decoder and size planner; reciprocal B5 decoding, pinned native reference, cross-host and WASM test infrastructure.

- Separate MR64 exact-width schema rank/unrank and bit I/O, conditional sparse8 category ranking; reciprocal multiply, independent arbitrary-precision tests, finite-language/type-class/LZ research oracles.

- Static schema header generator with exact fixed-order bucket partition and independent scalar prefix quotients; MR32 AVX2/NEON SoA batch kernels.

- Canonical dense schema serialization, MR64 AVX2/AArch64 NEON, proof-based correction-free reciprocals and matched rank-word microbenchmark.

- Exact contiguous factor-tree graph optimization, separate checked scalar decode profile and archived matched benchmark results.

- Expanded independent randomized wire tests and exact-sized sanitizer coverage; LZ4/Zstd comparisons, offline measured profile selection, and experimental adaptive schema blocks (dense/runs/sparse), preserving previous wire formats.

- Experimental conditional support mode 3 with exact colex ranks, bounded 16-position groups, uniform-domain specialization, set-bit sparse decoding, explicit encoder mode masks and lower-bound planner pruning. Exhaustive support enumeration, matched external comparisons, NiCE encode timings and isolated resource reports.

- Proven bounded conditional bit windows, direct singleton/full-support reconstruction and compile-time adaptive mode restrictions; matched previous/current decoding and isolated object comparisons.

- Width-proven narrow adaptive decode and transactional fused modular sum, including uniform support erasure and repeated-row aggregation. Forced-mode sanitizer tests and matched consumer benchmarks.

- Checked independent 16-position support unranking profiles, reversible modular causal delta, bounded symbol dictionary, and measured kernel selection.

- Same-wire compact Pascal tables, pair shortcuts, optional tiled/hybrid SIMD reconstruction, and measured full-wire specialization. Expanded differential encode/decode checks and archived profile comparisons.
