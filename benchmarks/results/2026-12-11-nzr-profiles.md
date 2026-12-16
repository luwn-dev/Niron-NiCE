# NZR1 profile and cost-parser CI measurements

Source: [CI run 48816510858](https://github.com/luwn-dev/Niron-NiCE/actions/runs/48816510858),
commit c0b9e8b587a829833ecd3d3d0025a6f6513dd61b. Pinned corpora: Genesis
aeaaa6dcc5ffd77347483c2fd1c9ee16b1f27117 and SDO
fe9670b41d1fca4e78c08fc1f134dae521bb5cbc (16 unique files each).
GCC 13.3.0 -O3, Zstd 1.5.5, hosted Linux x86-64 AMD EPYC 9V45 and
AArch64 Neoverse-V3. Median of 11 alternating timed sets of 64 hot decodes,
materialized output and checksums, reused Zstd context.

| Corpus | Output bytes | Greedy NZR1 | Cost NZR1 | Zstd-3 |
|---|---:|---:|---:|---:|
| Genesis | 47986 | 12770 | 12524 | 11534 |
| SDO | 28084 | 7455 | 7257 | 7720 |

All times below in microseconds, with bytewise CRC (B) or slice4 CRC (S).
D = direct 81920-byte table workspace, C = compact 25600-byte workspace.

| CPU / corpus | Greedy D/B | Greedy D/S | Greedy C/B | Greedy C/S | Cost D/B | Cost D/S | Cost C/B | Cost C/S |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| x86 Genesis | 83.57 | 65.37 | 88.54 | 73.71 | 83.55 | 66.01 | 88.41 | 67.96 |
| x86 SDO | 47.82 | 36.51 | 50.84 | 39.39 | 46.78 | 36.17 | 48.75 | 37.74 |
| ARM Genesis | 92.83 | 76.16 | 84.26 | 65.54 | 88.92 | 72.45 | 87.07 | 68.16 |
| ARM SDO | 44.48 | 34.94 | 47.23 | 35.84 | 43.29 | 32.92 | 46.62 | 37.09 |

Zstd matched cost-frame runs (fastest NZR configuration): x86 Genesis 26.76,
x86 SDO 18.17, ARM Genesis 31.60, ARM SDO 21.08 us. No overall speed win.
Greedy-to-cost size reductions 1.93% and 2.66%; SDO cost frame is 6.00%
smaller than Zstd-3. Hosted timing is exploratory, not a release guarantee.
Object sizes (text+rodata, not complete linked footprint) for D/B, D/S,
C/B, C/S respectively: x86 3042, 6278, 2977, 6209 bytes; ARM 2912, 6136,
2888, 6104 bytes. Compact profile cuts table workspace by 68.75%;
it does not always improve throughput. Slice4 trades 3072 bytes of lookup
data for speed. The new compatibility and native benchmark jobs succeeded
on both Linux architectures; macOS was still queued at report retrieval.

Conditional rank splitting on the greedy parse lowered empirical H0 but
increased total frame size: split-8 Genesis 12788 vs 12770, SDO 7462 vs 7455.
This motivates more compact model metadata rather than enabling additional
streams blindly. Size and checked decode latency goals are still open.
