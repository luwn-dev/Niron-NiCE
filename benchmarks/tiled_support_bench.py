#!/usr/bin/env python3
"""End-to-end matched checked scalar/tiled consumer, not isolated unrank."""
import argparse
import json
import re
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from adaptive import generate_adaptive
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument("--avx2",action="store_true");p.add_argument("--json",type=Path);a=p.parse_args()
flags=["-mavx2"] if a.avx2 else []
cc=os.environ.get("CC","cc")
CODE=r'''
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "wide.h"
#include "scalar.h"
#include "tiled.h"
#include "compact.h"
#include "pair.h"
#include "hybrid.h"
#define CHECK(c) do{if(!(c)){fprintf(stderr,"tile benchmark line %d\n",__LINE__);exit(1);}}while(0)
static uint64_t state=UINT64_C(0xb3729a89132);
static uint64_t next(void){state^=state<<13;state^=state>>7;state^=state<<17;return state;}
static uint64_t ns(void){struct timespec t;CHECK(clock_gettime(CLOCK_MONOTONIC,&t)==0);return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;}
static volatile uint64_t sink;
static int cmp(const void*a,const void*b){double x=*(const double*)a,y=*(const double*)b;return (x>y)-(x<y);}
typedef int (*decoder)(const uint8_t*,size_t,size_t,OUT*,size_t);
int main(void){
    size_t n=16384,count=n*F,cap=0,w=0;CHECK(wide_a_adaptive_bound(n,&cap)==0);
    uint64_t*v=malloc(count*8);OUT*out=malloc(count*sizeof(OUT));uint8_t*b=malloc(cap);
    CHECK(v&&out&&b);
    decoder f[]={scalar_a_adaptive_unpack,tiled_a_adaptive_unpack,compact_a_adaptive_unpack,pair_a_adaptive_unpack,hybrid_a_adaptive_unpack};
    for(unsigned d=0;d<4;++d){
        for(size_t i=0;i<count;++i)v[i]=d==0?next()%RAD:d==1?(next()%100<90?0:next()%RAD):d==2?(next()%100<50?0:next()%RAD):(i/F/32)%RAD;
        CHECK(wide_a_adaptive_pack(v,n,count,b,cap,&w)==0);
        for(unsigned j=0;j<5;++j){CHECK(f[j](b,w,n,out,count)==0);for(size_t i=0;i<count;++i)CHECK(out[i]==v[i]);}
        double times[5][9];
        for(unsigned r=0;r<9;++r)for(unsigned k=0;k<5;++k){
            unsigned j=(r+k)%5;uint64_t start=ns();
            for(unsigned rep=0;rep<8;++rep){CHECK(f[j](b,w,n,out,count)==0);sink+=out[rep*131u];}
            times[j][r]=(double)(ns()-start)/(n*8.0);
        }
        for(unsigned j=0;j<5;++j)qsort(times[j],9,sizeof(double),cmp);
        printf("TILED %s %zu bytes scalar %.3f tiled %.3f compact %.3f pair %.3f hybrid %.3f ns/row\n",d==0?"uniform":d==1?"sparse90":d==2?"sparse50":"runs32",w,times[0][4],times[1][4],times[2][4],times[3][4],times[4][4]);
    }
    free(v);free(out);free(b);return 0;
}'''
compiler=sp.check_output([cc,"--version"],text=True).splitlines()[0]
print("HOST",platform.machine(),compiler,flags,flush=True)
measurements={}
profiles=("scalar","tiled","compact","pair","hybrid")
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,r,nf,cap in (("binary64",2,64,64),("ternary40",3,40,64),("quinary11",5,11,32)):
        rad=[r]*nf
        for kind in ("u8","u64"):
            for label,c,profile in (("wide","u64","scalar"),("scalar",kind,"scalar"),("tiled",kind,"tiled"),("compact",kind,"compact"),("pair",kind,"pair"),("hybrid",kind,"hybrid")):
                (p/(label+".h")).write_text(generate_adaptive(rad,cap,label,consumer=c,support_profile=profile))
            typ="uint"+kind[1:]+"_t"
            (p/"main.c").write_text(f"#define F {nf}\n#define RAD {r}\n#define OUT {typ}\n"+CODE)
            print("TILE_SCHEMA",name,kind,flush=True)
            sp.run([cc,"-std=c99","-O3","-fno-tree-vectorize",*flags,"-I",str(ROOT/"include"),str(p/"main.c"),"-o",str(p/"bench")],check=True)
            output=sp.check_output([p/"bench"],text=True)
            print(output,end="",flush=True)
            case={"schema":rad,"word":cap,"consumer":kind,"rows":16384,"profiles":{label:{"ns":{}} for label in profiles}}
            pattern=r"^TILED (\w+) (\d+) bytes scalar ([\d.]+) tiled ([\d.]+) compact ([\d.]+) pair ([\d.]+) hybrid ([\d.]+) ns/row"
            for m in re.findall(pattern,output,re.M):
                for label,ns in zip(profiles,m[2:]):case["profiles"][label]["ns"][m[0]]=float(ns)
            for label in profiles:
                (p/"unit.c").write_text(f'#include "{label}.h"\nint entry(const uint8_t*s,size_t l,size_t n,{typ}*d,size_t c){{return {label}_a_adaptive_unpack(s,l,n,d,c);}}\n')
                sp.run([cc,"-std=c99","-Os","-ffreestanding","-fno-builtin","-fno-stack-protector",*flags,"-I",str(ROOT/"include"),"-c",str(p/"unit.c"),"-o",str(p/"unit.o")],check=True)
                sizes=sp.check_output(["size",str(p/"unit.o")],text=True).splitlines()[-1].split()
                print("TILE_SIZE",label,*sizes[:3],flush=True)
                case["profiles"][label]["object_os_bytes"]=sum(map(int,sizes[:3]))
                sp.run([cc,"-std=c99","-O3","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-tree-vectorize",*flags,"-I",str(ROOT/"include"),"-c",str(p/"unit.c"),"-o",str(p/"unit.o")],check=True)
                size=sp.check_output(["size",str(p/"unit.o")],text=True).splitlines()[-1].split()
                case["profiles"][label]["object_o3_bytes"]=sum(map(int,size[:3]))
                print("TILE_O3_SIZE",label,*size[:3],flush=True)
                if len(case["profiles"][label]["ns"])!=4:raise ValueError("incomplete timing data")
            measurements[name+"_"+kind]=case
if a.json:
    isa="avx2" if a.avx2 else "neon" if platform.machine() in ("aarch64","arm64") else "scalar"
    a.json.write_text(json.dumps({"version":1,"isa":isa,"machine":platform.machine(),"compiler":compiler,"flags":["-O3","-fno-tree-vectorize"]+flags,"cases":measurements},indent=2)+"\n")
