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
| 3 | Conditional support ranks: consecutive groups of at most 16 active positions, described below |

A nonzero value in a binary field has zero rank bits. Singleton fields have neither mask nor rank bits. Padding is zero. Out-of-range ranks, invalid modes, overlong runs, truncation and trailing bytes are rejected. The decoder accepts legal nonminimal mode choices, not only the encoder's chosen representation. Validation precedes writes; no allocations and no input-sized scratch, with one u64 row of explicit scratch in run mode. Compiler per-function stack reports are available; measured peak stack remains pending. This is not a self-describing or authenticated container.

## Exact selection

For a block of n rows, B dense bits per row, a nonconstant-field count A, runs R, nonzero values x, and rank widths w_j = ceil(log2(radix_j-1)):

- Dense: ceil(n B / 8).
- Runs: R (1 + ceil(B / 8)).
- Sparse: ceil(n A / 8) + ceil(sum of w_j over nonzero values / 8).
- Conditional: ceil(sum over groups of min(k+1,g) + bit_length(binomial(g,k)-1) + sum of w_j over nonzero values, all divided by 8).

Select the smallest block payload (ties prefer dense, then runs, then sparse, then conditional). Compare 1 + sum(1 + chosen block payload) against 1 + ceil(total rows * B / 8), prefer global on ties. The result is exact size-optimal among these candidates and fixed block boundaries. It never exceeds original dense bytes + one. This is not a bound for arbitrary lossless compression or an entropy-optimal distribution model.

The byte oracle independently computes each representation with Python integers and verifies exact output. The matched external benchmark includes adaptive decoding alongside dense NiCE, fixed-field bitpacking and LZ4/Zstd pipelines. Further work: faster conditional unranking, variable block boundaries, profile-specific adaptive code generation, real distributions and measured peak stack/linked code costs.

## Conditional support extension (mode 3)

Flatten active (nonconstant) positions in row-major order inside a block. Split into consecutive groups of g=min(16, remaining active positions). If k positions are nonzero, emit k one bits and a zero terminator, except when k=g (no terminator). Then emit the colex rank S=sum_{j=1..k} binomial(p_j,j), where p_j are ascending zero-based positions. Its exact fixed width is bit_length(binomial(g,k)-1). Next emit each nonzero value minus one in its original field's nonzero rank width, in ascending position order. No group padding; zero padding only at the block end. A zero-bit rank is allowed at cardinality one. The count is explicitly encoded, not free side information. The group count and support rank uniquely determine the support, with exact cardinality bound conditional on k; this is not globally entropy-optimal. Fixed 16-position groups bound combinatorial work. Pascal and width tables are compile-time constants (867 bytes before compiler elimination/alignment). Uniform power-of-two nonzero domains with width <=4 support a single packed value read per group and skip unranking during validation, since all value combinations are valid. General domains verify each rank. Existing mode 0/1/2 streams remain decodable. Old decoders do not support mode 3; experimental format, no forward-compatibility guarantee.

The checked reader validates the complete frame before writing any output. Global dense delegates to the existing checked dense decoder directly; block dense and run expansion use a private unchecked writer only after validation on immutable input. Sparse masks iterate set bits and bound every value read; no input-sized scratch. The code generator does not assume AVX2/BMI2 for these scalar changes.

## Encoder policy

adaptive_plan_mask and adaptive_pack_mask accept an unsigned mode mask (bits 0..3, bit 0 mandatory, no higher bits). Global dense remains the fallback; mask 3 enables runs, mask 7 additionally enables old sparse masks, and mask 15 enables conditional support. Original entry points use mask 15. Selection is size-minimal only within permitted modes. A smaller mask can reduce planning/decode work, but speed is workload-dependent. All masks share the same decoder. The benchmark includes masks 3, 7 and 15 on the same runner and measures complete NiCE encoding separately; it does not yet measure external compression time.

Disabled modes are not scanned. Sparse mode is skipped when its mask alone cannot beat the current best; conditional mode is skipped when one count bit per group already cannot beat it. Ties still prefer the earlier mode. [Matched measurements and compiler resource reports](../benchmarks/results/2026-12-01-conditional-support.md).

## Specialized generation and bounded windows

`generator/adaptive.py --modes MASK` emits a decoder restricted to a compile-time mode set (odd integer 1..15, dense mandatory). Its default encoder uses the same mask; explicit encoder masks must be subsets. Restricted decoders accept legal streams using supported modes and reject excluded modes before output writes. `--no-fast-window` retains separate checked reads. For uniform power-of-two nonzero domains, the generator proves the maximum group width across all g=1..16 and k=0..g. When <=57 bits, an eight-byte little-endian window covers the entire group at any bit offset, with a bounded short-tail load. Count, rank and values are extracted after extent checks; one/full support unranking is direct. No wire changes or extra guard bytes. [Matched measurements](../benchmarks/results/2026-12-01-conditional-window.md).

## Specialized consumers

`--consumer u8`, `u16`, `u32`, or `u64` selects uniform output element width; the generator rejects schemas exceeding that width. The adaptive unpack signature uses the selected type, capacity is in elements. Encoders and static APIs retain their original types. `--consumer sum` generates `name_a_adaptive_sum(src,len,n,&result)` with exact unsigned modulo-2^64 sum of all fields. A private accumulator is published only on success. Uniform nonzero power-of-two groups may skip support reconstruction; repeated rows multiply a checked row aggregate. All wire layouts unchanged. [Measurements](../benchmarks/results/2026-12-01-consumers.md).
