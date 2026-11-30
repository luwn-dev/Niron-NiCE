"""Small independent research oracles, not production codecs.

Arbitrary precision and Python allocations are deliberate. The finite
examples establish identities, not performance or scientific priority.
"""
from math import factorial
from itertools import product


def counts(transitions, accept, n):
    """Deterministic labeled automaton, fixed length n, -1 rejects."""
    if not 0 <= n <= 256:
        raise ValueError("oracle length")
    c = [[int(q in accept) for q in range(len(transitions))]]
    for _ in range(n):
        c.append([sum(c[-1][r] for r in row if r >= 0) for row in transitions])
    return c


def dfa_rank(transitions, accept, q, symbols):
    c = counts(transitions, accept, len(symbols))
    rank = 0
    for i, a in enumerate(symbols):
        rest = len(symbols) - i - 1
        row = transitions[q]
        if not 0 <= a < len(row) or row[a] < 0:
            raise ValueError("rejected symbol")
        rank += sum(c[rest][r] for r in row[:a] if r >= 0)
        q = row[a]
    if q not in accept:
        raise ValueError("rejected terminal")
    return rank


def dfa_unrank(transitions, accept, q, n, rank):
    c = counts(transitions, accept, n)
    if not 0 <= rank < c[n][q]:
        raise ValueError("rank outside language")
    result = []
    for rest in range(n - 1, -1, -1):
        for a, r in enumerate(transitions[q]):
            size = c[rest][r] if r >= 0 else 0
            if rank < size:
                result.append(a)
                q = r
                break
            rank -= size
        else:
            raise AssertionError("count invariant")
    return tuple(result)


def multinomial(freq):
    total = factorial(sum(freq))
    for f in freq:
        total //= factorial(f)
    return total


def type_rank(freq, symbols):
    f = list(freq)
    if len(symbols) != sum(f) or any(x < 0 for x in f):
        raise ValueError("frequency contract")
    size, rank, n = multinomial(f), 0, sum(f)
    for a in symbols:
        if not 0 <= a < len(f) or not f[a]:
            raise ValueError("invalid symbol")
        rank += size * sum(f[:a]) // n
        size = size * f[a] // n
        f[a] -= 1
        n -= 1
    return rank


def type_unrank(freq, rank):
    f = list(freq)
    if any(x < 0 for x in f):
        raise ValueError("frequency contract")
    size, n = multinomial(f), sum(f)
    if not 0 <= rank < size:
        raise ValueError("invalid rank")
    result = []
    while n:
        for a, k in enumerate(f):
            width = size * k // n
            if rank < width:
                result.append(a)
                size = width
                f[a] -= 1
                n -= 1
                break
            rank -= width
        else:
            raise AssertionError("type invariant")
    return tuple(result)


def phrase_classes(history, length, window):
    """Distinct decoded phrases at a known length; includes overlapping LZ copies.

    Order by lexicographic bytes; representative is smallest legal distance.
    Counts/ranks are derived only from already decoded history.
    """
    if not 1 <= length <= 256 or not 1 <= window <= 4096:
        raise ValueError("oracle bound")
    classes = {}
    for d in range(1, min(window, len(history)) + 1):
        phrase = (history[-d:] * ((length + d - 1) // d))[:length]
        classes.setdefault(phrase, d)
    return sorted(classes.items())


def self_test():
    # Binary strings with no consecutive ones: exact language rank.
    tr = ((0, 1), (0, -1))
    for n in range(13):
        legal = [x for x in product(range(2), repeat=n)
                 if all(not (a and b) for a, b in zip(x,x[1:]))]
        assert counts(tr, {0, 1}, n)[n][0] == len(legal)
        for i, x in enumerate(legal):
            assert dfa_rank(tr, {0, 1}, 0, x) == i
            assert dfa_unrank(tr, {0, 1}, 0, n, i) == x
    # Uniform type class: exact enumeration over all permutations.
    for n in range(8):
        for a in range(n+1):
            for b in range(n-a+1):
                f = (a,b,n-a-b)
                legal = [x for x in product(range(3), repeat=n)
                         if tuple(x.count(i) for i in range(3)) == f]
                assert multinomial(f) == len(legal)
                for i,x in enumerate(legal):
                    assert type_rank(f,x)==i and type_unrank(f,i)==x
    # History periodicity collapses multiple LZ distances.
    assert phrase_classes(b"ABABABAB",4,8)==[(b"ABAB",2),(b"BABA",5),(b"BABB",3),(b"BBBB",1)]
    assert phrase_classes(b"AAAAAAAA",32,8)==[(b"A"*32,1)]
    # Independently simulate overlapping copy for each possible distance.
    for n in range(1,8):
        for h in product(b"ab",repeat=n):
            h=bytes(h)
            for length in range(1,9):
                expected={}
                for d in range(1,n+1):
                    out=bytearray(h)
                    for _ in range(length): out.append(out[-d])
                    expected.setdefault(bytes(out[n:]),d)
                assert phrase_classes(h,length,n)==sorted(expected.items())
    print("Omega reference: exact finite-language/type-class ranks and LZ phrase classes")


if __name__=="__main__":
    self_test()
