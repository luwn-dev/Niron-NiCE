#!/usr/bin/env python3
"""Independent adaptive wire encoder and native generated-header round trips."""
import math
import os
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from adaptive import generate_adaptive
from schema import partition

rng=random.Random(826)
def dense(rows,groups):
    x=pos=0
    for row in rows:
        at=0
        for g in groups:
            rank=sum(row[at+j]*math.prod(g[:j]) for j in range(len(g)))
            x|=rank<<pos;pos+=(math.prod(g)-1).bit_length();at+=len(g)
    return x.to_bytes((pos+7)//8,"little")
def sparse(rows,rad):
    flags=fpos=values=vpos=0
    for row in rows:
        for x,r in zip(row,rad):
            if r==1:continue
            if x:
                flags|=1<<fpos;values|=(x-1)<<vpos;vpos+=(r-2).bit_length()
            fpos+=1
    return flags.to_bytes((fpos+7)//8,"little")+values.to_bytes((vpos+7)//8,"little")
def conditional(rows,rad):
    active=[(x,r) for row in rows for x,r in zip(row,rad) if r>1]
    result=pos=0
    for base in range(0,len(active),16):
        block=active[base:base+16];g=len(block)
        support=[i for i,(x,r) in enumerate(block) if x];k=len(support)
        result|=((1<<k)-1)<<pos;pos+=min(k+1,g)
        rank=sum(math.comb(i,j) for j,i in enumerate(support,1))
        result|=rank<<pos;pos+=(math.comb(g,k)-1).bit_length()
        for i in support:
            x,r=block[i];result|=(x-1)<<pos;pos+=(r-2).bit_length()
    return result.to_bytes((pos+7)//8,"little")
def rle(rows,groups):
    p=0;out=bytearray()
    while p<len(rows):
        e=p+1
        while e<len(rows) and rows[e]==rows[p]:e+=1
        out.append(e-p-1);out.extend(dense([rows[p]],groups));p=e
    return bytes(out)
def adaptive(rows,rad,cap,allowed=15):
    groups,_=partition(rad,cap)
    raw=b"\0"+dense(rows,groups);blocks=bytearray(b"\1")
    for start in range(0,len(rows),128):
        b=rows[start:start+128]
        candidates=[dense(b,groups),rle(b,groups),sparse(b,rad),conditional(b,rad)]
        m=min((j for j in range(4) if allowed>>j&1),key=lambda j:len(candidates[j]))
        blocks.append(m);blocks.extend(candidates[m])
    return bytes(blocks) if rows and len(blocks)<len(raw) else raw
schemas=[([21]*7,32),([5376]*5,64),([3]*40,64),([101,101,3,21,36,2],32),
         ([1,2,1,2**64,3],64),([2],32),([2]*64,64),([1,3,1,5,21],32)]
with tempfile.TemporaryDirectory() as d:
    p=Path(d);lines=['#include <stdio.h>','#include <stdlib.h>','#include <string.h>',
        '#define CHECK(x) do{if(!(x)){fprintf(stderr,"adaptive line %d\\n",__LINE__);exit(1);}}while(0)']
    calls=[];cases=0
    for si,(rad,cap) in enumerate(schemas):
        name=f"s{si}";pre=name+"_a_";(p/f"{name}.h").write_text(generate_adaptive(rad,cap,name))
        lines.append(f'#include "{name}.h"')
        for n in (0,1,127,128,129,257):
            for dist in range(3):
                rows=[[rng.randrange(r) if dist==0 else (0 if rng.randrange(10) else rng.randrange(r)) if dist==1 else (i//32+j)%r for j,r in enumerate(rad)] for i in range(n)]
                wire=adaptive(rows,rad,cap);cases+=1
                flat=[x for row in rows for x in row];count=len(flat)
                data=",".join(f"UINT64_C({x})" for x in flat) or "0"
                enc=",".join(map(str,wire))
                # Force legacy and new block modes independently, even when not optimal.
                groups,_=partition(rad,cap)
                forced=[]
                if n:
                    for m,encoder in enumerate((lambda b:dense(b,groups),lambda b:rle(b,groups),lambda b:sparse(b,rad),lambda b:conditional(b,rad))):
                        forced.append(b"\1"+b"".join(bytes([m])+encoder(rows[i:i+128]) for i in range(0,n,128)))
                calls+=["{",f"static const uint64_t v[]={{ {data} }};",f"static const uint8_t expected[]={{ {enc} }};",
                    f"size_t bound=0,w=999;unsigned mode=99;uint64_t *out=malloc(({count}u+1)*8);",
                    f"CHECK({pre}adaptive_bound({n},&bound)==0);uint8_t *buf=malloc(bound+1);CHECK(buf&&out);",
                    f"CHECK({pre}adaptive_plan(v,{n},{count},&mode,&w)==0&&w==sizeof(expected)&&mode==expected[0]);",
                    "buf[bound]=0xa5;",
                    f"CHECK({pre}adaptive_pack(v,{n},{count},buf,bound,&w)==0&&w==sizeof(expected)&&!memcmp(buf,expected,w)&&buf[bound]==0xa5);",
                    f"CHECK({pre}adaptive_unpack(buf,w,{n},out,{count})==0&&!memcmp(v,out,{count}u*8));",
                    "out[0]=42;",
                    f"CHECK({pre}adaptive_unpack(buf,w-1,{n},out,{count})==2&&out[0]==42);",
                    f"CHECK({pre}adaptive_unpack(buf,w+1,{n},out,{count})==2&&out[0]==42);",
                    "buf[0]=255;",
                    f"CHECK({pre}adaptive_unpack(buf,w,{n},out,{count})==2&&out[0]==42);",
                    "buf[0]=0xa5;",
                    f"CHECK({pre}adaptive_pack(v,{n},{count},buf,w-1,&w)==3&&buf[0]==0xa5);",
                    ]
                for mask in (1,3,7):
                    expected_mask=adaptive(rows,rad,cap,mask)
                    init=",".join(map(str,expected_mask))
                    calls += [f"static const uint8_t mask{mask}[]={{ {init} }};",
                              f"CHECK({pre}adaptive_pack_mask(v,{n},{count},{mask},buf,bound,&w)==0&&w==sizeof(mask{mask})&&!memcmp(buf,mask{mask},w));",
                              f"CHECK({pre}adaptive_unpack(buf,w,{n},out,{count})==0&&!memcmp(v,out,{count}u*8));"]
                calls += ["w=999;buf[0]=42;",
                          f"CHECK({pre}adaptive_pack_mask(v,{n},{count},8,buf,bound,&w)==2&&w==999&&buf[0]==42);"]
                for ix,stream in enumerate(forced):
                    init=",".join(map(str,stream))
                    calls += [f"static const uint8_t forced{ix}[]={{ {init} }};",
                              f"CHECK({pre}adaptive_unpack(forced{ix},sizeof(forced{ix}),{n},out,{count})==0&&!memcmp(v,out,{count}u*8));",
                              "for(size_t q=0;q<"+str(count)+"u;++q)out[q]=42;",
                              f"CHECK({pre}adaptive_unpack(forced{ix},sizeof(forced{ix})-1,{n},out,{count})==2);",
                              "for(size_t q=0;q<"+str(count)+"u;++q)CHECK(out[q]==42);"]
                calls += ["free(buf);free(out);}"]
    lines+=["int main(void){"]+calls+[f'puts("{cases} adaptive byte-oracle cases");return 0;}}']
    (p/"main.c").write_text("\n".join(lines))
    cc=os.environ.get("CC","cc")
    sp.run([cc,"-std=c99","-O1","-Wall","-Wextra","-Werror","-fsanitize=address,undefined","-fno-omit-frame-pointer",str(p/"main.c"),"-o",str(p/"test")],check=True)
    sp.run([str(p/"test")],check=True)
