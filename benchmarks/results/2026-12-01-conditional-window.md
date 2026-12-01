# Matched conditional-window and restricted decoder measurements

Source: `c4433bfa6b0ce1672377c97f804021983555970f`, [CI 46594051129](https://github.com/luwn-dev/Niron-NiCE/actions/runs/46594051129), ten successful jobs. Baseline generator: `08e7adec32761ac6ebc2936b0dc2ed86cb9a19bf`. The two decoders execute in the same process, alternating order across nine samples of eight repetitions, median ns/row, 16384 rows per synthetic distribution, identical checked output and byte-identical compressed streams. Same compiler and flags (-O3 -fno-tree-vectorize), no timed allocation. The independent seed differs from the earlier competitor benchmark. Isolated decoder object sizes are -Os freestanding section totals, not full linked deployment sizes. Restricted profiles reject modes outside their configured set; they are not equivalent full decoders. No general-purpose or universal speed/size dominance claim.

## x86-64

```text
SCHEMA base21x7
MATCH uniform 63489 bytes old 7.629 new 7.617 ns/row
MATCH sparse90 14037 bytes old 35.692 new 26.937 ns/row
MATCH runs32 2689 bytes old 1.329 new 1.332 ns/row
SIZE old 4223 0 0
SIZE full 4238 0 0
SIZE mask1 1631 0 0
SIZE mask3 1925 0 0
SIZE mask7 2586 0 0
SCHEMA records5
MATCH uniform 126977 bytes old 13.383 new 13.363 ns/row
MATCH sparse90 18683 bytes old 25.595 new 18.503 ns/row
MATCH runs32 4737 bytes old 0.979 new 0.978 ns/row
SIZE old 4331 0 0
SIZE full 4347 0 0
SIZE mask1 1824 0 0
SIZE mask3 2110 0 0
SIZE mask7 2687 0 0
SCHEMA ternary40
MATCH uniform 131073 bytes old 40.755 new 40.724 ns/row
MATCH sparse90 35926 bytes old 103.822 new 49.447 ns/row
MATCH runs32 4737 bytes old 14.524 new 14.560 ns/row
SIZE old 5502 0 0
SIZE full 5460 0 0
SIZE mask1 2338 0 0
SIZE mask3 2768 0 0
SIZE mask7 3911 0 0
SCHEMA game
MATCH uniform 53249 bytes old 5.871 new 5.878 ns/row
MATCH sparse90 10827 bytes old 29.858 new 23.318 ns/row
MATCH runs32 2689 bytes old 1.053 new 1.048 ns/row
SIZE old 4179 0 0
SIZE full 4194 0 0
SIZE mask1 1522 0 0
SIZE mask3 1816 0 0
SIZE mask7 2542 0 0
SCHEMA telemetry
MATCH uniform 86017 bytes old 5.995 new 6.007 ns/row
MATCH sparse90 14544 bytes old 30.347 new 24.245 ns/row
MATCH runs32 3713 bytes old 1.102 new 1.103 ns/row
SIZE old 4225 0 0
SIZE full 4240 0 0
SIZE mask1 1588 0 0
SIZE mask3 1882 0 0
SIZE mask7 2588 0 0
```

### x86-64 external comparison and resource reports

```text
COMPETITOR base21x7 bitpack_bits=35 nice_bits=31
DIST uniform rows=16384
PIPE bitpack 71680 bytes 9.570 ns/row 5.852 GB/s decoded
PIPE nice_direct 63488 bytes 10.162 ns/row 5.510 GB/s decoded
PIPE nice_tree 63488 bytes 7.229 ns/row 7.747 GB/s decoded
PIPE nice_simd 63488 bytes 6.309 ns/row 8.876 GB/s decoded
PIPE raw 917504 bytes 7.109 ns/row 7.877 GB/s decoded
PIPE nice_adaptive 63489 bytes 7.866 ns/row 7.119 GB/s decoded
PIPE nice_mask7 63489 bytes 7.762 ns/row 7.214 GB/s decoded
PIPE nice_mask3 63489 bytes 7.878 ns/row 7.109 GB/s decoded
PIPE lz4_raw 328158 bytes 23.233 ns/row 2.410 GB/s decoded
PIPE lz4_bitpack 71963 bytes 9.693 ns/row 5.778 GB/s decoded
PIPE lz4_nice 63738 bytes 7.350 ns/row 7.619 GB/s decoded
PIPE zstd_raw 80284 bytes 53.322 ns/row 1.050 GB/s decoded
PIPE zstd_bitpack 69317 bytes 12.695 ns/row 4.411 GB/s decoded
PIPE zstd_nice 63498 bytes 7.360 ns/row 7.609 GB/s decoded
ENCODE dense 10.682 ns/row
ENCODE mask1 12.215 ns/row
ENCODE mask3 13.282 ns/row
ENCODE mask7 15.160 ns/row
ENCODE mask15 27.529 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95992
DIST sparse90 rows=16384
PIPE bitpack 71680 bytes 9.527 ns/row 5.878 GB/s decoded
PIPE nice_direct 63488 bytes 10.173 ns/row 5.505 GB/s decoded
PIPE nice_tree 63488 bytes 7.262 ns/row 7.712 GB/s decoded
PIPE nice_simd 63488 bytes 6.242 ns/row 8.971 GB/s decoded
PIPE raw 917504 bytes 6.876 ns/row 8.145 GB/s decoded
PIPE nice_adaptive 14025 bytes 26.803 ns/row 2.089 GB/s decoded
PIPE nice_mask7 21387 bytes 18.527 ns/row 3.023 GB/s decoded
PIPE nice_mask3 61043 bytes 7.146 ns/row 7.837 GB/s decoded
PIPE lz4_raw 60244 bytes 17.757 ns/row 3.154 GB/s decoded
PIPE lz4_bitpack 30880 bytes 11.137 ns/row 5.028 GB/s decoded
PIPE lz4_nice 36121 bytes 8.859 ns/row 6.322 GB/s decoded
PIPE zstd_raw 27275 bytes 24.486 ns/row 2.287 GB/s decoded
PIPE zstd_bitpack 19969 bytes 13.446 ns/row 4.165 GB/s decoded
PIPE zstd_nice 28126 bytes 10.725 ns/row 5.221 GB/s decoded
ENCODE dense 10.631 ns/row
ENCODE mask1 12.100 ns/row
ENCODE mask3 17.550 ns/row
ENCODE mask7 40.798 ns/row
ENCODE mask15 61.885 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95992
DIST runs32 rows=16384
PIPE bitpack 71680 bytes 9.543 ns/row 5.868 GB/s decoded
PIPE nice_direct 63488 bytes 10.152 ns/row 5.516 GB/s decoded
PIPE nice_tree 63488 bytes 7.386 ns/row 7.582 GB/s decoded
PIPE nice_simd 63488 bytes 6.130 ns/row 9.136 GB/s decoded
PIPE raw 917504 bytes 7.098 ns/row 7.889 GB/s decoded
PIPE nice_adaptive 2689 bytes 1.279 ns/row 43.798 GB/s decoded
PIPE nice_mask7 2689 bytes 1.267 ns/row 44.204 GB/s decoded
PIPE nice_mask3 2689 bytes 1.267 ns/row 44.188 GB/s decoded
PIPE lz4_raw 10739 bytes 14.027 ns/row 3.992 GB/s decoded
PIPE lz4_bitpack 1119 bytes 9.734 ns/row 5.753 GB/s decoded
PIPE lz4_nice 4689 bytes 7.983 ns/row 7.015 GB/s decoded
PIPE zstd_raw 8982 bytes 18.676 ns/row 2.998 GB/s decoded
PIPE zstd_bitpack 1274 bytes 10.325 ns/row 5.424 GB/s decoded
PIPE zstd_nice 1095 bytes 8.056 ns/row 6.952 GB/s decoded
ENCODE dense 10.729 ns/row
ENCODE mask1 12.124 ns/row
ENCODE mask3 5.962 ns/row
ENCODE mask7 5.890 ns/row
ENCODE mask15 28.029 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95992
COMPETITOR records5 bitpack_bits=65 nice_bits=62
DIST uniform rows=16384
PIPE bitpack 133120 bytes 8.433 ns/row 4.744 GB/s decoded
PIPE nice_direct 126976 bytes 18.939 ns/row 2.112 GB/s decoded
PIPE nice_tree 126976 bytes 13.115 ns/row 3.050 GB/s decoded
PIPE nice_simd 126976 bytes 13.260 ns/row 3.017 GB/s decoded
PIPE raw 655360 bytes 4.998 ns/row 8.002 GB/s decoded
PIPE nice_adaptive 126977 bytes 13.578 ns/row 2.946 GB/s decoded
PIPE nice_mask7 126977 bytes 13.587 ns/row 2.944 GB/s decoded
PIPE nice_mask3 126977 bytes 13.542 ns/row 2.954 GB/s decoded
PIPE lz4_raw 299759 bytes 15.571 ns/row 2.569 GB/s decoded
PIPE lz4_bitpack 133643 bytes 8.644 ns/row 4.627 GB/s decoded
PIPE lz4_nice 127475 bytes 13.454 ns/row 2.973 GB/s decoded
PIPE zstd_raw 186606 bytes 41.131 ns/row 0.972 GB/s decoded
PIPE zstd_bitpack 133135 bytes 8.813 ns/row 4.539 GB/s decoded
PIPE zstd_nice 126988 bytes 13.437 ns/row 2.977 GB/s decoded
ENCODE dense 22.202 ns/row
ENCODE mask1 19.696 ns/row
ENCODE mask3 20.994 ns/row
ENCODE mask7 22.108 ns/row
ENCODE mask15 29.798 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95992
DIST sparse90 rows=16384
PIPE bitpack 133120 bytes 8.318 ns/row 4.809 GB/s decoded
PIPE nice_direct 126976 bytes 18.887 ns/row 2.118 GB/s decoded
PIPE nice_tree 126976 bytes 13.157 ns/row 3.040 GB/s decoded
PIPE nice_simd 126976 bytes 13.330 ns/row 3.001 GB/s decoded
PIPE raw 655360 bytes 4.525 ns/row 8.839 GB/s decoded
PIPE nice_adaptive 18715 bytes 19.641 ns/row 2.037 GB/s decoded
PIPE nice_mask7 23784 bytes 15.530 ns/row 2.576 GB/s decoded
PIPE nice_mask3 96861 bytes 5.539 ns/row 7.221 GB/s decoded
PIPE lz4_raw 52298 bytes 11.224 ns/row 3.564 GB/s decoded
PIPE lz4_bitpack 42111 bytes 11.139 ns/row 3.591 GB/s decoded
PIPE lz4_nice 47995 bytes 15.467 ns/row 2.586 GB/s decoded
PIPE zstd_raw 32045 bytes 18.633 ns/row 2.147 GB/s decoded
PIPE zstd_bitpack 29576 bytes 14.702 ns/row 2.721 GB/s decoded
PIPE zstd_nice 36904 bytes 18.910 ns/row 2.115 GB/s decoded
ENCODE dense 22.285 ns/row
ENCODE mask1 19.621 ns/row
ENCODE mask3 14.676 ns/row
ENCODE mask7 31.874 ns/row
ENCODE mask15 51.635 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95992
DIST runs32 rows=16384
PIPE bitpack 133120 bytes 8.428 ns/row 4.746 GB/s decoded
PIPE nice_direct 126976 bytes 18.977 ns/row 2.108 GB/s decoded
PIPE nice_tree 126976 bytes 13.113 ns/row 3.050 GB/s decoded
PIPE nice_simd 126976 bytes 13.246 ns/row 3.020 GB/s decoded
PIPE raw 655360 bytes 4.496 ns/row 8.896 GB/s decoded
PIPE nice_adaptive 4737 bytes 1.001 ns/row 39.974 GB/s decoded
PIPE nice_mask7 4737 bytes 0.990 ns/row 40.400 GB/s decoded
PIPE nice_mask3 4737 bytes 0.990 ns/row 40.406 GB/s decoded
PIPE lz4_raw 9576 bytes 11.555 ns/row 3.462 GB/s decoded
PIPE lz4_bitpack 25404 bytes 9.302 ns/row 4.300 GB/s decoded
PIPE lz4_nice 17950 bytes 15.723 ns/row 2.544 GB/s decoded
PIPE zstd_raw 2851 bytes 12.316 ns/row 3.248 GB/s decoded
PIPE zstd_bitpack 7708 bytes 11.057 ns/row 3.618 GB/s decoded
PIPE zstd_nice 15987 bytes 16.066 ns/row 2.490 GB/s decoded
ENCODE dense 22.243 ns/row
ENCODE mask1 19.696 ns/row
ENCODE mask3 4.497 ns/row
ENCODE mask7 4.476 ns/row
ENCODE mask15 19.647 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95992
COMPETITOR ternary40 bitpack_bits=80 nice_bits=64
DIST uniform rows=16384
PIPE bitpack 163840 bytes 24.282 ns/row 13.178 GB/s decoded
PIPE nice_direct 131072 bytes 88.426 ns/row 3.619 GB/s decoded
PIPE nice_tree 131072 bytes 41.234 ns/row 7.761 GB/s decoded
PIPE nice_simd 131072 bytes 24.780 ns/row 12.914 GB/s decoded
PIPE raw 5242880 bytes 37.737 ns/row 8.480 GB/s decoded
PIPE nice_adaptive 131073 bytes 41.031 ns/row 7.799 GB/s decoded
PIPE nice_mask7 131073 bytes 41.316 ns/row 7.745 GB/s decoded
PIPE nice_mask3 131073 bytes 41.110 ns/row 7.784 GB/s decoded
PIPE lz4_raw 1359096 bytes 178.641 ns/row 1.791 GB/s decoded
PIPE lz4_bitpack 164484 bytes 24.584 ns/row 13.016 GB/s decoded
PIPE lz4_nice 131587 bytes 41.103 ns/row 7.785 GB/s decoded
PIPE zstd_raw 318412 bytes 307.736 ns/row 1.040 GB/s decoded
PIPE zstd_bitpack 131358 bytes 31.657 ns/row 10.108 GB/s decoded
PIPE zstd_nice 131084 bytes 41.142 ns/row 7.778 GB/s decoded
ENCODE dense 20.861 ns/row
ENCODE mask1 33.760 ns/row
ENCODE mask3 35.070 ns/row
ENCODE mask7 148.966 ns/row
ENCODE mask15 286.008 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95992
DIST sparse90 rows=16384
PIPE bitpack 163840 bytes 24.281 ns/row 13.179 GB/s decoded
PIPE nice_direct 131072 bytes 88.465 ns/row 3.617 GB/s decoded
PIPE nice_tree 131072 bytes 41.242 ns/row 7.759 GB/s decoded
PIPE nice_simd 131072 bytes 24.816 ns/row 12.895 GB/s decoded
PIPE raw 5242880 bytes 37.777 ns/row 8.471 GB/s decoded
PIPE nice_adaptive 35799 bytes 50.120 ns/row 6.385 GB/s decoded
PIPE nice_mask7 87566 bytes 31.279 ns/row 10.231 GB/s decoded
PIPE nice_mask3 131073 bytes 41.048 ns/row 7.796 GB/s decoded
PIPE lz4_raw 245487 bytes 85.489 ns/row 3.743 GB/s decoded
PIPE lz4_bitpack 81611 bytes 28.452 ns/row 11.247 GB/s decoded
PIPE lz4_nice 100163 bytes 42.692 ns/row 7.496 GB/s decoded
PIPE zstd_raw 96129 bytes 111.226 ns/row 2.877 GB/s decoded
PIPE zstd_bitpack 49874 bytes 34.308 ns/row 9.327 GB/s decoded
PIPE zstd_nice 79718 bytes 47.864 ns/row 6.686 GB/s decoded
ENCODE dense 21.103 ns/row
ENCODE mask1 33.771 ns/row
ENCODE mask3 41.878 ns/row
ENCODE mask7 212.208 ns/row
ENCODE mask15 308.615 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95992
DIST runs32 rows=16384
PIPE bitpack 163840 bytes 24.269 ns/row 13.185 GB/s decoded
PIPE nice_direct 131072 bytes 88.642 ns/row 3.610 GB/s decoded
PIPE nice_tree 131072 bytes 41.220 ns/row 7.763 GB/s decoded
PIPE nice_simd 131072 bytes 24.792 ns/row 12.907 GB/s decoded
PIPE raw 5242880 bytes 37.631 ns/row 8.504 GB/s decoded
PIPE nice_adaptive 4737 bytes 5.313 ns/row 60.232 GB/s decoded
PIPE nice_mask7 4737 bytes 5.309 ns/row 60.280 GB/s decoded
PIPE nice_mask3 4737 bytes 5.300 ns/row 60.374 GB/s decoded
PIPE lz4_raw 29645 bytes 44.727 ns/row 7.155 GB/s decoded
PIPE lz4_bitpack 4109 bytes 30.610 ns/row 10.454 GB/s decoded
PIPE lz4_nice 3605 bytes 41.389 ns/row 7.731 GB/s decoded
PIPE zstd_raw 30435 bytes 97.349 ns/row 3.287 GB/s decoded
PIPE zstd_bitpack 716 bytes 31.174 ns/row 10.265 GB/s decoded
PIPE zstd_nice 643 bytes 41.816 ns/row 7.653 GB/s decoded
ENCODE dense 20.933 ns/row
ENCODE mask1 34.167 ns/row
ENCODE mask3 67.456 ns/row
ENCODE mask7 68.556 ns/row
ENCODE mask15 67.574 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95992
COMPETITOR game bitpack_bits=28 nice_bits=26
DIST uniform rows=16384
PIPE bitpack 57344 bytes 6.393 ns/row 7.508 GB/s decoded
PIPE nice_direct 53248 bytes 7.899 ns/row 6.077 GB/s decoded
PIPE nice_tree 53248 bytes 5.947 ns/row 8.071 GB/s decoded
PIPE nice_simd 53248 bytes 5.095 ns/row 9.421 GB/s decoded
PIPE raw 786432 bytes 5.265 ns/row 9.117 GB/s decoded
PIPE nice_adaptive 53249 bytes 6.013 ns/row 7.982 GB/s decoded
PIPE nice_mask7 53249 bytes 5.944 ns/row 8.075 GB/s decoded
PIPE nice_mask3 53249 bytes 5.854 ns/row 8.200 GB/s decoded
PIPE lz4_raw 270266 bytes 21.522 ns/row 2.230 GB/s decoded
PIPE lz4_bitpack 57570 bytes 6.477 ns/row 7.411 GB/s decoded
PIPE lz4_nice 53458 bytes 6.064 ns/row 7.915 GB/s decoded
PIPE zstd_raw 93578 bytes 45.908 ns/row 1.046 GB/s decoded
PIPE zstd_bitpack 56368 bytes 8.802 ns/row 5.453 GB/s decoded
PIPE zstd_nice 53258 bytes 6.041 ns/row 7.945 GB/s decoded
ENCODE dense 9.868 ns/row
ENCODE mask1 10.914 ns/row
ENCODE mask3 12.072 ns/row
ENCODE mask7 13.354 ns/row
ENCODE mask15 24.303 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
DIST sparse90 rows=16384
PIPE bitpack 57344 bytes 6.514 ns/row 7.369 GB/s decoded
PIPE nice_direct 53248 bytes 7.786 ns/row 6.165 GB/s decoded
PIPE nice_tree 53248 bytes 5.934 ns/row 8.089 GB/s decoded
PIPE nice_simd 53248 bytes 5.219 ns/row 9.197 GB/s decoded
PIPE raw 786432 bytes 5.148 ns/row 9.323 GB/s decoded
PIPE nice_adaptive 10655 bytes 24.230 ns/row 1.981 GB/s decoded
PIPE nice_mask7 17554 bytes 16.202 ns/row 2.963 GB/s decoded
PIPE nice_mask3 51326 bytes 6.026 ns/row 7.965 GB/s decoded
PIPE lz4_raw 46046 bytes 12.497 ns/row 3.841 GB/s decoded
PIPE lz4_bitpack 25520 bytes 8.129 ns/row 5.905 GB/s decoded
PIPE lz4_nice 27418 bytes 7.221 ns/row 6.648 GB/s decoded
PIPE zstd_raw 22795 bytes 17.888 ns/row 2.683 GB/s decoded
PIPE zstd_bitpack 15961 bytes 9.704 ns/row 4.947 GB/s decoded
PIPE zstd_nice 20826 bytes 8.735 ns/row 5.495 GB/s decoded
ENCODE dense 9.926 ns/row
ENCODE mask1 10.992 ns/row
ENCODE mask3 11.951 ns/row
ENCODE mask7 28.961 ns/row
ENCODE mask15 47.491 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
DIST runs32 rows=16384
PIPE bitpack 57344 bytes 6.391 ns/row 7.511 GB/s decoded
PIPE nice_direct 53248 bytes 7.906 ns/row 6.071 GB/s decoded
PIPE nice_tree 53248 bytes 5.961 ns/row 8.053 GB/s decoded
PIPE nice_simd 53248 bytes 5.093 ns/row 9.425 GB/s decoded
PIPE raw 786432 bytes 4.996 ns/row 9.608 GB/s decoded
PIPE nice_adaptive 2689 bytes 1.094 ns/row 43.875 GB/s decoded
PIPE nice_mask7 2689 bytes 1.084 ns/row 44.289 GB/s decoded
PIPE nice_mask3 2689 bytes 1.088 ns/row 44.122 GB/s decoded
PIPE lz4_raw 13691 bytes 7.891 ns/row 6.083 GB/s decoded
PIPE lz4_bitpack 5638 bytes 8.682 ns/row 5.529 GB/s decoded
PIPE lz4_nice 8710 bytes 7.688 ns/row 6.243 GB/s decoded
PIPE zstd_raw 36871 bytes 23.098 ns/row 2.078 GB/s decoded
PIPE zstd_bitpack 3928 bytes 8.658 ns/row 5.544 GB/s decoded
PIPE zstd_nice 6937 bytes 7.881 ns/row 6.091 GB/s decoded
ENCODE dense 9.916 ns/row
ENCODE mask1 10.913 ns/row
ENCODE mask3 5.156 ns/row
ENCODE mask7 5.118 ns/row
ENCODE mask15 20.746 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
COMPETITOR telemetry bitpack_bits=43 nice_bits=42
DIST uniform rows=16384
PIPE bitpack 88064 bytes 6.842 ns/row 7.016 GB/s decoded
PIPE nice_direct 86016 bytes 11.916 ns/row 4.028 GB/s decoded
PIPE nice_tree 86016 bytes 5.725 ns/row 8.385 GB/s decoded
PIPE nice_simd 86016 bytes 6.794 ns/row 7.065 GB/s decoded
PIPE raw 786432 bytes 5.554 ns/row 8.643 GB/s decoded
PIPE nice_adaptive 86017 bytes 5.845 ns/row 8.212 GB/s decoded
PIPE nice_mask7 86017 bytes 5.846 ns/row 8.211 GB/s decoded
PIPE nice_mask3 86017 bytes 5.833 ns/row 8.229 GB/s decoded
PIPE lz4_raw 301854 bytes 20.856 ns/row 2.301 GB/s decoded
PIPE lz4_bitpack 88411 bytes 6.965 ns/row 6.891 GB/s decoded
PIPE lz4_nice 86355 bytes 5.883 ns/row 8.159 GB/s decoded
PIPE zstd_raw 160542 bytes 51.607 ns/row 0.930 GB/s decoded
PIPE zstd_bitpack 88076 bytes 6.967 ns/row 6.889 GB/s decoded
PIPE zstd_nice 86028 bytes 5.839 ns/row 8.220 GB/s decoded
ENCODE dense 14.563 ns/row
ENCODE mask1 15.943 ns/row
ENCODE mask3 16.817 ns/row
ENCODE mask7 18.468 ns/row
ENCODE mask15 28.475 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
DIST sparse90 rows=16384
PIPE bitpack 88064 bytes 6.856 ns/row 7.001 GB/s decoded
PIPE nice_direct 86016 bytes 11.969 ns/row 4.010 GB/s decoded
PIPE nice_tree 86016 bytes 5.858 ns/row 8.194 GB/s decoded
PIPE nice_simd 86016 bytes 6.802 ns/row 7.057 GB/s decoded
PIPE raw 786432 bytes 5.502 ns/row 8.725 GB/s decoded
PIPE nice_adaptive 14363 bytes 23.866 ns/row 2.011 GB/s decoded
PIPE nice_mask7 20960 bytes 16.556 ns/row 2.899 GB/s decoded
PIPE nice_mask3 77612 bytes 5.525 ns/row 8.688 GB/s decoded
PIPE lz4_raw 52709 bytes 13.304 ns/row 3.608 GB/s decoded
PIPE lz4_bitpack 33670 bytes 8.820 ns/row 5.442 GB/s decoded
PIPE lz4_nice 37017 bytes 7.486 ns/row 6.412 GB/s decoded
PIPE zstd_raw 29274 bytes 21.606 ns/row 2.222 GB/s decoded
PIPE zstd_bitpack 23019 bytes 11.492 ns/row 4.177 GB/s decoded
PIPE zstd_nice 26955 bytes 10.023 ns/row 4.789 GB/s decoded
ENCODE dense 14.543 ns/row
ENCODE mask1 15.943 ns/row
ENCODE mask3 13.950 ns/row
ENCODE mask7 31.514 ns/row
ENCODE mask15 51.084 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
DIST runs32 rows=16384
PIPE bitpack 88064 bytes 6.721 ns/row 7.142 GB/s decoded
PIPE nice_direct 86016 bytes 11.884 ns/row 4.039 GB/s decoded
PIPE nice_tree 86016 bytes 5.851 ns/row 8.204 GB/s decoded
PIPE nice_simd 86016 bytes 6.796 ns/row 7.063 GB/s decoded
PIPE raw 786432 bytes 5.433 ns/row 8.835 GB/s decoded
PIPE nice_adaptive 3713 bytes 1.097 ns/row 43.748 GB/s decoded
PIPE nice_mask7 3713 bytes 1.090 ns/row 44.055 GB/s decoded
PIPE nice_mask3 3713 bytes 1.093 ns/row 43.913 GB/s decoded
PIPE lz4_raw 14025 bytes 8.343 ns/row 5.753 GB/s decoded
PIPE lz4_bitpack 24582 bytes 7.682 ns/row 6.248 GB/s decoded
PIPE lz4_nice 13315 bytes 7.407 ns/row 6.480 GB/s decoded
PIPE zstd_raw 31626 bytes 22.240 ns/row 2.158 GB/s decoded
PIPE zstd_bitpack 22555 bytes 7.627 ns/row 6.293 GB/s decoded
PIPE zstd_nice 11288 bytes 7.814 ns/row 6.143 GB/s decoded
ENCODE dense 14.550 ns/row
ENCODE mask1 16.003 ns/row
ENCODE mask3 5.351 ns/row
ENCODE mask7 5.320 ns/row
ENCODE mask15 21.830 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95992
RESOURCE base21x7 dense_decode text/data/bss 661 0 0 max_function_stack 88 sum_function_stack 96 stack_kinds static
UNDEFINED base21x7 dense_decode ''
RESOURCE base21x7 adaptive_decode text/data/bss 4238 0 0 max_function_stack 208 sum_function_stack 520 stack_kinds static
UNDEFINED base21x7 adaptive_decode ''
RESOURCE base21x7 adaptive_encode text/data/bss 3830 0 0 max_function_stack 192 sum_function_stack 456 stack_kinds static
UNDEFINED base21x7 adaptive_encode ''
RESOURCE base21x7 mask3_encode text/data/bss 3608 0 0 max_function_stack 192 sum_function_stack 408 stack_kinds static
UNDEFINED base21x7 mask3_encode ''
RESOURCE records5 dense_decode text/data/bss 661 0 0 max_function_stack 104 sum_function_stack 112 stack_kinds static
UNDEFINED records5 dense_decode ''
RESOURCE records5 adaptive_decode text/data/bss 4347 0 0 max_function_stack 192 sum_function_stack 544 stack_kinds static
UNDEFINED records5 adaptive_decode ''
RESOURCE records5 adaptive_encode text/data/bss 3809 0 0 max_function_stack 192 sum_function_stack 464 stack_kinds static
UNDEFINED records5 adaptive_encode ''
RESOURCE records5 mask3_encode text/data/bss 3591 0 0 max_function_stack 192 sum_function_stack 416 stack_kinds static
UNDEFINED records5 mask3_encode ''
RESOURCE ternary40 dense_decode text/data/bss 1427 0 0 max_function_stack 400 sum_function_stack 416 stack_kinds static
UNDEFINED ternary40 dense_decode ''
RESOURCE ternary40 adaptive_decode text/data/bss 5460 0 0 max_function_stack 424 sum_function_stack 1400 stack_kinds static
UNDEFINED ternary40 adaptive_decode ''
RESOURCE ternary40 adaptive_encode text/data/bss 5147 0 0 max_function_stack 168 sum_function_stack 384 stack_kinds static
UNDEFINED ternary40 adaptive_encode ''
RESOURCE ternary40 mask3_encode text/data/bss 4975 0 0 max_function_stack 168 sum_function_stack 352 stack_kinds static
UNDEFINED ternary40 mask3_encode ''
RESOURCE game dense_decode text/data/bss 614 0 0 max_function_stack 88 sum_function_stack 96 stack_kinds static
UNDEFINED game dense_decode ''
RESOURCE game adaptive_decode text/data/bss 4194 0 0 max_function_stack 208 sum_function_stack 504 stack_kinds static
UNDEFINED game adaptive_decode ''
RESOURCE game adaptive_encode text/data/bss 3792 0 0 max_function_stack 192 sum_function_stack 456 stack_kinds static
UNDEFINED game adaptive_encode ''
RESOURCE game mask3_encode text/data/bss 3573 0 0 max_function_stack 192 sum_function_stack 408 stack_kinds static
UNDEFINED game mask3_encode ''
RESOURCE telemetry dense_decode text/data/bss 620 0 0 max_function_stack 88 sum_function_stack 96 stack_kinds static
UNDEFINED telemetry dense_decode ''
RESOURCE telemetry adaptive_decode text/data/bss 4240 0 0 max_function_stack 208 sum_function_stack 568 stack_kinds static
UNDEFINED telemetry adaptive_decode ''
RESOURCE telemetry adaptive_encode text/data/bss 3802 0 0 max_function_stack 192 sum_function_stack 456 stack_kinds static
UNDEFINED telemetry adaptive_encode ''
RESOURCE telemetry mask3_encode text/data/bss 3583 0 0 max_function_stack 192 sum_function_stack 408 stack_kinds static
UNDEFINED telemetry mask3_encode ''
```

## AArch64

```text
SCHEMA base21x7
MATCH uniform 63489 bytes old 4.855 new 4.818 ns/row
MATCH sparse90 14037 bytes old 33.455 new 26.332 ns/row
MATCH runs32 2689 bytes old 0.858 new 0.876 ns/row
SIZE old 3936 0 0
SIZE full 3972 0 0
SIZE mask1 1552 0 0
SIZE mask3 1832 0 0
SIZE mask7 2416 0 0
SCHEMA records5
MATCH uniform 126977 bytes old 14.048 new 14.064 ns/row
MATCH sparse90 18683 bytes old 24.120 new 19.306 ns/row
MATCH runs32 4737 bytes old 0.694 new 0.699 ns/row
SIZE old 3936 0 0
SIZE full 3972 0 0
SIZE mask1 1588 0 0
SIZE mask3 1868 0 0
SIZE mask7 2364 0 0
SCHEMA ternary40
MATCH uniform 131073 bytes old 38.690 new 38.705 ns/row
MATCH sparse90 35926 bytes old 87.204 new 47.865 ns/row
MATCH runs32 4737 bytes old 19.593 new 19.580 ns/row
SIZE old 5076 0 0
SIZE full 5016 0 0
SIZE mask1 2116 0 0
SIZE mask3 2552 0 0
SIZE mask7 3592 0 0
SCHEMA game
MATCH uniform 53249 bytes old 4.231 new 4.248 ns/row
MATCH sparse90 10827 bytes old 26.677 new 21.981 ns/row
MATCH runs32 2689 bytes old 0.662 new 0.664 ns/row
SIZE old 3892 0 0
SIZE full 3928 0 0
SIZE mask1 1508 0 0
SIZE mask3 1780 0 0
SIZE mask7 2372 0 0
SCHEMA telemetry
MATCH uniform 86017 bytes old 4.039 new 3.983 ns/row
MATCH sparse90 14544 bytes old 27.329 new 22.554 ns/row
MATCH runs32 3713 bytes old 0.661 new 0.660 ns/row
SIZE old 3872 0 0
SIZE full 3908 0 0
SIZE mask1 1488 0 0
SIZE mask3 1760 0 0
SIZE mask7 2352 0 0
```

### AArch64 external comparison and resource reports

```text
COMPETITOR base21x7 bitpack_bits=35 nice_bits=31
DIST uniform rows=16384
PIPE bitpack 71680 bytes 10.213 ns/row 5.483 GB/s decoded
PIPE nice_direct 63488 bytes 6.346 ns/row 8.825 GB/s decoded
PIPE nice_tree 63488 bytes 4.999 ns/row 11.203 GB/s decoded
PIPE nice_simd 63488 bytes 7.667 ns/row 7.304 GB/s decoded
PIPE raw 917504 bytes 8.619 ns/row 6.498 GB/s decoded
PIPE nice_adaptive 63489 bytes 5.059 ns/row 11.070 GB/s decoded
PIPE nice_mask7 63489 bytes 4.900 ns/row 11.429 GB/s decoded
PIPE nice_mask3 63489 bytes 4.899 ns/row 11.432 GB/s decoded
PIPE lz4_raw 328158 bytes 26.255 ns/row 2.133 GB/s decoded
PIPE lz4_bitpack 71963 bytes 10.336 ns/row 5.418 GB/s decoded
PIPE lz4_nice 63738 bytes 5.118 ns/row 10.942 GB/s decoded
PIPE zstd_raw 80284 bytes 57.154 ns/row 0.980 GB/s decoded
PIPE zstd_bitpack 69317 bytes 15.910 ns/row 3.520 GB/s decoded
PIPE zstd_nice 63498 bytes 5.116 ns/row 10.945 GB/s decoded
ENCODE dense 11.284 ns/row
ENCODE mask1 12.898 ns/row
ENCODE mask3 14.177 ns/row
ENCODE mask7 18.396 ns/row
ENCODE mask15 31.947 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95984
DIST sparse90 rows=16384
PIPE bitpack 71680 bytes 10.169 ns/row 5.507 GB/s decoded
PIPE nice_direct 63488 bytes 6.441 ns/row 8.695 GB/s decoded
PIPE nice_tree 63488 bytes 4.994 ns/row 11.213 GB/s decoded
PIPE nice_simd 63488 bytes 7.644 ns/row 7.326 GB/s decoded
PIPE raw 917504 bytes 8.570 ns/row 6.534 GB/s decoded
PIPE nice_adaptive 14025 bytes 26.144 ns/row 2.142 GB/s decoded
PIPE nice_mask7 21387 bytes 17.370 ns/row 3.224 GB/s decoded
PIPE nice_mask3 61043 bytes 5.230 ns/row 10.708 GB/s decoded
PIPE lz4_raw 60244 bytes 18.089 ns/row 3.096 GB/s decoded
PIPE lz4_bitpack 30880 bytes 12.000 ns/row 4.667 GB/s decoded
PIPE lz4_nice 36121 bytes 6.818 ns/row 8.214 GB/s decoded
PIPE zstd_raw 27275 bytes 28.463 ns/row 1.967 GB/s decoded
PIPE zstd_bitpack 19969 bytes 14.968 ns/row 3.741 GB/s decoded
PIPE zstd_nice 28126 bytes 9.105 ns/row 6.150 GB/s decoded
ENCODE dense 11.248 ns/row
ENCODE mask1 12.834 ns/row
ENCODE mask3 20.799 ns/row
ENCODE mask7 32.327 ns/row
ENCODE mask15 48.165 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95984
DIST runs32 rows=16384
PIPE bitpack 71680 bytes 10.199 ns/row 5.491 GB/s decoded
PIPE nice_direct 63488 bytes 6.317 ns/row 8.865 GB/s decoded
PIPE nice_tree 63488 bytes 5.159 ns/row 10.854 GB/s decoded
PIPE nice_simd 63488 bytes 7.567 ns/row 7.400 GB/s decoded
PIPE raw 917504 bytes 8.523 ns/row 6.570 GB/s decoded
PIPE nice_adaptive 2689 bytes 0.884 ns/row 63.324 GB/s decoded
PIPE nice_mask7 2689 bytes 0.871 ns/row 64.320 GB/s decoded
PIPE nice_mask3 2689 bytes 0.878 ns/row 63.774 GB/s decoded
PIPE lz4_raw 10739 bytes 11.456 ns/row 4.888 GB/s decoded
PIPE lz4_bitpack 1119 bytes 10.443 ns/row 5.362 GB/s decoded
PIPE lz4_nice 4689 bytes 5.438 ns/row 10.297 GB/s decoded
PIPE zstd_raw 8982 bytes 17.216 ns/row 3.253 GB/s decoded
PIPE zstd_bitpack 1274 bytes 11.027 ns/row 5.079 GB/s decoded
PIPE zstd_nice 1095 bytes 5.786 ns/row 9.678 GB/s decoded
ENCODE dense 11.342 ns/row
ENCODE mask1 12.924 ns/row
ENCODE mask3 7.734 ns/row
ENCODE mask7 7.549 ns/row
ENCODE mask15 32.510 ns/row
SCRATCH external_staging_capacity=917504 zstd_context_after_decode=95984
COMPETITOR records5 bitpack_bits=65 nice_bits=62
DIST uniform rows=16384
PIPE bitpack 133120 bytes 8.931 ns/row 4.479 GB/s decoded
PIPE nice_direct 126976 bytes 19.333 ns/row 2.069 GB/s decoded
PIPE nice_tree 126976 bytes 13.920 ns/row 2.874 GB/s decoded
PIPE nice_simd 126976 bytes 21.628 ns/row 1.849 GB/s decoded
PIPE raw 655360 bytes 5.983 ns/row 6.686 GB/s decoded
PIPE nice_adaptive 126977 bytes 14.300 ns/row 2.797 GB/s decoded
PIPE nice_mask7 126977 bytes 14.276 ns/row 2.802 GB/s decoded
PIPE nice_mask3 126977 bytes 14.215 ns/row 2.814 GB/s decoded
PIPE lz4_raw 299759 bytes 18.157 ns/row 2.203 GB/s decoded
PIPE lz4_bitpack 133643 bytes 9.192 ns/row 4.352 GB/s decoded
PIPE lz4_nice 127475 bytes 14.196 ns/row 2.818 GB/s decoded
PIPE zstd_raw 186606 bytes 42.645 ns/row 0.938 GB/s decoded
PIPE zstd_bitpack 133135 bytes 9.125 ns/row 4.384 GB/s decoded
PIPE zstd_nice 126988 bytes 14.220 ns/row 2.813 GB/s decoded
ENCODE dense 17.464 ns/row
ENCODE mask1 18.380 ns/row
ENCODE mask3 19.074 ns/row
ENCODE mask7 22.019 ns/row
ENCODE mask15 30.249 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95984
DIST sparse90 rows=16384
PIPE bitpack 133120 bytes 8.889 ns/row 4.500 GB/s decoded
PIPE nice_direct 126976 bytes 19.316 ns/row 2.071 GB/s decoded
PIPE nice_tree 126976 bytes 13.895 ns/row 2.879 GB/s decoded
PIPE nice_simd 126976 bytes 21.643 ns/row 1.848 GB/s decoded
PIPE raw 655360 bytes 5.968 ns/row 6.703 GB/s decoded
PIPE nice_adaptive 18715 bytes 19.527 ns/row 2.048 GB/s decoded
PIPE nice_mask7 23784 bytes 15.187 ns/row 2.634 GB/s decoded
PIPE nice_mask3 96861 bytes 5.407 ns/row 7.398 GB/s decoded
PIPE lz4_raw 52298 bytes 13.102 ns/row 3.053 GB/s decoded
PIPE lz4_bitpack 42111 bytes 11.756 ns/row 3.402 GB/s decoded
PIPE lz4_nice 47995 bytes 16.395 ns/row 2.440 GB/s decoded
PIPE zstd_raw 32045 bytes 20.908 ns/row 1.913 GB/s decoded
PIPE zstd_bitpack 29576 bytes 16.405 ns/row 2.438 GB/s decoded
PIPE zstd_nice 36904 bytes 21.069 ns/row 1.898 GB/s decoded
ENCODE dense 17.369 ns/row
ENCODE mask1 18.216 ns/row
ENCODE mask3 19.795 ns/row
ENCODE mask7 23.970 ns/row
ENCODE mask15 41.042 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95984
DIST runs32 rows=16384
PIPE bitpack 133120 bytes 8.945 ns/row 4.472 GB/s decoded
PIPE nice_direct 126976 bytes 19.338 ns/row 2.068 GB/s decoded
PIPE nice_tree 126976 bytes 13.945 ns/row 2.868 GB/s decoded
PIPE nice_simd 126976 bytes 21.696 ns/row 1.844 GB/s decoded
PIPE raw 655360 bytes 6.144 ns/row 6.511 GB/s decoded
PIPE nice_adaptive 4737 bytes 0.723 ns/row 55.358 GB/s decoded
PIPE nice_mask7 4737 bytes 0.718 ns/row 55.678 GB/s decoded
PIPE nice_mask3 4737 bytes 0.720 ns/row 55.565 GB/s decoded
PIPE lz4_raw 9576 bytes 8.362 ns/row 4.784 GB/s decoded
PIPE lz4_bitpack 25404 bytes 9.992 ns/row 4.003 GB/s decoded
PIPE lz4_nice 17950 bytes 15.406 ns/row 2.596 GB/s decoded
PIPE zstd_raw 2851 bytes 9.793 ns/row 4.085 GB/s decoded
PIPE zstd_bitpack 7708 bytes 11.839 ns/row 3.379 GB/s decoded
PIPE zstd_nice 15987 bytes 16.024 ns/row 2.496 GB/s decoded
ENCODE dense 17.349 ns/row
ENCODE mask1 18.279 ns/row
ENCODE mask3 5.112 ns/row
ENCODE mask7 5.104 ns/row
ENCODE mask15 21.624 ns/row
SCRATCH external_staging_capacity=655360 zstd_context_after_decode=95984
COMPETITOR ternary40 bitpack_bits=80 nice_bits=64
DIST uniform rows=16384
PIPE bitpack 163840 bytes 24.767 ns/row 12.921 GB/s decoded
PIPE nice_direct 131072 bytes 76.093 ns/row 4.205 GB/s decoded
PIPE nice_tree 131072 bytes 37.601 ns/row 8.510 GB/s decoded
PIPE nice_simd 131072 bytes 36.987 ns/row 8.652 GB/s decoded
PIPE raw 5242880 bytes 53.667 ns/row 5.963 GB/s decoded
PIPE nice_adaptive 131073 bytes 37.686 ns/row 8.491 GB/s decoded
PIPE nice_mask7 131073 bytes 37.681 ns/row 8.492 GB/s decoded
PIPE nice_mask3 131073 bytes 37.579 ns/row 8.515 GB/s decoded
PIPE lz4_raw 1359096 bytes 177.778 ns/row 1.800 GB/s decoded
PIPE lz4_bitpack 164484 bytes 25.203 ns/row 12.697 GB/s decoded
PIPE lz4_nice 131587 bytes 38.469 ns/row 8.318 GB/s decoded
PIPE zstd_raw 318412 bytes 306.690 ns/row 1.043 GB/s decoded
PIPE zstd_bitpack 131358 bytes 42.977 ns/row 7.446 GB/s decoded
PIPE zstd_nice 131084 bytes 38.571 ns/row 8.296 GB/s decoded
ENCODE dense 21.445 ns/row
ENCODE mask1 33.451 ns/row
ENCODE mask3 37.555 ns/row
ENCODE mask7 118.277 ns/row
ENCODE mask15 216.641 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95984
DIST sparse90 rows=16384
PIPE bitpack 163840 bytes 24.773 ns/row 12.917 GB/s decoded
PIPE nice_direct 131072 bytes 76.189 ns/row 4.200 GB/s decoded
PIPE nice_tree 131072 bytes 37.675 ns/row 8.494 GB/s decoded
PIPE nice_simd 131072 bytes 36.978 ns/row 8.654 GB/s decoded
PIPE raw 5242880 bytes 52.038 ns/row 6.149 GB/s decoded
PIPE nice_adaptive 35799 bytes 47.549 ns/row 6.730 GB/s decoded
PIPE nice_mask7 87566 bytes 34.772 ns/row 9.203 GB/s decoded
PIPE nice_mask3 131073 bytes 37.691 ns/row 8.490 GB/s decoded
PIPE lz4_raw 245487 bytes 92.637 ns/row 3.454 GB/s decoded
PIPE lz4_bitpack 81611 bytes 29.229 ns/row 10.948 GB/s decoded
PIPE lz4_nice 100163 bytes 39.848 ns/row 8.031 GB/s decoded
PIPE zstd_raw 96129 bytes 136.256 ns/row 2.349 GB/s decoded
PIPE zstd_bitpack 49874 bytes 34.968 ns/row 9.151 GB/s decoded
PIPE zstd_nice 79718 bytes 46.699 ns/row 6.852 GB/s decoded
ENCODE dense 20.792 ns/row
ENCODE mask1 33.451 ns/row
ENCODE mask3 47.912 ns/row
ENCODE mask7 218.796 ns/row
ENCODE mask15 276.965 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95984
DIST runs32 rows=16384
PIPE bitpack 163840 bytes 24.712 ns/row 12.949 GB/s decoded
PIPE nice_direct 131072 bytes 75.991 ns/row 4.211 GB/s decoded
PIPE nice_tree 131072 bytes 37.491 ns/row 8.535 GB/s decoded
PIPE nice_simd 131072 bytes 36.942 ns/row 8.662 GB/s decoded
PIPE raw 5242880 bytes 52.780 ns/row 6.063 GB/s decoded
PIPE nice_adaptive 4737 bytes 18.404 ns/row 17.387 GB/s decoded
PIPE nice_mask7 4737 bytes 17.391 ns/row 18.400 GB/s decoded
PIPE nice_mask3 4737 bytes 17.386 ns/row 18.406 GB/s decoded
PIPE lz4_raw 29645 bytes 63.918 ns/row 5.006 GB/s decoded
PIPE lz4_bitpack 4109 bytes 28.877 ns/row 11.081 GB/s decoded
PIPE lz4_nice 3605 bytes 38.966 ns/row 8.212 GB/s decoded
PIPE zstd_raw 30435 bytes 88.530 ns/row 3.615 GB/s decoded
PIPE zstd_bitpack 716 bytes 29.349 ns/row 10.903 GB/s decoded
PIPE zstd_nice 643 bytes 38.465 ns/row 8.319 GB/s decoded
ENCODE dense 20.956 ns/row
ENCODE mask1 33.348 ns/row
ENCODE mask3 54.756 ns/row
ENCODE mask7 54.883 ns/row
ENCODE mask15 54.944 ns/row
SCRATCH external_staging_capacity=5242880 zstd_context_after_decode=95984
COMPETITOR game bitpack_bits=28 nice_bits=26
DIST uniform rows=16384
PIPE bitpack 57344 bytes 7.017 ns/row 6.840 GB/s decoded
PIPE nice_direct 53248 bytes 5.271 ns/row 9.106 GB/s decoded
PIPE nice_tree 53248 bytes 4.324 ns/row 11.102 GB/s decoded
PIPE nice_simd 53248 bytes 6.662 ns/row 7.205 GB/s decoded
PIPE raw 786432 bytes 7.329 ns/row 6.549 GB/s decoded
PIPE nice_adaptive 53249 bytes 4.205 ns/row 11.416 GB/s decoded
PIPE nice_mask7 53249 bytes 4.267 ns/row 11.249 GB/s decoded
PIPE nice_mask3 53249 bytes 4.256 ns/row 11.279 GB/s decoded
PIPE lz4_raw 270266 bytes 24.220 ns/row 1.982 GB/s decoded
PIPE lz4_bitpack 57570 bytes 7.178 ns/row 6.687 GB/s decoded
PIPE lz4_nice 53458 bytes 4.291 ns/row 11.187 GB/s decoded
PIPE zstd_raw 93578 bytes 50.156 ns/row 0.957 GB/s decoded
PIPE zstd_bitpack 56368 bytes 11.555 ns/row 4.154 GB/s decoded
PIPE zstd_nice 53258 bytes 4.300 ns/row 11.163 GB/s decoded
ENCODE dense 8.740 ns/row
ENCODE mask1 10.166 ns/row
ENCODE mask3 11.067 ns/row
ENCODE mask7 13.662 ns/row
ENCODE mask15 26.483 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
DIST sparse90 rows=16384
PIPE bitpack 57344 bytes 6.869 ns/row 6.988 GB/s decoded
PIPE nice_direct 53248 bytes 5.288 ns/row 9.078 GB/s decoded
PIPE nice_tree 53248 bytes 4.310 ns/row 11.137 GB/s decoded
PIPE nice_simd 53248 bytes 6.783 ns/row 7.077 GB/s decoded
PIPE raw 786432 bytes 7.366 ns/row 6.516 GB/s decoded
PIPE nice_adaptive 10655 bytes 21.836 ns/row 2.198 GB/s decoded
PIPE nice_mask7 17554 bytes 14.800 ns/row 3.243 GB/s decoded
PIPE nice_mask3 51326 bytes 4.260 ns/row 11.269 GB/s decoded
PIPE lz4_raw 46046 bytes 14.725 ns/row 3.260 GB/s decoded
PIPE lz4_bitpack 25520 bytes 8.779 ns/row 5.468 GB/s decoded
PIPE lz4_nice 27418 bytes 5.614 ns/row 8.549 GB/s decoded
PIPE zstd_raw 22795 bytes 22.720 ns/row 2.113 GB/s decoded
PIPE zstd_bitpack 15961 bytes 10.914 ns/row 4.398 GB/s decoded
PIPE zstd_nice 20826 bytes 7.699 ns/row 6.234 GB/s decoded
ENCODE dense 8.720 ns/row
ENCODE mask1 10.170 ns/row
ENCODE mask3 16.741 ns/row
ENCODE mask7 23.890 ns/row
ENCODE mask15 37.591 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
DIST runs32 rows=16384
PIPE bitpack 57344 bytes 6.863 ns/row 6.994 GB/s decoded
PIPE nice_direct 53248 bytes 5.371 ns/row 8.937 GB/s decoded
PIPE nice_tree 53248 bytes 4.203 ns/row 11.421 GB/s decoded
PIPE nice_simd 53248 bytes 6.804 ns/row 7.055 GB/s decoded
PIPE raw 786432 bytes 7.342 ns/row 6.538 GB/s decoded
PIPE nice_adaptive 2689 bytes 0.780 ns/row 61.505 GB/s decoded
PIPE nice_mask7 2689 bytes 0.689 ns/row 69.668 GB/s decoded
PIPE nice_mask3 2689 bytes 0.690 ns/row 69.570 GB/s decoded
PIPE lz4_raw 13691 bytes 9.797 ns/row 4.899 GB/s decoded
PIPE lz4_bitpack 5638 bytes 8.524 ns/row 5.631 GB/s decoded
PIPE lz4_nice 8710 bytes 5.305 ns/row 9.048 GB/s decoded
PIPE zstd_raw 36871 bytes 26.688 ns/row 1.799 GB/s decoded
PIPE zstd_bitpack 3928 bytes 8.557 ns/row 5.610 GB/s decoded
PIPE zstd_nice 6937 bytes 5.657 ns/row 8.485 GB/s decoded
ENCODE dense 8.686 ns/row
ENCODE mask1 10.091 ns/row
ENCODE mask3 6.341 ns/row
ENCODE mask7 6.248 ns/row
ENCODE mask15 23.475 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
COMPETITOR telemetry bitpack_bits=43 nice_bits=42
DIST uniform rows=16384
PIPE bitpack 88064 bytes 7.251 ns/row 6.620 GB/s decoded
PIPE nice_direct 86016 bytes 7.865 ns/row 6.103 GB/s decoded
PIPE nice_tree 86016 bytes 4.233 ns/row 11.341 GB/s decoded
PIPE nice_simd 86016 bytes 5.834 ns/row 8.228 GB/s decoded
PIPE raw 786432 bytes 6.911 ns/row 6.946 GB/s decoded
PIPE nice_adaptive 86017 bytes 4.049 ns/row 11.853 GB/s decoded
PIPE nice_mask7 86017 bytes 4.043 ns/row 11.871 GB/s decoded
PIPE nice_mask3 86017 bytes 4.045 ns/row 11.866 GB/s decoded
PIPE lz4_raw 301854 bytes 23.116 ns/row 2.076 GB/s decoded
PIPE lz4_bitpack 88411 bytes 7.393 ns/row 6.492 GB/s decoded
PIPE lz4_nice 86355 bytes 4.238 ns/row 11.327 GB/s decoded
PIPE zstd_raw 160542 bytes 55.482 ns/row 0.865 GB/s decoded
PIPE zstd_bitpack 88076 bytes 7.368 ns/row 6.514 GB/s decoded
PIPE zstd_nice 86028 bytes 4.179 ns/row 11.486 GB/s decoded
ENCODE dense 12.973 ns/row
ENCODE mask1 14.510 ns/row
ENCODE mask3 15.467 ns/row
ENCODE mask7 18.395 ns/row
ENCODE mask15 29.261 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
DIST sparse90 rows=16384
PIPE bitpack 88064 bytes 7.255 ns/row 6.616 GB/s decoded
PIPE nice_direct 86016 bytes 7.999 ns/row 6.000 GB/s decoded
PIPE nice_tree 86016 bytes 4.033 ns/row 11.902 GB/s decoded
PIPE nice_simd 86016 bytes 5.847 ns/row 8.209 GB/s decoded
PIPE raw 786432 bytes 6.826 ns/row 7.032 GB/s decoded
PIPE nice_adaptive 14363 bytes 22.002 ns/row 2.182 GB/s decoded
PIPE nice_mask7 20960 bytes 15.209 ns/row 3.156 GB/s decoded
PIPE nice_mask3 77612 bytes 4.909 ns/row 9.779 GB/s decoded
PIPE lz4_raw 52709 bytes 14.845 ns/row 3.233 GB/s decoded
PIPE lz4_bitpack 33670 bytes 9.475 ns/row 5.066 GB/s decoded
PIPE lz4_nice 37017 bytes 6.000 ns/row 8.001 GB/s decoded
PIPE zstd_raw 29274 bytes 23.384 ns/row 2.053 GB/s decoded
PIPE zstd_bitpack 23019 bytes 13.309 ns/row 3.607 GB/s decoded
PIPE zstd_nice 26955 bytes 9.554 ns/row 5.024 GB/s decoded
ENCODE dense 12.976 ns/row
ENCODE mask1 14.580 ns/row
ENCODE mask3 19.158 ns/row
ENCODE mask7 25.354 ns/row
ENCODE mask15 39.074 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
DIST runs32 rows=16384
PIPE bitpack 88064 bytes 7.224 ns/row 6.644 GB/s decoded
PIPE nice_direct 86016 bytes 8.011 ns/row 5.992 GB/s decoded
PIPE nice_tree 86016 bytes 4.042 ns/row 11.875 GB/s decoded
PIPE nice_simd 86016 bytes 5.828 ns/row 8.236 GB/s decoded
PIPE raw 786432 bytes 6.826 ns/row 7.032 GB/s decoded
PIPE nice_adaptive 3713 bytes 0.685 ns/row 70.115 GB/s decoded
PIPE nice_mask7 3713 bytes 0.668 ns/row 71.896 GB/s decoded
PIPE nice_mask3 3713 bytes 0.680 ns/row 70.542 GB/s decoded
PIPE lz4_raw 14025 bytes 9.567 ns/row 5.017 GB/s decoded
PIPE lz4_bitpack 24582 bytes 7.959 ns/row 6.031 GB/s decoded
PIPE lz4_nice 13315 bytes 5.090 ns/row 9.431 GB/s decoded
PIPE zstd_raw 31626 bytes 24.277 ns/row 1.977 GB/s decoded
PIPE zstd_bitpack 22555 bytes 8.113 ns/row 5.917 GB/s decoded
PIPE zstd_nice 11288 bytes 5.415 ns/row 8.864 GB/s decoded
ENCODE dense 13.025 ns/row
ENCODE mask1 14.544 ns/row
ENCODE mask3 6.421 ns/row
ENCODE mask7 6.344 ns/row
ENCODE mask15 24.677 ns/row
SCRATCH external_staging_capacity=786432 zstd_context_after_decode=95984
RESOURCE base21x7 dense_decode text/data/bss 568 0 0 max_function_stack 64 sum_function_stack 64 stack_kinds static
UNDEFINED base21x7 dense_decode ''
RESOURCE base21x7 adaptive_decode text/data/bss 3972 0 0 max_function_stack 224 sum_function_stack 416 stack_kinds static
UNDEFINED base21x7 adaptive_decode ''
RESOURCE base21x7 adaptive_encode text/data/bss 3612 0 0 max_function_stack 192 sum_function_stack 368 stack_kinds static
UNDEFINED base21x7 adaptive_encode ''
RESOURCE base21x7 mask3_encode text/data/bss 3420 0 0 max_function_stack 192 sum_function_stack 352 stack_kinds static
UNDEFINED base21x7 mask3_encode ''
RESOURCE records5 dense_decode text/data/bss 540 0 0 max_function_stack 80 sum_function_stack 80 stack_kinds static
UNDEFINED records5 dense_decode ''
RESOURCE records5 adaptive_decode text/data/bss 3972 0 0 max_function_stack 208 sum_function_stack 448 stack_kinds static
UNDEFINED records5 adaptive_decode ''
RESOURCE records5 adaptive_encode text/data/bss 3504 0 0 max_function_stack 192 sum_function_stack 368 stack_kinds static
UNDEFINED records5 adaptive_encode ''
RESOURCE records5 mask3_encode text/data/bss 3304 0 0 max_function_stack 192 sum_function_stack 352 stack_kinds static
UNDEFINED records5 mask3_encode ''
RESOURCE ternary40 dense_decode text/data/bss 1108 0 0 max_function_stack 416 sum_function_stack 416 stack_kinds static
UNDEFINED ternary40 dense_decode ''
RESOURCE ternary40 adaptive_decode text/data/bss 5016 0 0 max_function_stack 432 sum_function_stack 1376 stack_kinds static
UNDEFINED ternary40 adaptive_decode ''
RESOURCE ternary40 adaptive_encode text/data/bss 4964 0 0 max_function_stack 176 sum_function_stack 320 stack_kinds static
UNDEFINED ternary40 adaptive_encode ''
RESOURCE ternary40 mask3_encode text/data/bss 4732 0 0 max_function_stack 176 sum_function_stack 288 stack_kinds static
UNDEFINED ternary40 mask3_encode ''
RESOURCE game dense_decode text/data/bss 560 0 0 max_function_stack 80 sum_function_stack 80 stack_kinds static
UNDEFINED game dense_decode ''
RESOURCE game adaptive_decode text/data/bss 3928 0 0 max_function_stack 224 sum_function_stack 400 stack_kinds static
UNDEFINED game adaptive_decode ''
RESOURCE game adaptive_encode text/data/bss 3560 0 0 max_function_stack 192 sum_function_stack 368 stack_kinds static
UNDEFINED game adaptive_encode ''
RESOURCE game mask3_encode text/data/bss 3364 0 0 max_function_stack 192 sum_function_stack 352 stack_kinds static
UNDEFINED game mask3_encode ''
RESOURCE telemetry dense_decode text/data/bss 504 0 0 max_function_stack 64 sum_function_stack 64 stack_kinds static
UNDEFINED telemetry dense_decode ''
RESOURCE telemetry adaptive_decode text/data/bss 3908 0 0 max_function_stack 224 sum_function_stack 448 stack_kinds static
UNDEFINED telemetry adaptive_decode ''
RESOURCE telemetry adaptive_encode text/data/bss 3564 0 0 max_function_stack 192 sum_function_stack 368 stack_kinds static
UNDEFINED telemetry adaptive_encode ''
RESOURCE telemetry mask3_encode text/data/bss 3360 0 0 max_function_stack 192 sum_function_stack 352 stack_kinds static
UNDEFINED telemetry mask3_encode ''
```

## Findings

All five sparse distributions improve in matched decoder timing. For ternary40, 103.822 to 49.447 ns/row (x86-64), 87.204 to 47.865 (AArch64). The full decoder object size changes little; restricted mode sets remove unused code and tables. No wire changes. Whole-frame validation precedes output writes; no guard bytes required. The window optimization applies only to proven uniform nonzero alphabets with maximum group width <=57 bits; other domains retain checked separate reads. Zero/one/full-support shortcuts reduce unranking work. Performance counters are not measured, so individual instruction/cache/branch contributions are hypotheses, not profiled attribution.

For the earlier sparse90 ternary distribution, the idealized independent source has nonzero probability 1/15 and entropy h2(1/15)+1/15 = 0.420026 bits/trit. For 655360 trits, expected entropy is 34408.53 bytes, versus 35799 bytes in the earlier measured NiCE payload (+4.04%). This is a model expectation, not a per-file bound. Further improvements should prioritize bounded bit reading, support reconstruction, narrow consumer output and fused computation, alongside comparisons with optimized SIMD codecs and real datasets. LZ4/Zstd can exploit repeated phrases and statistical dependencies beyond this block model. External encoder timing, total linked sizes, measured peak stack and RAM, and hardware counter profiling remain pending.
