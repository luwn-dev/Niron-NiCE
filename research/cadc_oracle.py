# SPDX-License-Identifier: Apache-2.0
"""Experimental conditional-cardinality DAG compiler, Python offline oracle.

Bounded ordered integer fields, at most one equality guard per field on a
preceding field. If its guard is true, only the stated values are legal.
The offline generator may allocate; the generated scalar C99 codec does not.
This does not change A0/A2/NZR1/NZX1 wire formats.
"""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re

MAX = (1 << 64) - 1


@dataclass(frozen=True)
class Edge:
    lo: int
    hi: int
    child: int
    count: int


@dataclass(frozen=True)
class Node:
    edges: tuple
    count: int


class Model:
    def __init__(self, schema, max_prefixes=200000):
        if not isinstance(schema, dict) or set(schema) != {"fields"} or not isinstance(schema["fields"], list):
            raise ValueError("schema requires only a fields list")
        if not 1 <= len(schema["fields"]) <= 8:
            raise ValueError("one to eight fields")
        self.fields = []
        names = {}
        for item in schema["fields"]:
            if not isinstance(item, dict) or set(item) - {"name", "radix", "when"}:
                raise ValueError("unknown field option")
            name, radix = item.get("name"), item.get("radix")
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) or name in names:
                raise ValueError("invalid or duplicate field")
            if type(radix) is not int or not 1 <= radix <= 256:
                raise ValueError("radix outside 1..256")
            when = item.get("when")
            if when is not None:
                if not isinstance(when, dict) or set(when) != {"field", "eq", "allowed"}:
                    raise ValueError("guard requires field/eq/allowed")
                prev = names.get(when["field"]) if isinstance(when["field"], str) else None
                if prev is None:
                    raise ValueError("guard must reference preceding field")
                value, allowed = when["eq"], when["allowed"]
                if type(value) is not int or not 0 <= value < self.fields[prev]["radix"]:
                    raise ValueError("invalid comparison")
                if not isinstance(allowed, list) or not allowed or any(
                    type(v) is not int or not 0 <= v < radix for v in allowed
                ) or len(set(allowed)) != len(allowed):
                    raise ValueError("invalid allowed set")
                when = (prev, value, frozenset(allowed))
            names[name] = len(self.fields)
            self.fields.append({"name": name, "radix": radix, "when": when})
        self.nodes = [Node((), 1)]
        cache = {(): 0}
        visits = 0

        def build(index, prefix):
            nonlocal visits
            visits += 1
            if visits > max_prefixes:
                raise ValueError("offline enumeration budget exceeded")
            if index == len(self.fields):
                return 0
            field = self.fields[index]
            guard = field["when"]
            allowed = (range(field["radix"]) if guard is None or prefix[guard[0]] != guard[1]
                       else sorted(guard[2]))
            edges = []
            for digit in allowed:
                child = build(index + 1, prefix + (digit,))
                if edges and edges[-1].hi + 1 == digit and edges[-1].child == child:
                    prior = edges[-1]
                    edges[-1] = Edge(prior.lo, digit, child, prior.count)
                else:
                    edges.append(Edge(digit, digit, child, self.nodes[child].count))
            key = tuple(edges)
            if key not in cache:
                total = sum((e.hi - e.lo + 1) * e.count for e in edges)
                if not 0 < total <= MAX:
                    raise ValueError("invalid or oversized state space")
                cache[key] = len(self.nodes)
                self.nodes.append(Node(key, total))
            return cache[key]

        self.root = build(0, ())
        self.count = self.nodes[self.root].count
        self.bits = (self.count - 1).bit_length()

    def rank(self, digits):
        if len(digits) != len(self.fields):
            raise ValueError("wrong digit count")
        node, rank = self.root, 0
        for digit in digits:
            if type(digit) is not int:
                raise ValueError("noninteger digit")
            for edge in self.nodes[node].edges:
                if digit > edge.hi:
                    rank += (edge.hi - edge.lo + 1) * edge.count
                elif digit >= edge.lo:
                    rank += (digit - edge.lo) * edge.count
                    node = edge.child
                    break
                else:
                    raise ValueError("invalid digit")
            else:
                raise ValueError("invalid digit")
        assert node == 0 and rank < self.count
        return rank

    def unrank(self, rank):
        if type(rank) is not int or not 0 <= rank < self.count:
            raise ValueError("rank outside admissible set")
        node, digits = self.root, []
        for _ in self.fields:
            for edge in self.nodes[node].edges:
                span = (edge.hi - edge.lo + 1) * edge.count
                if rank >= span:
                    rank -= span
                else:
                    quotient, rank = divmod(rank, edge.count)
                    digits.append(edge.lo + quotient)
                    node = edge.child
                    break
            else:
                raise AssertionError("unrank exhausted edges")
        assert node == 0 and rank == 0
        return tuple(digits)

    def header(self, name="cadc"):
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError("invalid C identifier")
        macro = name.upper()
        edges, spans = [], []
        for node in self.nodes:
            spans.append((len(edges), len(node.edges)))
            edges.extend(node.edges)
        edge_rows = ",\n".join(
            "    {%du,%du,%du,UINT64_C(%d)}" % (e.lo, e.hi, e.child, e.count)
            for e in edges
        )
        node_rows = ",\n".join("    {%du,%du}" % span for span in spans)
        return f'''/* SPDX-License-Identifier: Apache-2.0 */
/* Research generated C99. Schema and record count are external context.
 * Caller owns disjoint buffers. No heap, global mutable state or libc. */
#ifndef {macro}_GENERATED_H
#define {macro}_GENERATED_H
#include <stddef.h>
#include <stdint.h>
#define {macro}_FIELDS {len(self.fields)}u
#define {macro}_BITS {self.bits}u
#define {macro}_BYTES {(self.bits+7)//8}u
#define {macro}_STATES UINT64_C({self.count})
typedef struct {{uint32_t lo,hi,child;uint64_t count;}} {name}_edge;
typedef struct {{uint32_t start,size;}} {name}_node;
static const {name}_edge {name}_edges[] = {{
{edge_rows}
}};
static const {name}_node {name}_nodes[] = {{
{node_rows}
}};
/* No publication on failure. */
static int {name}_rank(const uint32_t *digits,size_t n,uint64_t *result) {{
    if (!digits || !result || n != {macro}_FIELDS) return 1;
    uint32_t node={self.root}u;
    uint64_t rank=0;
    for(size_t i=0;i<{macro}_FIELDS;++i) {{
        const {name}_node s={name}_nodes[node];
        int found=0;
        for(size_t j=0;j<s.size;++j) {{
            const {name}_edge e={name}_edges[s.start+j];
            if (digits[i]>e.hi) rank+=(uint64_t)(e.hi-e.lo+1u)*e.count;
            else if (digits[i]>=e.lo) {{
                rank+=(uint64_t)(digits[i]-e.lo)*e.count;
                node=e.child;found=1;break;
            }} else break;
        }}
        if (!found) return 1;
    }}
    *result=rank;return 0;
}}
/* rank < states proves every remaining branch exists, so writes cannot fail. */
static int {name}_unrank(uint64_t rank,uint32_t *digits,size_t n) {{
    if (!digits || n<{macro}_FIELDS || rank>={macro}_STATES) return 1;
    uint32_t node={self.root}u;
    for(size_t i=0;i<{macro}_FIELDS;++i) {{
        const {name}_node s={name}_nodes[node];
        for(size_t j=0;j<s.size;++j) {{
            const {name}_edge e={name}_edges[s.start+j];
            const uint64_t span=(uint64_t)(e.hi-e.lo+1u)*e.count;
            if (rank>=span) rank-=span;
            else {{
                digits[i]=e.lo+(uint32_t)(rank/e.count);
                rank%=e.count;node=e.child;break;
            }}
        }}
    }}
    return 0;
}}
static int {name}_encode(const uint32_t *digits,size_t n,
                         uint8_t *wire,size_t capacity) {{
    const size_t bytes={macro}_BYTES;
    if ((bytes && !wire) || capacity<bytes) return 1;
    uint64_t rank;
    if ({name}_rank(digits,n,&rank)) return 1;
    for(size_t i=0;i<bytes;++i) wire[i]=(uint8_t)(rank>>(8u*i));
    return 0;
}}
static int {name}_decode(const uint8_t *wire,size_t length,
                         uint32_t *digits,size_t capacity) {{
    const size_t bytes={macro}_BYTES;
    if ((bytes && !wire) || length!=bytes ||
        !digits || capacity<{macro}_FIELDS) return 1;
    uint64_t rank=0;
    for(size_t i=0;i<bytes;++i) rank|=(uint64_t)wire[i]<<(8u*i);
    return {name}_unrank(rank,digits,capacity);
}}
#endif
'''

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schema", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--name", default="cadc")
    args = parser.parse_args()
    model = Model(json.loads(args.schema.read_text(encoding="utf-8")))
    args.output.write_text(model.header(args.name), encoding="utf-8")
    print(f"{model.count} admissible states, {model.bits} bits, {(model.bits+7)//8} payload bytes; {len(model.nodes)} DAG nodes")

if __name__ == "__main__":
    main()
