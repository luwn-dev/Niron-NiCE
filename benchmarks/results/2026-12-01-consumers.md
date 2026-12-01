# Narrow and fused consumers — matched benchmark

[CI 46598524840](https://github.com/luwn-dev/Niron-NiCE/actions/runs/46598524840), source 9f472c8215fad6a5a1caa7e802227c58bbe90850. All ten jobs passed. Seven schemas, seven row counts, three distributions and five selected/forced modes (735 cases), exact-size input buffers, sanitizer checks, all four wire modes, u8/u16/u32/u64, modular sum including full-range u64 and invalid narrowing rejection.

The same wire bytes are decoded in one process, 16384 synthetic records, seven interleaved timing samples, four repetitions, median ns/row. Convert: checked u64 decode followed by conversion into the same narrow array. Narrow: direct checked narrow output. Materialize_sum: checked u64 decode then modulo-u64 sum. Fused_sum: same checked scalar result without an input-sized output array. Allocation, packing and initial correctness checks excluded. GCC -O3 -fno-tree-vectorize; isolated object sections at -Os, not total linked code. No claim about arbitrary reductions, real workloads, or external compressor performance. 

## x86-64

```text
SCHEMA base21x7 output_bits 8
CONSUMER uniform 63489 bytes convert 7.593 narrow 5.949 materialize_sum 8.112 fused_sum 6.667 ns/row
CONSUMER sparse90 14025 bytes convert 31.566 narrow 29.704 materialize_sum 31.459 fused_sum 14.692 ns/row
CONSUMER runs32 2689 bytes convert 2.554 narrow 1.214 materialize_sum 3.069 fused_sum 0.153 ns/row
CONSUMER_SIZE wide 4238 0 0
CONSUMER_SIZE narrow 3975 0 0
CONSUMER_SIZE sum 3633 0 0
SCHEMA records5 output_bits 16
CONSUMER uniform 126977 bytes convert 13.346 narrow 11.811 materialize_sum 13.325 fused_sum 12.197 ns/row
CONSUMER sparse90 18715 bytes convert 23.328 narrow 22.332 materialize_sum 23.121 fused_sum 10.485 ns/row
CONSUMER runs32 4737 bytes convert 2.018 narrow 1.034 materialize_sum 2.317 fused_sum 0.121 ns/row
CONSUMER_SIZE wide 4347 0 0
CONSUMER_SIZE narrow 3953 0 0
CONSUMER_SIZE sum 3565 0 0
SCHEMA ternary40 output_bits 8
CONSUMER uniform 131073 bytes convert 38.951 narrow 26.756 materialize_sum 39.284 fused_sum 28.375 ns/row
CONSUMER sparse90 35799 bytes convert 73.501 narrow 51.677 materialize_sum 72.986 fused_sum 17.210 ns/row
CONSUMER runs32 4737 bytes convert 24.335 narrow 1.676 materialize_sum 24.168 fused_sum 0.894 ns/row
CONSUMER_SIZE wide 5460 0 0
CONSUMER_SIZE narrow 4919 0 0
CONSUMER_SIZE sum 4463 0 0
SCHEMA game output_bits 8
CONSUMER uniform 53249 bytes convert 5.621 narrow 4.166 materialize_sum 6.112 fused_sum 4.985 ns/row
CONSUMER sparse90 10655 bytes convert 26.612 narrow 25.171 materialize_sum 26.553 fused_sum 12.285 ns/row
CONSUMER runs32 2689 bytes convert 2.224 narrow 0.917 materialize_sum 2.652 fused_sum 0.118 ns/row
CONSUMER_SIZE wide 4194 0 0
CONSUMER_SIZE narrow 3926 0 0
CONSUMER_SIZE sum 3593 0 0
SCHEMA telemetry output_bits 16
CONSUMER uniform 86017 bytes convert 5.703 narrow 4.283 materialize_sum 6.319 fused_sum 4.971 ns/row
CONSUMER sparse90 14363 bytes convert 27.929 narrow 26.602 materialize_sum 28.123 fused_sum 12.618 ns/row
CONSUMER runs32 3713 bytes convert 2.227 narrow 0.906 materialize_sum 2.585 fused_sum 0.122 ns/row
CONSUMER_SIZE wide 4240 0 0
CONSUMER_SIZE narrow 3962 0 0
CONSUMER_SIZE sum 3616 0 0
```

## AArch64

```text
SCHEMA base21x7 output_bits 8
CONSUMER uniform 63489 bytes convert 7.375 narrow 4.889 materialize_sum 7.998 fused_sum 5.527 ns/row
CONSUMER sparse90 14025 bytes convert 28.244 narrow 25.223 materialize_sum 28.653 fused_sum 12.759 ns/row
CONSUMER runs32 2689 bytes convert 3.197 narrow 1.254 materialize_sum 3.726 fused_sum 0.143 ns/row
CONSUMER_SIZE wide 3972 0 0
CONSUMER_SIZE narrow 3776 0 0
CONSUMER_SIZE sum 3424 0 0
SCHEMA records5 output_bits 16
CONSUMER uniform 126977 bytes convert 16.050 narrow 14.209 materialize_sum 15.970 fused_sum 14.556 ns/row
CONSUMER sparse90 18715 bytes convert 20.840 narrow 18.710 materialize_sum 20.723 fused_sum 9.471 ns/row
CONSUMER runs32 4737 bytes convert 2.583 narrow 0.982 materialize_sum 2.567 fused_sum 0.131 ns/row
CONSUMER_SIZE wide 3972 0 0
CONSUMER_SIZE narrow 3672 0 0
CONSUMER_SIZE sum 3300 0 0
SCHEMA ternary40 output_bits 8
CONSUMER uniform 131073 bytes convert 50.792 narrow 34.910 materialize_sum 54.340 fused_sum 36.846 ns/row
CONSUMER sparse90 35799 bytes convert 59.668 narrow 40.954 materialize_sum 63.110 fused_sum 14.770 ns/row
CONSUMER runs32 4737 bytes convert 32.430 narrow 2.317 materialize_sum 36.144 fused_sum 1.083 ns/row
CONSUMER_SIZE wide 5016 0 0
CONSUMER_SIZE narrow 4504 0 0
CONSUMER_SIZE sum 3984 0 0
SCHEMA game output_bits 8
CONSUMER uniform 53249 bytes convert 6.191 narrow 3.880 materialize_sum 6.636 fused_sum 4.883 ns/row
CONSUMER sparse90 10655 bytes convert 22.840 narrow 20.685 materialize_sum 23.372 fused_sum 10.326 ns/row
CONSUMER runs32 2689 bytes convert 2.589 narrow 1.101 materialize_sum 3.046 fused_sum 0.131 ns/row
CONSUMER_SIZE wide 3928 0 0
CONSUMER_SIZE narrow 3756 0 0
CONSUMER_SIZE sum 3404 0 0
SCHEMA telemetry output_bits 16
CONSUMER uniform 86017 bytes convert 6.412 narrow 3.896 materialize_sum 6.467 fused_sum 4.605 ns/row
CONSUMER sparse90 14363 bytes convert 23.879 narrow 21.555 materialize_sum 24.057 fused_sum 10.887 ns/row
CONSUMER runs32 3713 bytes convert 3.031 narrow 1.102 materialize_sum 3.062 fused_sum 0.121 ns/row
CONSUMER_SIZE wide 3908 0 0
CONSUMER_SIZE narrow 3676 0 0
CONSUMER_SIZE sum 3368 0 0
```

## Contract and limitations

Narrow decoding uses a whole-frame validation pass before writing any output. Generation proves every field cardinality fits the selected uniform output type. Encoders still accept row-major u64 values; capacities are elements, not bytes. No change to wire. The fused sum uses a private u64 accumulator, publishes only on success, and validates every rank and length. For uniform power-of-two nonzero domains, position reconstruction is unnecessary; binary contributes k, ternary contributes k+popcount(values). In run mode sum the row once, multiply by run length. Dense and nonuniform sparse cases still need arithmetic extraction. The sum wraps modulo 2^64; it is not a floating-point neural network operation. The base static APIs in the generated header are unchanged. Compiler peak stack, linked sizes, external comparison and additional consumers remain open.
