# Experimental adaptive schema wire

The adaptive generator is separate from the existing static schema generator and the Genesis A0/A2 format. Schema and record count are external. At least one field must have cardinality greater than one. Field count, radices, and dense bucket partition are inherited from schema.py. All integers and masks are LSB-first.

Generate: `python3 generator/adaptive.py examples/radices.json codec.h --word 64 --name game`. The output contains the original schema API plus game_a_adaptive_bound, game_a_adaptive_plan, game_a_adaptive_pack and game_a_adaptive_unpack. These operate on the same row-major u64 arrays; input/output buffers must be disjoint, valid for their declared lengths, and immutable during validation.

## Wire

A single leading byte is 0 for the original global dense stream, or 1 for a sequence of at most 128-row blocks (count determines block boundaries). Empty input uses global dense. Each block starts with a mode byte:

| Mode | Payload |
|---|---|
| 0 | Existing dense schema bitstream for that block, byte padded |
| 1 | Sequence of one-byte run lengths minus one (1..128 rows), each followed by one dense row, byte padded |
| 2 | LSB-first presence mask over nonconstant fields, row-major, rounded to bytes; concatenated nonzero ranks x-1 with width ceil(log2(radix-1)), rounded to bytes |

A nonzero value in a binary field has zero rank bits. Singleton fields have neither mask nor rank bits. Padding is zero. Out-of-range ranks, invalid modes, overlong runs, truncation and trailing bytes are rejected. The decoder accepts legal nonminimal mode choices, not only the encoder's chosen representation. Validation precedes writes; no allocations and no input-sized scratch, with one u64 row of explicit scratch in run mode. Compiler stack usage is not yet measured. This is not a self-describing or authenticated container.

## Exact selection

For a block of n rows, B dense bits per row, a nonconstant-field count A, runs R, nonzero values x, and rank widths w_j = ceil(log2(radix_j-1)):

- Dense: ceil(n B / 8).
- Runs: R (1 + ceil(B / 8)).
- Sparse: ceil(n A / 8) + ceil(sum of w_j over nonzero values / 8).

Select the smallest block payload (ties prefer dense, then runs, then sparse). Compare 1 + sum(1 + chosen block payload) against 1 + ceil(total rows * B / 8), prefer global on ties. The result is exact size-optimal among these candidates and fixed block boundaries. It never exceeds original dense bytes + one. This is not a bound for arbitrary lossless compression or an entropy-optimal distribution model.

The byte oracle independently computes each representation with Python integers and verifies exact output. The matched external benchmark includes adaptive decoding alongside dense NiCE, fixed-field bitpacking and LZ4/Zstd pipelines. Further work: entropy/conditional support ranking, variable block boundaries, fewer validation passes, profile-specific adaptive code generation, real distributions and measured stack/code costs.
