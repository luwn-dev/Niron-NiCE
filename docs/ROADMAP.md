# Roadmap

- [x] N01: preserve Genesis reference kernels and A2 images.
- [x] N02: checked portable C API for existing modes and size-first A2.
- [ ] N03: cross-platform CI, freestanding WASM and signed alpha distribution.
- [ ] N04: generalized mixed radix MR32/MR64. MR64 exact bounded rank, bit IO and sparse8 implemented; MR32-specific SIMD and larger blocks pending.
- [ ] N05: exact reciprocal planner with range-specific proof and scalar baseline. General u64 reciprocal scalar proof and implementation complete; range-specific lowering and benchmarks pending.
- [ ] N06: measured AVX2, NEON, WASM SIMD; scalar fallback.
- [ ] N07: adaptive plan including metadata, memory, latency and bitpacking fallback.
- [ ] N08: schema compiler; static and dynamic profiles, versioned .nice container.
- [ ] N09: reproducible comparisons with bitpacking, StreamVByte, LZ4, Zstd and embedded codecs using real and synthetic data; include losing cases and whole-library code/RAM.
- [ ] N10: public alpha, examples, browser demonstration and package registry checks.

Do not claim universal compression, first-ever mixed radix, or unmeasured speed. Preserve historical implementations and benchmark provenance. Publish only verified current artifacts, SHA-256 and signed provenance. Proposed package identifiers: niron-nice (PyPI/crates/npm), niron_nice (C), scoped @luwn-dev/niron-nice if available. Registry ownership and trademark clearance are separate checks.

[Omega](OMEGA.md): conditional cardinality, finite-language and type-class ranking, phrase equivalence and exact finite graph optimization. Python research oracles are not production codecs. Preserve A0/A2 compatibility and prove benefits before changing default wire formats.

Schema prototype: exact contiguous partition, static independent quotient lowering and MR32 AVX2/NEON batch kernels. Dense bitstream and MR64 vector variants implemented; exact bounded reciprocals and matched rank-word microbenchmark. Next: vectorized packed extraction, platform dispatch, full code-size/latency/throughput comparisons with equivalent bitpacking schema generators and real workloads. See [SCHEMA](SCHEMA.md).

Factor tree: exact scalar graph planning over contiguous splits, narrowed subranks, independent exhaustive oracle and four-way microbenchmark. [Measured results](../benchmarks/results/2026-12-01-rank-word.md). Keep scalar/independent/SIMD/tree variants; narrowed SIMD tree and tiled dense-wire profiles implemented. Measured hardware selection remains future work.

[Matched dense-wire results](../benchmarks/results/2026-12-01-narrowed-wire.md): optimize the Pareto frontier, not a fixed binary size ceiling. Next: target-specific selection, faster bit extraction and output layout, stack/peak RAM measurement, optimized external bitpacking/StreamVByte/LZ4/Zstd comparisons, real workloads and complete linked-size accounting. Keep losing cases in results.

Measured same-wire profile selection (speed/size with hard measured constraints) and adaptive 128-row dense/run/sparse blocks are implemented. The [external comparison](../benchmarks/results/2026-12-01-external-adaptive.md) covers LZ4/Zstd and three synthetic distributions, not real workloads. Next: redundant validation removal, sparse rank specialization, conditional/causal encoding, StreamVByte and optimized SIMD bitpacking, full linked code and measured stack/RAM, encoding time and real data. Public stable container and release remain pending.

Conditional support mode 3, set-bit sparse decode, redundant dense validation removal, explicit masks 1/3/7/15 and lower-bound planner pruning are implemented. [Measurements](../benchmarks/results/2026-12-01-conditional-support.md) cover synthetic distributions, NiCE encoding time, isolated objects and per-function compiler stack reports. Optimize unranking and mode-specialized code generation next; real data, optimized external baselines, measured peak RAM, linked size, public container and distribution remain open.

Bounded conditional windows, direct support shortcuts and compile-time mode-restricted headers implemented; [matched benchmark](../benchmarks/results/2026-12-01-conditional-window.md) compares the pinned previous generator within one process. Next: narrow output and fused consumers, further support reconstruction, optimized external baselines, real datasets, external encode timing, peak stack and complete linked size.

Narrow adaptive output and fused modular sum implemented. [Consumer measurements](../benchmarks/results/2026-12-01-consumers.md). Prioritize independent support kernels, causal transforms, exact measured kernel choice and bounded dictionary primitives; maximum-ratio compression is a separate later research phase. Additional fused computations and real workload comparison remain open.

Independent 16-position support kernels (scan, binary, fixed and SIMD), reversible modular delta and bounded 64-symbol rank/select are implemented as separate primitives. Same-wire adaptive compact/pair/tiled/hybrid reconstruction and measured full-wire selector are implemented. [Matched measurements](../benchmarks/results/2026-12-01-support-profiles.md) show that vector gains are workload-dependent; scalar remains the default. Next: reduce serial extraction/scatter overhead, broaden real-workload and external baselines, measure complete linked size and peak RAM, integrate causal consumers, then investigate higher compression ratios. General instruction superoptimization remains open.

[Product plan and public benchmark contract](PRODUCT.md).

[Native bounded-window rANS experiment](../benchmarks/results/2026-12-11-nzr-native.md).

NZR1 same-wire profile experiment: direct 80-KiB tables versus compact
25-KiB tables, and bytewise versus slicing-by-four IEEE CRC-32. Four build
profiles, unchanged default, cross-profile oracle and CRC-valid malformed
input tests, and matched real-corpus runner. See
[experiment contract](../benchmarks/results/nzr-profile-experiment.md).
Performance selection is pending measurements; no stable format change.

NZR1 cost-aware parse experiment: backward shortest-path optimization of
literal and bounded-match edges using integer per-symbol model costs.
Re-estimate up to three times and select by actual complete frame length,
including frequency tables and CRC. Preserve the greedy baseline and split-8
wire contract; native decoder unchanged. Compare the same four decode profiles
on both parsers. This is an offline Python research encoder, not an
allocation-free production encoder or proof of globally minimal wire size.

Compact model experiment: optional NZR1 stream mode 2 encodes support as a
256-bit bitmap and positive frequencies as canonical 1–2 byte varints,
omitting the last frequency. Existing stream modes 0/1 remain accepted;
old decoders cannot read mode 2. Compare full wire sizes and six decoder
build profiles, including two bounded-renormalization variants. No public
format promotion; baseline encoder unchanged.

NZX1 follow-up: same-wire circular-block move-to-front recency experiment.
Keep baseline memmove and compare block widths 16/32/64 on identical frames;
the full permutation remains observable through a differential oracle.
Additional workspace is 4096/B bytes; per transition moves at most one
partial block and rotates preceding blocks. This is a bounded engineering
trade-off, not an asserted speed win. See
[recency experiment](../benchmarks/results/nzx-recency-experiment.md).

## SDO-aware longer-term research, after NZX1 fast-path profiling

- [ ] R11: profile NZX1 recency-index/phrase distributions, isolate recency,
  entropy pull, CRC and copy. Compare bounded-window same-wire fast path to
  baseline, including losing cases.
- [x] R12 (finite prototype): exact conditional-cardinality DAG counting,
  Python exhaustive oracle, guarded schema validation and generated checked
  scalar C99 rank/unrank; broader SDO graph integration remains open.
  See [CADC prototype](../benchmarks/results/cadc-prototype.md).
- [ ] R13: create a minimal CADC schema-to-C99 research pipeline and a
  target-independent graph optimizer, retaining scalar proof/reference.
- [ ] R14: implement checked Direct fused consumers with no materialized
  array where possible; distinguish fusion from true computation on codes.
- [ ] R15: measure interleaved rANS/ISA profiles on complete checked frames;
  introduce a distinct wire submode when format requires it.
- [ ] R16: retain all six Tiny/Fast/Dense/Balanced/Direct/Archive objectives,
  compose compatible modes under explicit resource budgets and select only
  measured Pareto winners.
- [ ] R17: measure true linked deployment size and peak RAM/stack, expand
  64-player/60Hz and 1000-entity netcode suites, then public DX and stable v1.

See [SDO research architecture](SDO_RESEARCH.md) for proof obligations,
negative results, profile definitions and acceptance gates.

NZX1 second same-wire experiment: optional NZX_RECENCY_SMALL=8/16
direct constant-offset stores for small move-to-front indexes, libc
memmove otherwise. No changes to frame or decoder API. Explicitly
compare checked end-to-end performance with the default and the losing
circular-block variants on identical corpora and record microbranch
effects and code-size costs. Never enable globally from synthetic data.
