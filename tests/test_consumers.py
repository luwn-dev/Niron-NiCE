#!/usr/bin/env python3
"""Consumer checks: all wire modes, widths and modulo-u64 sums."""
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from adaptive import generate_adaptive
from schema import partition

CASES=[([3]*40,64,"u8"),([2]*64,64,"u8"),([1,5,21,256,1],32,"u8"),
       ([101,65536,3,1],64,"u16"),([2**32,1,7],64,"u32"),
       ([2**64,3,1],64,"u64"),([17]*16,64,"u8")]
CODE=r'''
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "wide.h"
#include "narrow.h"
#include "sum.h"
#define CHECK(c) do{if(!(c)){fprintf(stderr,"consumer check line %d\n",__LINE__);return 1;}}while(0)
static uint64_t state=UINT64_C(0xb3729a89132);
static uint64_t rng(void){state^=state<<13;state^=state>>7;state^=state<<17;return state;}
int main(void){
    enum{N=257};
    const uint64_t maxval[F]={MAXVAL};
    uint64_t v[N*F]; OUT narrow[N*F+2];
    size_t bound=0;CHECK(wide_a_adaptive_bound(N,&bound)==0);
    uint8_t *buf=malloc(bound+32);CHECK(buf);
    const size_t counts[]={0,1,7,127,128,129,257};
    for(unsigned ci=0;ci<7;++ci)for(unsigned dist=0;dist<3;++dist){
        size_t n=counts[ci],count=n*F;uint64_t want=0;
        for(size_t i=0;i<n;++i)for(unsigned j=0;j<F;++j){
            uint64_t r=maxval[j],x=r==UINT64_MAX?rng():rng()%(r+1);
            if(dist==1&&rng()%100<90)x=0;
            if(dist==2)x=r==UINT64_MAX?r:(i/32+j)%(r+1);
            v[i*F+j]=x;want+=x;
        }
        for(unsigned mode=0;mode<5;++mode){
            size_t w=0;
            if(mode==4||!n){CHECK(wide_a_adaptive_pack(v,n,count,buf,bound,&w)==0);}
            else{
                /* Force one legal block representation, even if larger than
                   the dense fallback. Allocate a separate larger buffer. */
                size_t room=n*F*9+1024;
                free(buf);buf=malloc(room);CHECK(buf);
                buf[0]=1;w=1;
                for(size_t i=0;i<n;){
                    size_t k=n-i<128?n-i:128;
                    buf[w++]=(uint8_t)mode;
                    size_t payload=mode==3?wide_a_conditional_size(v+i*F,k):0;
                    w+=wide_a_emit_block(v+i*F,k,mode,payload,buf+w);i+=k;
                }
            }
            uint8_t *exact=malloc(w);CHECK(exact);memcpy(exact,buf,w);
            narrow[0]=(OUT)42;narrow[count+1]=(OUT)42;
            CHECK(narrow_a_adaptive_unpack(exact,w,n,narrow+1,count)==0);
            CHECK(narrow[0]==42&&narrow[count+1]==42);
            for(size_t i=0;i<count;++i)CHECK(narrow[i+1]==v[i]);
            uint64_t result=0;
            CHECK(sum_a_adaptive_sum(exact,w,n,&result)==0&&result==want);
            for(size_t i=0;i<count;++i)narrow[i+1]=(OUT)42;
            result=42;
            CHECK(narrow_a_adaptive_unpack(exact,w-1,n,narrow+1,count)==2);
            CHECK(sum_a_adaptive_sum(exact,w-1,n,&result)==2&&result==42);
            for(size_t i=0;i<count;++i)CHECK(narrow[i+1]==42);
            free(exact);
        }
    }
    free(buf);puts("consumer modes and boundaries passed");return 0;
}'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for rad,cap,kind in CASES:
        for name,c in (("wide","u64"),("narrow",kind),("sum","sum")):
            (p/(name+".h")).write_text(generate_adaptive(rad,cap,name,consumer=c))
        prefix="#define F "+str(len(rad))+"\n#define OUT uint"+kind[1:]+"_t\n#define MAXVAL "+",".join(f"UINT64_C({r-1})" for r in rad)+"\n"
        (p/"main.c").write_text(prefix+CODE)
        sp.run([os.environ.get("CC","cc"),"-std=c99","-O1","-Wall","-Wextra","-Werror",
                "-fsanitize=address,undefined","-fno-omit-frame-pointer",str(p/"main.c"),"-o",str(p/"test")],check=True)
        sp.run([str(p/"test")],check=True)
try:generate_adaptive([257],32,"bad",consumer="u8")
except ValueError:pass
else:raise AssertionError("narrowing overflow")
print("735 forced/selected consumer cases, exact buffers and modular sum")
