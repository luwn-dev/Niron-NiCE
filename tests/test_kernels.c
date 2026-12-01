/* SPDX-License-Identifier: Apache-2.0 */
#include "niron_nice_support.h"
#include "niron_nice_causal.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"kernel check line %d\n",__LINE__);return 1;}}while(0)
static unsigned choose(unsigned n,unsigned k){
    if(k>n)return 0;
    unsigned x=1;for(unsigned i=1;i<=k;++i)x=x*(n-i+1)/i;return x;
}
static uint64_t rng=UINT64_C(0xb3729a89132);
static uint64_t next(void){rng^=rng<<13;rng^=rng>>7;return rng;}
int main(void){
    enum{N=65536};
    static uint16_t ranks[N],counts[N],out[N];
    for(unsigned mask=0;mask<N;++mask){
        unsigned k=0,rank=0;
        for(unsigned j=0;j<16;++j)if((mask>>j)&1u){++k;rank+=choose(j,k);}
        ranks[mask]=(uint16_t)rank;counts[mask]=(uint16_t)k;
    }
    for(unsigned mode=0;mode<4;++mode){
        CHECK(niron_nice_support16_batch(ranks,counts,N,out,N,mode)==0);
        for(unsigned i=0;i<N;++i)CHECK(out[i]==i);
        CHECK(niron_nice_support16_batch(ranks,counts,33,out,N,mode)==0);
        for(unsigned i=0;i<33;++i)CHECK(out[i]==i);
        out[0]=42;out[1]=42;
        uint16_t bad[2]={0,17},valid[2]={0,0};
        CHECK(niron_nice_support16_batch(valid,bad,2,out,2,mode)==2&&out[0]==42&&out[1]==42);
        CHECK(niron_nice_support16_batch(valid,valid,2,out,1,mode)==3&&out[0]==42);
        bad[1]=16;valid[1]=1;
        CHECK(niron_nice_support16_batch(valid,bad,2,out,2,mode)==2&&out[0]==42&&out[1]==42);
    }
    const uint64_t rad[]={1,2,3,UINT64_MAX,0,65536};
    uint64_t values[6*129],copy[6*129];
    for(unsigned run=0;run<100;++run){
        for(unsigned i=0;i<129;++i)for(unsigned j=0;j<6;++j)values[i*6+j]=rad[j]?next()%rad[j]:next();
        memcpy(copy,values,sizeof values);
        CHECK(niron_nice_delta_forward(values,129,6,rad)==0);
        for(unsigned i=1;i<129;++i)for(unsigned j=0;j<6;++j){
            uint64_t x=copy[i*6+j],p=copy[(i-1)*6+j],r=rad[j];
            CHECK(values[i*6+j]==(!r||x>=p?x-p:r-(p-x)));
        }
        CHECK(niron_nice_delta_inverse(values,129,6,rad)==0&&!memcmp(values,copy,sizeof values));
    }
    values[0]=1;memcpy(copy,values,sizeof values);
    CHECK(niron_nice_delta_forward(values,129,6,rad)==2&&!memcmp(values,copy,sizeof values));
    CHECK(niron_nice_delta_inverse(values,129,6,rad)==2&&!memcmp(values,copy,sizeof values));
    for(unsigned run=0;run<10000;++run){
        uint64_t mask=next();unsigned i=0;
        for(unsigned v=0;v<64;++v)if((mask>>v)&1u){
            unsigned rank=99,width=99,value=99;
            CHECK(niron_nice_dict64_rank(mask,v,&rank,&width)==0&&rank==i++);
            CHECK(niron_nice_dict64_unrank(mask,rank,&value)==0&&value==v);
            CHECK(width<=6);
        }
        unsigned value=99;CHECK(niron_nice_dict64_unrank(mask,i,&value)==2&&value==99);
    }
    uint8_t hist[]={4,4,0,63,4};uint64_t mask=0;
    CHECK(niron_nice_dict64_build(hist,sizeof hist,&mask)==0&&mask==(UINT64_C(1)|UINT64_C(16)|(UINT64_C(1)<<63)));
    unsigned rank=99,width=99;CHECK(niron_nice_dict64_rank(UINT64_C(1)<<63,63,&rank,&width)==0&&rank==0&&width==0);
    puts("65536 supports x four profiles, causal delta and dictionary checks passed");
    return 0;
}
