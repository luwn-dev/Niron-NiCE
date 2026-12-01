# Support reconstruction: matched profile measurements

Date: 2026-12-01. Independent-kernel commit `07e2a24029f73b3b37c429031469b7d0fb9847b0`; full-wire commit `277c59f017ecc257aa6570077b76c56f0bbcc231`. Both exact-head PR runs passed 10/10 jobs. Measurements are synthetic, hosted-runner observations, not universal hardware guarantees. All full-wire candidates decode identical bytes to identical output types. Timing uses -O3; object section totals at -Os and -O3 use freestanding/no-builtin/no-stack-protector flags and are not linked executable size. Small timing differences may be noise. The independent kernel excludes bitstream extraction and output scattering.

## Independent support kernels, x86-64

[CI run 46599642960](https://github.com/luwn-dev/Niron-NiCE/actions/runs/46599642960) · job 142477325808

```text
SUPPORT uniform profile0 75.868 ns/group
SUPPORT uniform profile1 69.906 ns/group
SUPPORT uniform profile2 34.905 ns/group
SUPPORT uniform profile3 3.415 ns/group
SUPPORT sparse profile0 16.996 ns/group
SUPPORT sparse profile1 12.374 ns/group
SUPPORT sparse profile2 34.949 ns/group
SUPPORT sparse profile3 3.409 ns/group
SUPPORT_SIZE 0 1688
SUPPORT_SIZE 1 1307
SUPPORT_SIZE 2 2377
SUPPORT_SIZE 3 2780
Selected support profile 3
```

## Independent support kernels, AArch64

[CI run 46599642960](https://github.com/luwn-dev/Niron-NiCE/actions/runs/46599642960) · job 142477325856

```text
SUPPORT uniform profile0 58.865 ns/group
SUPPORT uniform profile1 61.109 ns/group
SUPPORT uniform profile2 37.527 ns/group
SUPPORT uniform profile3 8.951 ns/group
SUPPORT sparse profile0 14.535 ns/group
SUPPORT sparse profile1 9.655 ns/group
SUPPORT sparse profile2 37.522 ns/group
SUPPORT sparse profile3 8.948 ns/group
SUPPORT_SIZE 0 1500
SUPPORT_SIZE 1 1036
SUPPORT_SIZE 2 2104
SUPPORT_SIZE 3 3720
Selected support profile 3
```

## Full checked wire, x86-64

[CI run 46631581890](https://github.com/luwn-dev/Niron-NiCE/actions/runs/46631581890) · job 142587210574

```text
TILE_SCHEMA binary64 u8
TILED uniform 131073 bytes scalar 42.117 tiled 42.050 compact 42.127 pair 42.163 hybrid 42.104 ns/row
TILED sparse90 39117 bytes scalar 76.765 tiled 89.260 compact 107.074 pair 70.962 hybrid 67.890 ns/row
TILED sparse50 127745 bytes scalar 209.719 tiled 102.647 compact 247.034 pair 203.889 hybrid 106.329 ns/row
TILED runs32 4737 bytes scalar 2.935 tiled 2.515 compact 2.506 pair 2.496 hybrid 2.543 ns/row
TILE_SIZE scalar 5518 0 0
TILE_O3_SIZE scalar 7337 0 0
TILE_SIZE tiled 6655 0 0
TILE_O3_SIZE tiled 8153 0 0
TILE_SIZE compact 4987 0 0
TILE_O3_SIZE compact 6137 0 0
TILE_SIZE pair 5673 0 0
TILE_O3_SIZE pair 7505 0 0
TILE_SIZE hybrid 7017 0 0
TILE_O3_SIZE hybrid 8313 0 0
TILE_SCHEMA binary64 u64
TILED uniform 131073 bytes scalar 25.838 tiled 25.730 compact 25.828 pair 25.826 hybrid 25.815 ns/row
TILED sparse90 39117 bytes scalar 84.905 tiled 102.804 compact 120.939 pair 77.983 hybrid 78.320 ns/row
TILED sparse50 127745 bytes scalar 218.272 tiled 117.546 compact 261.442 pair 214.447 hybrid 116.358 ns/row
TILED runs32 4737 bytes scalar 10.736 tiled 10.721 compact 10.881 pair 10.738 hybrid 10.768 ns/row
TILE_SIZE scalar 5967 0 0
TILE_O3_SIZE scalar 7881 0 0
TILE_SIZE tiled 7093 0 0
TILE_O3_SIZE tiled 8777 0 0
TILE_SIZE compact 5409 0 0
TILE_O3_SIZE compact 6793 0 0
TILE_SIZE pair 6122 0 0
TILE_O3_SIZE pair 8033 0 0
TILE_SIZE hybrid 7373 0 0
TILE_O3_SIZE hybrid 9017 0 0
TILE_SCHEMA ternary40 u8
TILED uniform 131073 bytes scalar 45.980 tiled 46.207 compact 45.923 pair 45.988 hybrid 46.631 ns/row
TILED sparse90 35799 bytes scalar 56.858 tiled 62.118 compact 73.464 pair 50.696 hybrid 50.498 ns/row
TILED sparse50 109377 bytes scalar 111.737 tiled 112.498 compact 111.064 pair 109.551 hybrid 110.330 ns/row
TILED runs32 4737 bytes scalar 2.448 tiled 2.361 compact 2.523 pair 2.298 hybrid 2.297 ns/row
TILE_SIZE scalar 4919 0 0
TILE_O3_SIZE scalar 9927 0 0
TILE_SIZE tiled 6124 0 0
TILE_O3_SIZE tiled 10871 0 0
TILE_SIZE compact 4345 0 0
TILE_O3_SIZE compact 8775 0 0
TILE_SIZE pair 5080 0 0
TILE_O3_SIZE pair 10095 0 0
TILE_SIZE hybrid 6432 0 0
TILE_O3_SIZE hybrid 11047 0 0
TILE_SCHEMA ternary40 u64
TILED uniform 131073 bytes scalar 46.672 tiled 46.674 compact 46.660 pair 46.635 hybrid 46.645 ns/row
TILED sparse90 35799 bytes scalar 61.131 tiled 68.974 compact 77.138 pair 54.001 hybrid 54.217 ns/row
TILED sparse50 109377 bytes scalar 113.941 tiled 115.744 compact 114.685 pair 115.515 hybrid 112.929 ns/row
TILED runs32 4737 bytes scalar 7.663 tiled 7.738 compact 7.593 pair 7.759 hybrid 7.636 ns/row
TILE_SIZE scalar 5460 0 0
TILE_O3_SIZE scalar 12178 0 0
TILE_SIZE tiled 6546 0 0
TILE_O3_SIZE tiled 12962 0 0
TILE_SIZE compact 4874 0 0
TILE_O3_SIZE compact 11042 0 0
TILE_SIZE pair 5630 0 0
TILE_O3_SIZE pair 12346 0 0
TILE_SIZE hybrid 6840 0 0
TILE_O3_SIZE hybrid 13138 0 0
TILE_SCHEMA quinary11 u8
TILED uniform 53249 bytes scalar 10.526 tiled 11.252 compact 10.554 pair 10.548 hybrid 11.232 ns/row
TILED sparse90 13559 bytes scalar 15.407 tiled 16.106 compact 21.640 pair 14.051 hybrid 15.447 ns/row
TILED sparse50 40707 bytes scalar 47.657 tiled 47.243 compact 47.686 pair 47.188 hybrid 48.771 ns/row
TILED runs32 2689 bytes scalar 2.119 tiled 2.327 compact 2.115 pair 2.129 hybrid 2.262 ns/row
TILE_SIZE scalar 3958 0 0
TILE_O3_SIZE scalar 6143 0 0
TILE_SIZE tiled 5213 0 0
TILE_O3_SIZE tiled 6943 0 0
TILE_SIZE compact 3373 0 0
TILE_O3_SIZE compact 4975 0 0
TILE_SIZE pair 4145 0 0
TILE_O3_SIZE pair 6287 0 0
TILE_SIZE hybrid 5492 0 0
TILE_O3_SIZE hybrid 7167 0 0
TILE_SCHEMA quinary11 u64
TILED uniform 53249 bytes scalar 11.019 tiled 11.075 compact 11.107 pair 11.017 hybrid 11.087 ns/row
TILED sparse90 13559 bytes scalar 17.172 tiled 17.829 compact 22.562 pair 15.629 hybrid 17.116 ns/row
TILED sparse50 40707 bytes scalar 47.439 tiled 47.882 compact 48.122 pair 47.808 hybrid 48.090 ns/row
TILED runs32 2689 bytes scalar 2.538 tiled 2.522 compact 2.533 pair 2.553 hybrid 2.581 ns/row
TILE_SIZE scalar 4242 0 0
TILE_O3_SIZE scalar 6825 0 0
TILE_SIZE tiled 5496 0 0
TILE_O3_SIZE tiled 7689 0 0
TILE_SIZE compact 3652 0 0
TILE_O3_SIZE compact 5689 0 0
TILE_SIZE pair 4427 0 0
TILE_O3_SIZE pair 7033 0 0
TILE_SIZE hybrid 5768 0 0
TILE_O3_SIZE hybrid 7897 0 0
Selected adaptive support profile hybrid
```

## Full checked wire, AArch64

[CI run 46631581890](https://github.com/luwn-dev/Niron-NiCE/actions/runs/46631581890) · job 142587209854

```text
TILE_SCHEMA binary64 u8
TILED uniform 131073 bytes scalar 32.905 tiled 32.847 compact 32.948 pair 32.926 hybrid 32.785 ns/row
TILED sparse90 39117 bytes scalar 57.140 tiled 97.825 compact 82.626 pair 52.813 hybrid 52.338 ns/row
TILED sparse50 127745 bytes scalar 152.164 tiled 109.823 compact 175.578 pair 149.622 hybrid 105.502 ns/row
TILED runs32 4737 bytes scalar 2.419 tiled 2.578 compact 2.430 pair 2.434 hybrid 2.549 ns/row
TILE_SIZE scalar 4684 0 0
TILE_O3_SIZE scalar 6160 0 0
TILE_SIZE tiled 5572 0 0
TILE_O3_SIZE tiled 8408 0 0
TILE_SIZE compact 4152 0 0
TILE_O3_SIZE compact 5184 0 0
TILE_SIZE pair 4848 0 0
TILE_O3_SIZE pair 6328 0 0
TILE_SIZE hybrid 5856 0 0
TILE_O3_SIZE hybrid 8616 0 0
TILE_SCHEMA binary64 u64
TILED uniform 131073 bytes scalar 38.508 tiled 38.567 compact 38.501 pair 38.586 hybrid 38.453 ns/row
TILED sparse90 39117 bytes scalar 67.137 tiled 108.109 compact 92.154 pair 62.417 hybrid 61.458 ns/row
TILED sparse50 127745 bytes scalar 159.405 tiled 120.741 compact 187.406 pair 157.625 hybrid 117.513 ns/row
TILED runs32 4737 bytes scalar 23.719 tiled 23.245 compact 23.717 pair 23.724 hybrid 23.448 ns/row
TILE_SIZE scalar 5136 0 0
TILE_O3_SIZE scalar 6776 0 0
TILE_SIZE tiled 6016 0 0
TILE_O3_SIZE tiled 8800 0 0
TILE_SIZE compact 4608 0 0
TILE_O3_SIZE compact 5808 0 0
TILE_SIZE pair 5300 0 0
TILE_O3_SIZE pair 6944 0 0
TILE_SIZE hybrid 6304 0 0
TILE_O3_SIZE hybrid 9016 0 0
TILE_SCHEMA ternary40 u8
TILED uniform 131073 bytes scalar 36.123 tiled 36.133 compact 36.117 pair 36.111 hybrid 36.189 ns/row
TILED sparse90 35799 bytes scalar 41.363 tiled 65.165 compact 54.473 pair 37.712 hybrid 37.849 ns/row
TILED sparse50 109377 bytes scalar 100.036 tiled 94.826 compact 94.662 pair 100.074 hybrid 99.036 ns/row
TILED runs32 4737 bytes scalar 2.051 tiled 2.029 compact 2.052 pair 2.085 hybrid 2.064 ns/row
TILE_SIZE scalar 4504 0 0
TILE_O3_SIZE scalar 9356 0 0
TILE_SIZE tiled 5408 0 0
TILE_O3_SIZE tiled 11476 0 0
TILE_SIZE compact 3980 0 0
TILE_O3_SIZE compact 8316 0 0
TILE_SIZE pair 4668 0 0
TILE_O3_SIZE pair 9524 0 0
TILE_SIZE hybrid 5660 0 0
TILE_O3_SIZE hybrid 11756 0 0
TILE_SCHEMA ternary40 u64
TILED uniform 131073 bytes scalar 38.357 tiled 38.314 compact 38.354 pair 38.371 hybrid 38.387 ns/row
TILED sparse90 35799 bytes scalar 47.338 tiled 72.428 compact 60.327 pair 43.821 hybrid 43.757 ns/row
TILED sparse50 109377 bytes scalar 102.057 tiled 101.243 compact 101.831 pair 102.244 hybrid 102.085 ns/row
TILED runs32 4737 bytes scalar 19.883 tiled 19.717 compact 19.921 pair 19.906 hybrid 19.588 ns/row
TILE_SIZE scalar 5016 0 0
TILE_O3_SIZE scalar 11168 0 0
TILE_SIZE tiled 5888 0 0
TILE_O3_SIZE tiled 13240 0 0
TILE_SIZE compact 4484 0 0
TILE_O3_SIZE compact 10112 0 0
TILE_SIZE pair 5180 0 0
TILE_O3_SIZE pair 11328 0 0
TILE_SIZE hybrid 6208 0 0
TILE_O3_SIZE hybrid 13464 0 0
TILE_SCHEMA quinary11 u8
TILED uniform 53249 bytes scalar 6.056 tiled 6.086 compact 6.053 pair 6.051 hybrid 6.084 ns/row
TILED sparse90 13559 bytes scalar 12.296 tiled 18.444 compact 15.534 pair 11.435 hybrid 11.779 ns/row
TILED sparse50 40707 bytes scalar 40.667 tiled 40.658 compact 40.792 pair 40.664 hybrid 40.662 ns/row
TILED runs32 2689 bytes scalar 1.894 tiled 1.894 compact 1.913 pair 1.907 hybrid 1.899 ns/row
TILE_SIZE scalar 3760 0 0
TILE_O3_SIZE scalar 5852 0 0
TILE_SIZE tiled 4664 0 0
TILE_O3_SIZE tiled 7980 0 0
TILE_SIZE compact 3228 0 0
TILE_O3_SIZE compact 4820 0 0
TILE_SIZE pair 3924 0 0
TILE_O3_SIZE pair 6044 0 0
TILE_SIZE hybrid 4920 0 0
TILE_O3_SIZE hybrid 8196 0 0
TILE_SCHEMA quinary11 u64
TILED uniform 53249 bytes scalar 6.542 tiled 6.530 compact 6.584 pair 6.528 hybrid 6.532 ns/row
TILED sparse90 13559 bytes scalar 13.873 tiled 20.105 compact 17.206 pair 12.970 hybrid 13.467 ns/row
TILED sparse50 40707 bytes scalar 42.185 tiled 42.261 compact 42.221 pair 42.064 hybrid 41.985 ns/row
TILED runs32 2689 bytes scalar 1.231 tiled 1.223 compact 1.247 pair 1.221 hybrid 1.221 ns/row
TILE_SIZE scalar 3932 0 0
TILE_O3_SIZE scalar 6392 0 0
TILE_SIZE tiled 4836 0 0
TILE_O3_SIZE tiled 8536 0 0
TILE_SIZE compact 3432 0 0
TILE_O3_SIZE compact 5376 0 0
TILE_SIZE pair 4096 0 0
TILE_O3_SIZE pair 6560 0 0
TILE_SIZE hybrid 5288 0 0
TILE_O3_SIZE hybrid 8784 0 0
Selected adaptive support profile pair
```

## Interpretation

- The independent vector kernel can be much faster than scalar unranking but full-wire gain is limited by serial boundary extraction, setup and scattering. On binary64/u8 sparse50, final x86-64 tiled is 209.719/102.647 = 2.04x faster; AArch64 hybrid is 152.164/105.502 = 1.44x faster. Pure tiled loses on sparse90.
- Pair and hybrid avoid much of the sparse90 penalty. Ternary40/u8 x86-64 scalar/pair/hybrid: 56.858/50.696/50.498 ns/row; AArch64 41.363/37.712/37.849. Near ties are not robust ranking evidence. Compact reduces -Os objects for all six tested schema/output combinations on both hosts but generally slows sparse90. Hybrid costs more code and explicit scratch. Scalar remains default.
- The full-wire selector emits a compile-time candidate under measured latency/size constraints, not runtime detection or a global instruction optimum. No compressed bytes changed. Higher-ratio compression remains deferred; real workloads, full linked sizes, measured peak stack/RAM, optimized external baselines, general instruction superoptimization and integration of causal/dictionary primitives into a stream remain open.
