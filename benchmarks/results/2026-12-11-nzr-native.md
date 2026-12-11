# Native NZR1 decoder, split-8 research profile

Run `./benchmarks/run_nzr.sh ../Genesis ../SDO` with C99, Python 3 and the Zstd development library. The runner reads the local NAS0 checkouts and excludes archives and duplicates. Use Genesis `aeaaa6d` and SDO `fe9670b` to reproduce these corpora. It generates the frames using the bounded-history parser and rANS model in `research/nzr_model.py`.

Local AMD EPYC 9V74, GCC 14.2.0 `-std=c99 -O3`, Zstd 1.5.7. Median of 11 alternating timed sets of 64 hot decodes with output materialization and checksum checks. Zstd reuses its context. NZR1 constructs the tables per frame in caller-provided storage. Its CRC-32 IEEE checksum and Zstd's checksum are both enabled. The harness verifies equal output, tests the rejection of a single-bit change in every frame byte, and tests every truncated prefix.

| Corpus | Output | NZR1 bytes | NZR1 decode | Zstd-3 plus checksum bytes | Zstd-3 decode |
|---|---:|---:|---:|---:|---:|
| Genesis, 16 files | 47,986 B | 12,770 | 89.58 µs | 11,538 | 35.02 µs |
| SDO, 16 held-out files | 28,084 B | 7,455 | 49.78 µs | 7,717 | 23.18 µs |

The split-8 decoder reserves 81,920 bytes of table workspace and allocates no heap. Output and input buffers, stack, and code are separate. Zstd reported 95,992 bytes for the reused decoding context, which is not peak RAM. The reference profile limits match history to 4,096 pairs and reads that history from the staged output. It does not publish on malformed input: publication is the caller's responsibility after success. The staged buffer can contain a prefix on error and is not an output-preserving public API.

The native check passes the held-out size target, with a decode latency gap of about 2.15 times on SDO. Genesis still has a gap on both dimensions. NZR1 is an isolated research contract. Profile selection, sparse/compact table tradeoffs, interleaving and end-to-end checked throughput are the next experiments.
