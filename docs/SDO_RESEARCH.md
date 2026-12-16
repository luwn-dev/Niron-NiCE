# NiCE SDO-aware research architecture and six-profile contract

Status: research specification, not a released codec or an originality claim.
This document complements [PRODUCT](PRODUCT.md), [OMEGA](OMEGA.md),
[SCHEMA](SCHEMA.md), [CAUSAL_KERNELS](CAUSAL_KERNELS.md), and
[ROADMAP](ROADMAP.md). The principal objective is a demonstrably better
*end-to-end* representation of bounded structured data, including operations
on encoded states, under the SDO constraints. No technology is mandatory
unless it improves an explicitly measured Pareto point.

## Principles and invariants

- Niron priorities: SDO, Genesis, NiCE, Bootstrap; Lang paused. NiCE is
  independently usable and helps Genesis/SDO, not a dependency that dilutes
  SDO's ownership, spatial/temporal dataflow or deterministic constraints.
- Preserve C99, reproducibility, controlled static stack/workspace,
  bounded windows, no runtime heap allocation in core native decoders,
  overflow-safe limits, exactly checked input and caller-owned output.
  Preserve verified A0/A2 and experimental NZR1/NZX1 wire semantics
  unless a distinct versioned mode is explicitly introduced.
- Optimize the Pareto frontier of *wire bytes; encode latency; fully checked
  decode and useful-result latency; throughput; text/rodata; peak
  stack/workspace and external context; energy where measured.* Do not
  conflate zero dynamic allocations with zero memory use.
- Genesis/Tiny constraints are a separately verified deployment envelope,
  not a universal target for all profiles. No forced 2 KiB ceiling; prefer
  a demonstrable advantage at a measured resource budget.
- Shared schema, prior snapshot, pre-trained dictionary or trusted context
  is only "free" within a documented contract; standalone wire comparisons
  must include context provisioning, resynchronization, headers, padding
  and integrity fields. Keep hard negative and uncompressible cases.

## Six orthogonal user-facing profiles

| Profile | Primary optimization | Research directions | Hard acceptance rule |
|---|---|---|---|
| Tiny | Minimal linked code and bounded RAM | static graph slicing, compile-time constant propagation, table-free mixed radix, bounded reciprocal schedules, compact interval and no-heap decoding | Actual linked footprint, stack and caller-owned memory measured; no loss of safety |
| Fast | Encode/decode latency and bandwidth | interleaved rANS states, independent input streams, bounded move-to-front, output copy fusion, SIMD AVX2/NEON/WASM and cache-aware layout | End-to-end checked latency wins over tuned baselines for a declared workload |
| Dense | Lowest transmitted bits | conditional cardinality, enumerative finite-state rank, model metadata optimization, causal contexts and block ranking | Count every bit including model and framing; show held-out improvement |
| Balanced | Automatic Pareto selection | offline target-specific empirical search with exact budgets; scalar fallback and cross-compile profiles | No silent regression against requested constraints; reproducible selection |
| Direct | Useful operations without full expansion | fused aggregate/filter/compare, compressed-state predicates and controlled in-place state transitions | Measure the identical *result*, validation and bytes materialized vs decode-then-compute |
| Archive | Maximum ratio with slow encoding allowed | larger bounded context, exact/approximate graph search, high-precision models, histogram/type-class ranking, multi-stage offline tuning | Separate archive mode and decoder complexity budget, comparisons against Zstd-9/19, trained dictionaries and modern high-ratio codecs |

Profiles are independent objectives and can compose where the implementation
and format allow. Example: Tiny+Archive may use an expensive offline encoder
to produce a tiny-decodable representation; Dense+Direct must still account
for the cost of the requested operation. Invalid combinations must be
explicitly rejected, not silently mapped.

## Conditional cardinality as a first-class schema operation

Let C be a context both endpoints know and Omega(C) the finite admissible
set. An exact fixed-length rank needs ceil(log2 |Omega(C)|) bits. Independent
field radices R_i imply |Omega|=product R_i only when all combinations are
legal. For dependent fields X,Y, |Omega|=sum_x |Y(x)|; more generally count
valid causal paths through a deterministic finite transition system.
A zero-bit field is possible when its value is uniquely determined by C.
Proof obligations: decoder sees the same C, transition determinism,
nonempty languages, invertible rank/unrank, integer overflow bounds,
canonical bit/byte padding, and exact roundtrip from all legal states.

Candidate schema representation: bounded typed fields with legal ranges,
context predicates, finite transition tables, known previous-value
dependencies and explicit versioned context IDs. Constraints must not be
inferred from coincidental statistics unless the protocol validates them.
For example: dead entity -> action always 0 is an *application guarantee*
only if the schema enforces it; otherwise no values may be discarded.
Test adversarial invalid combinations and baseline-loss recovery.

## CADC: Cardinality-Aware Dataflow Compiler (research hypothesis)

CADC is a proposed *pipeline*, not a claim that the resulting combination
has already been invented first or is known to outperform competitors:

1. Parse bounded SDO-compatible typed dependency/ownership graph.
2. Count legal states and admissible causal transitions; specialize static
   known constraints. Use exact finite oracle for small graphs, count or
   approximate with stated bounds for larger graphs.
3. Enumerate equivalent wire families: static MR32/MR64, bounded spill,
   bitpack, sparse support, entropy-coded NZR1/NZX1, conditional ranks.
4. Lower each to a verified scalar checked decoder/consumer dependency DAG;
   identify computations that do not require materializing all fields.
5. Optimize the *joint* graph for target ISA and the user's actual objective.
   Explore quotient DAGs, reciprocal multiply, vector lanes, scratch
   scheduling, staged publication and generated-code size.
6. Generate C99 portable fallback plus optional AVX2/NEON/WASM, and
   deterministic machine/format metadata. Prove scalar equivalence and
   differential test compiled variants.
7. Compare with tuned bitpacking, Protobuf/nanopb, FlatBuffers, LZ4,
   StreamVByte, Zstd-1/3/9/19 and, for relevant modes, dictionary Zstd.
   Publish ablations: cardinality alone, DAG lowering alone, fusion alone,
   and their combination. Test unseen schemas and distributions.

Initially implement a tiny Python proof-of-concept on 2–6 fields and
2–3 conditional cases. Use an exhaustive finite oracle; then add a
portable generated C99 scalar implementation, followed by target-specific
optimization only after measurable baseline. Avoid introducing a general
runtime optimizer in a no-heap decoder.

## Direct: first meaningful consumers

- Checked filtered count, bounded sum, min/max, simple predicate and
  schema-level equality on selected fields. Explicitly document if CRC
  still requires reading all bytes and if a compressed representation
  genuinely permits skipping unused entropy symbols.
- Prefer fused decode-to-aggregate over materializing arrays, but report
  the correct distinction: a fused consumer may avoid memory writes
  without doing algebra directly on compressed bits. Claim "direct
  compressed computation" only for operations proven to skip expansion.
- SDO ownership and publication: deterministic outputs, caller-owned
  disjoint spans, verified integrity and explicit staging; on error no
  partial state is published. Measure the same semantic operation against
  decode+aggregate and tuned data-layout/columnar baselines.

## Immediate NZX1 speed tasks, grounded in December 2026 measurements

On the pinned Genesis/SDO NAS0 corpora, NZX1 Fast has better complete
wire size than Zstd-3 (11417 vs 11538 B, 6738 vs 7717 B) but substantially
slower checked decode. Archive Genesis remains a ratio loss
(4688 vs 4550 B Zstd-3). A ranked model saves only 9/19/11 B over
NZX1 Fast across the reported corpora while dramatically increasing
decode time. Keep ranked off fast/balanced defaults.

The circular-block recency experiment `NZX_RECENCY_BLOCK=16/32/64`
passes differential and CI checks but regressed relative to the original
flat memmove on most x86-64/ARM64 cases in
[the CI run](https://github.com/luwn-dev/Niron-NiCE/actions/runs/48975572946).
Preserve as experimental losing case, do not enable as default.
Next isolate recency lookup/movement, entropy pulls, match copying and
checksum with stage-level profiling; only then spend code/stack budget.

Potential same-wire experiments (independent switches, never
premature default changes):
- bounded small-window fast path using the existing identical permutation,
  with direct copies or unrolled short shifts, and libc memmove fallback;
- specialized distance-zero/near-zero contexts when demonstrably common;
- optimizing reverse metadata/table construction and fuse checked pull
  with output reconstruction;
- independent/interleaved entropy streams require a *new* wire submode,
  with exact bounds, correct flush and interop test vectors;
- scalar/NEON/AVX2 SIMD or compile-time ISA select only for safely
  independent lanes, not for artificial interleaving;
- shorter recency windows may shrink latency and memory but compare
  full wire size: if the chosen encoder changes the window ID this is a
  different encoded frame, even when NZX1 decoder semantics remain.

For every experiment: same frames, same validation, same checksum, same
compiler/CPU; synthetic and held-out traces; record the exact distribution
of recency index, percentage of literals/matches, length histogram,
cycles/pull, cycles/copy, setup and CRC. When an optimization loses,
retain a benchmark and note rather than removing other deployment options.

## Benchmarks and release gates

1. Correctness: Python exact oracle, differential C99 scalar/ISA variants,
   exact wire roundtrip, checksum-repaired malicious mutations, truncation,
   all cardinality boundaries, zero/maximum count, integer overflow,
   fuzzing, ASan/UBSan, Windows/Linux/macOS and AArch64/x86-64/WASM CI.
2. Measurement: warm/cold context, p50/p95/p99 per-packet latency, checked
   end-to-end decoding, encode time, pre/post integrity, actual peak stack
   and linked code+rodata, heap allocations, complete wire bytes,
   packet loss/resynchronization and reproducible hardware/versions.
   Never combine results measured on separate hosts in a single "win".
3. Flagship game workloads: 64 players at 60Hz, packets of
   1/8/16/64/128 entities, 1000-entity snapshots with real IDs/positions/
   inventory/flags and temporally correlated changes. Telemetry and
   Genesis/SDO/archived corpora remain separate suites.
4. Declare the workload and metric before tuning. Evaluate held-out
   traces, record losses, compare strongest tuned external baselines
   at an equivalent API/integrity/ownership contract. Aim for both
   Zstd-3 size and checked decode time in the predeclared niche before
   promoting the primary marketing claim; improve Archive independently.
5. DX after gates: documented two-level API (simple overflow-safe
   buffer ownership and expert measured plan selection), generated
   single-header, examples C/C++/WASM, RU/EN README and reproducible
   scripts, package/ABI/format compatibility, signed release v1.0.0.
   Do not tag stable format while experimental NZX1 changes.

## Immediate acceptance checklist

- [ ] Quantify recency experiments with matched run and keep loser evidence.
- [ ] Implement tested small-window same-wire path or a better profile
      only if microbench and full checks support it.
- [ ] Add actual independent netcode corpus with documented provenance.
- [x] Implement tiny conditional cardinality oracle and schema declaration (research v0/v1).
- [x] Implement first checked Direct consumer with an internal decode+compute baseline (raw batch; external framing and tuned competitor pending).
- [ ] Measure and report both gains and losses; no universal or novelty
      claim without independent prior-art survey and ablation.


CADC v1 implementation and measured raw batch / Direct results: [prototype report](../benchmarks/results/cadc-prototype.md). The live equality-context compiler and Direct count are experimental; no stable wire format or general performance claim.
