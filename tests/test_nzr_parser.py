# SPDX-License-Identifier: Apache-2.0
"""Independent small-graph shortest-path oracle for the experimental parser."""
from functools import lru_cache
import random

from test_nzr_profiles import MODEL, frame, build, decode
from pathlib import Path
import tempfile


def exhaustive(raw, costs):
    rows = list(zip(raw[::2], raw[1::2]))
    shape, high, low, ranks, values = costs

    @lru_cache(None)
    def visit(i):
        if i == len(rows):
            return 0
        v, r = rows[i]
        best = shape[0] + values[v] + ranks[r] + visit(i + 1)
        for d in range(1, min(i, 4096) + 1):
            for k in range(1, min(256, len(rows) - i) + 1):
                if rows[i + k - 1] != rows[i + k - 1 - d]:
                    break
                if k >= 2:
                    best = min(best, shape[k - 1] + high[(d - 1) >> 8]
                               + low[(d - 1) & 255] + visit(i + k))
        return best
    return visit(0)


def main():
    rng = random.Random(42)
    for n in range(13):
        for _ in range(40):
            raw = bytes(v for _ in range(n)
                        for v in (rng.randrange(3), rng.randrange(2)))
            costs = [[rng.randrange(1, 2000) for _ in range(256)]
                     for _ in range(5)]
            tokens, score = MODEL["cost_parse"](raw, costs)
            assert score == exhaustive(raw, costs), (raw, score)
            assert MODEL["rebuild"](MODEL["factor"](tokens, 8, False),
                                    8, False) == raw

    with tempfile.TemporaryDirectory() as tmp:
        libs = [build(Path(tmp), c, s) for c in (0, 1) for s in (0, 1)]
        for n in (0, 1, 2, 64, 256, 511, 4097, 8195):
            for pattern in range(3):
                raw = bytes(v for i in range(n) for v in (
                    (i % 7, i % 3) if pattern == 0 else
                    (rng.randrange(8), rng.randrange(3)) if pattern == 1 else
                    (rng.randrange(256), rng.randrange(21))))
                tokens, packed, sizes = MODEL["choose_parse"](raw)
                assert len(packed) == min(sizes)
                assert len(packed) <= len(frame(MODEL["factor"](
                    list(MODEL["tokens_from_pairs"](raw)), 8, False), n))
                assert packed == MODEL["pack_frame"](raw, tokens)
                for lib in libs:
                    assert decode(lib, packed, len(raw)) == (0, raw)
                if n <= 511:
                    _, incumbent, _ = MODEL["choose_parse"](raw, compact_model=True)
                    chosen, refined, trials = MODEL["refine_parse"](raw)
                    assert len(refined) == min(trials) <= len(incumbent)
                    assert refined == MODEL["pack_frame"](raw, chosen, compact_model=True)
                    for lib in libs:
                        assert decode(lib, refined, len(raw)) == (0, raw)
    print("NZR1 cost parser: exhaustive small-graph oracle and native wire checks passed")


if __name__ == "__main__":
    main()
