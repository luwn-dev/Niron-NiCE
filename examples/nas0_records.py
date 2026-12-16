#!/usr/bin/env python3
"""Convert Genesis NAS0 tokens to NiCE pairs or back to canonical NAS0 text."""
import argparse
from pathlib import Path
import re
import sys


MARKERS = ("", "@", "!", "%", "^", "~", "&", *"GHIJKLMNOPQRST")
RANK = {marker: rank for rank, marker in enumerate(MARKERS)}
TOKEN = re.compile(rb"([@!%^~&G-T]?)([0-9A-Fa-f]{2})")


def to_records(source):
    records = bytearray()
    for line_number, line in enumerate(source.split(b"\n"), 1):
        offset = 0
        line = line.split(b"#", 1)[0].strip(b" \t\r\v\f")
        while offset < len(line):
            match = TOKEN.match(line, offset)
            if not match:
                raise ValueError(f"invalid NAS0 token on line {line_number}")
            marker, value = match.groups()
            records.extend((int(value, 16), RANK[marker.decode("ascii")]))
            offset = match.end()
            while offset < len(line) and line[offset] in b" \t\r\v\f":
                offset += 1
    return records


def to_nas0(records):
    if len(records) % 2:
        raise ValueError("incomplete record")
    tokens = []
    for offset in range(0, len(records), 2):
        value, rank = records[offset:offset + 2]
        if rank >= len(MARKERS):
            raise ValueError(f"invalid rank in record {offset // 2}")
        tokens.append(f"{MARKERS[rank]}{value:02x}")
    return (" ".join(tokens) + "\n").encode("ascii") if tokens else b""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("direction", choices=("encode", "decode"))
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        convert = to_records if args.direction == "encode" else to_nas0
        sys.stdout.buffer.write(convert(args.input.read_bytes()))
    except (OSError, ValueError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
