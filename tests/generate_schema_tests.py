"""Independent partition enumeration and generated C differential tests."""
import itertools
import math
import random
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from schema import generate, partition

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
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
schemas=[[21]*7,[21,6,101,2,1],[65536,65536],[2**32],[1,1,1],
         [5376]*5,[2**32,2**32],[2**64],[2**64-1],[3,5,7,11,13,17,19,23,29,31]]
lines=['#include <stdio.h>','#include <stdlib.h>','#include <stdint.h>',
       '#define CHECK(x) do { if(!(x)) { fprintf(stderr,"line %d\\n",__LINE__); exit(1); } } while(0)']
body=[]
for z,rad in enumerate(schemas):
    cap=64 if z>=5 else 32
    name=f"schema{z}"
    (out/f"{name}.h").write_text(generate(rad,cap,name))
    lines.append(f'#include "{name}.h"')
    for k,g in enumerate(partition(rad,cap)[0]):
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
               f"for(size_t i=0;i<33;++i) {{ CHECK({pre}_decode(x[i],digits)==0);",
               f"for(size_t j=0;j<{len(g)};++j) CHECK(digits[j]==want[j*33+i]);",
               f"CHECK({pre}_rank(digits,&rank)==0 && rank==x[i]); }}",
               f"CHECK({pre}_decode_batch(x,33,decoded,{33*len(g)-1})==3);"]
        if p<2**w:
            body += [f"const {typ} bad[2]={{0,{c(p)}}}; decoded[0]=42;",
                     f"CHECK({pre}_decode_batch(bad,2,decoded,{33*len(g)})==2 && decoded[0]==42);"]
        body += ["}"]
lines+=["int main(void) {"]+body+['puts("Generated schema scalar/SIMD direct quotients passed");','return 0;','}']
(out/"test_schema.c").write_text("\n".join(lines)+"\n")
