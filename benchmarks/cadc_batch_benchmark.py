# SPDX-License-Identifier: Apache-2.0
"""Reproduce the checked CADC batch/Direct microbenchmark with native C99."""
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
from cadc_oracle import Model

SCHEMA = {"fields": [
    {"name": "health", "radix": 4},
    {"name": "action", "radix": 21,
     "when": {"field": "health", "eq": 0, "allowed": [0]}},
]}

SOURCE = r"""
#include "cadc.h"
#include <stdio.h>
#include <time.h>
#define N 1000u
#define REPS 5000u
static uint32_t src[N*CADC_FIELDS],dst[N*CADC_FIELDS];
static uint8_t wire[N*CADC_BYTES];
static volatile size_t sink;
int main(void) {
    size_t bytes, expected[2]={0,0}, c;
    uint32_t seed=123456789u;
    if(cadc_batch_size(N,&bytes)) return 1;
    for(size_t i=0;i<N;++i) {
        seed=1664525u*seed+1013904223u;
        uint32_t h=(seed>>16)%4u;
        seed=1664525u*seed+1013904223u;
        uint32_t a=h ? (seed>>16)%21u : 0u;
        src[2*i]=h;src[2*i+1]=a;
        expected[0]+=(h==0);expected[1]+=(a==0);
    }
    clock_t start=clock();
    for(size_t r=0;r<REPS;++r) {
        if(cadc_batch_encode(src,N*CADC_FIELDS,N,wire,bytes)) return 2;
        sink+=wire[r%bytes];
    }
    printf("batch bytes=%zu, encode %.2f ns/record\n",bytes,
        (double)(clock()-start)*1e9/CLOCKS_PER_SEC/REPS/N);
    for(size_t f=0;f<CADC_FIELDS;++f) {
        if(cadc_count_equal(wire,bytes,N,f,0,&c)||c!=expected[f]) return 3;
        start=clock();
        for(size_t r=0;r<REPS;++r) {
            if(cadc_batch_decode(wire,bytes,N,dst,N*CADC_FIELDS)) return 4;
            c=0;
            for(size_t i=0;i<N;++i)c+=(dst[2*i+f]==0);
            if(c!=expected[f])return 5;
            sink+=c;
        }
        double baseline=(double)(clock()-start)*1e9/CLOCKS_PER_SEC/REPS/N;
        start=clock();
        for(size_t r=0;r<REPS;++r) {
            if(cadc_count_equal(wire,bytes,N,f,0,&c)||c!=expected[f]) return 6;
            sink+=c;
        }
        double direct=(double)(clock()-start)*1e9/CLOCKS_PER_SEC/REPS/N;
        printf("field=%zu decode+count %.2f ns/record, direct %.2f ns/record, ratio %.3fx\n",
            f,baseline,direct,baseline/direct);
    }
    return 0;
}
"""

def main():
    cc = shlex.split(os.environ.get("CC", "cc"))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "cadc.h").write_text(Model(SCHEMA).header(), encoding="utf-8")
        (tmp / "bench.c").write_text(SOURCE, encoding="utf-8")
        exe = tmp / "bench"
        subprocess.run(cc + ["-std=c99", "-O3", "-Wall", "-Wextra", "-Werror",
                             str(tmp / "bench.c"), "-o", str(exe)], check=True)
        for _ in range(3):
            subprocess.run([str(exe)], check=True)

if __name__ == "__main__":
    main()
