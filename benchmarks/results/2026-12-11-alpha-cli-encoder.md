# Adaptive encoder and Genesis stream comparison

## Checked adaptive schema encoding

Run `python3 benchmarks/adaptive_encoder_bench.py` from a checkout with commit
`fe6feadf1fadec03362896e4ddfc613150255bf0`. The two checked encoders run in one
process with the same compiler, callers, output capacity and timed operation.
The benchmark verifies byte-for-byte equality before timing. Each column uses
the median of nine alternating samples of eight runs on 16,384 rows. Local
host x86-64 AMD EPYC 9V74, GCC 14.2.0, `-std=c99 -O3`. These synthetic
inputs cover equal and mixed nonzero widths, including singleton fields.
Numbers are nanoseconds per input row.

| Schema | Distribution | Bytes | Baseline | Updated |
|---|---|---:|---:|---:|
| base21x7 | uniform | 63,489 | 34.060 | 20.329 |
| base21x7 | sparse90 | 14,223 | 94.120 | 55.760 |
| base21x7 | sparse50 | 48,593 | 204.971 | 135.585 |
| base21x7 | runs32 | 2,689 | 32.957 | 11.350 |
| ternary40 | uniform | 131,073 | 229.346 | 60.382 |
| ternary40 | sparse90 | 35,819 | 318.081 | 170.247 |
| ternary40 | sparse50 | 109,429 | 594.842 | 270.013 |
| ternary40 | runs32 | 4,737 | 63.237 | 62.709 |
| mixed | uniform | 49,153 | 41.841 | 31.722 |
| mixed | sparse90 | 9,936 | 93.557 | 62.354 |
| mixed | sparse50 | 33,892 | 165.888 | 98.822 |
| mixed | runs32 | 2,177 | 37.248 | 29.344 |

The planner only needs the count of nonzero ranks, their bit widths and the
support cardinality for that count. It can skip colex rank construction until
emission and reuse the payload length computed during mode selection. The
reported gains apply to generated adaptive encoding. Decoding and the separate
Genesis A0/A2 API keep their existing algorithms.

## User-facing CLI on a real corpus

Run `python3 benchmarks/genesis_corpus.py ../Niron-Genesis build/niron-nice`
with shared LZ4 and Zstd libraries. Genesis revision
`aeaaa6dcc5ffd77347483c2fd1c9ee16b1f27117`, 16 canonical NAS0 files outside
`archive/`, 23,993 normalized tokens. Each input record is a two-byte
`[value, rank]` pair. All compared payloads restore the same pairs or their
reversible representation. Concatenation is a benchmark, with source-file
boundaries excluded for all pipelines. This is a byte-size comparison.

| Pipeline | Bytes |
|---|---:|
| Input records | 47,986 |
| NiCE v1 stream including framing and CRC | 28,587 |
| LZ4 1.10.0 raw block | 19,188 |
| Zstd 1.5.7 level 3 on input records | 11,534 |
| Zstd level 3 on the NiCE stream | 20,825 |
| Zstd level 3 on separate value and rank planes | 12,497 |

LZ4 block length and decoded length are external. Zstd includes its own frame.
NiCE reduces the pair stream by 40.4% on this corpus. LZ4 and Zstd produce
smaller outputs, and feeding NiCE into Zstd loses useful repeated byte
patterns here. The next comparison should measure dictionary/window choices,
encode and decode throughput, and peak working memory on this and additional
corpora. The NAS0 example also reproduced identical assembled machine bytes
for all 16 files after normalization on Linux x86-64.
