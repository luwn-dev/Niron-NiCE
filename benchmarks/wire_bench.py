#!/usr/bin/env python3
"""Matched dense-wire comparison with schema-specialized field bitpacking.

Both formats use external known schemas/counts, validate canonical padding
and every field/rank, then output the same row-major u64 array.
No compression format headers, no allocator inside timed decode.
"""
import argparse
import math
import json
import re
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from schema import generate, partition

CASES={"base21x7":[21]*7,"records5":[5376]*5,"ternary40":[3]*40,
       "game":[101,101,3,21,36,2],"telemetry":[4096,1001,360,61,2,21]}

def run(name,rad,n,reps,cc,flags):
    fields=len(rad)
    widths=[(r-1).bit_length() for r in rad]
    bw=sum(widths)
    cap=32 if math.prod(rad)<=2**32 else 64
    _,mw=partition(rad,cap)
    # Exact same bit extraction helper as the generated MR decoder;
    # specialize each field offset/width in the reference implementation.
    base=r"""
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "codec.h"
#define CHECK(x) do {if(!(x)){fprintf(stderr,"wire check line %d\n",__LINE__);exit(1);}}while(0)
#define NOINLINE __attribute__((noinline))
static uint64_t rngstate=UINT64_C(0xb3729a89132);
static uint64_t rng(void){rngstate^=rngstate<<13;rngstate^=rngstate>>7;rngstate^=rngstate<<17;return rngstate;}
static uint64_t ns(void){struct timespec t;CHECK(clock_gettime(CLOCK_MONOTONIC,&t)==0);return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;}
static volatile uint64_t sink;
"""
    lines=[base,f"#define FIELDS {fields}u",f"#define BP_BITS {bw}u",
           "static NOINLINE int mr(const uint8_t *s,size_t len,size_t n,uint64_t *out,size_t cap){return schema_unpack(s,len,n,out,cap);}",
           "static NOINLINE int tree(const uint8_t *s,size_t len,size_t n,uint64_t *out,size_t cap){return schema_unpack_tree(s,len,n,out,cap);}",
           "static NOINLINE int simd(const uint8_t *s,size_t len,size_t n,uint64_t *out,size_t cap){return schema_unpack_simd(s,len,n,out,cap);}",
           "static NOINLINE int bp(const uint8_t *s,size_t len,size_t n,uint64_t *out,size_t cap){",
           "    if(n>SIZE_MAX/BP_BITS || n>SIZE_MAX/sizeof(uint64_t)/FIELDS || cap<n*FIELDS)return 3;",
           "    size_t bits=n*BP_BITS,bytes=bits/8+(bits%8!=0);",
           "    if(len!=bytes || (bytes && !s) || (n && !out))return 2;",
           "    unsigned tail=(unsigned)(bits%8); if(tail && (s[bytes-1]>>tail))return 2;",
           "    for(size_t i=0;i<n;++i){"]
    off=0
    for r,w in zip(rad,widths):
        if w and r<2**w:
            lines.append(f"        if(schema_get(s,i*BP_BITS+{off}u,{w}u)>=UINT64_C({r}))return 2;")
        off+=w
    lines += ["    }","    for(size_t i=0;i<n;++i){"]
    off=0
    for j,w in enumerate(widths):
        expr=f"schema_get(s,i*BP_BITS+{off}u,{w}u)" if w else "0"
        lines.append(f"        out[i*FIELDS+{j}u]={expr};")
        off+=w
    lines += ["    }return 0;}",
              "typedef int (*decoder)(const uint8_t*,size_t,size_t,uint64_t*,size_t);",
              "static int cmp(const void *a,const void *b){double x=*(const double*)a,y=*(const double*)b;return (x>y)-(x<y);}",
              "int main(void){",
              f"    size_t n={n}u,reps={reps}u,mbytes=0,bbytes=(n*BP_BITS+7)/8,written=0;",
              "    CHECK(schema_size(n,&mbytes)==0);",
              "    uint64_t *raw=malloc(n*FIELDS*sizeof(uint64_t)),*out=malloc(n*FIELDS*sizeof(uint64_t));",
              "    uint8_t *m=malloc(mbytes),*b=calloc(bbytes,1);CHECK(raw && out && m && b);",
              "    for(size_t i=0;i<n;++i){"]
    off=0
    for j,(r,w) in enumerate(zip(rad,widths)):
        lines.append(f"        raw[i*FIELDS+{j}u]=rng()%UINT64_C({r});")
        if w:
            lines.append(f"        schema_put(b,i*BP_BITS+{off}u,{w}u,raw[i*FIELDS+{j}u]);")
        off+=w
    lines += ["    }",
              "    CHECK(schema_pack(raw,n,n*FIELDS,m,mbytes,&written)==0 && written==mbytes);",
              "    decoder funcs[]={bp,mr,tree,simd};const uint8_t *src[]={b,m,m,m};size_t lens[]={bbytes,mbytes,mbytes,mbytes};const char *names[]={\"bitpack\",\"nice\",\"tree\",\"simd\"};",
              "    for(unsigned j=0;j<4;++j){CHECK(funcs[j](src[j],lens[j],n,out,n*FIELDS)==0);CHECK(!memcmp(raw,out,n*FIELDS*sizeof(uint64_t)));",
              "        out[0]=42;CHECK(funcs[j](src[j],lens[j]-1,n,out,n*FIELDS)==2 && out[0]==42);}",
              "    double samples[4][9];",
              "    for(unsigned run=0;run<9;++run)for(unsigned k=0;k<4;++k){unsigned j=(run+k)%4;uint64_t start=ns();",
              "        for(size_t r=0;r<reps;++r){CHECK(funcs[j](src[j],lens[j],n,out,n*FIELDS)==0);sink+=out[(r*131u)%(n*FIELDS)];}",
              "        samples[j][run]=(double)(ns()-start)/(double)(n*reps);}",
              "    for(unsigned j=0;j<4;++j){qsort(samples[j],9,sizeof(double),cmp);",
              '        printf("%s %zu bytes %.3f ns/record %.3f GB/s decoded output\\n",names[j],lens[j],samples[j][4],(double)(sizeof(uint64_t)*FIELDS)/samples[j][4]);}',
              "    free(raw);free(out);free(m);free(b);return 0;}"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        (tmp/"codec.h").write_text(generate(rad,cap,"schema"))
        (tmp/"wire.c").write_text("\n".join(lines)+"\n")
        exe=tmp/"wire"
        sp.run([cc,"-std=c99","-O3","-fno-tree-vectorize",*flags,str(tmp/"wire.c"),"-o",str(exe)],check=True)
        print(f"WIRE {name} rows={n} fields={fields} bitpack_bits={bw} nice_bits={mw}",flush=True)
        result=sp.check_output([exe],text=True)
        print(result,end="",flush=True)
        measurements={}
        for mode,size,ns in re.findall(r"^(\w+) (\d+) bytes ([0-9.]+) ns/record",result,re.M):
            measurements[mode]={"payload_bytes":int(size),"ns_per_row":float(ns)}
        # Isolate all live decoder code/data, including outlined helpers.
        # Each object has one exported wrapper; no benchmark or other codec.
        for mode,fn in (("bitpack","bp"),("nice","mr"),("tree","tree"),("simd","simd")):
            prefix="\n".join(["#include \"codec.h\"","#define NOINLINE __attribute__((noinline))",f"#define FIELDS {fields}u",f"#define BP_BITS {bw}u"]+lines[3:next(i for i,s in enumerate(lines) if s.startswith("typedef int (*decoder)"))])
            # Static unused comparator is discarded; compile without runtime calls.
            source=tmp/(mode+".c")
            source.write_text(prefix+f"\nint decode(const uint8_t *s,size_t len,size_t n,uint64_t *out,size_t cap){{return {fn}(s,len,n,out,cap);}}\n")
            obj=tmp/(mode+".o")
            sp.run([cc,"-std=c99","-Os","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-tree-vectorize",*flags,"-c",str(source),"-o",str(obj)],check=True)
            sizes=sp.check_output(["size",str(obj)],text=True).splitlines()[-1].split()
            print("OBJECT",mode,"text/data/bss",*sizes[:3],flush=True)
            measurements[mode]["object_bytes"]=sum(map(int,sizes[:3]))
        return {"schema":rad,"word":cap,"rows":n,"profiles":measurements}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--avx2",action="store_true")
    parser.add_argument("--json",type=Path,help="write machine-specific measurements")
    args=parser.parse_args()
    flags=["-mavx2"] if args.avx2 else []
    cc=os.environ.get("CC","cc")
    print("HOST",platform.machine(),sp.check_output([cc,"--version"],text=True).splitlines()[0],flags,flush=True)
    measurements={name:run(name,rad,65536,8,cc,flags) for name,rad in CASES.items()}
    if args.json:
        cpuinfo=Path("/proc/cpuinfo")
        args.json.write_text(json.dumps({"version":1,"machine":platform.machine(),"compiler":sp.check_output([cc,"--version"],text=True).splitlines()[0],"flags":flags,"cpuinfo":cpuinfo.read_text() if cpuinfo.exists() else None,"cases":measurements},indent=2)+"\n")
