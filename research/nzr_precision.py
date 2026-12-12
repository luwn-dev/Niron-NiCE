# SPDX-License-Identifier: Apache-2.0
"""Offline precision/interleaving experiment. No production NZR1 output.

Run python3 research/nzr_precision.py records.bin on the pinned raw records.
Assume a distinct four-byte magic and reuse one mode byte per stream:
raw or 2 table types x 5 precisions x 4 lane counts fit in 41 codes.
Counts include the five size pairs, checksum, states and model bytes.
This measures size and active slots, not speed or allocated memory.
"""
import json
from pathlib import Path
import sys

from nzr_model import RANS_L, factor, normalize, refine_parse


def probe(data, bits, lanes):
    """Round-trip interleaved states sharing one renormalization stack."""
    if not data:
        return 1, 0, 0
    size = 1 << bits
    weights = normalize(data, size)
    table = []
    starts = {}
    ordered = sorted(weights.items())
    for symbol, frequency in ordered:
        starts[symbol] = len(table)
        table.extend([symbol] * frequency)
    sparse = 3 + 3 * len(weights)
    bitmap = 33 + sum(1 + (f >= 128) for _, f in ordered[:-1])
    states = [RANS_L] * lanes
    tail = bytearray()
    for i in reversed(range(len(data))):
        symbol = data[i]
        frequency = weights[symbol]
        state = states[i % lanes]
        while state >= ((RANS_L >> bits) << 8) * frequency:
            tail.append(state & 255)
            state >>= 8
        q, r = divmod(state, frequency)
        states[i % lanes] = (q << bits) + r + starts[symbol]
        assert RANS_L <= states[i % lanes] < 2**31
    total = min(sparse, bitmap) + 4 * lanes + len(tail)
    for i, expected in enumerate(data):
        state = states[i % lanes]
        slot = state & (size - 1)
        symbol = table[slot]
        assert symbol == expected
        state = weights[symbol] * (state >> bits) + slot - starts[symbol]
        while state < RANS_L:
            state = (state << 8) | tail.pop()
        states[i % lanes] = state
    assert not tail and states == [RANS_L] * lanes
    return total, size, bits


def sweep(raw):
    tokens, frame, _ = refine_parse(raw)
    fields = factor(tokens, 8, False)
    for lanes in (1, 2, 4, 8):
        choices = []
        baseline = 55
        for field in fields:
            raw_cost = (1 + len(field), 0, 0)
            trials = [probe(field, bits, lanes) for bits in range(8, 13)]
            baseline += min(raw_cost, trials[-1])[0]
            choices.append(min(raw_cost, *trials))
        if lanes == 1:
            assert baseline == len(frame)
        yield dict(lanes=lanes, fixed12_bytes=baseline,
                   adaptive_bytes=55 + sum(t[0] for t in choices),
                   active_slots=sum(t[1] for t in choices),
                   bits=[t[2] for t in choices])


if __name__ == "__main__":
    for result in sweep(Path(sys.argv[1]).read_bytes()):
        print(json.dumps(result))
