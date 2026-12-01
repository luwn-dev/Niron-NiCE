#!/usr/bin/env python3
"""Independent randomized wire oracle; compile and execute the generated tests.

Exact-sized heap input buffers make ASan detect reads beyond declared length.
The oracle uses Python integers, not the generated C extraction routines.
"""
import math
import random
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from schema import generate, partition

rng=random.Random(0x4e694345)
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
schemas=[([],32),([1]*64,64),([2**64,3,1,2**64],64),
         ([3]*40,64),([21]*7,32),([5376]*5,64),([2**32,2**32,1],64)]
for i in range(24):
    cap=(32,64)[i%2]
    rad=[rng.choice([1,2,3,5,21,257,2**rng.randrange(1,cap+1),rng.randrange(1,2**min(cap,17))])
         for _ in range(rng.randrange(1,17))]
    schemas.append((rad,cap))
lines=['#include <stdint.h>','#include <stdio.h>','#include <stdlib.h>','#include <string.h>',
       '#define CHECK(x) do { if(!(x)){fprintf(stderr,"wire oracle failed at %d\\n",__LINE__);exit(1);} } while(0)']
calls=[]
cases=0
for si,(rad,cap) in enumerate(schemas):
    name=f"rnd{si}"
    (out/f"{name}.h").write_text(generate(rad,cap,name))
    lines.append(f'#include "{name}.h"')
    groups,bits=partition(rad,cap)
    widths=[(math.prod(g)-1).bit_length() for g in groups]
    lines += [f"static void {name}_check(const uint8_t *input,size_t len,size_t rows,const uint64_t *want,int valid){{",
              f"    size_t count=rows*{len(rad)}u;",
              "    uint8_t *src=len?malloc(len):NULL;",
              "    uint64_t *dst=malloc((count+2)*sizeof(uint64_t));",
              "    CHECK((!len || src) && dst); if(len)memcpy(src,input,len);",
              "    typedef int (*decoder)(const uint8_t*,size_t,size_t,uint64_t*,size_t);",
              f"    decoder f[]={{ {name}_unpack,{name}_unpack_tree,{name}_unpack_simd }};",
              "    for(unsigned p=0;p<3;++p){",
              "        for(size_t j=0;j<count+2;++j)dst[j]=UINT64_C(0xdeadbeef12345678);",
              "        CHECK(f[p](src,len,rows,dst+1,count)==(valid?0:2));",
              "        CHECK(dst[0]==UINT64_C(0xdeadbeef12345678) && dst[count+1]==UINT64_C(0xdeadbeef12345678));",
              "        for(size_t j=0;j<count;++j)CHECK(dst[j+1]==(valid?want[j]:UINT64_C(0xdeadbeef12345678)));",
              "        if(valid && count){CHECK(f[p](src,len,rows,dst+1,count-1)==3);",
              "            for(size_t j=0;j<count;++j)CHECK(dst[j+1]==want[j]);}",
              "    } free(src);free(dst);",
              "}"]
    def oracle(wire,n):
        if len(wire)!=(n*bits+7)//8:return None
        x=int.from_bytes(wire,"little")
        if x>>(n*bits):return None
        values=[]
        for _ in range(n):
            for g,w in zip(groups,widths):
                rank=x&((1<<w)-1);x>>=w
                if rank>=math.prod(g):return None
                for d in g:
                    values.append(rank%d);rank//=d
        return values
    for n in (0,1,3,4,7,8,9,15,16,17,33):
        vals=[[rng.randrange(r) for r in rad] for _ in range(n)]
        if n:vals[0]=[r-1 for r in rad]
        x=pos=0
        for row in vals:
            i=0
            for g,w in zip(groups,widths):
                rank=sum(row[i+j]*math.prod(g[:j]) for j in range(len(g)))
                x|=rank<<pos;pos+=w;i+=len(g)
        wire=x.to_bytes((pos+7)//8,"little")
        variants=[wire,wire+b"\0"]
        if wire:
            variants += [wire[:-1],bytes([255])*len(wire)]
            for _ in range(2):
                bad=bytearray(wire);j=rng.randrange(len(bad));bad[j]^=1<<rng.randrange(8);variants.append(bytes(bad))
        for wi,data in enumerate(variants):
            wanted=oracle(data,n); cases+=1
            byte_init=",".join(map(str,data)) or "0"
            val_init=",".join(f"UINT64_C({v})" for v in wanted) if wanted else "0"
            calls += ["{",f"static const uint8_t s[]={{ {byte_init} }};",
                      f"static const uint64_t v[]={{ {val_init} }};",
                      f"{name}_check(s,{len(data)}u,{n}u,v,{int(wanted is not None)});","}"]
lines+=["int main(void){"]+calls+[f'puts("{cases} independent wire cases across {len(schemas)} schemas, three profiles each");',"return 0;}"]
(out/"test_random_wire.c").write_text("\n".join(lines)+"\n")
