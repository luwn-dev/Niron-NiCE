# NZR1 same-wire profile experiment

Two independent compile-time switches (default 0):

| NZR_COMPACT_TABLES | NZR_CRC_SLICE4 | Table workspace | Additional CRC lookup data |
|---:|---:|---:|---:|
| 0 | 0 | 81,920 B | 0 B |
| 0 | 1 | 81,920 B | 3,072 B |
| 1 | 0 | 25,600 B | 0 B |
| 1 | 1 | 25,600 B | 3,072 B |

Workspace values follow directly from the array layouts and are asserted in
the profile tests. Compact tables index a per-stream array of packed entries
with one byte per slot, reducing workspace by 68.75% at the cost of a dependent
load. Slicing-by-four uses the same reflected IEEE CRC-32 polynomial and
checksum coverage; it is not the incompatible CRC-32C instruction. It exchanges
read-only table space for fewer serial CRC steps. Neither change alters the wire,
encoder, heap allocation, validation contract or default profile.

Run `python3 tests/test_nzr_profiles.py` on Linux with a C99 compiler. It
compiles all four variants with strict warnings, checks raw and entropy-coded
streams against the Python encoder, compares repaired-CRC mutations, checks
known malformed cases and output canaries. It is not a substitute for
sanitizer fuzzing or a formal proof.

Run `sh benchmarks/run_nzr.sh ../Genesis ../SDO` with the pinned corpora from
the [baseline report](2026-12-11-nzr-native.md). The runner builds all four
variants, prints decoder object sizes where available and reports matched
output, checked latency, and workspace for each. Reuse the same compiler,
hardware and inputs; run repeated trials before selecting a default. The
reported object size is not a complete linked footprint. The benchmark does
not isolate CRC/setup cost yet.

No measured speed improvement is claimed here. The compact profile may lose
on some CPUs because of the extra lookup, and the CRC profile may lose on
small packets or constrained flash. Retain the baseline and record losses.

The `nzr-native-benchmark` CI matrix checks out Genesis and SDO at the full
pinned commit IDs, runs the same comparison on Linux x86-64 and AArch64,
and uploads `nzr-native-<runner>` logs with CPU, compiler, dependency and
revision provenance. Hosted-runner timing is exploratory, not a release
performance guarantee; use dedicated hardware for promotion decisions.

## Cost-aware token selection

The baseline parser uses legacy prefix-cost estimates, not the actual NZR1
entropy model. The alternative uses a bounded match graph and a shortest path
for fixed additive symbol costs, then re-estimates costs for up to three
passes. Only a strictly smaller complete split-8 frame replaces the baseline.
The runner now prints both parses and all four decode profiles; it does not
measure encoder time yet. No compression improvement is claimed until the
pinned-corpus run completes. The Python encoder is an allocating offline
research oracle. The native decoder has the same bounds and wire contract.

## Compact frequency model and bounded renormalization

Mode 2 is experimental, not backward-readable by the original decoder.
The updated decoder reads modes 0, 1 and 2. Mode 2 uses 32 bytes of support,
ascending symbol order, canonical positive base-128 frequency values (one
or two bytes), and the final frequency inferred from the 4096-slot sum.
The encoder chooses the shortest complete stream including its model bytes;
the legacy encoder remains available. The cost parser retains the smallest
complete candidate. This is a general model-header optimization rather than
a new entropy algorithm. The alternative renormalization profile exploits
the invariant state >= 2^23 before a pull: after the inverse rANS step,
state >= 2^11, so at most two byte reads are necessary. Both reads are checked
independently. The default retains the loop. Compare latency, object footprint
and workspace with the same CRC and inputs. Neither change adds heap storage.
