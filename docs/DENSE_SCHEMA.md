# Dense schema specialization: wire and hardware profiles

The generated header retains the checked aligned per-bucket APIs and adds:
- schema_size(n,&bytes): exact byte extent for n records.
- schema_pack(values,n,elements,dst,capacity,&written): record-major uint64_t digits, caller-owned disjoint buffers.
- schema_unpack(src,len,n,out,elements): exact-length canonical decode; rejects out-of-range bucket ranks and nonzero final padding before writing any output.

Each record concatenates buckets in schema order, each bucket is the minimum fixed bit width bit_length(product-1); each rank is least-significant-bit first. Records concatenate without alignment. Only the final byte has zero padding. Empty/singleton schemas consume zero bits. Known schema and count are external context; no version, checksum or authentication is carried. A standalone container remains a separate future contract. Size uses checked size_t bit count (may conservatively reject theoretical extents near SIZE_MAX); output array capacity is in uint64_t elements. No heap. Dense unpack uses bounded scalar bucket scratch and does not yet vectorize packed byte extraction. Aligned batch input/output are word arrays, with field-major output.

## Exact bounded reciprocal

For a fixed prefix divisor d, rank range [0,M], B=2^w and m=ceil(B/d), q(x)=floor(x*m/B) never underestimates floor(x/d). At fixed true quotient k, the error test x*m-(k+1)*B grows with x. At successive full quotient intervals' last points it grows by d*m-B>=0. Hence it is sufficient and necessary to check x=M and x=floor(M/d)*d-1 (for M>=d). If both agree, use the ceil multiply without correction; otherwise use the exact floor-multiply plus one correction. Power-of-two prefixes use shifts; constant and terminal prefixes are erased. This is a bounded proof for the chosen multiply/shift form, not a general minimum instruction proof. Independent tests exhaust all bounds/divisors for word widths 2–7 and compare generated native/SIMD output against arbitrary precision.

## SIMD MR64

AVX2 four lanes, AArch64 NEON two lanes. For a=a1*2^32+a0, b=b1*2^32+b0:
t=a1*b0+high32(a0*b0); u=low32(t)+a0*b1;
high64(a*b)=a1*b1+high32(t)+high32(u).
Low64 is a0*b0+(a1*b0+a0*b1)*2^32 mod 2^64. Products use widened 32-bit lane multiplies. Unsigned correction uses comparison masks. Compile-time ISA selection; no runtime dispatch. No data-dependent branches or indexed table lookup in vector extraction; validation, loops and tails remain. Constants may occupy constant pools. This is exact arithmetic, not a claim of superior speed on all architectures.

## Reproducible microbenchmark

Run on Linux x64 / ARM64:
```sh
python3 benchmarks/schema_bench.py
# on AVX2-capable host only:
python3 benchmarks/schema_bench.py --avx2
```

All four word decoders validate all input ranks and produce identical SoA uint32_t/uint64_t output. Sequential uses ordinary constant-divisor C, direct uses generated independent quotients, batch uses explicit SIMD when enabled, and tree uses the exact structural [factor-tree planner](FACTOR_TREE.md). GCC -O3 -fno-tree-vectorize prevents implicit SIMD in scalar comparison; explicit intrinsics remain. Median nine interleaved batches, warmed buffers, allocation and initial correctness checks outside timed region. Reports ns/record, GB/s of decoded output (not compressed-input throughput), isolated symbol sizes (not full header/lib size). Data is deterministic synthetic; no Zstd/LZ4 or real workload comparison, no dense-wire speed or energy claim. Dense bit count shown separately from aligned rank timings.

[Archived benchmark results and CI provenance](../benchmarks/results/2026-12-01-rank-word.md).
