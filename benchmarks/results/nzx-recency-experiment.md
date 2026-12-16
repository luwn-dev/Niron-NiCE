# NZX1 circular-block recency experiment

Baseline commit [7c4a41b](https://github.com/luwn-dev/Niron-NiCE/commit/7c4a41bf5a2c16b26d91db3a124579c2313c824d)
and [previous NZX1 measurements](2026-12-12-spill-nzx.md).
Keep NZX1, NZR1, A0 and A2 wire bytes and checked staging rules unchanged.

The old implementation stores a 4096-entry permutation and moves the prefix
with memmove for every match. On a miss it swaps the selected outside entry
with the last active entry first. For large recency indices this moves up
to 8190 bytes. The new optional build flag NZX_RECENCY_BLOCK=16/32/64 stores
a circular head per block. The active windows are powers of two; windows
smaller than a block retain the flat implementation. Outside the active
window entries remain in their original physical positions.

For a move of index i = b*B+k, each preceding block is rotated by one and
its previous last element becomes the next block's new first. Only the
prefix of the final block is shifted, at most B-1 elements; if its entire
block participates, rotate it too. Inductively the concatenated logical
sequence equals the flat move-to-front permutation. A miss first writes
the logical window tail into the outside entry. Code zero is a no-op.

| Block | Additional head bytes | Max full-block rotations | Max partial element moves |
|---:|---:|---:|---:|
| 16 | 256 | 256 | 15 |
| 32 | 128 | 128 | 31 |
| 64 | 64 | 64 | 63 |

These maxima are separate upper bounds; the final fully covered block
is counted as a rotation. Actual workspace is reported with sizeof,
including alignment. The baseline uses 33792 bytes with compact rANS
tables; caller buffers and stack are separate. No heap is introduced.
All translation units must use the same build flags.

The test compares every index plus 4096 seeded random transitions for
each window, checks entire permutations periodically and reruns the full
NZX1 valid/malformed differential suite across all eight direct/compact
and block combinations. The benchmark encodes each corpus and mode once,
then compares the original and the three block widths with identical
wire bytes, checksums, output materialization and compiler options.

Run python3 tests/test_nzx.py and
NICE_EXPERIMENTS=true sh benchmarks/run_nzr.sh ../Genesis ../SDO.
Pinned inputs and methodology are in the previous reports. Retain the
baseline unless repeated matched measurements establish an advantage.
Vectorized libc memmove can outperform rotations for small indices;
measure the distribution of indices and full checked latency. No speed
claim is made before native results. A separate future experiment can
compare a sparse rank/select history or smaller bounded window chosen
by latency as well as size.

## CI measurements — circular-block path is not a default winner

[Successful cross-platform CI run 48975572946](https://github.com/luwn-dev/Niron-NiCE/actions/runs/48975572946)
compiled all configurations and exercised valid/malformed NZX1 frames.
Representative end-to-end checked medians, in microseconds on hosted runners
(compiler and CPU may differ between runs):

| ARM64, NZX1 Fast | B=0 flat | B=16 | B=32 | B=64 |
|---|---:|---:|---:|---:|
| Genesis | 209.98 | 272.47 | 227.06 | 207.94 |
| SDO | 124.41 | 162.83 | 133.54 | 125.96 |
| Archive | 63.36 | 77.07 | 65.45 | 61.97 |

| x86-64, NZX1 Fast | B=0 flat | B=16 | B=32 | B=64 |
|---|---:|---:|---:|---:|
| Genesis | 197.41 | 490.23 | 345.01 | 264.66 |
| SDO | 108.77 | 295.19 | 209.07 | 152.32 |
| Archive | 48.06 | 119.95 | 86.51 | 62.87 |

These single hosted-run medians are exploratory. Some B=64 ARM64 cases
are slightly quicker but not enough to claim a stable advantage.
The additional address arithmetic and full-block rotation overhead can
overcome fewer moved elements. Keep B=0 by default. Retain the alternate
profiles for future target-specific offline evaluation rather than deleting
them. The winner must be validated on dedicated and held-out workloads.

## Small-index fast path candidate

Flag `NZX_RECENCY_SMALL=8` or `16`, default 0. For a selected
recency index at most this threshold, perform high-to-low fixed
register-address assignments directly. Larger indexes retain the
existing libc memmove, and non-active-window semantics are identical.
This is a compiler-controlled code/branch vs call/short-copy tradeoff;
it may be slower if the switch branch outweighs libc setup. The original
flat and circular-block profiles are still present. A build-time error
rejects combining the new short-index profile with circular-block
recency, so no untested mixed state machine can enter production.

CI runs the independent 4096-index plus 4096-random-step per-window
full-permutation oracle for both new candidates, and the complete
NZX1 valid/invalid interop suite. All same-wire variants decode one
shared frame per corpus and mode. Benchmarks report full checked timing,
workspace and compiled object size, not an isolated branch-only
microbenchmark. No speed claim until runs complete.
