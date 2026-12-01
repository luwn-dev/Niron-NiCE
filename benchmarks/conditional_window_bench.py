#!/usr/bin/env python3
"""Matched previous/current decode, isolated code size of restricted profiles."""
import math
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from adaptive import generate_adaptive
from wire_bench import CASES

BASE="08e7adec32761ac6ebc2936b0dc2ed86cb9a19bf"
old={}
exec(compile(sp.check_output(["git","show",BASE+":generator/adaptive.py"],text=True),"previous_adaptive.py","exec"),old)
CC=os.environ.get("CC","cc")
print("HOST",platform.machine(),sp.check_output([CC,"--version"],text=True).splitlines()[0],flush=True)

CODE=r'''
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "old.h"
#include "new.h"
#define CHECK(c) do{if(!(c)){fprintf(stderr,"window check line %d\n",__LINE__);exit(1);}}while(0)
static uint64_t rng=UINT64_C(0x123456789abc);
static uint64_t next(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
static uint64_t ns(void){struct timespec t;CHECK(clock_gettime(CLOCK_MONOTONIC,&t)==0);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
typedef int (*decoder)(const uint8_t*,size_t,size_t,uint64_t*,size_t);
static volatile uint64_t sink;
static int cmp(const void*a,const void*b){double x=*(const double*)a,y=*(const double*)b;return (x>y)-(x<y);}
int main(void){
    const size_t n=16384,count=n*F;
    uint64_t *v=malloc(count*8),*out=malloc(count*8);
    size_t cap=0,w=0,w2=0;
    CHECK(old_a_adaptive_bound(n,&cap)==0);
    uint8_t *a=malloc(cap),*b=malloc(cap);
    CHECK(v&&out&&a&&b);
    const uint64_t rad[F]={RADICES};
    decoder fn[2]={old_a_adaptive_unpack,new_a_adaptive_unpack};
    for(unsigned d=0;d<3;++d){
        for(size_t i=0;i<n;++i)for(unsigned j=0;j<F;++j){
            uint64_t r=rad[j];
            v[i*F+j]=d==0?next()%r:d==1?(next()%100<90?0:next()%r):(i/32+j)%r;
        }
        CHECK(old_a_adaptive_pack(v,n,count,a,cap,&w)==0);
        CHECK(new_a_adaptive_pack(v,n,count,b,cap,&w2)==0);
        CHECK(w==w2&&!memcmp(a,b,w));
        for(unsigned j=0;j<2;++j)CHECK(fn[j](a,w,n,out,count)==0&&!memcmp(v,out,count*8));
        double t[2][9];
        for(unsigned rep=0;rep<9;++rep)for(unsigned k=0;k<2;++k){
            unsigned j=(rep+k)&1;uint64_t start=ns();
            for(unsigned r=0;r<8;++r){CHECK(fn[j](a,w,n,out,count)==0);sink+=out[(r*131u)%count];}
            t[j][rep]=(double)(ns()-start)/(n*8.0);
        }
        for(unsigned j=0;j<2;++j)qsort(t[j],9,sizeof(double),cmp);
        printf("MATCH %s %zu bytes old %.3f new %.3f ns/row\n",d==0?"uniform":d==1?"sparse90":"runs32",w,t[0][4],t[1][4]);
    }
    free(a);free(b);free(v);free(out);return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,rad in CASES.items():
        cap=32 if math.prod(rad)<=2**32 else 64
        (p/"old.h").write_text(old["generate_adaptive"](rad,cap,"old"))
        (p/"new.h").write_text(generate_adaptive(rad,cap,"new"))
        print("SCHEMA",name,flush=True)
        (p/"main.c").write_text("#define F "+str(len(rad))+"\n#define RADICES "+",".join(map(str,rad))+"\n"+CODE)
        sp.run([CC,"-std=c99","-O3","-fno-tree-vectorize",str(p/"main.c"),"-o",str(p/"test")],check=True)
        print(sp.check_output([str(p/"test")],text=True),end="",flush=True)
        for label,mask in (("old",15),("full",15),("mask1",1),("mask3",3),("mask7",7)):
            code=old["generate_adaptive"](rad,cap,"s") if label=="old" else generate_adaptive(rad,cap,"s",mask)
            (p/"codec.h").write_text(code)
            (p/"unit.c").write_text('#include "codec.h"\nint entry(const uint8_t*s,size_t l,size_t n,uint64_t*d,size_t c){return s_a_adaptive_unpack(s,l,n,d,c);}\n')
            sp.run([CC,"-std=c99","-Os","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-tree-vectorize","-c",str(p/"unit.c"),"-o",str(p/"unit.o")],check=True)
            sizes=sp.check_output(["size",str(p/"unit.o")],text=True).splitlines()[-1].split()
            print("SIZE",label,*sizes[:3],flush=True)
