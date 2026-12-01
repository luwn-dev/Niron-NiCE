#!/usr/bin/env python3
"""Matched consumers with identical wire and final results."""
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
CC=os.environ.get("CC","cc")
CODE=r'''
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "wide.h"
#include "narrow.h"
#include "sum.h"
#define CHECK(c) do{if(!(c)){fprintf(stderr,"consumer bench line %d\n",__LINE__);exit(1);}}while(0)
#define NOINLINE __attribute__((noinline))
static uint64_t state=UINT64_C(0xb3729a89132);
static uint64_t rng(void){state^=state<<13;state^=state>>7;state^=state<<17;return state;}
static uint64_t ns(void){struct timespec t;CHECK(clock_gettime(CLOCK_MONOTONIC,&t)==0);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static volatile uint64_t sink;
static int cmp(const void*a,const void*b){double x=*(const double*)a,y=*(const double*)b;return (x>y)-(x<y);}
static NOINLINE int convert(const uint8_t*b,size_t w,size_t n,uint64_t*tmp,OUT*out){
    if(wide_a_adaptive_unpack(b,w,n,tmp,n*F))return 2;
    for(size_t i=0;i<n*F;++i)out[i]=(OUT)tmp[i];return 0;
}
static NOINLINE int materialize_sum(const uint8_t*b,size_t w,size_t n,uint64_t*tmp,uint64_t*out){
    if(wide_a_adaptive_unpack(b,w,n,tmp,n*F))return 2;
    uint64_t s=0;for(size_t i=0;i<n*F;++i)s+=tmp[i];*out=s;return 0;
}
int main(void){
    const size_t n=16384,count=n*F;const uint64_t rad[F]={RADICES};
    uint64_t *v=malloc(count*8),*tmp=malloc(count*8);
    OUT *out=malloc(count*sizeof(OUT));size_t cap=0,w=0;
    CHECK(wide_a_adaptive_bound(n,&cap)==0);
    uint8_t *b=malloc(cap);CHECK(v&&tmp&&out&&b);
    for(unsigned d=0;d<3;++d){
        uint64_t want=0;
        for(size_t i=0;i<n;++i)for(unsigned j=0;j<F;++j){
            uint64_t x=d==0?rng()%rad[j]:d==1?(rng()%100<90?0:rng()%rad[j]):(i/32+j)%rad[j];
            v[i*F+j]=x;want+=x;
        }
        CHECK(wide_a_adaptive_pack(v,n,count,b,cap,&w)==0);
        CHECK(convert(b,w,n,tmp,out)==0);
        for(size_t i=0;i<count;++i)CHECK(out[i]==v[i]);
        CHECK(narrow_a_adaptive_unpack(b,w,n,out,count)==0);
        for(size_t i=0;i<count;++i)CHECK(out[i]==v[i]);
        uint64_t val=0;CHECK(materialize_sum(b,w,n,tmp,&val)==0&&val==want);
        CHECK(sum_a_adaptive_sum(b,w,n,&val)==0&&val==want);
        double times[4][7];
        for(unsigned r=0;r<7;++r)for(unsigned k=0;k<4;++k){
            unsigned j=(r+k)%4;uint64_t start=ns();
            for(unsigned rep=0;rep<4;++rep){
                if(j==0)CHECK(convert(b,w,n,tmp,out)==0);
                if(j==1)CHECK(narrow_a_adaptive_unpack(b,w,n,out,count)==0);
                if(j==2)CHECK(materialize_sum(b,w,n,tmp,&val)==0);
                if(j==3)CHECK(sum_a_adaptive_sum(b,w,n,&val)==0);
                sink+=j<2?out[(rep*131u)%count]:val;
            }
            times[j][r]=(double)(ns()-start)/(n*4.0);
        }
        for(unsigned j=0;j<4;++j)qsort(times[j],7,sizeof(double),cmp);
        printf("CONSUMER %s %zu bytes convert %.3f narrow %.3f materialize_sum %.3f fused_sum %.3f ns/row\n",d==0?"uniform":d==1?"sparse90":"runs32",w,times[0][3],times[1][3],times[2][3],times[3][3]);
    }
    free(v);free(tmp);free(out);free(b);return 0;
}'''
print("HOST",platform.machine(),sp.check_output([CC,"--version"],text=True).splitlines()[0],flush=True)
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,rad in CASES.items():
        cap=32 if math.prod(rad)<=2**32 else 64
        bits=next(w for w in (8,16,32,64) if max(rad)<=2**w)
        for label,c in (("wide","u64"),("narrow","u"+str(bits)),("sum","sum")):
            (p/(label+".h")).write_text(generate_adaptive(rad,cap,label,consumer=c))
        print("SCHEMA",name,"output_bits",bits,flush=True)
        (p/"main.c").write_text("#define F "+str(len(rad))+"\n#define OUT uint"+str(bits)+"_t\n#define RADICES "+",".join(map(str,rad))+"\n"+CODE)
        sp.run([CC,"-std=c99","-O3","-fno-tree-vectorize",str(p/"main.c"),"-o",str(p/"bench")],check=True)
        print(sp.check_output([str(p/"bench")],text=True),end="",flush=True)
        for label,typ in (("wide","uint64_t"),("narrow",f"uint{bits}_t"),("sum","uint64_t")):
            body=f"int entry(const uint8_t*s,size_t l,size_t n,{typ}*d,size_t c){{return {label}_a_adaptive_unpack(s,l,n,d,c);}}" if label!="sum" else "int entry(const uint8_t*s,size_t l,size_t n,uint64_t*d){return sum_a_adaptive_sum(s,l,n,d);}"
            (p/"unit.c").write_text('#include "'+label+'.h"\n'+body+"\n")
            sp.run([CC,"-std=c99","-Os","-ffreestanding","-fno-builtin","-fno-stack-protector","-c",str(p/"unit.c"),"-o",str(p/"unit.o")],check=True)
            sizes=sp.check_output(["size",str(p/"unit.o")],text=True).splitlines()[-1].split()
            print("CONSUMER_SIZE",label,*sizes[:3],flush=True)
