"""Check symbol models for the bounded-window NAS0 prototype."""

import argparse
import collections
import math
import struct
import zlib
from bisect import bisect_left
from pathlib import Path

SCALE = 12
STATES = 1 << SCALE
RANS_L = 1 << 23


def normalize(data, states=STATES):
    counts = collections.Counter(data)
    weights = {s: max(1, count * states // len(data)) for s, count in counts.items()}
    difference = states - sum(weights.values())
    if difference > 0:
        order = sorted(
            counts,
            key=lambda s: (counts[s] * states % len(data), counts[s]),
            reverse=True,
        )
        for i in range(difference):
            weights[order[i % len(order)]] += 1
    elif difference < 0:
        order = sorted(weights, key=weights.get, reverse=True)
        for symbol in order:
            step = min(weights[symbol] - 1, -difference)
            weights[symbol] -= step
            difference += step
            if difference == 0:
                break
    assert sum(weights.values()) == states
    return weights


def encode_stream(data, compact_model=False, force_entropy=False):
    raw = b"\0" + data
    if not data:
        return raw
    weights = normalize(data)
    starts = {}
    acc = 0
    table = bytearray(struct.pack("<H", len(weights)))
    for s, weight in sorted(weights.items()):
        table.extend(struct.pack("<BH", s, weight))
        starts[s] = acc
        acc += weight
    x = RANS_L
    tail = bytearray()
    for symbol in reversed(data):
        f = weights[symbol]
        threshold = ((RANS_L >> SCALE) << 8) * f
        while x >= threshold:
            tail.append(x & 255)
            x >>= 8
        q, r = divmod(x, f)
        x = (q << SCALE) + r + starts[symbol]
    variant = b"\1" + table + struct.pack("<I", x) + bytes(reversed(tail))
    if force_entropy:
        return variant
    variants = [raw, variant]
    if compact_model:
        support = bytearray(32)
        ordered = sorted(weights)
        frequencies = bytearray()
        for i, symbol in enumerate(ordered):
            support[symbol >> 3] |= 1 << (symbol & 7)
            if i + 1 == len(ordered):
                continue
            weight = weights[symbol]
            if weight < 128:
                frequencies.append(weight)
            else:
                frequencies.extend((128 | (weight & 127), weight >> 7))
        variants.append(b"\2" + support + frequencies
                        + struct.pack("<I", x) + bytes(reversed(tail)))
    return min(variants, key=len)


def decode_stream(frame, count):
    if frame[0] == 0:
        assert len(frame) == count + 1
        return frame[1:]
    table = []
    if frame[0] == 1:
        (k,) = struct.unpack_from("<H", frame, 1)
        index = 3
        for _ in range(k):
            s, f = struct.unpack_from("<BH", frame, index)
            index += 3
            low = len(table)
            table.extend([(s, f, low)] * f)
    else:
        assert frame[0] == 2 and len(frame) >= 37
        symbols = [s for s in range(256)
                   if frame[1 + (s >> 3)] & (1 << (s & 7))]
        assert symbols
        index = 33
        for i, s in enumerate(symbols):
            if i + 1 == len(symbols):
                f = STATES - len(table)
            else:
                f = frame[index]
                index += 1
                if f & 128:
                    upper = frame[index]
                    index += 1
                    assert 0 < upper <= 31
                    f = (f & 127) | (upper << 7)
            assert 0 < f <= STATES - len(table)
            low = len(table)
            table.extend([(s, f, low)] * f)
    assert len(table) == STATES
    (x,) = struct.unpack_from("<I", frame, index)
    index += 4
    out = bytearray()
    for _ in range(count):
        slot = x & (STATES - 1)
        s, f, low = table[slot]
        x = f * (x >> SCALE) + slot - low
        while x < RANS_L:
            x = (x << 8) + frame[index]
            index += 1
        out.append(s)
    assert x == RANS_L and index == len(frame)
    return bytes(out)


def tokens_from_pairs(raw):
    if len(raw) % 2 or any(rank > 20 for rank in raw[1::2]):
        raise ValueError("expected complete value/rank pairs with ranks 0–20")
    records = list(zip(raw[::2], raw[1::2]))
    positions_by_pair = collections.defaultdict(list)
    literal_sizes = [0]
    for i, (_, rank) in enumerate(records):
        if i + 1 < len(records):
            positions_by_pair[tuple(records[i : i + 2])].append(i)
        literal_sizes.append(
            literal_sizes[-1] + (10 if not rank else 13 if rank <= 3 else 16)
        )

    i = 0
    while i < len(records):
        positions = positions_by_pair[tuple(records[i : i + 2])]
        first = bisect_left(positions, i - 4096)
        end = bisect_left(positions, i, first)
        best_gain, best_length, distance = 0, 0, 0
        limit = min(256, len(records) - i)
        for previous in reversed(positions[max(first, end - 128) : end]):
            length = 2
            while length < limit and records[previous + length] == records[i + length]:
                length += 1
            # Use the original bounded-window prefix costs so the experiment
            # isolates the rANS backend from any change to the match parser.
            cost = 12 + 2 * (length - 1).bit_length()
            gain = literal_sizes[i + length] - literal_sizes[i] - cost
            if gain > best_gain:
                best_gain, best_length, distance = gain, length, i - previous
            if length == limit:
                break
        if best_length:
            yield ("match", distance, best_length)
            i += best_length
        else:
            yield ("literal", *records[i])
            i += 1


def factor(operations, column_bits, by_rank):
    fields = [bytearray() for _ in range(7 if by_rank else 5)]
    for kind, a, b in operations:
        if kind == "match":
            fields[0].append(b - 1)
            fields[1].append((a - 1) >> column_bits)
            fields[2].append((a - 1) & ((1 << column_bits) - 1))
        else:
            fields[0].append(0)
            fields[3].append(b)
            fields[4 + min(b, 2) if by_rank else 4].append(a)
    return [bytes(stream) for stream in fields]


def rebuild(fields, column_bits, by_rank):
    shape, high, low, ranks, *values = map(iter, fields)
    out = bytearray()
    for symbol in shape:
        if symbol:
            match_length = symbol + 1
            d = (((next(high) << column_bits) | next(low)) + 1) * 2
            for _ in range(match_length):
                value, rank = out[-d], out[1 - d]
                out.extend((value, rank))
        else:
            r = next(ranks)
            out.extend((next(values[min(r, 2) if by_rank else 0]), r))
    return out


def h0(data):
    counts = collections.Counter(data)
    return -sum(v * math.log2(v / len(data)) for v in counts.values()) / 8



def pack_frame(raw, tokens, split=8, by_rank=False, compact_model=False):
    """Complete experimental frame; all model and framing bytes count."""
    streams = factor(tokens, split, by_rank)
    packed = [encode_stream(s, compact_model) for s in streams]
    header = struct.pack("<4sBBIB", b"NZR1", split, by_rank,
                         len(raw) // 2, len(streams))
    block = header + b"".join(struct.pack("<II", len(s), len(p))
                              for s, p in zip(streams, packed))
    block += b"".join(packed)
    block += struct.pack("<I", zlib.crc32(block))
    decoded = []
    pos = len(header) + 8 * len(streams)
    for stream, payload in zip(streams, packed):
        decoded.append(decode_stream(block[pos:pos + len(payload)], len(stream)))
        pos += len(payload)
    assert pos + 4 == len(block) and rebuild(decoded, split, by_rank) == raw
    return block


def symbol_costs(streams, compact=False, prior=0.5):
    """Integer costs in 1/256 bit units; model absent symbols with smoothing."""
    result = []
    for stream in streams:
        if encode_stream(stream, compact)[0] == 0:
            result.append([8 * 256] * 256)
            continue
        counts = collections.Counter(stream)
        total = len(stream) + 256 * prior
        result.append([round(256 * math.log2(total / (counts[s] + prior)))
                       for s in range(256)])
    return result


def cost_parse(raw, costs, max_candidates=128):
    """Shortest path over the bounded candidate graph for a fixed cost model.

    Each position has a literal edge and every available match length 2..256,
    using up to max_candidates most recent two-record matches within 4096.
    Candidate distances are sorted by modeled price; the cheapest distance
    covering each length suffices because the suffix cost depends only on
    the end position. The graph is acyclic even for overlapping LZ matches.
    Research encoder only; allocates offline, not in the native decoder.
    """
    if len(raw) % 2 or any(rank > 20 for rank in raw[1::2]):
        raise ValueError("expected complete value/rank pairs with ranks 0–20")
    records = list(zip(raw[::2], raw[1::2]))
    n = len(records)
    positions = collections.defaultdict(list)
    for i in range(n - 1):
        positions[tuple(records[i:i + 2])].append(i)
    shape, high, low, ranks, values = costs
    distance_cost = [high[d >> 8] + low[d & 255] for d in range(4096)]
    best = [0] * (n + 1)
    choice = [None] * n
    for i in range(n - 1, -1, -1):
        value, rank = records[i]
        price = shape[0] + ranks[rank] + values[value] + best[i + 1]
        token = ("literal", value, rank)
        limit = min(256, n - i)
        if limit >= 2:
            matches = positions[tuple(records[i:i + 2])]
            first = bisect_left(matches, i - 4096)
            end = bisect_left(matches, i, first)
            candidates = sorted(matches[max(first, end - max_candidates):end],
                                key=lambda p: (distance_cost[i - p - 1], i - p))
            covered = 1
            for previous in candidates:
                length = 2
                while length < limit and records[previous + length] == records[i + length]:
                    length += 1
                if length <= covered:
                    continue
                distance = i - previous
                cost = distance_cost[distance - 1]
                for k in range(covered + 1, length + 1):
                    trial = shape[k - 1] + cost + best[i + k]
                    if trial < price:
                        price, token = trial, ("match", distance, k)
                covered = length
                if covered == limit:
                    break
        best[i], choice[i] = price, token
    out = []
    i = 0
    while i < n:
        token = choice[i]
        out.append(token)
        i += token[2] if token[0] == "match" else 1
    return out, best[0]


def choose_parse(raw, passes=3, compact_model=False):
    """Re-estimate costs, retain the smallest actual complete frame.

    This is not a proof of globally optimal compressed size: costs are fixed
    within a pass, normalization and table overhead depend on the parse.
    """
    tokens = list(tokens_from_pairs(raw))
    best_tokens = tokens
    best_frame = pack_frame(raw, tokens, compact_model=compact_model)
    sizes = [len(best_frame)]
    seen = {tuple(tokens)}
    for _ in range(passes):
        candidate, _ = cost_parse(raw, symbol_costs(factor(tokens, 8, False)))
        block = pack_frame(raw, candidate, compact_model=compact_model)
        sizes.append(len(block))
        if len(block) < len(best_frame):
            best_tokens, best_frame = candidate, block
        key = tuple(candidate)
        if key in seen:
            break
        seen.add(key)
        tokens = candidate
    return best_tokens, best_frame, sizes


def refine_parse(raw):
    """Offline search. Keep the compact incumbent even if a pass regresses."""
    best, frame, sizes = choose_parse(raw, compact_model=True)
    tokens = best
    seen = {tuple(tokens)}
    for _ in range(4):
        fields = factor(tokens, 8, False)
        # Match the actual raw/entropy decision, including bitmap models.
        tokens, _ = cost_parse(raw, symbol_costs(fields, compact=True, prior=0.2))
        key = tuple(tokens)
        if key in seen:
            break
        seen.add(key)
        candidate = pack_frame(raw, tokens, compact_model=True)
        sizes.append(len(candidate))
        if len(candidate) < len(frame):
            best, frame = tokens, candidate
    return best, frame, sizes


def compare(raw, output_path=None, parser_mode="greedy"):
    tokens = list(tokens_from_pairs(raw))
    if parser_mode in ("cost", "compact", "refine"):
        tokens, block, sizes = (refine_parse(raw) if parser_mode == "refine" else
                                choose_parse(raw, compact_model=parser_mode == "compact"))
        print("cost parser complete frame bytes:", sizes, "selected", len(block))
        if output_path:
            output_path.write_bytes(block)
        return
    for split in range(4, 9):
        for by_rank in (False, True):
            streams = factor(tokens, split, by_rank)
            packed = [encode_stream(s) for s in streams]
            # Probe container: magic, two mode bytes, original record count,
            # stream count, each stream's raw and compressed length, then CRC.
            header = struct.pack(
                "<4sBBIB", b"NZR1", split, by_rank, len(raw) // 2, len(streams)
            )
            block = header + b"".join(
                struct.pack("<II", len(s), len(p)) for s, p in zip(streams, packed)
            )
            block += b"".join(packed)
            block += struct.pack("<I", zlib.crc32(block))
            start = len(header) + 8 * len(streams)
            decoded = []
            for i in range(len(streams)):
                count, n = struct.unpack_from("<II", block, len(header) + 8 * i)
                decoded.append(decode_stream(block[start : start + n], count))
                start += n
            assert start + 4 == len(block) and rebuild(decoded, split, by_rank) == raw
            if output_path and split == 8 and not by_rank:
                output_path.write_bytes(block)
            print(
                f"split {split} by_rank {int(by_rank)} H0 {sum(map(h0, streams)):.1f} body+model+framing {len(block)}",
                [len(p) for p in packed],
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument(
        "--output", type=Path, help="write the fixed split-8 NZR1 frame"
    )
    parser.add_argument("--parser", choices=("greedy", "cost", "compact", "refine"), default="greedy",
                        help="experimental split-8 cost parser, or baseline")
    args = parser.parse_args()
    compare(args.raw.read_bytes(), args.output, args.parser)
