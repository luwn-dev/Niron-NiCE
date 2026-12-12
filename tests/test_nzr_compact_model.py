# SPDX-License-Identifier: Apache-2.0
"""Experimental compact model and bounded renormalization interoperability."""
from pathlib import Path
import random
import struct
import tempfile

from test_nzr_profiles import MODEL, build, checksum, decode, frame


def main():
    rng = random.Random(8342)
    with tempfile.TemporaryDirectory() as tmp:
        libs = [build(Path(tmp), c, s, r)
                for c in (0, 1) for s in (0, 1) for r in (0, 1)]

        libs.append(build(Path(tmp), 0, 1, 1, intervals=1))

        def verify(data, n, expected=None, invalid=False):
            results = [decode(lib, data, n) for lib in libs]
            assert all(x == results[0] for x in results)
            if invalid:
                assert results[0][0] != 0
            elif expected is not None:
                assert results[0] == (0, expected)

        # The dense alphabet and skew force mode 2 to beat the legacy table.
        values = bytes(range(256)) * 8 + b"\0" * 4096
        ranks = b"\x05" * len(values)
        fields = [b"\0" * len(values), b"", b"", ranks, values]
        encoded = [MODEL["encode_stream"](x, True) for x in fields]
        assert encoded[4][0] == 2
        plain = bytes(v for pair in zip(values, ranks) for v in pair)

        def wrap(parts, counts):
            head = struct.pack("<4sBBIB", b"NZR1", 8, 0, len(values), 5)
            head += b"".join(struct.pack("<II", n, len(p))
                             for n, p in zip(counts, parts))
            return checksum(head + b"".join(parts))

        counts = list(map(len, fields))
        data = wrap(encoded, counts)
        repaired = checksum(bytearray(data[:-4]))
        assert isinstance(repaired, bytes) and repaired == data
        verify(repaired, len(plain), plain)
        verify(data, len(plain), plain)
        # Force both singleton representations, including a bitmap whose
        # only set bit is in the last byte. The encoder prefers mode 1.
        for value in (0, 255):
            bitmap = (1 << value).to_bytes(32, "little")
            for model in (b"\x01" + struct.pack("<HBH", 1, value, 4096),
                          b"\x02" + bitmap):
                state = struct.pack("<I", MODEL["RANS_L"])
                expected = bytes((value, 5)) * len(values)
                verify(wrap(encoded[:4] + [model + state], counts), len(plain), expected)
                for tail in (state[:-1], state + b"\0",
                             struct.pack("<I", MODEL["RANS_L"] + 1)):
                    verify(wrap(encoded[:4] + [model + tail], counts),
                           len(plain), invalid=True)
        assert len(data) < len(frame(fields, len(values)))
        for n in (0, 1, 7, 64, 511, 4097):
            raw = bytes(v for _ in range(n)
                        for v in (rng.randrange(256), rng.randrange(21)))
            tokens = list(MODEL["tokens_from_pairs"](raw))
            old = MODEL["pack_frame"](raw, tokens)
            new = MODEL["pack_frame"](raw, tokens, compact_model=True)
            assert len(new) <= len(old)
            verify(old, len(raw), raw)
            verify(new, len(raw), raw)
        # Repaired checksum mutations of the new stream header and body.
        for _ in range(128):
            broken = bytearray(data[:-4])
            pos = rng.randrange(51, len(broken))
            broken[pos] ^= 1 << rng.randrange(8)
            verify(checksum(broken), len(plain))
        # No support; missing weights; noncanonical varint; sum exhausted.
        for bad in (b"\x02" + bytes(32) + bytes(4),
                    b"\x02\x03" + bytes(31) + bytes(4),
                    b"\x02\x03" + bytes(31) + b"\x80\x00" + bytes(4),
                    b"\x02\x07" + bytes(31) + b"\xff\x1f\x01" + bytes(4)):
            parts = encoded[:4] + [bad]
            verify(wrap(parts, counts), len(plain), invalid=True)
    print("NZR1 compact-model and bounded renormalization profiles passed")


if __name__ == "__main__":
    main()
