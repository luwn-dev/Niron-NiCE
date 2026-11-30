# Roadmap

- [x] N01: preserve Genesis reference kernels and A2 images.
- [x] N02: checked portable C API for existing modes and size-first A2.
- [ ] N03: cross-platform CI, freestanding WASM and signed alpha distribution.
- [ ] N04: generalized mixed radix MR32/MR64 with overflow and canonicality checks.
- [ ] N05: exact reciprocal planner with range-specific proof and scalar baseline.
- [ ] N06: measured AVX2, NEON, WASM SIMD; scalar fallback.
- [ ] N07: adaptive plan including metadata, memory, latency and bitpacking fallback.
- [ ] N08: schema compiler; static and dynamic profiles, versioned .nice container.
- [ ] N09: reproducible comparisons with bitpacking, StreamVByte, LZ4, Zstd and embedded codecs using real and synthetic data; include losing cases and whole-library code/RAM.
- [ ] N10: public alpha, examples, browser demonstration and package registry checks.

Do not claim universal compression, first-ever mixed radix, or unmeasured speed. Preserve historical implementations and benchmark provenance. Publish only verified current artifacts, SHA-256 and signed provenance. Proposed package identifiers: niron-nice (PyPI/crates/npm), niron_nice (C), scoped @luwn-dev/niron-nice if available. Registry ownership and trademark clearance are separate checks.
