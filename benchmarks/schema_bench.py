#!/usr/bin/env python3
"""Matched rank-word decode benchmark (not a general byte compressor contest).

The five decoders validate the same ranks and produce identical field-major
arrays. All timed calls include the validation pass. Dense byte layout size
is reported separately; unpacking bytes is not included in word timings.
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
from schema import generate, partition, quotient_magic, factor_tree

CASES = {
    "base21x7": [21]*7,
    "records5": [5376]*5,
    "ternary40": [3]*40,
    "game": [101,101,3,21,36,2],
}

PREAMBLE = r"""
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "codec.h"
#define CHECK(c) do { if(!(c)) { fprintf(stderr,"benchmark check failed at %d\n",__LINE__); exit(1); } } while(0)
#define NOINLINE __attribute__((noinline))
static uint64_t state=UINT64_C(0x2817ca13873f23);
static uint64_t rng(void) { state^=state<<13;state^=state>>7;state^=state<<17;return state; }
static uint64_t now_ns(void) { struct timespec t; CHECK(clock_gettime(CLOCK_MONOTONIC,&t)==0); return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec; }
static volatile uint64_t sink;
"""

def run(name, rad, n, repetitions, cc, flags):
    p=math.prod(rad)
    cap=32 if p<=2**32 else 64
    groups,bits=partition(rad,cap)
    assert groups==[rad]
    w=32 if p<=2**32 else 64
    typ=f"uint{w}_t"
    c=lambda v:f"UINT{w}_C({v})"
    fields=len(rad)
    lines=[PREAMBLE,f"typedef {typ} word;",
           f"#define FIELDS {fields}u",f"#define MAX_RANK {c(p-1)}",
           "typedef int (*decoder)(const word*,size_t,word*,size_t);",
           "static NOINLINE int sequential(const word *x,size_t n,word *out,size_t cap) {",
           "    if(n>SIZE_MAX/sizeof(word)/FIELDS || cap<n*FIELDS) return 3;",
           "    if(n && (!x || !out)) return 2;",
           "    for(size_t i=0;i<n;++i) if(x[i]>MAX_RANK) return 2;",
           "    for(size_t i=0;i<n;++i) {word q=x[i];"]
    for i,d in enumerate(rad):
        if i==fields-1:
            lines += [f"        out[{i}u*n+i]=q;"]
        else:
            lines += [f"        out[{i}u*n+i]=q%{c(d)}; q/={c(d)};"]
    lines += ["    } return 0; }",
              "static NOINLINE int direct(const word *x,size_t n,word *out,size_t cap) {",
              "    if(n>SIZE_MAX/sizeof(word)/FIELDS || cap<n*FIELDS) return 3;",
              "    if(n && (!x || !out)) return 2;",
              "    for(size_t i=0;i<n;++i) if(x[i]>MAX_RANK) return 2;",
              "    for(size_t i=0;i<n;++i) schema_b0_unchecked(x[i],out+i,n);",
              "    return 0; }",
              "static NOINLINE int batch(const word *x,size_t n,word *out,size_t cap) {return schema_b0_decode_batch(x,n,out,cap);}",
              "static NOINLINE int tree(const word *x,size_t n,word *out,size_t cap) {return schema_b0_decode_batch_tree(x,n,out,cap);}",
              "static NOINLINE int tree_simd(const word *x,size_t n,word *out,size_t cap) {return schema_b0_decode_batch_tree_simd(x,n,out,cap);}",
              "static int cmp(const void *a,const void *b) { double x=*(const double*)a,y=*(const double*)b;return (x>y)-(x<y);}",
              "int main(void) {",
              f"    const size_t n={n}u,reps={repetitions}u;",
              "    word *x=malloc(n*sizeof(word)),*out=malloc(n*FIELDS*sizeof(word)),*ref=malloc(n*FIELDS*sizeof(word));",
              "    CHECK(x && out && ref);",
              "    for(size_t i=0;i<n;++i) x[i]=(word)(rng()%((uint64_t)MAX_RANK+1));",
              "    x[0]=0;x[n-1]=MAX_RANK;",
              "    decoder funcs[]={sequential,direct,batch,tree,tree_simd}; const char *names[]={\"sequential\",\"direct_scalar\",\"batch\",\"tree\",\"tree_simd\"};",
              "    CHECK(sequential(x,n,ref,n*FIELDS)==0);",
              "    for(unsigned j=0;j<5;++j) {CHECK(funcs[j](x,n,out,n*FIELDS)==0);CHECK(!memcmp(ref,out,n*FIELDS*sizeof(word)));}",
              "    double samples[5][9];",
              "    for(unsigned run=0;run<9;++run) for(unsigned shift=0;shift<5;++shift) {",
              "        unsigned j=(run+shift)%5;",
              "        uint64_t start=now_ns();",
              "        for(size_t r=0;r<reps;++r) {CHECK(funcs[j](x,n,out,n*FIELDS)==0);sink+=out[(r*131u)%(n*FIELDS)];}",
              "        samples[j][run]=(double)(now_ns()-start)/(double)(n*reps);",
              "    }",
              "    for(unsigned j=0;j<5;++j) {qsort(samples[j],9,sizeof(double),cmp);",
              '        printf("%s %.3f ns/record %.3f GB/s decoded output\\n",names[j],samples[j][4],(double)(sizeof(word)*FIELDS)/samples[j][4]);}',
              "    free(x);free(out);free(ref);return 0; }"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        (tmp/"codec.h").write_text(generate(rad,cap,"schema"))
        (tmp/"bench.c").write_text("\n".join(lines)+"\n")
        exe=tmp/"bench"
        sp.run([cc,"-std=c99","-O3","-fno-tree-vectorize",*flags,str(tmp/"bench.c"),"-o",str(exe)],check=True)
        baseline=sum((d-1).bit_length() for d in rad)
        prefixes=[math.prod(rad[:i]) for i in range(len(rad))]
        plans=[quotient_magic(d,w,p-1) for d in prefixes if 1<d<p and d&(d-1)]
        print(f"CASE {name} rank={w} fields={fields} exact={bits} bitpack={baseline} aligned={w} correction_free={sum(not c for m,c in plans)}/{len(plans)} tree_cost={factor_tree(rad)[0]} n={n} reps={repetitions}",flush=True)
        print(sp.check_output([exe],text=True),end="",flush=True)
        symbols=sp.check_output(["nm","-S","--defined-only",str(exe)],text=True)
        for line in symbols.splitlines():
            parts=line.split()
            if len(parts)==4 and parts[3] in ("sequential","direct","batch","tree","tree_simd"):
                print("SYMBOL",parts[3],int(parts[1],16),"bytes",flush=True)


def main():
    a=argparse.ArgumentParser()
    a.add_argument("--records",type=int,default=262144)
    a.add_argument("--reps",type=int,default=8)
    a.add_argument("--avx2",action="store_true")
    args=a.parse_args()
    if args.records<2 or args.reps<1:
        a.error("records >=2 and reps >=1")
    cc=os.environ.get("CC","cc")
    flags=["-mavx2"] if args.avx2 else []
    print("HOST",platform.platform(),platform.machine(),sp.check_output([cc,"--version"],text=True).splitlines()[0],"flags",flags,flush=True)
    for name,rad in CASES.items():
        run(name,rad,args.records,args.reps,cc,flags)


if __name__=="__main__":
    main()
