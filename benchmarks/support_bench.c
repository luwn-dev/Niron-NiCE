/* SPDX-License-Identifier: Apache-2.0 */
#define _POSIX_C_SOURCE 200809L
#include "niron_nice_support.h"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#define CHECK(x) do{if(!(x))exit(1);}while(0)
static uint64_t ns(void){struct timespec t;CHECK(clock_gettime(CLOCK_MONOTONIC,&t)==0);return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;}
static volatile uint64_t sink;
static int cmp(const void*a,const void*b){double x=*(const double*)a,y=*(const double*)b;return (x>y)-(x<y);}
static uint64_t state=UINT64_C(0xb3729a89132);
static uint64_t next(void){state^=state<<13;state^=state>>7;state^=state<<17;return state;}
int main(void){
    enum{N=65536};static uint16_t r[N],k[N],out[N],want[N];
    for(unsigned d=0;d<2;++d){
        for(unsigned i=0;i<N;++i){
            unsigned m=0;
            if(d==0)m=(unsigned)next()&65535u;
            else for(unsigned j=0;j<16;++j)if(next()%15==0)m|=1u<<j;
            unsigned count=0,rank=0;
            for(unsigned j=0;j<16;++j)if((m>>j)&1u){++count;rank+=niron_nice_support16_choose(j,count);}
            r[i]=(uint16_t)rank;k[i]=(uint16_t)count;want[i]=(uint16_t)m;
        }
        for(unsigned p=0;p<4;++p){CHECK(niron_nice_support16_batch(r,k,N,out,N,p)==0);for(unsigned i=0;i<N;++i)CHECK(out[i]==want[i]);}
        double times[4][7];
        for(unsigned run=0;run<7;++run)for(unsigned j=0;j<4;++j){
            unsigned p=(run+j)%4;uint64_t start=ns();
            for(unsigned rep=0;rep<16;++rep){CHECK(niron_nice_support16_batch(r,k,N,out,N,p)==0);sink+=out[rep*131u];}
            times[p][run]=(double)(ns()-start)/(N*16.0);
        }
        for(unsigned p=0;p<4;++p){qsort(times[p],7,sizeof(double),cmp);printf("SUPPORT %s profile%u %.3f ns/group\n",d?"sparse":"uniform",p,times[p][3]);}
    }
    return 0;
}
