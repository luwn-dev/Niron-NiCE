# CADC v0 — exact conditional-cardinality DAG prototype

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
has a 200000-prefix enumeration limit to bound offline memory/time.
The final finite state count must be between 1 and UINT64_MAX inclusive.

The builder enumerates legal prefixes, coalesces adjacent edges with
equivalent suffixes, interns identical suffix subtrees into an acyclic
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
the SDO compiler. Next verify multi-record bit packing, specialize
common two-field guarded cases into arithmetic, fuse useful consumers
without materializing all fields and compare generated code/throughput
against tuned bitpacking. Do not equate exact legal-state cardinality
with Shannon entropy or claim global optimal compression. Research
source and documentation: [SDO_RESEARCH](../docs/SDO_RESEARCH.md).
