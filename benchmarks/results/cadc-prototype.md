# CADC v0/v1 — exact conditional-cardinality DAG prototype

This is a research proof-of-concept, not a released SDO language feature or
an NZX1 replacement. Python offline generator:
`research/cadc_oracle.py`; exact exhaustive and native C99 differential tests:
`tests/test_cadc.py`. Example schema `examples/cadc-health-action.json`.

```sh
python3 research/cadc_oracle.py examples/cadc-health-action.json /tmp/cadc.h --name cadc
python3 tests/test_cadc.py
```

The schema lists 1..8 bounded integer fields of radix 1..256 in wire order.
Each may have one strict equality guard on a preceding field; if the
guard is true, its allowed set overrides the full field domain.
The validator rejects unknown schema properties, duplicate field names,
future dependencies, invalid values and empty allowed sets. The generator
has a 200000-context budget to bound offline memory/time (v0 counted
all prefixes).
The final finite state count must be between 1 and UINT64_MAX inclusive.

The builder enumerates distinct live equality contexts, coalesces adjacent
edges with equivalent suffixes, interns identical suffix subtrees into an acyclic
finite DAG and counts legal suffix states with exact integer arithmetic.
Rank sums counts of lexicographically previous legal branches; unrank
selects the unique weighted interval. This is a bijection by induction
on the remaining field depth. The required fixed payload width is
`bit_length(count-1)`; a singleton requires 0 bits. Generated scalar
C99 stores immutable DAG tables in static storage, uses no heap and
exposes rank, unrank, encode and decode with caller-owned buffers.
The integer rank is byte-encoded little endian, rejecting unused ranks
and noncanonical high padding by checking rank < state count. Schema ID,
frame length/count, checksum and context synchronization are not included.

For the example, 4 health values x 21 action values would allow 84
combinations in the independent schema, requiring 7 fixed payload bits.
If health 0 requires action 0, there are exactly 1 + 3*21 = 64
admissible combinations, requiring 6 bits. Both still require one
byte when each record is transported alone. Real savings require
bit-level batching, schema sharing and correct frame overhead accounting.

The generated scalar table format is deliberately simple. It is not
code-size optimal, vectorized, fast, public ABI-stable or integrated with
the SDO compiler. Next specialize
common two-field guarded cases into arithmetic, extend useful consumers and compare generated code/throughput
against tuned bitpacking. Do not equate exact legal-state cardinality
with Shannon entropy or claim global optimal compression. Research
source and documentation: [SDO_RESEARCH](../../docs/SDO_RESEARCH.md).



## v1: memoized contexts, raw batched ranks, checked Direct count

A bit per target guard captures whether its earlier source matched. After
the guard is consumed, that bit is dropped. At the same depth, equivalent
live equality outcomes imply identical future admissible sets: future
guards see only those outcomes or future digits. Memoization on
(depth, live mask) therefore preserves lexicographic ranks without
enumerating all legal prefix combinations. Adjacent range coalescing and
suffix interning remain unchanged. This is not a general minimal automaton
claim and does not generalize to arbitrary predicates.

Seven independent radix-256 fields now compile in 8 contexts (2^56 legal
states); the earlier 200000-prefix budget could not complete this case.
The uint64 state-count ABI still rejects 2^64. Tests now independently
filter legal tuples before checking ranks, exercise multiple distinct
guards on a single source, a 64-bit rank schema, invalid padding/ranks,
empty/singleton batches, overflow, and unchanged outputs on failure.

New generated C99 APIs: batch_size, batch_encode, batch_decode, count_equal.
The raw batch is concatenated fixed-width ranks, least-significant bit
first, with zero padding to a byte boundary. Caller supplies schema and
record count; exact length, canonical padding, and each legal rank are
checked. Batch encode and decode preflight validity before writing any
output. Direct count validates each rank and walks only the prefix through
the requested field; it accumulates locally and publishes only on success.
It does not allocate or materialize the record array. For singleton schemas
it returns the result in constant time. No CRC, schema ID, or record count
is transmitted by this experimental API; it is not a stable wire format.

### Local controlled smoke benchmark (2026-12-16)

Reproduce: `python3 benchmarks/cadc_batch_benchmark.py`.
GCC 14.2.0, -O3, x86-64 AMD EPYC 9V74 cloud CPU, C clock() process
CPU time, deterministic synthetic 1000-record health/action snapshot,
5000 repetitions per operation, three runs. No external baseline or
dedicated CPU pinning. Payload only: 750 B vs 875 B ideal independent
7-bit packing or 1000 B standalone byte ranks. Decoded uint32 array:
8000 B. Direct writes only a size_t result (excludes caller input and
local state). This is not a complete network-frame comparison.

| Operation | Three run times (ns/record) |
|---|---|
| Batch encode | 6.69 / 7.09 / 6.46 |
| Decode+count health | 9.69 / 8.30 / 7.07 |
| Direct count health | 3.95 / 3.82 / 3.43 |
| Decode+count action | 8.37 / 9.86 / 7.09 |
| Direct count action | 4.94 / 4.65 / 4.71 |

Matched-run Direct speedups: health 2.06–2.46x, action 1.51–2.12x.
Initial two-pass Direct (validate all ranks, then scan again) measured
0.95–1.10x for health and 0.98–1.11x for action; fusing validity checks
with accumulation improved the result without weakening validation.
These are small-schema results against our own fully checked batch
decoder, not Zstd, manual bitpack or a general speed claim. Next: larger
schemas, tuned packed baseline, code/rodata and stack measurement,
dedicated hardware, fuzzing and a versioned integrity/context envelope.
