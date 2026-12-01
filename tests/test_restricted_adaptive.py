#!/usr/bin/env python3
"""Mode restrictions, same-wire fallback, and exact buffer extent checks."""
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from adaptive import generate_adaptive

CODE=r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "full.h"
#include "slow.h"
#include "dense.h"
#include "runs.h"
#include "legacy.h"
#define CHECK(c) do{if(!(c)){fprintf(stderr,"restricted codec check line %d\n",__LINE__);return 1;}}while(0)
int main(void){
    enum {N=257,F=40};
    uint64_t v[N*F],out[N*F];
    uint8_t buf[N*8+1],slowbuf[N*8+1];
    size_t written=0,other=0;
    for(unsigned dist=0;dist<3;++dist){
        for(unsigned j=0;j<N*F;++j)v[j]=dist==0?(j*17u+j/11)%3:dist==1?(j%19==0?1+j%2:0):(j/F/32)%3;
        for(unsigned mask=1;mask<=15;mask+=2){
            CHECK(full_a_adaptive_pack_mask(v,N,N*F,mask,buf,sizeof buf,&written)==0);
            CHECK(slow_a_adaptive_pack_mask(v,N,N*F,mask,slowbuf,sizeof slowbuf,&other)==0);
            CHECK(written==other&&!memcmp(buf,slowbuf,written));
            uint8_t *exact=malloc(written);
            CHECK(exact);memcpy(exact,buf,written);
            CHECK(full_a_adaptive_unpack(exact,written,N,out,N*F)==0&&!memcmp(v,out,sizeof v));
            CHECK(slow_a_adaptive_unpack(exact,written,N,out,N*F)==0&&!memcmp(v,out,sizeof v));
            for(unsigned j=0;j<N*F;++j)out[j]=42;
            CHECK(full_a_adaptive_unpack(exact,written-1,N,out,N*F)==2);
            for(unsigned j=0;j<N*F;++j)CHECK(out[j]==42);
            free(exact);
        }
        CHECK(dense_a_adaptive_pack(v,N,N*F,buf,sizeof buf,&written)==0);
        CHECK(full_a_adaptive_pack_mask(v,N,N*F,1,slowbuf,sizeof slowbuf,&other)==0);
        CHECK(written==other&&!memcmp(buf,slowbuf,written));
        CHECK(dense_a_adaptive_unpack(buf,written,N,out,N*F)==0&&!memcmp(v,out,sizeof v));
        CHECK(runs_a_adaptive_pack(v,N,N*F,buf,sizeof buf,&written)==0);
        CHECK(full_a_adaptive_pack_mask(v,N,N*F,3,slowbuf,sizeof slowbuf,&other)==0);
        CHECK(written==other&&!memcmp(buf,slowbuf,written));
        CHECK(runs_a_adaptive_unpack(buf,written,N,out,N*F)==0&&!memcmp(v,out,sizeof v));
        CHECK(legacy_a_adaptive_pack(v,N,N*F,buf,sizeof buf,&written)==0);
        CHECK(full_a_adaptive_pack_mask(v,N,N*F,7,slowbuf,sizeof slowbuf,&other)==0);
        CHECK(written==other&&!memcmp(buf,slowbuf,written));
        CHECK(legacy_a_adaptive_unpack(buf,written,N,out,N*F)==0&&!memcmp(v,out,sizeof v));
    }
    const uint8_t excluded[]={1,3,0,0,0}; /* 40 zero positions: three count bits */
    CHECK(full_a_adaptive_unpack(excluded,3,1,out,F)==0);
    for(unsigned j=0;j<F;++j)out[j]=42;
    CHECK(legacy_a_adaptive_unpack(excluded,3,1,out,F)==2);
    for(unsigned j=0;j<F;++j)CHECK(out[j]==42);
    CHECK(dense_a_adaptive_pack_mask(v,N,N*F,15,buf,sizeof buf,&written)==2);
    puts("restricted profiles, fast/fallback exact wire and exact allocation passed");
    return 0;
}'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,mask,fast in (("full",15,True),("slow",15,False),("dense",1,True),("runs",3,True),("legacy",7,True)):
        (p/(name+".h")).write_text(generate_adaptive([3]*40,64,name,mask,fast))
    (p/"main.c").write_text(CODE)
    sp.run([os.environ.get("CC","cc"),"-std=c99","-O1","-Wall","-Wextra","-Werror",
            "-fsanitize=address,undefined","-fno-omit-frame-pointer",str(p/"main.c"),"-o",str(p/"test")],check=True)
    sp.run([str(p/"test")],check=True)
