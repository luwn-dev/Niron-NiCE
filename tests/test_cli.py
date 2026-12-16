#!/usr/bin/env python3
"""Check the stream CLI against a byte-level framing oracle."""
import struct
import subprocess
import sys
import zlib


MAGIC = b"NIRONNC\x01"
END = b"\0\0"
RECORDS = 21845


def run(command, data, status=0):
    result = subprocess.run([sys.argv[1], command], input=data, capture_output=True)
    assert result.returncode == status, (command, result.returncode, result.stderr)
    return result.stdout


def chunk(frame):
    return struct.pack("<HI", len(frame), zlib.crc32(frame)) + frame


def frames(stream):
    assert stream.startswith(MAGIC)
    offset = len(MAGIC)
    while True:
        length, = struct.unpack_from("<H", stream, offset)
        if not length:
            assert stream[offset:] == END
            return
        crc, = struct.unpack_from("<I", stream, offset + 2)
        offset += 6
        frame = stream[offset:offset + length]
        assert len(frame) == length and zlib.crc32(frame) == crc
        yield frame
        offset += length


small = b"\x00\x00\x0a\x00\x1a\x00\xff\x00"
frame = b"\x00" + struct.pack("<Q", len(small) // 2) + small[::2]
example = MAGIC + chunk(frame) + END
assert run("pack", small) == example
assert run("unpack", example) == small
assert run("verify", example) == b""
assert run("pack", b"") == MAGIC + END
assert run("unpack", MAGIC + END) == b""
assert b"pack|unpack|verify" in run("--help", b"")
assert run("unknown", b"", 1) == b""

for count in (RECORDS - 1, RECORDS, RECORDS + 1, 2 * RECORDS + 7):
    data = bytes(x for i in range(count) for x in (i % 256, i % 21 if i % 17 == 0 else 0))
    packed = run("pack", data)
    counts = [struct.unpack_from("<Q", current, 1)[0] for current in frames(packed)]
    assert counts == [min(RECORDS, count - i) for i in range(0, count, RECORDS)]
    assert run("unpack", packed) == data
    assert run("verify", packed) == b""

for index in range(len(example)):
    assert run("verify", example[:index], 2) == b""
for bad in (example + b"x", example[:7] + b"\x02" + example[8:],
            MAGIC + b"\xff\xff", MAGIC + chunk(bytes(9)) + END,
            MAGIC + chunk(b"\xff" + frame[1:]) + END):
    assert run("verify", bad, 2) == b""

corrupt = bytearray(chunk(frame))
corrupt[-1] ^= 1
assert run("unpack", MAGIC + corrupt + END, 2) == b""
assert run("unpack", MAGIC + chunk(frame) + corrupt + END, 2) == small
assert run("pack", b"\xff", 2) == MAGIC
assert run("pack", b"\xff\x15", 2) == MAGIC
print("CLI framing, binary round trips, chunk bounds and damaged streams passed")
