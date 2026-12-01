#!/usr/bin/env python3
"""Compare complete decode pipelines against system LZ4 and Zstandard.

All decode to identical native uint64_t rows; raw representation is LE on
the tested hosts. External compressors operate on raw, bitpack and NiCE
payloads, with original length/schema/count known to every pipeline.
"""
import argparse
import math
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from schema import partition
from adaptive import generate_adaptive
from wire_bench import CASES

def run(name,rad,n,cc,flags):
    widths=[(r-1).bit_length() for r in rad]
    cap=32 if math.prod(rad)<=2**32 else 64
    _,mw=partition(rad,cap)
    bw=sum(widths);nf=len(rad)
    lines=[r'''
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <limits.h>
#include <lz4.h>
#include <zstd.h>
#include "codec.h"
#define CHECK(x) do {if(!(x)){fprintf(stderr,"comparison failure line %d\n",__LINE__);exit(1);}}while(0)
static uint64_t rngstate=UINT64_C(0xb3729a89132);
static uint64_t rng(void){rngstate^=rngstate<<13;rngstate^=rngstate>>7;rngstate^=rngstate<<17;return rngstate;}
static uint64_t ns(void){struct timespec t;CHECK(clock_gettime(CLOCK_MONOTONIC,&t)==0);return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;}
static volatile uint64_t sink;
static int cmp(const void *a,const void *b){double x=*(const double*)a,y=*(const double*)b;return (x>y)-(x<y);}
''',f"#define FIELDS {nf}u",f"#define ROWS {n}u",f"#define BP_BITS {bw}u",
"static const uint64_t radix[]={"+",".join(f"UINT64_C({r})" for r in rad)+"};",
r'''static int bp(const uint8_t *s,size_t len,uint64_t *out){
    if(len!=(ROWS*BP_BITS+7)/8)return 2;
    if((ROWS*BP_BITS)%8 && (s[len-1]>>((ROWS*BP_BITS)%8)))return 2;
    for(size_t i=0;i<ROWS;++i){''']
    off=0
    for r,w in zip(rad,widths):
        if r<2**w:lines.append(f"        if(schema_get(s,i*BP_BITS+{off}u,{w}u)>=UINT64_C({r}))return 2;")
        off+=w
    lines+=["    }","    for(size_t i=0;i<ROWS;++i){"]
    off=0
    for j,w in enumerate(widths):
        expr=f"schema_get(s,i*BP_BITS+{off}u,{w}u)" if w else "0"
        lines.append(f"        out[i*FIELDS+{j}u]={expr};");off+=w
    lines+=["    }return 0;}",r'''
typedef struct {
    const char *name;
    int codec,layout,profile;
    const uint8_t *src;
    size_t size,plain;
} pipeline;
static int decode(const pipeline *p,uint8_t *tmp,uint64_t *out,ZSTD_DCtx *ctx){
    const uint8_t *s=p->src;size_t len=p->size;
    if(p->codec==1){
        int k=LZ4_decompress_safe((const char*)s,(char*)tmp,(int)len,(int)p->plain);
        if(k<0 || (size_t)k!=p->plain)return 2;
        s=tmp;len=(size_t)k;
    }else if(p->codec==2){
        size_t k=ZSTD_decompressDCtx(ctx,tmp,p->plain,s,len);
        if(ZSTD_isError(k) || k!=p->plain)return 2;
        s=tmp;len=k;
    }
    if(p->layout==0){
        if(len!=ROWS*FIELDS*sizeof(uint64_t))return 2;
        /* tmp/raw arrays are malloc aligned; use memcpy to avoid aliasing. */
        for(size_t i=0;i<ROWS*FIELDS;++i){uint64_t v;memcpy(&v,s+i*8,8);if(v>=radix[i%FIELDS])return 2;}
        memcpy(out,s,len);return 0;
    }
    if(p->layout==1)return bp(s,len,out);
    if(p->layout==3)return schema_a_adaptive_unpack(s,len,ROWS,out,ROWS*FIELDS);
    if(p->profile==0)return schema_unpack(s,len,ROWS,out,ROWS*FIELDS);
    if(p->profile==1)return schema_unpack_tree(s,len,ROWS,out,ROWS*FIELDS);
    return schema_unpack_simd(s,len,ROWS,out,ROWS*FIELDS);
}
int main(void){
    const size_t count=ROWS*FIELDS,rawlen=count*8,bplen=(ROWS*BP_BITS+7)/8;
    size_t mlen=0,written=0,abound=0,alen=0,legacylen=0,fastlen=0;CHECK(schema_size(ROWS,&mlen)==0);CHECK(schema_a_adaptive_bound(ROWS,&abound)==0);
    uint64_t *raw=malloc(rawlen),*out=malloc(rawlen);
    uint8_t *b=malloc(bplen),*m=malloc(mlen),*tmp=malloc(rawlen);
    uint8_t *a=malloc(abound),*legacy=malloc(abound),*fast=malloc(abound);CHECK(raw&&out&&b&&m&&tmp&&a&&legacy&&fast);
    printf("LIBS LZ4 %s ZSTD %s\n",LZ4_versionString(),ZSTD_versionString());
    for(unsigned dist=0;dist<3;++dist){
        memset(b,0,bplen);
        for(size_t i=0;i<ROWS;++i)for(size_t j=0;j<FIELDS;++j){
            uint64_t d=radix[j];
            if(dist==0)raw[i*FIELDS+j]=rng()%d;
            else if(dist==1)raw[i*FIELDS+j]=(rng()%100<90)?0:rng()%d;
            else raw[i*FIELDS+j]=(i/32+j)%d;
        }
        for(size_t i=0;i<ROWS;++i){''']
    off=0
    for j,w in enumerate(widths):
        if w:lines.append(f"            schema_put(b,i*BP_BITS+{off}u,{w}u,raw[i*FIELDS+{j}u]);")
        off+=w
    lines+=[r'''        }
        CHECK(schema_pack(raw,ROWS,count,m,mlen,&written)==0 && written==mlen);
        CHECK(schema_a_adaptive_pack(raw,ROWS,count,a,abound,&alen)==0);CHECK(alen<=mlen+1);
        CHECK(schema_a_adaptive_pack_mask(raw,ROWS,count,7,legacy,abound,&legacylen)==0);
        CHECK(schema_a_adaptive_pack_mask(raw,ROWS,count,3,fast,abound,&fastlen)==0);
        CHECK(alen<=legacylen&&legacylen<=fastlen&&fastlen<=mlen+1);
        pipeline ps[14]={{"bitpack",0,1,0,b,bplen,bplen},
                         {"nice_direct",0,2,0,m,mlen,mlen},
                         {"nice_tree",0,2,1,m,mlen,mlen},
                         {"nice_simd",0,2,2,m,mlen,mlen},
                         {"raw",0,0,0,(const uint8_t*)raw,rawlen,rawlen},
                         {"nice_adaptive",0,3,0,a,alen,alen},
                         {"nice_mask7",0,3,0,legacy,legacylen,legacylen},
                         {"nice_mask3",0,3,0,fast,fastlen,fastlen}};
        const char *names[2][3]={{"lz4_raw","lz4_bitpack","lz4_nice"},{"zstd_raw","zstd_bitpack","zstd_nice"}};
        const uint8_t *plain[]={ (const uint8_t*)raw,b,m };
        size_t lengths[]={rawlen,bplen,mlen};
        for(int codec=1;codec<=2;++codec)for(int layout=0;layout<3;++layout){
            size_t len=lengths[layout];CHECK(len<=INT_MAX);
            size_t bound=codec==1?(size_t)LZ4_compressBound((int)len):ZSTD_compressBound(len);
            uint8_t *buf=malloc(bound);CHECK(buf);
            size_t k;
            if(codec==1){int z=LZ4_compress_default((const char*)plain[layout],(char*)buf,(int)len,(int)bound);CHECK(z>0);k=(size_t)z;}
            else{k=ZSTD_compress(buf,bound,plain[layout],len,3);CHECK(!ZSTD_isError(k));}
            ps[8+(codec-1)*3+layout]=(pipeline){names[codec-1][layout],codec,layout,1,buf,k,len};
        }
        ZSTD_DCtx *ctx=ZSTD_createDCtx();CHECK(ctx);
        for(unsigned j=0;j<14;++j){CHECK(decode(&ps[j],tmp,out,ctx)==0);CHECK(!memcmp(raw,out,rawlen));}
        double samples[14][5];
        for(unsigned run=0;run<5;++run)for(unsigned k=0;k<14;++k){
            unsigned j=(run+k)%14;uint64_t start=ns();
            for(unsigned r=0;r<4;++r){CHECK(decode(&ps[j],tmp,out,ctx)==0);sink+=out[(r*131u)%count];}
            samples[j][run]=(double)(ns()-start)/(ROWS*4.0);
        }
        printf("DIST %s rows=%u\n",dist==0?"uniform":dist==1?"sparse90":"runs32",ROWS);
        for(unsigned j=0;j<14;++j){qsort(samples[j],5,sizeof(double),cmp);
            printf("PIPE %s %zu bytes %.3f ns/row %.3f GB/s decoded\n",ps[j].name,ps[j].size,samples[j][2],(double)(FIELDS*8)/samples[j][2]);}
        /* Measure complete NiCE encoding, including plan and validation. */
        const unsigned masks[]={1,3,7,15};
        for(unsigned j=0;j<5;++j){
            double t[5];
            for(unsigned run=0;run<5;++run){
                uint64_t start=ns();
                for(unsigned r=0;r<4;++r){
                    size_t w=0;
                    if(j==0)CHECK(schema_pack(raw,ROWS,count,m,mlen,&w)==0 && w==mlen);
                    else CHECK(schema_a_adaptive_pack_mask(raw,ROWS,count,masks[j-1],a,abound,&w)==0);
                    sink+=w;
                }
                t[run]=(double)(ns()-start)/(ROWS*4.0);
            }
            qsort(t,5,sizeof(double),cmp);
            if(j==0)printf("ENCODE dense %.3f ns/row\n",t[2]);
            else printf("ENCODE mask%u %.3f ns/row\n",masks[j-1],t[2]);
        }
        printf("SCRATCH external_staging_capacity=%zu zstd_context_after_decode=%zu\n",rawlen,ZSTD_sizeof_DCtx(ctx));
        ZSTD_freeDCtx(ctx);for(unsigned j=8;j<14;++j)free((void*)ps[j].src);
    }
    free(raw);free(out);free(b);free(m);free(tmp);free(a);free(legacy);free(fast);return 0;
}''']
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);(tmp/"codec.h").write_text(generate_adaptive(rad,cap,"schema"))
        (tmp/"bench.c").write_text("\n".join(lines)+"\n")
        exe=tmp/"bench"
        sp.run([cc,"-std=c99","-O3","-fno-tree-vectorize",*flags,str(tmp/"bench.c"),"-llz4","-lzstd","-o",str(exe)],check=True)
        print(f"COMPETITOR {name} bitpack_bits={bw} nice_bits={mw}",flush=True)
        print(sp.check_output([exe],text=True),end="",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--avx2",action="store_true");p.add_argument("--rows",type=int,default=16384)
    a=p.parse_args()
    if not 1<=a.rows<=65536:p.error("rows must be 1..65536")
    cc=os.environ.get("CC","cc");flags=["-mavx2"] if a.avx2 else []
    print("HOST",platform.machine(),sp.check_output([cc,"--version"],text=True).splitlines()[0],flags,flush=True)
    for name in CASES:run(name,CASES[name],a.rows,cc,flags)
