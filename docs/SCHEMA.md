# Static schema specialization

Experimental offline generator, not a stable wire format. Input JSON is an ordered array of 0–64 positive integer cardinalities, each at most 2^w, w=32 or 64. Dynamic programming partitions contiguous fields with product <=2^w, minimizing sum of bit_length(product-1), then bucket count and deterministic boundaries. This is exact only for fixed field order, contiguous buckets and this cost function; not general bin packing or the global arbitrary-precision bound. Actual current API stores aligned u32/u64 rank words, so the exact bit total is a planning metric, not yet actual wire length.

For a bucket with prefixes P_i=product_{j<i} R_j and rank x=sum_i d_i P_i, Q_i=floor(x/P_i). Then d_i=Q_i-R_i Q_{i+1}, since floor(floor(x/P_i)/R_i)=floor(x/P_{i+1}). Each quotient depends on x, not the previous quotient. Constant quotient 0 for terminal prefix, identity for 1, shifts for powers of two, otherwise exact reciprocal multiply and correction. Neighboring digits share quotient expressions (SEC-inspired common-subexpression reuse); the dependency graph has no digit-to-digit serial chain. This trades more arithmetic for parallelism; speed is not guaranteed. Known schema is compiled into code; external schema agreement is necessary.

Header generation:
```sh
python3 generator/schema.py examples/radices.json codec.h --word 32 --name game
```

Per bucket game_b0_rank(digits,&rank), game_b0_decode(rank,digits), game_b0_decode_batch(ranks,n,out,capacity_elements). Scalar uint32_t when cardinality <=2^32, otherwise uint64_t. Batch output is field-major (out[field*n+row]), callers provide live, disjoint arrays of appropriate extents. Validates all rank words and capacity before writing. Empty schema has no buckets. No malloc, runtime plan, tags, or external runtime generator. Generated unchecked helpers are internal and require verified ranks. No byte framing, endian conversion, dense bitstream packing, or runtime ISA detection yet.

MR32 uses eight lanes on AVX2 and four on NEON, with widened 32x32 multiplication, exact high-half extraction and unsigned correction. Scalar MR64 uses portable 32-bit limbs for mulhi64. Compile-time ISA selection; build for baseline when the target hardware is not known. Vector body has no data-dependent control flow or indexed lookup tables; validation, loops and tail handling do branch. Constants may reside in compiler constant pools. MR64 SIMD, code generation for constrained languages, energy and performance benchmarks pending. No size or throughput target is claimed.

Prior art: [schema-driven bitpacking](https://github.com/mas-bandwidth/serialize), [Arrow SIMD layout](https://arrow.apache.org/overview/), [correct-by-construction serialization](https://pit-claudel.fr/clement/MSc/), [vectorized integer decoding](https://doi.org/10.1002/spe.2203). Independent prefix quotient identity and dynamic programming are standard algebraic techniques. Research goal: prove and measure a specific advantage in finite-schema cardinality, dependency depth and total deployment cost over matched baselines, not priority claims about schema code generation alone.
