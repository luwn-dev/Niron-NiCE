# Experimental frame compatibility

Genesis A0/A2: mode byte, little-endian u64 record count (0..21845), then exactly one payload. Modes 0–4 are raw8, dense16, LSB-first 9/14-bit prefix (zero rank: value<<1; otherwise value<<6 | rank<<1 | 1), mask (flags then up to eight values then nonzero ranks), B5 (five value bytes padded with zero, three little-endian bytes of Horner base-21 ranks for actual records). All tails canonical, exact EOF. Mode 5 requires nonempty count and one mode 0–4 per consecutive group of up to 256 records. No recursive modes. Decoder accepts any canonical mode, not only minimum size.

Planning chooses minimum exact length, tie lower mode; mode 5 only when strictly smaller than global. Mask specifies allowed base modes; no cost-first policy in this API. Status 0/2/3 success/invalid/limit. Byte lengths include the header. Caller supplies disjoint, live, immutable input and adequate output; library cannot validate C pointer lifetime. Decode validates before writing. No checksum, magic or version in inherited frame. A separate public .nice container must be versioned and must not silently change existing frame semantics.

Upstream: [Genesis aeaaa6d](https://github.com/luwn-dev/Niron-Genesis/tree/aeaaa6dcc5ffd77347483c2fd1c9ee16b1f27117), [A2 contract](https://github.com/luwn-dev/Niron-Genesis/blob/aeaaa6dcc5ffd77347483c2fd1c9ee16b1f27117/adaptive/blocks/README.md), [block mathematics](https://github.com/luwn-dev/Niron-Genesis/blob/aeaaa6dcc5ffd77347483c2fd1c9ee16b1f27117/docs/NICE_BLOCKS.md).

## CLI stream version 1

The experimental CLI wraps unchanged A0/A2 frames in a versioned stream. This profile accepts the fixed Genesis pair schema. The separate generated schema formats have their own contracts.

| Structure | Representation |
|---|---|
| Stream header | ASCII `NIRONNC` followed by byte 1 |
| Frame | Nonzero little-endian u16 inner-frame length, little-endian u32 CRC-32, then the inner frame |
| End | Zero u16 followed immediately by EOF |

CRC-32 uses the reflected IEEE polynomial `0xedb88320`, initial value `0xffffffff` and final XOR `0xffffffff`. It covers only the inner frame bytes. Each frame has 1–21,845 records and is bounded to 46,430 bytes. `pack` uses blocks of 21,845 records except the tail and selects the smallest A0/A2 variant within each frame. `verify` checks the same framing, checksums and record payload as `unpack` without producing output. Empty input becomes a header and terminator.

Exit status is 0 for success, 1 for invalid arguments, 2 for invalid data and 3 for I/O errors. File redirection is streaming. A failure can leave a valid prefix in stdout or a partially written frame on an I/O failure. Check the exit status before publishing a redirected output file. Use separate input and output paths. Frame CRC detects accidental frame corruption. The stream specifies neither authenticity nor a whole-stream checksum.
