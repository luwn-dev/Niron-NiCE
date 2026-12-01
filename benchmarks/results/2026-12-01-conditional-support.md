# Conditional support: matched synthetic benchmarks

- Source: `b774b22417d11e2e7d27f0c2e5f07f5ebb83cfb9`; [CI run 46589539576](https://github.com/luwn-dev/Niron-NiCE/actions/runs/46589539576), all ten jobs passed.
- Ubuntu x86-64 and AArch64 runners. 16384 records per schema/distribution; same checked row-major u64 output, median of five measurements, four decode repetitions. Payload lengths include NiCE mode bytes; schema and record count are external. LZ4/Zstd pipelines include their respective encoded bytes and decoding to the same output. Synthetic distributions only; no claim about real workloads or general-purpose compression. The original independent fixed-field bitpacking is a scalar baseline, not a tuned SIMD competitor. Encoder timing is NiCE only. Runner timings are not controlled cross-run comparisons.
- Resource sizes are isolated compiled object sections at -Os, not total linked deployment sizes. Compiler stack reports are per-function static usage and sum of reported functions, not measured peak call-chain stack or total RAM. Caller buffers excluded. No input-sized scratch or heap allocation in generated NiCE codecs.
- Mode masks 1/3/7/15 enable respectively dense; dense/runs; dense/runs/sparse; all four modes. The size planner prunes disabled modes and candidates whose lower bound cannot beat the current minimum. All masks share the same decoder. Old adaptive mode 0/1/2 streams remain readable; old decoders cannot read the experimental mode 3 extension. A0/A2 and static schema formats are unchanged.

## x86-64

```text
COMPETITOR base21x7 bitpack_bits=35 nice_bits=31
DIST uniform rows=16384
PIPE bitpack 71680 bytes 13.100 ns/row 4.275 GB/s decoded
PIPE nice_direct 63488 bytes 8.724 ns/row 6.419 GB/s decoded
PIPE nice_tree 63488 bytes 6.162 ns/row 9.087 GB/s decoded
PIPE nice_simd 63488 bytes 6.788 ns/row 8.249 GB/s decoded
PIPE raw 917504 bytes 6.324 ns/row 8.855 GB/s decoded
PIPE nice_adaptive 63489 bytes 6.239 ns/row 8.975 GB/s decoded
PIPE nice_mask7 63489 bytes 6.077 ns/row 9.216 GB/s decoded
PIPE nice_mask3 63489 bytes 6.145 ns/row 9.113 GB/s decoded
PIPE lz4_raw 328158 bytes 22.513 ns/row 2.488 GB/s decoded
PIPE lz4_bitpack 71963 bytes 13.268 ns/row 4.221 GB/s decoded
PIPE lz4_nice 63738 bytes 6.117 ns/row 9.155 GB/s decoded
PIPE zstd_raw 80284 bytes 47.373 ns/row 1.182 GB/s decoded
PIPE zstd_bitpack 69317 bytes 17.008 ns/row 3.293 GB/s decoded
PIPE zstd_nice 63498 bytes 6.121 ns/row 9.149 GB/s decoded
ENCODE dense 9.872 ns/row
ENCODE mask1 11.780 ns/row
ENCODE mask3 12.730 ns/row
ENCODE mask7 15.064 ns/row
ENCODE mask15 27.177 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95992
DIST sparse90 rows=16384
PIPE bitpack 71680 bytes 13.077 ns/row 4.282 GB/s decoded
PIPE nice_direct 63488 bytes 8.729 ns/row 6.415 GB/s decoded
PIPE nice_tree 63488 bytes 6.141 ns/row 9.120 GB/s decoded
PIPE nice_simd 63488 bytes 6.816 ns/row 8.216 GB/s decoded
PIPE raw 917504 bytes 6.363 ns/row 8.801 GB/s decoded
PIPE nice_adaptive 14025 bytes 38.167 ns/row 1.467 GB/s decoded
PIPE nice_mask7 21387 bytes 22.585 ns/row 2.479 GB/s decoded
PIPE nice_mask3 61043 bytes 5.776 ns/row 9.696 GB/s decoded
PIPE lz4_raw 60244 bytes 18.363 ns/row 3.050 GB/s decoded
PIPE lz4_bitpack 30880 bytes 15.624 ns/row 3.584 GB/s decoded
PIPE lz4_nice 36121 bytes 7.893 ns/row 7.095 GB/s decoded
PIPE zstd_raw 27275 bytes 24.675 ns/row 2.270 GB/s decoded
PIPE zstd_bitpack 19969 bytes 17.406 ns/row 3.217 GB/s decoded
PIPE zstd_nice 28126 bytes 9.640 ns/row 5.809 GB/s decoded
ENCODE dense 10.020 ns/row
ENCODE mask1 11.612 ns/row
ENCODE mask3 20.757 ns/row
ENCODE mask7 45.357 ns/row
ENCODE mask15 67.637 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95992
DIST runs32 rows=16384
PIPE bitpack 71680 bytes 13.086 ns/row 4.280 GB/s decoded
PIPE nice_direct 63488 bytes 8.760 ns/row 6.393 GB/s decoded
PIPE nice_tree 63488 bytes 6.208 ns/row 9.021 GB/s decoded
PIPE nice_simd 63488 bytes 6.902 ns/row 8.114 GB/s decoded
PIPE raw 917504 bytes 6.301 ns/row 8.887 GB/s decoded
PIPE nice_adaptive 2689 bytes 1.190 ns/row 47.062 GB/s decoded
PIPE nice_mask7 2689 bytes 1.185 ns/row 47.240 GB/s decoded
PIPE nice_mask3 2689 bytes 1.186 ns/row 47.221 GB/s decoded
PIPE lz4_raw 10739 bytes 12.325 ns/row 4.544 GB/s decoded
PIPE lz4_bitpack 1119 bytes 13.237 ns/row 4.230 GB/s decoded
PIPE lz4_nice 4689 bytes 6.734 ns/row 8.316 GB/s decoded
PIPE zstd_raw 8982 bytes 16.292 ns/row 3.437 GB/s decoded
PIPE zstd_bitpack 1274 bytes 13.728 ns/row 4.079 GB/s decoded
PIPE zstd_nice 1095 bytes 6.921 ns/row 8.092 GB/s decoded
ENCODE dense 9.831 ns/row
ENCODE mask1 11.702 ns/row
ENCODE mask3 6.476 ns/row
ENCODE mask7 6.504 ns/row
ENCODE mask15 24.492 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95992
COMPETITOR records5 bitpack_bits=65 nice_bits=62
DIST uniform rows=16384
PIPE bitpack 133120 bytes 11.077 ns/row 3.611 GB/s decoded
PIPE nice_direct 126976 bytes 16.969 ns/row 2.357 GB/s decoded
PIPE nice_tree 126976 bytes 12.124 ns/row 3.299 GB/s decoded
PIPE nice_simd 126976 bytes 14.802 ns/row 2.702 GB/s decoded
PIPE raw 655360 bytes 3.399 ns/row 11.767 GB/s decoded
PIPE nice_adaptive 126977 bytes 12.179 ns/row 3.284 GB/s decoded
PIPE nice_mask7 126977 bytes 11.985 ns/row 3.337 GB/s decoded
PIPE nice_mask3 126977 bytes 11.905 ns/row 3.360 GB/s decoded
PIPE lz4_raw 299759 bytes 13.855 ns/row 2.887 GB/s decoded
PIPE lz4_bitpack 133643 bytes 11.356 ns/row 3.522 GB/s decoded
PIPE lz4_nice 127475 bytes 12.199 ns/row 3.279 GB/s decoded
PIPE zstd_raw 186606 bytes 36.484 ns/row 1.096 GB/s decoded
PIPE zstd_bitpack 133135 bytes 11.466 ns/row 3.489 GB/s decoded
PIPE zstd_nice 126988 bytes 12.213 ns/row 3.275 GB/s decoded
ENCODE dense 15.562 ns/row
ENCODE mask1 16.468 ns/row
ENCODE mask3 17.025 ns/row
ENCODE mask7 17.934 ns/row
ENCODE mask15 23.511 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95992
DIST sparse90 rows=16384
PIPE bitpack 133120 bytes 11.022 ns/row 3.629 GB/s decoded
PIPE nice_direct 126976 bytes 17.008 ns/row 2.352 GB/s decoded
PIPE nice_tree 126976 bytes 11.988 ns/row 3.337 GB/s decoded
PIPE nice_simd 126976 bytes 14.703 ns/row 2.720 GB/s decoded
PIPE raw 655360 bytes 3.514 ns/row 11.382 GB/s decoded
PIPE nice_adaptive 18715 bytes 30.034 ns/row 1.332 GB/s decoded
PIPE nice_mask7 23784 bytes 18.912 ns/row 2.115 GB/s decoded
PIPE nice_mask3 96861 bytes 5.521 ns/row 7.246 GB/s decoded
PIPE lz4_raw 52298 bytes 12.386 ns/row 3.229 GB/s decoded
PIPE lz4_bitpack 42111 bytes 14.263 ns/row 2.804 GB/s decoded
PIPE lz4_nice 47995 bytes 14.870 ns/row 2.690 GB/s decoded
PIPE zstd_raw 32045 bytes 18.434 ns/row 2.170 GB/s decoded
PIPE zstd_bitpack 29576 bytes 18.899 ns/row 2.117 GB/s decoded
PIPE zstd_nice 36904 bytes 19.051 ns/row 2.100 GB/s decoded
ENCODE dense 15.600 ns/row
ENCODE mask1 16.423 ns/row
ENCODE mask3 22.031 ns/row
ENCODE mask7 35.124 ns/row
ENCODE mask15 56.901 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95992
DIST runs32 rows=16384
PIPE bitpack 133120 bytes 11.071 ns/row 3.613 GB/s decoded
PIPE nice_direct 126976 bytes 17.207 ns/row 2.325 GB/s decoded
PIPE nice_tree 126976 bytes 12.050 ns/row 3.320 GB/s decoded
PIPE nice_simd 126976 bytes 14.692 ns/row 2.723 GB/s decoded
PIPE raw 655360 bytes 3.354 ns/row 11.927 GB/s decoded
PIPE nice_adaptive 4737 bytes 1.016 ns/row 39.362 GB/s decoded
PIPE nice_mask7 4737 bytes 1.016 ns/row 39.370 GB/s decoded
PIPE nice_mask3 4737 bytes 1.022 ns/row 39.136 GB/s decoded
PIPE lz4_raw 9576 bytes 9.836 ns/row 4.067 GB/s decoded
PIPE lz4_bitpack 25404 bytes 11.869 ns/row 3.370 GB/s decoded
PIPE lz4_nice 17950 bytes 14.316 ns/row 2.794 GB/s decoded
PIPE zstd_raw 2851 bytes 10.450 ns/row 3.828 GB/s decoded
PIPE zstd_bitpack 7708 bytes 13.748 ns/row 2.909 GB/s decoded
PIPE zstd_nice 15987 bytes 14.519 ns/row 2.755 GB/s decoded
ENCODE dense 15.553 ns/row
ENCODE mask1 16.496 ns/row
ENCODE mask3 5.039 ns/row
ENCODE mask7 5.032 ns/row
ENCODE mask15 16.155 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95992
COMPETITOR ternary40 bitpack_bits=80 nice_bits=64
DIST uniform rows=16384
PIPE bitpack 163840 bytes 31.628 ns/row 10.117 GB/s decoded
PIPE nice_direct 131072 bytes 71.555 ns/row 4.472 GB/s decoded
PIPE nice_tree 131072 bytes 27.236 ns/row 11.749 GB/s decoded
PIPE nice_simd 131072 bytes 36.168 ns/row 8.848 GB/s decoded
PIPE raw 5242880 bytes 44.425 ns/row 7.203 GB/s decoded
PIPE nice_adaptive 131073 bytes 26.944 ns/row 11.877 GB/s decoded
PIPE nice_mask7 131073 bytes 27.150 ns/row 11.786 GB/s decoded
PIPE nice_mask3 131073 bytes 27.057 ns/row 11.827 GB/s decoded
PIPE lz4_raw 1359096 bytes 190.851 ns/row 1.677 GB/s decoded
PIPE lz4_bitpack 164484 bytes 32.036 ns/row 9.989 GB/s decoded
PIPE lz4_nice 131587 bytes 27.607 ns/row 11.591 GB/s decoded
PIPE zstd_raw 318412 bytes 316.121 ns/row 1.012 GB/s decoded
PIPE zstd_bitpack 131358 bytes 40.245 ns/row 7.951 GB/s decoded
PIPE zstd_nice 131084 bytes 27.594 ns/row 11.597 GB/s decoded
ENCODE dense 25.468 ns/row
ENCODE mask1 44.269 ns/row
ENCODE mask3 50.815 ns/row
ENCODE mask7 190.673 ns/row
ENCODE mask15 316.488 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95992
DIST sparse90 rows=16384
PIPE bitpack 163840 bytes 31.692 ns/row 10.097 GB/s decoded
PIPE nice_direct 131072 bytes 71.052 ns/row 4.504 GB/s decoded
PIPE nice_tree 131072 bytes 27.000 ns/row 11.852 GB/s decoded
PIPE nice_simd 131072 bytes 37.491 ns/row 8.535 GB/s decoded
PIPE raw 5242880 bytes 44.391 ns/row 7.209 GB/s decoded
PIPE nice_adaptive 35799 bytes 111.987 ns/row 2.857 GB/s decoded
PIPE nice_mask7 87566 bytes 39.748 ns/row 8.051 GB/s decoded
PIPE nice_mask3 131073 bytes 27.678 ns/row 11.561 GB/s decoded
PIPE lz4_raw 245487 bytes 94.547 ns/row 3.385 GB/s decoded
PIPE lz4_bitpack 81611 bytes 36.132 ns/row 8.856 GB/s decoded
PIPE lz4_nice 100163 bytes 29.476 ns/row 10.856 GB/s decoded
PIPE zstd_raw 96129 bytes 122.229 ns/row 2.618 GB/s decoded
PIPE zstd_bitpack 49874 bytes 41.168 ns/row 7.773 GB/s decoded
PIPE zstd_nice 79718 bytes 34.266 ns/row 9.339 GB/s decoded
ENCODE dense 25.420 ns/row
ENCODE mask1 44.271 ns/row
ENCODE mask3 58.264 ns/row
ENCODE mask7 254.563 ns/row
ENCODE mask15 359.714 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95992
DIST runs32 rows=16384
PIPE bitpack 163840 bytes 31.650 ns/row 10.111 GB/s decoded
PIPE nice_direct 131072 bytes 71.317 ns/row 4.487 GB/s decoded
PIPE nice_tree 131072 bytes 27.123 ns/row 11.798 GB/s decoded
PIPE nice_simd 131072 bytes 36.232 ns/row 8.832 GB/s decoded
PIPE raw 5242880 bytes 44.406 ns/row 7.206 GB/s decoded
PIPE nice_adaptive 4737 bytes 12.754 ns/row 25.091 GB/s decoded
PIPE nice_mask7 4737 bytes 12.343 ns/row 25.926 GB/s decoded
PIPE nice_mask3 4737 bytes 12.636 ns/row 25.325 GB/s decoded
PIPE lz4_raw 29645 bytes 55.996 ns/row 5.715 GB/s decoded
PIPE lz4_bitpack 4109 bytes 37.590 ns/row 8.513 GB/s decoded
PIPE lz4_nice 3605 bytes 27.211 ns/row 11.760 GB/s decoded
PIPE zstd_raw 30435 bytes 100.804 ns/row 3.174 GB/s decoded
PIPE zstd_bitpack 716 bytes 38.125 ns/row 8.393 GB/s decoded
PIPE zstd_nice 643 bytes 27.499 ns/row 11.637 GB/s decoded
ENCODE dense 25.454 ns/row
ENCODE mask1 44.299 ns/row
ENCODE mask3 88.578 ns/row
ENCODE mask7 88.178 ns/row
ENCODE mask15 88.277 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95992
COMPETITOR game bitpack_bits=28 nice_bits=26
DIST uniform rows=16384
PIPE bitpack 57344 bytes 8.928 ns/row 5.376 GB/s decoded
PIPE nice_direct 53248 bytes 6.535 ns/row 7.345 GB/s decoded
PIPE nice_tree 53248 bytes 4.337 ns/row 11.068 GB/s decoded
PIPE nice_simd 53248 bytes 5.632 ns/row 8.522 GB/s decoded
PIPE raw 786432 bytes 4.414 ns/row 10.875 GB/s decoded
PIPE nice_adaptive 53249 bytes 4.372 ns/row 10.979 GB/s decoded
PIPE nice_mask7 53249 bytes 4.402 ns/row 10.903 GB/s decoded
PIPE nice_mask3 53249 bytes 4.297 ns/row 11.172 GB/s decoded
PIPE lz4_raw 270266 bytes 21.095 ns/row 2.275 GB/s decoded
PIPE lz4_bitpack 57570 bytes 9.055 ns/row 5.301 GB/s decoded
PIPE lz4_nice 53458 bytes 4.375 ns/row 10.970 GB/s decoded
PIPE zstd_raw 93578 bytes 43.028 ns/row 1.116 GB/s decoded
PIPE zstd_bitpack 56368 bytes 12.036 ns/row 3.988 GB/s decoded
PIPE zstd_nice 53258 bytes 4.385 ns/row 10.947 GB/s decoded
ENCODE dense 7.847 ns/row
ENCODE mask1 8.923 ns/row
ENCODE mask3 9.539 ns/row
ENCODE mask7 10.579 ns/row
ENCODE mask15 22.966 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
DIST sparse90 rows=16384
PIPE bitpack 57344 bytes 8.827 ns/row 5.438 GB/s decoded
PIPE nice_direct 53248 bytes 6.539 ns/row 7.341 GB/s decoded
PIPE nice_tree 53248 bytes 4.297 ns/row 11.171 GB/s decoded
PIPE nice_simd 53248 bytes 5.478 ns/row 8.762 GB/s decoded
PIPE raw 786432 bytes 4.398 ns/row 10.915 GB/s decoded
PIPE nice_adaptive 10655 bytes 33.706 ns/row 1.424 GB/s decoded
PIPE nice_mask7 17554 bytes 19.549 ns/row 2.455 GB/s decoded
PIPE nice_mask3 51326 bytes 4.720 ns/row 10.170 GB/s decoded
PIPE lz4_raw 46046 bytes 13.599 ns/row 3.530 GB/s decoded
PIPE lz4_bitpack 25520 bytes 10.753 ns/row 4.464 GB/s decoded
PIPE lz4_nice 27418 bytes 5.736 ns/row 8.368 GB/s decoded
PIPE zstd_raw 22795 bytes 18.213 ns/row 2.636 GB/s decoded
PIPE zstd_bitpack 15961 bytes 12.351 ns/row 3.886 GB/s decoded
PIPE zstd_nice 20826 bytes 7.438 ns/row 6.453 GB/s decoded
ENCODE dense 7.615 ns/row
ENCODE mask1 8.888 ns/row
ENCODE mask3 17.258 ns/row
ENCODE mask7 31.966 ns/row
ENCODE mask15 50.473 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
DIST runs32 rows=16384
PIPE bitpack 57344 bytes 8.878 ns/row 5.407 GB/s decoded
PIPE nice_direct 53248 bytes 6.491 ns/row 7.395 GB/s decoded
PIPE nice_tree 53248 bytes 4.313 ns/row 11.128 GB/s decoded
PIPE nice_simd 53248 bytes 5.480 ns/row 8.759 GB/s decoded
PIPE raw 786432 bytes 4.124 ns/row 11.638 GB/s decoded
PIPE nice_adaptive 2689 bytes 1.048 ns/row 45.794 GB/s decoded
PIPE nice_mask7 2689 bytes 1.034 ns/row 46.429 GB/s decoded
PIPE nice_mask3 2689 bytes 1.033 ns/row 46.450 GB/s decoded
PIPE lz4_raw 13691 bytes 6.396 ns/row 7.505 GB/s decoded
PIPE lz4_bitpack 5638 bytes 10.996 ns/row 4.365 GB/s decoded
PIPE lz4_nice 8710 bytes 6.007 ns/row 7.991 GB/s decoded
PIPE zstd_raw 36871 bytes 19.372 ns/row 2.478 GB/s decoded
PIPE zstd_bitpack 3928 bytes 11.065 ns/row 4.338 GB/s decoded
PIPE zstd_nice 6937 bytes 6.084 ns/row 7.889 GB/s decoded
ENCODE dense 7.600 ns/row
ENCODE mask1 8.886 ns/row
ENCODE mask3 5.758 ns/row
ENCODE mask7 5.747 ns/row
ENCODE mask15 17.610 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
COMPETITOR telemetry bitpack_bits=43 nice_bits=42
DIST uniform rows=16384
PIPE bitpack 88064 bytes 8.902 ns/row 5.392 GB/s decoded
PIPE nice_direct 86016 bytes 7.988 ns/row 6.009 GB/s decoded
PIPE nice_tree 86016 bytes 4.384 ns/row 10.948 GB/s decoded
PIPE nice_simd 86016 bytes 7.691 ns/row 6.241 GB/s decoded
PIPE raw 786432 bytes 4.268 ns/row 11.246 GB/s decoded
PIPE nice_adaptive 86017 bytes 4.272 ns/row 11.237 GB/s decoded
PIPE nice_mask7 86017 bytes 4.338 ns/row 11.065 GB/s decoded
PIPE nice_mask3 86017 bytes 4.466 ns/row 10.748 GB/s decoded
PIPE lz4_raw 301854 bytes 19.638 ns/row 2.444 GB/s decoded
PIPE lz4_bitpack 88411 bytes 9.127 ns/row 5.259 GB/s decoded
PIPE lz4_nice 86355 bytes 4.469 ns/row 10.740 GB/s decoded
PIPE zstd_raw 160542 bytes 49.025 ns/row 0.979 GB/s decoded
PIPE zstd_bitpack 88076 bytes 9.124 ns/row 5.261 GB/s decoded
PIPE zstd_nice 86028 bytes 4.465 ns/row 10.749 GB/s decoded
ENCODE dense 11.340 ns/row
ENCODE mask1 12.306 ns/row
ENCODE mask3 12.792 ns/row
ENCODE mask7 13.983 ns/row
ENCODE mask15 23.320 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
DIST sparse90 rows=16384
PIPE bitpack 88064 bytes 8.870 ns/row 5.411 GB/s decoded
PIPE nice_direct 86016 bytes 7.978 ns/row 6.017 GB/s decoded
PIPE nice_tree 86016 bytes 4.404 ns/row 10.900 GB/s decoded
PIPE nice_simd 86016 bytes 7.522 ns/row 6.381 GB/s decoded
PIPE raw 786432 bytes 4.462 ns/row 10.759 GB/s decoded
PIPE nice_adaptive 14363 bytes 33.527 ns/row 1.432 GB/s decoded
PIPE nice_mask7 20960 bytes 20.464 ns/row 2.346 GB/s decoded
PIPE nice_mask3 77612 bytes 5.239 ns/row 9.161 GB/s decoded
PIPE lz4_raw 52709 bytes 14.074 ns/row 3.411 GB/s decoded
PIPE lz4_bitpack 33670 bytes 11.163 ns/row 4.300 GB/s decoded
PIPE lz4_nice 37017 bytes 6.318 ns/row 7.598 GB/s decoded
PIPE zstd_raw 29274 bytes 21.022 ns/row 2.283 GB/s decoded
PIPE zstd_bitpack 23019 bytes 14.529 ns/row 3.304 GB/s decoded
PIPE zstd_nice 26955 bytes 9.347 ns/row 5.135 GB/s decoded
ENCODE dense 11.632 ns/row
ENCODE mask1 12.381 ns/row
ENCODE mask3 21.037 ns/row
ENCODE mask7 35.896 ns/row
ENCODE mask15 53.738 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
DIST runs32 rows=16384
PIPE bitpack 88064 bytes 8.919 ns/row 5.382 GB/s decoded
PIPE nice_direct 86016 bytes 7.951 ns/row 6.037 GB/s decoded
PIPE nice_tree 86016 bytes 4.443 ns/row 10.803 GB/s decoded
PIPE nice_simd 86016 bytes 7.642 ns/row 6.281 GB/s decoded
PIPE raw 786432 bytes 4.127 ns/row 11.631 GB/s decoded
PIPE nice_adaptive 3713 bytes 1.046 ns/row 45.898 GB/s decoded
PIPE nice_mask7 3713 bytes 1.036 ns/row 46.332 GB/s decoded
PIPE nice_mask3 3713 bytes 1.034 ns/row 46.419 GB/s decoded
PIPE lz4_raw 14025 bytes 6.281 ns/row 7.642 GB/s decoded
PIPE lz4_bitpack 24582 bytes 9.732 ns/row 4.932 GB/s decoded
PIPE lz4_nice 13315 bytes 5.913 ns/row 8.117 GB/s decoded
PIPE zstd_raw 31626 bytes 18.736 ns/row 2.562 GB/s decoded
PIPE zstd_bitpack 22555 bytes 9.798 ns/row 4.899 GB/s decoded
PIPE zstd_nice 11288 bytes 6.105 ns/row 7.863 GB/s decoded
ENCODE dense 11.344 ns/row
ENCODE mask1 12.286 ns/row
ENCODE mask3 5.857 ns/row
ENCODE mask7 5.770 ns/row
ENCODE mask15 18.125 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
RESOURCE base21x7 dense_decode text/data/bss 661 0 0 max_function_stack 88 sum_function_stack 96 stack_kinds static
UNDEFINED base21x7 dense_decode ''
RESOURCE base21x7 adaptive_decode text/data/bss 4223 0 0 max_function_stack 216 sum_function_stack 528 stack_kinds static
UNDEFINED base21x7 adaptive_decode ''
RESOURCE base21x7 adaptive_encode text/data/bss 3830 0 0 max_function_stack 192 sum_function_stack 456 stack_kinds static
UNDEFINED base21x7 adaptive_encode ''
RESOURCE base21x7 mask3_encode text/data/bss 3608 0 0 max_function_stack 192 sum_function_stack 408 stack_kinds static
UNDEFINED base21x7 mask3_encode ''
RESOURCE records5 dense_decode text/data/bss 661 0 0 max_function_stack 104 sum_function_stack 112 stack_kinds static
UNDEFINED records5 dense_decode ''
RESOURCE records5 adaptive_decode text/data/bss 4331 0 0 max_function_stack 200 sum_function_stack 552 stack_kinds static
UNDEFINED records5 adaptive_decode ''
RESOURCE records5 adaptive_encode text/data/bss 3809 0 0 max_function_stack 192 sum_function_stack 464 stack_kinds static
UNDEFINED records5 adaptive_encode ''
RESOURCE records5 mask3_encode text/data/bss 3591 0 0 max_function_stack 192 sum_function_stack 416 stack_kinds static
UNDEFINED records5 mask3_encode ''
RESOURCE ternary40 dense_decode text/data/bss 1427 0 0 max_function_stack 400 sum_function_stack 416 stack_kinds static
UNDEFINED ternary40 dense_decode ''
RESOURCE ternary40 adaptive_decode text/data/bss 5502 0 0 max_function_stack 440 sum_function_stack 1448 stack_kinds static
UNDEFINED ternary40 adaptive_decode ''
RESOURCE ternary40 adaptive_encode text/data/bss 5147 0 0 max_function_stack 168 sum_function_stack 384 stack_kinds static
UNDEFINED ternary40 adaptive_encode ''
RESOURCE ternary40 mask3_encode text/data/bss 4975 0 0 max_function_stack 168 sum_function_stack 352 stack_kinds static
UNDEFINED ternary40 mask3_encode ''
RESOURCE game dense_decode text/data/bss 614 0 0 max_function_stack 88 sum_function_stack 96 stack_kinds static
UNDEFINED game dense_decode ''
RESOURCE game adaptive_decode text/data/bss 4179 0 0 max_function_stack 216 sum_function_stack 512 stack_kinds static
UNDEFINED game adaptive_decode ''
RESOURCE game adaptive_encode text/data/bss 3792 0 0 max_function_stack 192 sum_function_stack 456 stack_kinds static
UNDEFINED game adaptive_encode ''
RESOURCE game mask3_encode text/data/bss 3573 0 0 max_function_stack 192 sum_function_stack 408 stack_kinds static
UNDEFINED game mask3_encode ''
RESOURCE telemetry dense_decode text/data/bss 620 0 0 max_function_stack 88 sum_function_stack 96 stack_kinds static
UNDEFINED telemetry dense_decode ''
RESOURCE telemetry adaptive_decode text/data/bss 4225 0 0 max_function_stack 216 sum_function_stack 576 stack_kinds static
UNDEFINED telemetry adaptive_decode ''
RESOURCE telemetry adaptive_encode text/data/bss 3802 0 0 max_function_stack 192 sum_function_stack 456 stack_kinds static
UNDEFINED telemetry adaptive_encode ''
RESOURCE telemetry mask3_encode text/data/bss 3583 0 0 max_function_stack 192 sum_function_stack 408 stack_kinds static
UNDEFINED telemetry mask3_encode ''
```

## AArch64

```text
COMPETITOR base21x7 bitpack_bits=35 nice_bits=31
DIST uniform rows=16384
PIPE bitpack 71680 bytes 10.230 ns/row 5.474 GB/s decoded
PIPE nice_direct 63488 bytes 6.357 ns/row 8.810 GB/s decoded
PIPE nice_tree 63488 bytes 4.997 ns/row 11.206 GB/s decoded
PIPE nice_simd 63488 bytes 7.715 ns/row 7.259 GB/s decoded
PIPE raw 917504 bytes 8.649 ns/row 6.475 GB/s decoded
PIPE nice_adaptive 63489 bytes 4.897 ns/row 11.435 GB/s decoded
PIPE nice_mask7 63489 bytes 5.124 ns/row 10.929 GB/s decoded
PIPE nice_mask3 63489 bytes 4.900 ns/row 11.428 GB/s decoded
PIPE lz4_raw 328158 bytes 26.575 ns/row 2.107 GB/s decoded
PIPE lz4_bitpack 71963 bytes 10.394 ns/row 5.388 GB/s decoded
PIPE lz4_nice 63738 bytes 5.133 ns/row 10.909 GB/s decoded
PIPE zstd_raw 80284 bytes 57.366 ns/row 0.976 GB/s decoded
PIPE zstd_bitpack 69317 bytes 16.038 ns/row 3.492 GB/s decoded
PIPE zstd_nice 63498 bytes 5.131 ns/row 10.915 GB/s decoded
ENCODE dense 11.209 ns/row
ENCODE mask1 12.875 ns/row
ENCODE mask3 13.979 ns/row
ENCODE mask7 18.150 ns/row
ENCODE mask15 31.726 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95984
DIST sparse90 rows=16384
PIPE bitpack 71680 bytes 10.130 ns/row 5.528 GB/s decoded
PIPE nice_direct 63488 bytes 6.454 ns/row 8.677 GB/s decoded
PIPE nice_tree 63488 bytes 5.005 ns/row 11.188 GB/s decoded
PIPE nice_simd 63488 bytes 7.664 ns/row 7.307 GB/s decoded
PIPE raw 917504 bytes 8.615 ns/row 6.500 GB/s decoded
PIPE nice_adaptive 14025 bytes 32.616 ns/row 1.717 GB/s decoded
PIPE nice_mask7 21387 bytes 17.368 ns/row 3.224 GB/s decoded
PIPE nice_mask3 61043 bytes 5.381 ns/row 10.407 GB/s decoded
PIPE lz4_raw 60244 bytes 18.071 ns/row 3.099 GB/s decoded
PIPE lz4_bitpack 30880 bytes 12.064 ns/row 4.642 GB/s decoded
PIPE lz4_nice 36121 bytes 6.829 ns/row 8.200 GB/s decoded
PIPE zstd_raw 27275 bytes 28.580 ns/row 1.959 GB/s decoded
PIPE zstd_bitpack 19969 bytes 15.046 ns/row 3.722 GB/s decoded
PIPE zstd_nice 28126 bytes 9.271 ns/row 6.040 GB/s decoded
ENCODE dense 11.176 ns/row
ENCODE mask1 12.825 ns/row
ENCODE mask3 20.409 ns/row
ENCODE mask7 32.734 ns/row
ENCODE mask15 47.993 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95984
DIST runs32 rows=16384
PIPE bitpack 71680 bytes 10.173 ns/row 5.505 GB/s decoded
PIPE nice_direct 63488 bytes 6.381 ns/row 8.776 GB/s decoded
PIPE nice_tree 63488 bytes 5.095 ns/row 10.991 GB/s decoded
PIPE nice_simd 63488 bytes 7.543 ns/row 7.424 GB/s decoded
PIPE raw 917504 bytes 8.622 ns/row 6.495 GB/s decoded
PIPE nice_adaptive 2689 bytes 0.889 ns/row 62.979 GB/s decoded
PIPE nice_mask7 2689 bytes 0.873 ns/row 64.159 GB/s decoded
PIPE nice_mask3 2689 bytes 0.875 ns/row 64.033 GB/s decoded
PIPE lz4_raw 10739 bytes 11.488 ns/row 4.875 GB/s decoded
PIPE lz4_bitpack 1119 bytes 10.257 ns/row 5.460 GB/s decoded
PIPE lz4_nice 4689 bytes 5.535 ns/row 10.118 GB/s decoded
PIPE zstd_raw 8982 bytes 17.176 ns/row 3.260 GB/s decoded
PIPE zstd_bitpack 1274 bytes 10.934 ns/row 5.122 GB/s decoded
PIPE zstd_nice 1095 bytes 5.648 ns/row 9.915 GB/s decoded
ENCODE dense 11.154 ns/row
ENCODE mask1 12.842 ns/row
ENCODE mask3 7.526 ns/row
ENCODE mask7 7.350 ns/row
ENCODE mask15 32.084 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95984
COMPETITOR records5 bitpack_bits=65 nice_bits=62
DIST uniform rows=16384
PIPE bitpack 133120 bytes 8.838 ns/row 4.526 GB/s decoded
PIPE nice_direct 126976 bytes 20.757 ns/row 1.927 GB/s decoded
PIPE nice_tree 126976 bytes 13.917 ns/row 2.874 GB/s decoded
PIPE nice_simd 126976 bytes 21.635 ns/row 1.849 GB/s decoded
PIPE raw 655360 bytes 6.003 ns/row 6.663 GB/s decoded
PIPE nice_adaptive 126977 bytes 14.217 ns/row 2.814 GB/s decoded
PIPE nice_mask7 126977 bytes 14.123 ns/row 2.832 GB/s decoded
PIPE nice_mask3 126977 bytes 14.135 ns/row 2.830 GB/s decoded
PIPE lz4_raw 299759 bytes 18.073 ns/row 2.213 GB/s decoded
PIPE lz4_bitpack 133643 bytes 9.229 ns/row 4.334 GB/s decoded
PIPE lz4_nice 127475 bytes 14.137 ns/row 2.830 GB/s decoded
PIPE zstd_raw 186606 bytes 42.502 ns/row 0.941 GB/s decoded
PIPE zstd_bitpack 133135 bytes 9.181 ns/row 4.357 GB/s decoded
PIPE zstd_nice 126988 bytes 14.183 ns/row 2.820 GB/s decoded
ENCODE dense 17.485 ns/row
ENCODE mask1 18.504 ns/row
ENCODE mask3 19.298 ns/row
ENCODE mask7 22.202 ns/row
ENCODE mask15 30.679 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95984
DIST sparse90 rows=16384
PIPE bitpack 133120 bytes 8.871 ns/row 4.509 GB/s decoded
PIPE nice_direct 126976 bytes 20.624 ns/row 1.940 GB/s decoded
PIPE nice_tree 126976 bytes 13.894 ns/row 2.879 GB/s decoded
PIPE nice_simd 126976 bytes 21.674 ns/row 1.846 GB/s decoded
PIPE raw 655360 bytes 6.130 ns/row 6.525 GB/s decoded
PIPE nice_adaptive 18715 bytes 24.313 ns/row 1.645 GB/s decoded
PIPE nice_mask7 23784 bytes 15.057 ns/row 2.656 GB/s decoded
PIPE nice_mask3 96861 bytes 5.428 ns/row 7.370 GB/s decoded
PIPE lz4_raw 52298 bytes 13.065 ns/row 3.062 GB/s decoded
PIPE lz4_bitpack 42111 bytes 11.812 ns/row 3.386 GB/s decoded
PIPE lz4_nice 47995 bytes 16.430 ns/row 2.435 GB/s decoded
PIPE zstd_raw 32045 bytes 20.865 ns/row 1.917 GB/s decoded
PIPE zstd_bitpack 29576 bytes 16.485 ns/row 2.426 GB/s decoded
PIPE zstd_nice 36904 bytes 21.134 ns/row 1.893 GB/s decoded
ENCODE dense 17.482 ns/row
ENCODE mask1 18.526 ns/row
ENCODE mask3 20.040 ns/row
ENCODE mask7 23.887 ns/row
ENCODE mask15 41.052 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95984
DIST runs32 rows=16384
PIPE bitpack 133120 bytes 8.899 ns/row 4.495 GB/s decoded
PIPE nice_direct 126976 bytes 20.685 ns/row 1.934 GB/s decoded
PIPE nice_tree 126976 bytes 13.833 ns/row 2.892 GB/s decoded
PIPE nice_simd 126976 bytes 21.627 ns/row 1.850 GB/s decoded
PIPE raw 655360 bytes 5.980 ns/row 6.689 GB/s decoded
PIPE nice_adaptive 4737 bytes 0.730 ns/row 54.786 GB/s decoded
PIPE nice_mask7 4737 bytes 0.729 ns/row 54.895 GB/s decoded
PIPE nice_mask3 4737 bytes 0.726 ns/row 55.098 GB/s decoded
PIPE lz4_raw 9576 bytes 8.474 ns/row 4.720 GB/s decoded
PIPE lz4_bitpack 25404 bytes 9.955 ns/row 4.018 GB/s decoded
PIPE lz4_nice 17950 bytes 15.373 ns/row 2.602 GB/s decoded
PIPE zstd_raw 2851 bytes 9.578 ns/row 4.176 GB/s decoded
PIPE zstd_bitpack 7708 bytes 11.936 ns/row 3.351 GB/s decoded
PIPE zstd_nice 15987 bytes 15.898 ns/row 2.516 GB/s decoded
ENCODE dense 17.479 ns/row
ENCODE mask1 18.574 ns/row
ENCODE mask3 5.348 ns/row
ENCODE mask7 5.299 ns/row
ENCODE mask15 21.911 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95984
COMPETITOR ternary40 bitpack_bits=80 nice_bits=64
DIST uniform rows=16384
PIPE bitpack 163840 bytes 24.766 ns/row 12.921 GB/s decoded
PIPE nice_direct 131072 bytes 76.060 ns/row 4.207 GB/s decoded
PIPE nice_tree 131072 bytes 37.504 ns/row 8.532 GB/s decoded
PIPE nice_simd 131072 bytes 38.014 ns/row 8.418 GB/s decoded
PIPE raw 5242880 bytes 53.843 ns/row 5.943 GB/s decoded
PIPE nice_adaptive 131073 bytes 37.734 ns/row 8.481 GB/s decoded
PIPE nice_mask7 131073 bytes 37.481 ns/row 8.538 GB/s decoded
PIPE nice_mask3 131073 bytes 37.538 ns/row 8.525 GB/s decoded
PIPE lz4_raw 1359096 bytes 177.554 ns/row 1.802 GB/s decoded
PIPE lz4_bitpack 164484 bytes 25.243 ns/row 12.677 GB/s decoded
PIPE lz4_nice 131587 bytes 38.152 ns/row 8.388 GB/s decoded
PIPE zstd_raw 318412 bytes 306.937 ns/row 1.043 GB/s decoded
PIPE zstd_bitpack 131358 bytes 43.106 ns/row 7.424 GB/s decoded
PIPE zstd_nice 131084 bytes 38.214 ns/row 8.374 GB/s decoded
ENCODE dense 19.584 ns/row
ENCODE mask1 32.918 ns/row
ENCODE mask3 36.792 ns/row
ENCODE mask7 117.809 ns/row
ENCODE mask15 217.083 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95984
DIST sparse90 rows=16384
PIPE bitpack 163840 bytes 24.806 ns/row 12.900 GB/s decoded
PIPE nice_direct 131072 bytes 76.031 ns/row 4.209 GB/s decoded
PIPE nice_tree 131072 bytes 37.438 ns/row 8.547 GB/s decoded
PIPE nice_simd 131072 bytes 38.049 ns/row 8.410 GB/s decoded
PIPE raw 5242880 bytes 53.621 ns/row 5.968 GB/s decoded
PIPE nice_adaptive 35799 bytes 87.081 ns/row 3.675 GB/s decoded
PIPE nice_mask7 87566 bytes 34.331 ns/row 9.321 GB/s decoded
PIPE nice_mask3 131073 bytes 37.426 ns/row 8.550 GB/s decoded
PIPE lz4_raw 245487 bytes 93.013 ns/row 3.440 GB/s decoded
PIPE lz4_bitpack 81611 bytes 29.258 ns/row 10.937 GB/s decoded
PIPE lz4_nice 100163 bytes 39.818 ns/row 8.036 GB/s decoded
PIPE zstd_raw 96129 bytes 135.626 ns/row 2.359 GB/s decoded
PIPE zstd_bitpack 49874 bytes 35.026 ns/row 9.136 GB/s decoded
PIPE zstd_nice 79718 bytes 46.737 ns/row 6.847 GB/s decoded
ENCODE dense 19.657 ns/row
ENCODE mask1 33.197 ns/row
ENCODE mask3 47.055 ns/row
ENCODE mask7 199.296 ns/row
ENCODE mask15 276.848 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95984
DIST runs32 rows=16384
PIPE bitpack 163840 bytes 24.804 ns/row 12.901 GB/s decoded
PIPE nice_direct 131072 bytes 76.279 ns/row 4.195 GB/s decoded
PIPE nice_tree 131072 bytes 37.443 ns/row 8.546 GB/s decoded
PIPE nice_simd 131072 bytes 38.091 ns/row 8.401 GB/s decoded
PIPE raw 5242880 bytes 54.035 ns/row 5.922 GB/s decoded
PIPE nice_adaptive 4737 bytes 19.048 ns/row 16.799 GB/s decoded
PIPE nice_mask7 4737 bytes 16.389 ns/row 19.525 GB/s decoded
PIPE nice_mask3 4737 bytes 16.328 ns/row 19.599 GB/s decoded
PIPE lz4_raw 29645 bytes 64.238 ns/row 4.981 GB/s decoded
PIPE lz4_bitpack 4109 bytes 28.755 ns/row 11.128 GB/s decoded
PIPE lz4_nice 3605 bytes 38.416 ns/row 8.330 GB/s decoded
PIPE zstd_raw 30435 bytes 87.700 ns/row 3.649 GB/s decoded
PIPE zstd_bitpack 716 bytes 29.321 ns/row 10.914 GB/s decoded
PIPE zstd_nice 643 bytes 38.619 ns/row 8.286 GB/s decoded
ENCODE dense 19.870 ns/row
ENCODE mask1 32.973 ns/row
ENCODE mask3 54.873 ns/row
ENCODE mask7 54.779 ns/row
ENCODE mask15 54.758 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95984
COMPETITOR game bitpack_bits=28 nice_bits=26
DIST uniform rows=16384
PIPE bitpack 57344 bytes 6.971 ns/row 6.886 GB/s decoded
PIPE nice_direct 53248 bytes 5.329 ns/row 9.007 GB/s decoded
PIPE nice_tree 53248 bytes 4.318 ns/row 11.116 GB/s decoded
PIPE nice_simd 53248 bytes 6.696 ns/row 7.169 GB/s decoded
PIPE raw 786432 bytes 7.510 ns/row 6.391 GB/s decoded
PIPE nice_adaptive 53249 bytes 4.281 ns/row 11.212 GB/s decoded
PIPE nice_mask7 53249 bytes 4.273 ns/row 11.233 GB/s decoded
PIPE nice_mask3 53249 bytes 4.262 ns/row 11.261 GB/s decoded
PIPE lz4_raw 270266 bytes 24.163 ns/row 1.986 GB/s decoded
PIPE lz4_bitpack 57570 bytes 6.996 ns/row 6.861 GB/s decoded
PIPE lz4_nice 53458 bytes 4.286 ns/row 11.200 GB/s decoded
PIPE zstd_raw 93578 bytes 50.118 ns/row 0.958 GB/s decoded
PIPE zstd_bitpack 56368 bytes 11.615 ns/row 4.133 GB/s decoded
PIPE zstd_nice 53258 bytes 4.310 ns/row 11.138 GB/s decoded
ENCODE dense 8.651 ns/row
ENCODE mask1 10.062 ns/row
ENCODE mask3 11.023 ns/row
ENCODE mask7 13.623 ns/row
ENCODE mask15 26.201 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
DIST sparse90 rows=16384
PIPE bitpack 57344 bytes 6.910 ns/row 6.947 GB/s decoded
PIPE nice_direct 53248 bytes 5.346 ns/row 8.979 GB/s decoded
PIPE nice_tree 53248 bytes 4.202 ns/row 11.424 GB/s decoded
PIPE nice_simd 53248 bytes 6.702 ns/row 7.162 GB/s decoded
PIPE raw 786432 bytes 7.344 ns/row 6.536 GB/s decoded
PIPE nice_adaptive 10655 bytes 26.503 ns/row 1.811 GB/s decoded
PIPE nice_mask7 17554 bytes 14.774 ns/row 3.249 GB/s decoded
PIPE nice_mask3 51326 bytes 4.294 ns/row 11.178 GB/s decoded
PIPE lz4_raw 46046 bytes 14.741 ns/row 3.256 GB/s decoded
PIPE lz4_bitpack 25520 bytes 8.787 ns/row 5.463 GB/s decoded
PIPE lz4_nice 27418 bytes 5.542 ns/row 8.661 GB/s decoded
PIPE zstd_raw 22795 bytes 22.683 ns/row 2.116 GB/s decoded
PIPE zstd_bitpack 15961 bytes 10.689 ns/row 4.491 GB/s decoded
PIPE zstd_nice 20826 bytes 7.693 ns/row 6.239 GB/s decoded
ENCODE dense 8.629 ns/row
ENCODE mask1 9.977 ns/row
ENCODE mask3 16.441 ns/row
ENCODE mask7 23.915 ns/row
ENCODE mask15 37.418 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
DIST runs32 rows=16384
PIPE bitpack 57344 bytes 6.859 ns/row 6.998 GB/s decoded
PIPE nice_direct 53248 bytes 5.405 ns/row 8.881 GB/s decoded
PIPE nice_tree 53248 bytes 4.325 ns/row 11.098 GB/s decoded
PIPE nice_simd 53248 bytes 6.676 ns/row 7.190 GB/s decoded
PIPE raw 786432 bytes 7.349 ns/row 6.532 GB/s decoded
PIPE nice_adaptive 2689 bytes 0.791 ns/row 60.670 GB/s decoded
PIPE nice_mask7 2689 bytes 0.711 ns/row 67.538 GB/s decoded
PIPE nice_mask3 2689 bytes 0.706 ns/row 68.028 GB/s decoded
PIPE lz4_raw 13691 bytes 9.850 ns/row 4.873 GB/s decoded
PIPE lz4_bitpack 5638 bytes 8.512 ns/row 5.639 GB/s decoded
PIPE lz4_nice 8710 bytes 5.310 ns/row 9.040 GB/s decoded
PIPE zstd_raw 36871 bytes 26.668 ns/row 1.800 GB/s decoded
PIPE zstd_bitpack 3928 bytes 8.709 ns/row 5.512 GB/s decoded
PIPE zstd_nice 6937 bytes 5.489 ns/row 8.745 GB/s decoded
ENCODE dense 8.634 ns/row
ENCODE mask1 10.154 ns/row
ENCODE mask3 6.308 ns/row
ENCODE mask7 6.195 ns/row
ENCODE mask15 23.352 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
COMPETITOR telemetry bitpack_bits=43 nice_bits=42
DIST uniform rows=16384
PIPE bitpack 88064 bytes 7.227 ns/row 6.641 GB/s decoded
PIPE nice_direct 86016 bytes 8.035 ns/row 5.974 GB/s decoded
PIPE nice_tree 86016 bytes 4.032 ns/row 11.903 GB/s decoded
PIPE nice_simd 86016 bytes 5.845 ns/row 8.212 GB/s decoded
PIPE raw 786432 bytes 7.199 ns/row 6.668 GB/s decoded
PIPE nice_adaptive 86017 bytes 4.025 ns/row 11.925 GB/s decoded
PIPE nice_mask7 86017 bytes 4.032 ns/row 11.905 GB/s decoded
PIPE nice_mask3 86017 bytes 4.034 ns/row 11.899 GB/s decoded
PIPE lz4_raw 301854 bytes 23.141 ns/row 2.074 GB/s decoded
PIPE lz4_bitpack 88411 bytes 7.579 ns/row 6.334 GB/s decoded
PIPE lz4_nice 86355 bytes 4.234 ns/row 11.336 GB/s decoded
PIPE zstd_raw 160542 bytes 55.236 ns/row 0.869 GB/s decoded
PIPE zstd_bitpack 88076 bytes 7.602 ns/row 6.314 GB/s decoded
PIPE zstd_nice 86028 bytes 4.195 ns/row 11.441 GB/s decoded
ENCODE dense 12.890 ns/row
ENCODE mask1 14.563 ns/row
ENCODE mask3 15.409 ns/row
ENCODE mask7 18.334 ns/row
ENCODE mask15 29.462 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
DIST sparse90 rows=16384
PIPE bitpack 88064 bytes 7.203 ns/row 6.664 GB/s decoded
PIPE nice_direct 86016 bytes 8.096 ns/row 5.929 GB/s decoded
PIPE nice_tree 86016 bytes 4.038 ns/row 11.887 GB/s decoded
PIPE nice_simd 86016 bytes 5.838 ns/row 8.222 GB/s decoded
PIPE raw 786432 bytes 7.001 ns/row 6.856 GB/s decoded
PIPE nice_adaptive 14363 bytes 26.743 ns/row 1.795 GB/s decoded
PIPE nice_mask7 20960 bytes 15.677 ns/row 3.062 GB/s decoded
PIPE nice_mask3 77612 bytes 4.762 ns/row 10.081 GB/s decoded
PIPE lz4_raw 52709 bytes 15.015 ns/row 3.197 GB/s decoded
PIPE lz4_bitpack 33670 bytes 9.255 ns/row 5.186 GB/s decoded
PIPE lz4_nice 37017 bytes 6.117 ns/row 7.847 GB/s decoded
PIPE zstd_raw 29274 bytes 23.279 ns/row 2.062 GB/s decoded
PIPE zstd_bitpack 23019 bytes 13.287 ns/row 3.613 GB/s decoded
PIPE zstd_nice 26955 bytes 9.515 ns/row 5.045 GB/s decoded
ENCODE dense 12.854 ns/row
ENCODE mask1 14.503 ns/row
ENCODE mask3 19.232 ns/row
ENCODE mask7 25.044 ns/row
ENCODE mask15 39.285 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
DIST runs32 rows=16384
PIPE bitpack 88064 bytes 7.213 ns/row 6.654 GB/s decoded
PIPE nice_direct 86016 bytes 8.037 ns/row 5.973 GB/s decoded
PIPE nice_tree 86016 bytes 4.024 ns/row 11.928 GB/s decoded
PIPE nice_simd 86016 bytes 5.832 ns/row 8.231 GB/s decoded
PIPE raw 786432 bytes 7.149 ns/row 6.714 GB/s decoded
PIPE nice_adaptive 3713 bytes 0.713 ns/row 67.330 GB/s decoded
PIPE nice_mask7 3713 bytes 0.700 ns/row 68.561 GB/s decoded
PIPE nice_mask3 3713 bytes 0.697 ns/row 68.839 GB/s decoded
PIPE lz4_raw 14025 bytes 9.591 ns/row 5.005 GB/s decoded
PIPE lz4_bitpack 24582 bytes 7.801 ns/row 6.153 GB/s decoded
PIPE lz4_nice 13315 bytes 5.076 ns/row 9.455 GB/s decoded
PIPE zstd_raw 31626 bytes 24.366 ns/row 1.970 GB/s decoded
PIPE zstd_bitpack 22555 bytes 7.947 ns/row 6.040 GB/s decoded
PIPE zstd_nice 11288 bytes 5.351 ns/row 8.970 GB/s decoded
ENCODE dense 12.919 ns/row
ENCODE mask1 14.584 ns/row
ENCODE mask3 6.389 ns/row
ENCODE mask7 6.536 ns/row
ENCODE mask15 24.709 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
RESOURCE base21x7 dense_decode text/data/bss 568 0 0 max_function_stack 64 sum_function_stack 64 stack_kinds static
UNDEFINED base21x7 dense_decode ''
RESOURCE base21x7 adaptive_decode text/data/bss 3936 0 0 max_function_stack 240 sum_function_stack 432 stack_kinds static
UNDEFINED base21x7 adaptive_decode ''
RESOURCE base21x7 adaptive_encode text/data/bss 3612 0 0 max_function_stack 192 sum_function_stack 368 stack_kinds static
UNDEFINED base21x7 adaptive_encode ''
RESOURCE base21x7 mask3_encode text/data/bss 3420 0 0 max_function_stack 192 sum_function_stack 352 stack_kinds static
UNDEFINED base21x7 mask3_encode ''
RESOURCE records5 dense_decode text/data/bss 540 0 0 max_function_stack 80 sum_function_stack 80 stack_kinds static
UNDEFINED records5 dense_decode ''
RESOURCE records5 adaptive_decode text/data/bss 3936 0 0 max_function_stack 224 sum_function_stack 464 stack_kinds static
UNDEFINED records5 adaptive_decode ''
RESOURCE records5 adaptive_encode text/data/bss 3504 0 0 max_function_stack 192 sum_function_stack 368 stack_kinds static
UNDEFINED records5 adaptive_encode ''
RESOURCE records5 mask3_encode text/data/bss 3304 0 0 max_function_stack 192 sum_function_stack 352 stack_kinds static
UNDEFINED records5 mask3_encode ''
RESOURCE ternary40 dense_decode text/data/bss 1108 0 0 max_function_stack 416 sum_function_stack 416 stack_kinds static
UNDEFINED ternary40 dense_decode ''
RESOURCE ternary40 adaptive_decode text/data/bss 5076 0 0 max_function_stack 448 sum_function_stack 1408 stack_kinds static
UNDEFINED ternary40 adaptive_decode ''
RESOURCE ternary40 adaptive_encode text/data/bss 4964 0 0 max_function_stack 176 sum_function_stack 320 stack_kinds static
UNDEFINED ternary40 adaptive_encode ''
RESOURCE ternary40 mask3_encode text/data/bss 4732 0 0 max_function_stack 176 sum_function_stack 288 stack_kinds static
UNDEFINED ternary40 mask3_encode ''
RESOURCE game dense_decode text/data/bss 560 0 0 max_function_stack 80 sum_function_stack 80 stack_kinds static
UNDEFINED game dense_decode ''
RESOURCE game adaptive_decode text/data/bss 3892 0 0 max_function_stack 240 sum_function_stack 416 stack_kinds static
UNDEFINED game adaptive_decode ''
RESOURCE game adaptive_encode text/data/bss 3560 0 0 max_function_stack 192 sum_function_stack 368 stack_kinds static
UNDEFINED game adaptive_encode ''
RESOURCE game mask3_encode text/data/bss 3364 0 0 max_function_stack 192 sum_function_stack 352 stack_kinds static
UNDEFINED game mask3_encode ''
RESOURCE telemetry dense_decode text/data/bss 504 0 0 max_function_stack 64 sum_function_stack 64 stack_kinds static
UNDEFINED telemetry dense_decode ''
RESOURCE telemetry adaptive_decode text/data/bss 3872 0 0 max_function_stack 240 sum_function_stack 464 stack_kinds static
UNDEFINED telemetry adaptive_decode ''
RESOURCE telemetry adaptive_encode text/data/bss 3564 0 0 max_function_stack 192 sum_function_stack 368 stack_kinds static
UNDEFINED telemetry adaptive_encode ''
RESOURCE telemetry mask3_encode text/data/bss 3360 0 0 max_function_stack 192 sum_function_stack 352 stack_kinds static
UNDEFINED telemetry mask3_encode ''
```

## Interpretation

Conditional supports reduce sparse90 bytes in all five schemas relative to mask7 and the smallest measured LZ4/Zstd pipelines. These gains are distribution-specific. Conditional unranking remains slower on sparse90 than the fastest competing pipelines; mask3 and mask7 trade compressed size for speed. The adaptive decoder is larger than the dense-only object; no universal speed, size or novelty claim follows. Next priorities: faster support reconstruction, specialized decoders under explicit mode budgets, measured peak stack and linked code sizes, optimized SIMD bitpacking/StreamVByte, real data and matched external encode measurements.
