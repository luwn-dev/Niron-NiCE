/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NIRON_NICE_CAUSAL_H
#define NIRON_NICE_CAUSAL_H
#include <stdint.h>
#include <stddef.h>

/* In-place causal delta on exclusive row-major u64 storage.
 * Radix zero denotes the full 2^64 domain, not an empty domain.
 * First row is unchanged. No scratch, no writes on invalid input.
 * The caller knows the schema and transform; no new wire format. */
static inline int niron_nice_delta_check(const uint64_t *v,size_t n,size_t fields,const uint64_t *radix){
    if(!fields||fields>64||!radix||(n&&!v))return 2;
    if(n>SIZE_MAX/sizeof(uint64_t)/fields)return 3;
    for(size_t i=0;i<n;++i)for(size_t j=0;j<fields;++j)
        if(radix[j]&&v[i*fields+j]>=radix[j])return 2;
    return 0;
}
static inline int niron_nice_delta_forward(uint64_t *v,size_t n,size_t fields,const uint64_t *radix){
    int rc=niron_nice_delta_check(v,n,fields,radix);if(rc)return rc;
    for(size_t i=n;i>1;--i)for(size_t j=0;j<fields;++j){
        size_t at=(i-1)*fields+j;uint64_t x=v[at],p=v[at-fields],r=radix[j];
        v[at]=!r||x>=p?x-p:r-(p-x);
    }
    return 0;
}
static inline int niron_nice_delta_inverse(uint64_t *v,size_t n,size_t fields,const uint64_t *radix){
    int rc=niron_nice_delta_check(v,n,fields,radix);if(rc)return rc;
    for(size_t i=1;i<n;++i)for(size_t j=0;j<fields;++j){
        size_t at=i*fields+j;uint64_t x=v[at],p=v[at-fields],r=radix[j];
        if(!r)v[at]=p+x;
        else {uint64_t gap=r-p;v[at]=x>=gap?x-gap:p+x;}
    }
    return 0;
}

/* A decoder-known dictionary of distinct symbols from a <=64-state
 * alphabet, represented by one u64 membership word. Sorted rank is
 * canonical, independent of duplicate history entries. */
static inline unsigned niron_nice_pop64(uint64_t v){
    v-=((v>>1)&UINT64_C(0x5555555555555555));
    v=(v&UINT64_C(0x3333333333333333))+((v>>2)&UINT64_C(0x3333333333333333));
    v=(v+(v>>4))&UINT64_C(0x0f0f0f0f0f0f0f0f);
    return (unsigned)((v*UINT64_C(0x0101010101010101))>>56);
}
static inline int niron_nice_dict64_build(const uint8_t *history,size_t n,uint64_t *mask){
    if(!mask||(n&&!history))return 2;
    uint64_t m=0;
    for(size_t i=0;i<n;++i){if(history[i]>=64)return 2;m|=UINT64_C(1)<<history[i];}
    *mask=m;return 0;
}
static inline int niron_nice_dict64_rank(uint64_t mask,unsigned value,unsigned *rank,unsigned *width){
    if(value>=64||!rank||!width||!(mask&(UINT64_C(1)<<value)))return 2;
    unsigned n=niron_nice_pop64(mask)-1,w=0;
    while(n){++w;n>>=1;}
    *rank=niron_nice_pop64(mask&((UINT64_C(1)<<value)-1));*width=w;return 0;
}
static inline int niron_nice_dict64_unrank(uint64_t mask,unsigned rank,unsigned *value){
    if(!value||rank>=niron_nice_pop64(mask))return 2;
    unsigned offset=0;
    for(unsigned step=32;step;step/=2){
        uint64_t lower=mask&((UINT64_C(1)<<step)-1);
        unsigned count=niron_nice_pop64(lower);
        if(rank<count)mask=lower;
        else{rank-=count;mask>>=step;offset+=step;}
    }
    *value=offset;return 0;
}
#endif
