#!/usr/bin/env python3
"""Exhaust all 16-bit supports, independently construct conditional wire."""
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
#include "codec.h"
#define CHECK(c) do{if(!(c)){fprintf(stderr,"support check line %d mask %u\n",__LINE__,mask);exit(1);}}while(0)
static unsigned choose(unsigned n,unsigned k){
    if(k>n)return 0;
    unsigned x=1;
    for(unsigned i=1;i<=k;++i)x=x*(n-i+1)/i;
    return x;
}
static unsigned width(unsigned x){unsigned n=0;while(x){++n;x>>=1;}return n;}
static void put(uint8_t *b,unsigned *pos,unsigned w,unsigned x){
    for(unsigned i=0;i<w;++i,++*pos)if((x>>i)&1u)b[*pos/8]|=(uint8_t)(1u<<(*pos%8));
}
int main(void){
    for(unsigned mask=0;mask<65536u;++mask){
        unsigned k=0,rank=0,bits=0;uint64_t want[16],out[16];
        uint8_t b[16]={1,3};
        for(unsigned j=0;j<16;++j){
            want[j]=0;
            if((mask>>j)&1u){++k;rank+=choose(j,k);want[j]=1+(j&1u);}
        }
        unsigned w=width(choose(16,k)-1);
        put(b+2,&bits,k<16?k+1:16,(1u<<k)-1);
        put(b+2,&bits,w,rank);
        for(unsigned j=0;j<16;++j)if(want[j])put(b+2,&bits,1,(unsigned)want[j]-1);
        size_t len=2+(bits+7)/8;
        CHECK(s_a_adaptive_unpack(b,len,1,out,16)==0&&!memcmp(want,out,sizeof out));
        for(unsigned j=0;j<16;++j)out[j]=42;
        CHECK(s_a_adaptive_unpack(b,len-1,1,out,16)==2);
        for(unsigned j=0;j<16;++j)CHECK(out[j]==42);
        if(bits%8){
            b[len-1]|=0x80;
            CHECK(s_a_adaptive_unpack(b,len,1,out,16)==2);
            for(unsigned j=0;j<16;++j)CHECK(out[j]==42);
        }
        if(w && choose(16,k)!=(1u<<w)){
            memset(b+2,0,sizeof(b)-2);bits=0;
            put(b+2,&bits,k<16?k+1:16,(1u<<k)-1);
            put(b+2,&bits,w,choose(16,k));
            put(b+2,&bits,k,0);
            CHECK(s_a_adaptive_unpack(b,2+(bits+7)/8,1,out,16)==2);
            for(unsigned j=0;j<16;++j)CHECK(out[j]==42);
        }
    }
    puts("65536 conditional supports, rank limits, truncation and tail padding");
    return 0;
}'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d);(p/"codec.h").write_text(generate_adaptive([3]*16,32,"s"))
    (p/"main.c").write_text(CODE)
    sp.run([os.environ.get("CC","cc"),"-std=c99","-O1","-Wall","-Wextra","-Werror",
            "-fsanitize=address,undefined","-fno-omit-frame-pointer",str(p/"main.c"),"-o",str(p/"test")],check=True)
    sp.run([str(p/"test")],check=True)
