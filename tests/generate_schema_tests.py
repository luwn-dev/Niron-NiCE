"""Independent partition enumeration and generated C differential tests."""
import itertools
import math
import random
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from schema import generate, partition, quotient_magic, factor_tree

# Exhaustively prove endpoint criterion against every x for small word widths.
for w in range(2,8):
    for d in range(2,2**w):
        for maximum in range(d,2**w):
            m,correct=quotient_magic(d,w,maximum)
            b=2**w
            ceil=(b+d-1)//d
            assert correct == any((x*ceil)//b!=x//d for x in range(maximum+1))
            for x in range(maximum+1):
                q=(x*m)//b
                if correct: q+=int(x-q*d>=d)
                assert q==x//d
print("Exhaustive bounded reciprocal criterion (2–7 bit words)")
rng=random.Random(826)
for _ in range(500):
    rad=[rng.randrange(1,2**rng.randrange(1,22)) for _ in range(rng.randrange(1,9))]
    cap=rng.choice([32,64])
    best=None
    for mask in range(1<<(len(rad)-1)):
        groups=[]; start=0
        for i in range(len(rad)-1):
            if mask>>i&1: groups.append(rad[start:i+1]); start=i+1
        groups.append(rad[start:])
        ps=[math.prod(g) for g in groups]
        if max(ps)>2**cap: continue
        key=(sum((p-1).bit_length() for p in ps),len(ps))
        if best is None or key<best: best=key
    groups,bits=partition(rad,cap)
    assert (bits,len(groups))==best
print("500 independently enumerated partition optima")
# Exhaustive enumeration of the entire binary-tree family on small buckets.
def every_tree_cost(rad):
    if len(rad)==1:
        yield (0,0,0)
        return
    p=math.prod(rad)
    for k in range(1,len(rad)):
        a=math.prod(rad[:k]); b=math.prod(rad[k:])
        split=int(a>1 and b>1)
        div=int(bool(split and a&(a-1)))
        for lc in every_tree_cost(rad[:k]):
            for rc in every_tree_cost(rad[k:]):
                yield (lc[0]+rc[0]+int(div and p>2**32),lc[1]+rc[1]+div,max(lc[2],rc[2])+split)
for _ in range(250):
    rad=[rng.randrange(1,2**rng.randrange(1,18)) for _ in range(rng.randrange(1,9))]
    if math.prod(rad)>2**64: continue
    assert factor_tree(rad)[0]==min(every_tree_cost(rad))
assert factor_tree([3]*40)[0][0]==1
assert factor_tree([5376]*5)[0][0]==2
print("Exhaustive binary split tree oracle")
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
schemas=[[21]*7,[21,6,101,2,1],[65536,65536],[2**32],[1,1,1],
         [5376]*5,[2**32,2**32],[2**64],[2**64-1],[3,5,7,11,13,17,19,23,29,31],[],[1]*64,[2**64,1,2**64],[21]*40,[2**63+1,1],[2,2**63]]
lines=['#include <stdio.h>','#include <stdlib.h>','#include <stdint.h>',
       '#define CHECK(x) do { if(!(x)) { fprintf(stderr,"line %d\\n",__LINE__); exit(1); } } while(0)']
body=[]
for z,rad in enumerate(schemas):
    cap=64 if z>=5 else 32
    name=f"schema{z}"
    (out/f"{name}.h").write_text(generate(rad,cap,name))
    lines.append(f'#include "{name}.h"')
    groups,bits=partition(rad,cap)
    # Byte-for-byte oracle using arbitrary precision and one integer accumulator.
    n=17
    values=[[rng.randrange(r) for r in rad] for _ in range(n)]
    if rad:
        values[0]=[0]*len(rad)
        values[1]=[r-1 for r in rad]
    acc=0
    for row,v in enumerate(values):
        pos=row*bits; start=0
        for g in groups:
            rank=sum(v[start+i]*math.prod(g[:i]) for i in range(len(g)))
            acc|=rank<<pos
            pos+=(math.prod(g)-1).bit_length()
            start+=len(g)
    wire=acc.to_bytes((n*bits+7)//8,"little")
    data=[v for row in values for v in row]
    body+=["{",f"const uint64_t v[{max(1,len(data))}]={{"+(",".join(f"UINT64_C({x})" for x in data) or "0")+"};",
           f"const uint8_t expected[{max(1,len(wire))}]={{"+(",".join(map(str,wire)) or "0")+"};",
           f"uint64_t decoded[{max(1,len(data))}]; uint8_t buf[{len(wire)+1}]; size_t w=999;",
           f"CHECK({name}_size({n},&w)==0 && w=={len(wire)});",
           f"buf[{len(wire)}]=0xa5;",
           f"CHECK({name}_pack(v,{n},{len(data)},buf,{len(wire)},&w)==0 && w=={len(wire)});",
           f"CHECK(buf[{len(wire)}]==0xa5);",
           f"for(size_t i=0;i<w;++i) CHECK(buf[i]==expected[i]);",
           f"CHECK({name}_unpack(buf,w,{n},decoded,{len(data)})==0);"]
    for profile in ("tree","simd"):
        if data: body += [f"for(size_t i=0;i<{len(data)};++i) CHECK(decoded[i]==v[i]);"]
        body += [f"CHECK({name}_unpack_{profile}(buf,w,{n},decoded,{len(data)})==0);"]
    if data:
        body += [f"for(size_t i=0;i<{len(data)};++i) CHECK(decoded[i]==v[i]);",
                 f"decoded[0]=42; CHECK({name}_unpack(buf,w,{n},decoded,{len(data)-1})==3 && decoded[0]==42);"]
    if wire:
        body += [f"CHECK({name}_pack(v,{n},{len(data)},buf,{len(wire)-1},&w)==3);",
                 f"CHECK({name}_unpack(buf,{len(wire)-1},{n},decoded,{len(data)})==2);",
                 f"CHECK({name}_unpack(buf,{len(wire)+1},{n},decoded,{len(data)})==2);",
                 f"CHECK({name}_unpack_tree(buf,{len(wire)-1},{n},decoded,{len(data)})==2);",
                 f"CHECK({name}_unpack_simd(buf,{len(wire)-1},{n},decoded,{len(data)})==2);",
                 f"CHECK({name}_size(SIZE_MAX,&w)==3);" if bits>1 else "(void)w;"]
        if n*bits%8:
            body += [f"buf[{len(wire)-1}]|=0x80; decoded[0]=42;",
                     f"CHECK({name}_unpack(buf,{len(wire)},{n},decoded,{len(data)})==2 && decoded[0]==42);"]
    body += ["}"]
    for k,g in enumerate(groups):
        p=math.prod(g); w=32 if p<=2**32 else 64; typ=f"uint{w}_t"; pre=f"{name}_b{k}"
        # Independent rank samples and per-field expected values.
        xs=[0,p-1]+[rng.randrange(p) for _ in range(31)]
        expected=[]
        for i,d in enumerate(g):
            stride=math.prod(g[:i])
            expected.extend((x//stride)%d for x in xs)
        c=lambda a: f"UINT{w}_C({a})"
        body+=["{",f"const {typ} x[33]={{"+",".join(map(c,xs))+"};",
               f"const {typ} want[{33*len(g)}]={{"+",".join(map(c,expected))+"};",
               f"{typ} decoded[{33*len(g)}],digits[{len(g)}],rank=0;",
               f"CHECK({pre}_decode_batch(x,33,decoded,{33*len(g)})==0);",
               f"for(size_t i=0;i<{33*len(g)};++i) CHECK(decoded[i]==want[i]);",
               f"CHECK({pre}_decode_batch_tree(x,33,decoded,{33*len(g)})==0);",
               f"for(size_t i=0;i<{33*len(g)};++i) CHECK(decoded[i]==want[i]);",
               f"CHECK({pre}_decode_batch_tree_simd(x,33,decoded,{33*len(g)})==0);",
               f"for(size_t i=0;i<{33*len(g)};++i) CHECK(decoded[i]==want[i]);",
               f"for(size_t i=0;i<33;++i) {{ CHECK({pre}_decode(x[i],digits)==0);",
               f"for(size_t j=0;j<{len(g)};++j) CHECK(digits[j]==want[j*33+i]);",
               f"CHECK({pre}_rank(digits,&rank)==0 && rank==x[i]); }}",
               f"CHECK({pre}_decode_batch(x,33,decoded,{33*len(g)-1})==3);",
               f"CHECK({pre}_decode_batch_tree(x,33,decoded,{33*len(g)-1})==3);",
               f"CHECK({pre}_decode_batch_tree_simd(x,33,decoded,{33*len(g)-1})==3);"]
        if p<2**w:
            body += [f"const {typ} bad[2]={{0,{c(p)}}}; decoded[0]=42;",
                     f"CHECK({pre}_decode_batch(bad,2,decoded,{33*len(g)})==2 && decoded[0]==42);"]
        body += ["}"]
lines+=["int main(void) {"]+body+['puts("Generated schema scalar/SIMD direct quotients passed");','return 0;','}']
(out/"test_schema.c").write_text("\n".join(lines)+"\n")
