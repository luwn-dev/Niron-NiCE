# SPDX-License-Identifier: Apache-2.0
"""Experimental conditional-cardinality DAG compiler, Python offline oracle.

Bounded ordered integer fields, at most one equality guard per field on a
preceding field. If its guard is true, only the stated values are legal.
The offline generator may allocate; the generated scalar C99 codec does not.
This does not change A0/A2/NZR1/NZX1 wire formats.
"""
import argparse
from dataclasses import dataclass
from functools import lru_cache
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
        # Each guard has a bit at its target field index. Only equality
        # outcomes on already assigned fields are needed by future guards.
        # Histories with identical live outcomes have identical suffixes.
        checks = [[] for _ in self.fields]
        for target, field in enumerate(self.fields):
            if field["when"] is not None:
                source, value, _ = field["when"]
                checks[source].append((target, value))
        visits = 0

        @lru_cache(maxsize=None)
        def build(index, context):
            nonlocal visits
            visits += 1
            if visits > max_prefixes:
                raise ValueError("offline context budget exceeded")
            if index == len(self.fields):
                return 0
            field = self.fields[index]
            guard = field["when"]
            allowed = (sorted(guard[2]) if guard is not None and context & (1 << index)
                       else range(field["radix"]))
            remaining = context & ~(1 << index)
            edges = []
            for digit in allowed:
                next_context = remaining
                for target, value in checks[index]:
                    if digit == value:
                        next_context |= 1 << target
                child = build(index + 1, next_context)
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

        self.root = build(0, 0)
        self.contexts = visits
        build.cache_clear()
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
static inline int {name}_rank(const uint32_t *digits,size_t n,uint64_t *result) {{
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
static inline int {name}_unrank(uint64_t rank,uint32_t *digits,size_t n) {{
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
static inline int {name}_encode(const uint32_t *digits,size_t n,
                         uint8_t *wire,size_t capacity) {{
    const size_t bytes={macro}_BYTES;
    if ((bytes && !wire) || capacity<bytes) return 1;
    uint64_t rank;
    if ({name}_rank(digits,n,&rank)) return 1;
    for(size_t i=0;i<bytes;++i) wire[i]=(uint8_t)(rank>>(8u*i));
    return 0;
}}
static inline int {name}_decode(const uint8_t *wire,size_t length,
                         uint32_t *digits,size_t capacity) {{
    const size_t bytes={macro}_BYTES;
    if ((bytes && !wire) || length!=bytes ||
        !digits || capacity<{macro}_FIELDS) return 1;
    uint64_t rank=0;
    for(size_t i=0;i<bytes;++i) rank|=(uint64_t)wire[i]<<(8u*i);
    return {name}_unrank(rank,digits,capacity);
}}

/* Raw packed batches: concatenated LSB-first ranks, zero tail padding.
 * Record count and schema are external. Disjoint caller-owned buffers.
 * Sizes are proven before bit-offset or record-index arithmetic. */
static inline int {name}_batch_size(size_t count,size_t *result) {{
    const size_t width={macro}_BITS;
    if (!result || (width && count>SIZE_MAX/(width ? width : 1u))) return 1;
    const size_t bits=count*width;
    *result=bits/8u+(bits%8u!=0u);
    return 0;
}}
static inline uint64_t {name}_batch_rank(const uint8_t *wire,size_t offset) {{
    uint64_t rank=0;
    for(size_t done=0,width={macro}_BITS;done<width;) {{
        const unsigned shift=(unsigned)(offset%8u);
        unsigned take=8u-shift;
        if(take>{macro}_BITS-done) take=(unsigned)({macro}_BITS-done);
        const unsigned mask=(1u<<take)-1u;
        rank|=(uint64_t)((wire[offset/8u]>>shift)&mask)<<done;
        done+=take;offset+=take;
    }}
    return rank;
}}
static inline void {name}_batch_put(uint8_t *wire,size_t offset,uint64_t rank) {{
    for(size_t done=0,width={macro}_BITS;done<width;) {{
        const unsigned shift=(unsigned)(offset%8u);
        unsigned take=8u-shift;
        if(take>{macro}_BITS-done) take=(unsigned)({macro}_BITS-done);
        const unsigned mask=(1u<<take)-1u;
        wire[offset/8u]|=(uint8_t)(((unsigned)(rank>>done)&mask)<<shift);
        done+=take;offset+=take;
    }}
}}
static inline int {name}_batch_layout(const uint8_t *wire,size_t length,size_t count) {{
    size_t bytes;
    if ({name}_batch_size(count,&bytes) || length!=bytes || (bytes && !wire)) return 1;
    const size_t tail=(count*{macro}_BITS)%8u;
    if(tail && (wire[bytes-1u]>>tail)) return 1;
    return 0;
}}
static inline int {name}_batch_check(const uint8_t *wire,size_t length,size_t count) {{
    if ({name}_batch_layout(wire,length,count)) return 1;
    for(size_t i=0;i<count && {macro}_BITS!=0u;++i)
        if({name}_batch_rank(wire,i*{macro}_BITS)>={macro}_STATES) return 1;
    return 0;
}}
static inline int {name}_batch_encode(const uint32_t *digits,size_t digits_count,
                                     size_t count,uint8_t *wire,size_t capacity) {{
    size_t bytes;
    if(count>SIZE_MAX/{macro}_FIELDS || digits_count!=count*{macro}_FIELDS ||
       (digits_count && !digits) || {name}_batch_size(count,&bytes) ||
       capacity<bytes || (bytes && !wire)) return 1;
    uint64_t rank;
    for(size_t i=0;i<count;++i)
        if({name}_rank(digits+i*{macro}_FIELDS,{macro}_FIELDS,&rank)) return 1;
    for(size_t i=0;i<bytes;++i) wire[i]=0;
    for(size_t i=0;i<count && {macro}_BITS!=0u;++i) {{
        (void){name}_rank(digits+i*{macro}_FIELDS,{macro}_FIELDS,&rank);
        {name}_batch_put(wire,i*{macro}_BITS,rank);
    }}
    return 0;
}}
static inline int {name}_batch_decode(const uint8_t *wire,size_t length,size_t count,
                                     uint32_t *digits,size_t capacity) {{
    if(count>SIZE_MAX/{macro}_FIELDS || capacity<count*{macro}_FIELDS ||
       (count && !digits) || {name}_batch_check(wire,length,count)) return 1;
    for(size_t i=0;i<count;++i)
        (void){name}_unrank({name}_batch_rank(wire,i*{macro}_BITS),
                           digits+i*{macro}_FIELDS,{macro}_FIELDS);
    return 0;
}}
/* Select only the requested digit. The checked caller already proved rank
 * is legal; no subsequent suffix fields need to be traversed or stored. */
static inline uint32_t {name}_field_at_rank(uint64_t rank,size_t field) {{
    uint32_t node={self.root}u;
    for(size_t i=0;i<=field;++i) {{
        const {name}_node s={name}_nodes[node];
        for(size_t j=0;j<s.size;++j) {{
            const {name}_edge e={name}_edges[s.start+j];
            const uint64_t span=(uint64_t)(e.hi-e.lo+1u)*e.count;
            if(rank>=span) rank-=span;
            else {{
                if(i==field) return e.lo+(uint32_t)(rank/e.count);
                rank%=e.count;node=e.child;break;
            }}
        }}
    }}
    return 0; /* unreachable for validated rank and field */
}}
/* Checked Direct count: publication only after all ranks and padding pass.
 * It visits only selected prefixes, never materializes a record array. */
static inline int {name}_count_equal(const uint8_t *wire,size_t length,size_t count,
                                    size_t field,uint32_t value,size_t *result) {{
    if(!result || field>={macro}_FIELDS || {name}_batch_layout(wire,length,count)) return 1;
    size_t matches=0;
    if({macro}_BITS==0u) {{
        matches={name}_field_at_rank(0,field)==value ? count : 0u;
    }} else {{
        for(size_t i=0;i<count;++i) {{
            const uint64_t rank={name}_batch_rank(wire,i*{macro}_BITS);
            if(rank>={macro}_STATES) return 1;
            matches+=({name}_field_at_rank(rank,field)==value);
        }}
    }}
    *result=matches;
    return 0;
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

