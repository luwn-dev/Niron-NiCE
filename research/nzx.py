# SPDX-License-Identifier: Apache-2.0
"""NZX1 offline size experiment. Python oracle for trusted research data only."""
import argparse
from itertools import accumulate
from math import comb
from pathlib import Path
import struct
import zlib

import nzr_model as model


def rank(items):
    return sum(comb(value, i) for i, value in enumerate(items, 1))


def unrank(n, k, value):
    if not 0 <= value < comb(n, k):
        raise ValueError("invalid subset")
    out = []
    for i in range(k, 0, -1):
        left, right = i - 1, n
        while left + 1 < right:
            mid = (left + right) // 2
            if comb(mid, i) <= value:
                left = mid
            else:
                right = mid
        out.append(left)
        value -= comb(left, i)
        n = left
    return out[::-1]


def space(k):
    partitions = comb(4095, k - 1)
    count = comb(256, k) * partitions
    return partitions, (count - 1).bit_length()


def integer_bits(value, mode):
    """Positive Rice (0..11) or Elias gamma (12), LSB-first suffix."""
    width = value.bit_length() - 1 if mode == 12 else mode
    q = width if mode == 12 else (value - 1) >> width
    suffix = value if mode == 12 else value - 1
    return (1 | ((suffix & ((1 << width) - 1)) << 1)) << q, q + 1 + width


def fast_header(weights):
    symbols = sorted(weights)
    k = len(symbols)
    gaps = [b - a for a, b in zip([-1] + symbols, symbols)]
    support = [(sum(1 << x for x in symbols), 256, 1)]
    if symbols[-1] == k - 1:
        support.append((0, 0, 0))
    code = used = 0
    for gap in gaps:
        value, length = integer_bits(gap, 12)
        code |= value << used
        used += length
    support.append((code, used, 2))
    if k > 224:
        absent = [x for x in range(256) if x not in weights]
        support.append((int.from_bytes(bytes(absent), "little"), 8 * len(absent), 3))
    code, used, kind = min(support, key=lambda x: x[1])
    freq = [weights[s] for s in symbols[:-1]]
    def cost(mode):
        if mode == 12:
            return sum(2 * f.bit_length() - 1 for f in freq)
        return (mode + 1) * len(freq) + sum((f-1) >> mode for f in freq)
    mode = min(range(13), key=cost)
    for f in freq:
        v, length = integer_bits(f, mode)
        code |= v << used
        used += length
    return bytes((4, k-1, 16*kind + mode)) + code.to_bytes((used+7)//8, "little")


def expand_fast(data):
    k, kind, mode = data[1] + 1, data[2] >> 4, data[2] & 15
    if mode > 12 or kind > 3:
        raise ValueError("model mode")
    bit = 24

    def get(n):
        nonlocal bit
        value = 0
        for i in range(n):
            value |= ((data[bit//8] >> (bit % 8)) & 1) << i
            bit += 1
        return value

    def integer(m):
        q = 0
        while not get(1):
            q += 1
            if q >= 4096 or (m == 12 and q > 12):
                raise ValueError("model integer")
        return (1 << q) + get(q) if m == 12 else 1 + (q << m) + get(m)

    if kind == 0:
        symbols = list(range(k))
    elif kind == 1:
        symbols = [i for i in range(256) if get(1)]
    elif kind == 2:
        symbols = [x-1 for x in accumulate(integer(12) for _ in range(k))]
    else:
        missing = {get(8) for _ in range(256-k)}
        symbols = [i for i in range(256) if i not in missing]
    if len(symbols) != k or symbols[-1] > 255:
        raise ValueError("support")
    weights = [integer(mode) for _ in range(k-1)]
    weights.append(4096 - sum(weights))
    if weights[-1] <= 0 or get(-bit % 8):
        raise ValueError("frequencies or padding")
    sparse = struct.pack("<BH", 1, k)
    return sparse + b"".join(struct.pack("<BH", s, f) for s, f in zip(symbols, weights)) + data[bit//8:]


def encode(field, ranked=True):
    incumbent = model.encode_stream(field, True)
    if len(field) <= 6:
        return incumbent
    weights = model.normalize(field)
    symbols = sorted(weights)
    k = len(symbols)
    partitions, bits = space(k)
    length = (bits + 7) // 8
    # Reuse the exact rANS payload even if the old encoder picked raw.
    sparse = model.encode_stream(field, False, force_entropy=True)
    tail = sparse[3 + 3*k:]
    incumbent = min((incumbent, fast_header(weights) + tail), key=len)
    if not ranked or 2 + length + len(tail) >= len(incumbent):
        return incumbent
    ends = list(accumulate(weights[s] for s in symbols))
    code = rank(symbols) * partitions + rank(x - 1 for x in ends[:-1])
    return bytes((3, k - 1)) + code.to_bytes(length, 'little') + tail


def decode(data, count):
    if data[0] == 4:
        data = expand_fast(data)
    if data[0] != 3:
        return model.decode_stream(data, count)
    k = data[1] + 1
    partitions, bits = space(k)
    stop = 2 + (bits + 7) // 8
    if len(data) < stop + 4:
        raise ValueError("short ranked model")
    a, b = divmod(int.from_bytes(data[2:stop], 'little'), partitions)
    symbols = unrank(256, k, a)
    ends = [0] + [v + 1 for v in unrank(4095, k - 1, b)] + [4096]
    sparse = struct.pack("<BH", 1, k)
    sparse += b"".join(struct.pack("<BH", s, ends[i + 1] - ends[i])
                       for i, s in enumerate(symbols))
    return model.decode_stream(sparse + data[stop:], count)


def retarget(raw, tokens, limit=512):
    """Reuse the most recent equivalent distance without changing match lengths."""
    recent = []
    pos = 0
    out = []
    for kind, a, b in tokens:
        if kind == "literal":
            pos += 2
        else:
            phrase = raw[pos:pos + 2*b]
            for d in recent:
                if d == a or raw[pos - 2*d:pos - 2*d + 2*b] == phrase:
                    a = d
                    break
            if a in recent:
                recent.remove(a)
            recent.insert(0, a)
            del recent[limit:]
            pos += 2*b
        out.append((kind, a, b))
    return out


def buckets(codes):
    """Entropy-code bit lengths. Store residuals low bit first."""
    lengths = bytearray()
    residual = bytearray()
    acc = used = 0
    for x in codes:
        bits = x.bit_length()
        lengths.append(bits)
        if bits > 1:
            acc |= (x ^ (1 << (bits - 1))) << used
            used += bits - 1
            while used >= 8:
                residual.append(acc & 255)
                acc >>= 8
                used -= 8
    if used:
        residual.append(acc)
    return bytes(lengths), bytes(residual)


def unbucket(lengths, residual):
    acc = used = pos = 0
    codes = []
    for bits in lengths:
        if bits > 12:
            raise ValueError("distance width")
        if not bits:
            codes.append(0)
            continue
        width = bits - 1
        while used < width:
            if pos == len(residual):
                raise ValueError("short residual")
            acc |= residual[pos] << used
            pos += 1
            used += 8
        codes.append((1 << width) | (acc & ((1 << width) - 1)))
        acc >>= width
        used -= width
    if pos != len(residual) or acc:
        raise ValueError("noncanonical residual")
    return codes


def permute(distances, window, inverse=False):
    if not window:
        return distances
    order = list(range(4096))
    result = []
    for d in distances:
        i = d if inverse else order.index(d)
        result.append(order[i] if inverse else i)
        if i >= window:
            order[i], order[window-1] = order[window-1], order[i]
        order.insert(0, order.pop(min(i, window-1)))
    return result


# Small frames only. Shape and match counts imply the other stream counts.
HEADER = struct.Struct("<4sBBHHH4H")
WINDOWS = (0, 16, 64, 256, 1024, 4096)


def frame(records, shapes, matches, split, window_id, parts):
    head = HEADER.pack(b"NZX1", split, window_id, records, shapes, matches,
                       *(len(p) for p in parts[:4]))
    data = head + b"".join(parts)
    return data + struct.pack("<I", zlib.crc32(data))


def unpack(block):
    if len(block) < HEADER.size + 4 or zlib.crc32(block[:-4]) != int.from_bytes(block[-4:], 'little'):
        raise ValueError("CRC or length")
    magic, split, wid, records, shapes, matches, *lengths = HEADER.unpack_from(block)
    if (magic != b'NZX1' or split not in (0, 4, 5, 6, 7, 8) or wid >= len(WINDOWS)
            or not matches <= shapes <= records):
        raise ValueError("header")
    pos = HEADER.size
    lengths.append(len(block) - pos - 4 - sum(lengths))
    if min(lengths[:2] + lengths[3:]) < 1 or lengths[2] < bool(split):
        raise ValueError("directory")
    counts = [shapes, matches, matches, shapes - matches, shapes - matches]
    fields = []
    for length, count in zip(lengths, counts):
        part = block[pos:pos + length]
        fields.append(part if not split and len(fields) == 2 else decode(part, count))
        pos += length
    shape, hi, lo, ranks, values = fields
    if (sum(shape) + shapes != records or shapes - shape.count(0) != matches
            or any(r > 20 for r in ranks)):
        raise ValueError("streams")
    if split:
        if any(v >= 1 << split for v in lo) or any(v >= 4096 >> split for v in hi):
            raise ValueError("distance range")
        codes = [(a << split) | b for a, b in zip(hi, lo)]
    else:
        codes = unbucket(hi, lo)
    dist = iter(permute(codes, WINDOWS[wid], True))
    literals = iter(zip(values, ranks))
    out = bytearray()
    for s in shape:
        if s:
            d = 2 * (1 + next(dist))
            if d > len(out):
                raise ValueError("history")
            for _ in range(s + 1):
                out.extend((out[-d], out[1-d]))
        else:
            out.extend(next(literals))
    return bytes(out)


def search(raw, tokens, ranked=False):
    if len(raw) > 2 * 65535:
        raise ValueError("single NZX1 frame exceeds 65535 records")
    shape, hi, lo, ranks, values = model.factor(tokens, 8, False)
    distances = [a * 256 + b for a, b in zip(hi, lo)]
    common = [encode(s, ranked) for s in (shape, ranks, values)]
    best = None
    sizes = {}
    for wid, window in enumerate(WINDOWS):
        codes = permute(distances, window)
        widths, residual = buckets(codes)
        parts = [common[0], encode(widths, ranked), residual, *common[1:]]
        candidate = frame(len(raw)//2, len(shape), len(hi), 0, wid, parts)
        sizes[window, 0] = len(candidate)
        if best is None or len(candidate) < len(best):
            best = candidate
        for split in range(4, 9):
            high = bytes(v >> split for v in codes)
            low = bytes(v & ((1 << split) - 1) for v in codes)
            parts = [common[0], encode(high, ranked), encode(low, ranked), *common[1:]]
            candidate = frame(len(raw)//2, len(shape), len(hi), split, wid, parts)
            sizes[window, split] = len(candidate)
            if best is None or len(candidate) < len(best):
                best = candidate
    if unpack(best) != raw:
        raise ValueError("round trip")
    return best, sizes


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--ranked", action="store_true")
    args = cli.parse_args()
    raw = args.input.read_bytes()
    tokens, old, _ = model.refine_parse(raw)
    initial, sizes = search(raw, tokens, args.ranked)
    alternate, _ = search(raw, retarget(raw, tokens), args.ranked)
    block = min((initial, alternate), key=len)
    print("NZR1", len(old), "NZX1 header only", len(old)-31,
          "model only", sizes[0, 8], "initial", len(initial), "chosen", len(block),
          "split", block[4], "window", WINDOWS[block[5]])
    if args.output:
        args.output.write_bytes(block)
