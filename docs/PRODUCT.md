# Niron-NiCE direction and product roadmap

## Where we are going

NiCE should make bounded structured data cheaper to transmit and fast to reconstruct with predictable memory. The primary product is an allocation-free packer for GameDev/netcode in C99, C++ and the browser. Embedded telemetry is a second use case for ESP32/STM32-style limits. Keep both deployment goals tied to real data, portable scalar support and measured hardware profiles.

Priority for the wider Niron project is SDO and the supporting Genesis, NiCE and Bootstrap projects, starting with NiCE. SDO remains an independent systems language. Genesis supplies the low-level code generation and bootstrap tools, while Bootstrap checks offline byte-for-byte reproduction. Lang has its own direction and is paused. NiCE should work as a standalone library and can supply bounded codecs to Genesis and SDO.

## Research gates before productization

- **Rate.** Approach the entropy of an explicit source model conditioned on what the decoder actually knows. Count complete wire bytes, including dictionaries, model tables, schema identifiers, framing, checksums and padding when transmitted. Test on held-out data. Distinguish theoretical cardinality, empirical entropy and achieved size. Retain the report of losing cases.
- **Model and parsing.** Use mixed-radix and adaptive dense/sparse profiles for known bounds. For correlations across records compare limited history, causal delta, bounded shared dictionaries, recent-offset coding and conditional literals. Compare greedy parsing with cost-aware parsing and separate gains from representation, token choices and entropy coding. Retain the simple checked fallback when a more complex mode loses. Explore stronger maximum-ratio profiles after the bounded performance baseline is established.
- **Throughput.** Measure single-thread bulk-copy throughput and cache-resident paths on the same host as the codec. Target the sustainable bandwidth of the applicable path, with mandatory input/output traffic and real consumers included. Benchmark table setup, CRC and copy costs separately. Evaluate interleaved rANS states, AVX2/NEON, WASM SIMD, VBMI2 masked expansion on supported x86-64, and size-dependent non-temporal stores. Select profiles from measured end-to-end results with scalar fallback. Zero allocation is a heap property; account separately for live history, tables, stack, input and staged output.
- **SDO compatibility.** Use bounded windows, verifiable spans, deterministic integer formats, explicit scratch budgets and safe publication of checked output. Keep architecture-specific fast paths equivalent to the scalar implementation. Preserve reproducibility and portable operation on Linux and Windows, with x86-64 and AArch64 verification where available.
- **Initial acceptance.** Reach Zstd-3 size and checked decode time together on the predeclared Genesis and held-out SDO corpora under matched output, framing and integrity requirements. Keep Zstd-19, trained Zstd dictionaries and LZ4 HC as stronger size baselines. Raw/bit-packed modes have a separate bandwidth goal. Treat the embedded code-size budget as a measured trade-off, including a sub-2-KiB profile if useful and attainable.

[Current native NZR1 measurements](../benchmarks/results/2026-12-11-nzr-native.md) and [technical milestones](ROADMAP.md).

## Product path after the research gates

1. Build a five-minute path for new users. Generate a single-file C99/C++ header with a one-translation-unit implementation option. Verify that generated artifacts build and link in C and C++. Provide a game snapshot and an ESP32/STM32-style temperature/pressure example, including bounds checks and practical error handling. Provide a WASM/browser example using the same snapshot bytes.
2. Put a short RU/EN quickstart, measured results, and linking instructions at the top of the README. Prepare a Conan recipe, vcpkg port, Rust crate and npm/WASM package. Test packaging locally or in CI. Coordinate ownership and authentication before registry publication.
3. Freeze the v1 contract after interoperability, fuzzing, cross-platform and compatibility checks. Decide how the discriminator/version byte relates to schema identifiers, counts, checksums and lengths. Document when those fields are supplied externally and count any such metadata in self-contained results. Reserve undefined modes, reject unknown versions, define canonical encoding and publish golden vectors. Build and verify signed v1.0.0 release assets with checksums, binaries and the single header.
4. Prepare Show HN, Reddit and Habr material once the release exists. Include the reproducible commands, benchmarks on both architectures and losing cases. Gather feedback on decoding latency, schema ergonomics and integration.

## Flagship benchmark

Use 60 Hz snapshots of 64 players and a 1,000-entity scenario, plus smaller independent packets and a stream of snapshots with realistic change patterns. Include both deterministic synthetic distributions and a recorded workload with documented provenance. Use one command such as `./benchmarks/run_all.sh` to print the generated Markdown table.

| Field | Cardinality | Independent fixed width |
|---|---:|---:|
| Entity type | 16 | 4 |
| State flags | 8 | 3 |
| Team | 4 | 2 |
| Health | 101 | 7 |
| Ammo | 31 | 5 |
| Action rank | 21 | 5 |

The six-field schema contains 33,664,512 states, slightly more than 2^25. Independent bitpacking and one complete-record mixed-radix rank both take 26 bits, or 3,250 bytes for 1,000 records. A single joint rank for 1,000 records has a theoretical minimum of 25,005 bits, or 3,126 byte-aligned payload bytes. That minimum is for a uniform admissible set, excludes metadata and requires an implementation that ranks records jointly. It is not a measured package size.

Compare raw C layout with actual sizeof, tuned checked bitpacking, Protobuf via nanopb, FlatBuffers, Zstd level 1 and 3, and NiCE scalar, AVX2 and NEON. Report encoded wire bytes, encode/decode ns per record and per packet, allocations in steady-state and setup, peak workspace and output bytes. Match source and materialized output types, validation and checksum semantics, and report framing and dictionaries. Both raw memcpy and zero-copy access can be useful separate rows when their API contracts differ. Pin versions and publish CPU, compiler, flags, cache sizes and method. Promote measured results only.

Put the measured flagship table immediately after the README introduction in both languages. Include raw-baseline savings, bytes per packet, ns per record, ns per packet and GB/s where helpful. Distinguish heap bytes from workspace and report sizes, validation and throughput separately for the telemetry and netcode examples. Do not turn illustrative target numbers into benchmark results.

## Competitive research and release decision

The goal is leadership in a clearly specified workload, not a claim that one
codec beats all codecs on every input. Preserve the existing checked formats,
C99, zero dynamic allocation, bounded state, explicit ownership and scalar
fallbacks. Treat the full resource envelope (wire bytes, latency, throughput,
code + read-only tables, stack, workspace, energy where measurable) as a
Pareto frontier. Never trade away an existing supported use case silently.

- First close the NZR1 checked decode gap and Genesis size gap on the pinned
  corpora; test on held-out workloads before changing a default. Compare compact
  and direct tables, bytewise and slicing CRC, token parsing costs and bounded
  context models independently. Keep checksum coverage, wire bytes and staged
  output semantics identical for same-wire optimizations.
- Then test conditional cardinality and block ranking against tuned schema
  bitpacking, bounded dictionaries, rANS/FSE-style entropy models and realistic
  temporal changes. Measure complete wire cost including any side information;
  count previous snapshots and shared schema as explicit dependencies.
- For netcode use small independent packets (including 1, 8, 16, 64 and 128
  entities), larger snapshots, sparse updates, dense bursts and packet loss /
  baseline resynchronization. Include identifiers, positions and realistic
  change distributions in a separate workload, not just six tiny fields.
  Report p50/p95/p99 packet latency, cold and reused context, throughput,
  encoders as well as decoders, and exact materialized outputs.
- A strong result is a reproducible Pareto advantage over optimized competitors
  in a predeclared target workload; novelty requires prior-art comparison and
  an ablation isolating the new mechanism. No first-ever or universal claim
  from a synthetic table. Publish losses and uncertainty.
- The simple default API must provide overflow-safe capacity calculation,
  explicit caller-owned spans, errors and a documented staging/publication
  contract. Automatic offline tuning must be optional, reproducible and usable
  when cross-compiling. Keep expert controls and identical wire semantics.
- Do not merge the research profile as a stable wire contract or tag v1.0 until
  correctness, cross-platform interoperability, performance and integration
  gates have evidence. Improve the maximum-ratio profile after the latency
  baseline, independently of the compact embedded profile.

## SDO-aware six-profile architecture (research extension)

[Research architecture and implementation gates](SDO_RESEARCH.md) specify
Tiny/Fast/Dense/Balanced/Direct/Archive, conditional cardinality,
Cardinality-Aware Dataflow Compiler (CADC) and verified Direct consumers.
These are goals and experiments, not existing general-purpose implementations.
Maintain the existing core SDO and Genesis constraints, preserve all
verified wire contracts, and distinguish mathematical minima from real
frame bytes and end-to-end useful-result latency. The research plan also
records the circular recency losing cases and prioritizes measured bottlenecks.
