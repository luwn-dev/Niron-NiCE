/* SPDX-License-Identifier: Apache-2.0 */
#include "niron_nice_exact.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"failure line %d\n",__LINE__); exit(1); } } while (0)
static uint64_t rng=UINT64_C(0x93295786ae12);
static uint64_t random64(void) { rng^=rng<<13; rng^=rng>>7; rng^=rng<<17; return rng; }
int main(void) {
    niron_nice_mr64 p;
    uint64_t r[]={5376,5376,5376,5376,5376},v[]={0,5375,1,123,5375},out[64],x=0;
    CHECK(niron_nice_mr64_init(&p,r,5)==0 && p.width==62);
    CHECK(niron_nice_mr64_rank(&p,v,&x)==0);
    uint8_t bytes[64],expected[64];
    for(unsigned off=0;off<8;++off) {
        memset(bytes,0xa5,sizeof bytes); memset(expected,0xa5,sizeof expected);
        for(unsigned j=0;j<p.width;++j) {
            unsigned k=off+j,mask=1u<<(k%8);
            expected[k/8]=(uint8_t)((expected[k/8]&~mask)|(((unsigned)(x>>j)&1u)<<(k%8)));
        }
        CHECK(niron_nice_mr64_encode(&p,v,bytes,sizeof bytes,off)==0 && !memcmp(bytes,expected,sizeof bytes));
        CHECK(niron_nice_mr64_decode(&p,bytes,sizeof bytes,off,out)==0 && !memcmp(v,out,sizeof v));
        CHECK(niron_nice_mr64_encode(&p,v,bytes,7,off)==3 && !memcmp(bytes,expected,sizeof bytes));
    }
    uint64_t wide[]={UINT64_C(4294967296),UINT64_C(4294967296)};
    CHECK(niron_nice_mr64_init(&p,wide,2)==0 && p.width==64 && p.max_rank==UINT64_MAX);
    CHECK(niron_nice_mr64_unrank(&p,UINT64_MAX,out)==0 && out[0]==UINT32_MAX && out[1]==UINT32_MAX);
    CHECK(niron_nice_mr64_rank(&p,out,&x)==0 && x==UINT64_MAX);
    uint64_t bad[]={UINT64_MAX,2},zero[]={0};
    CHECK(niron_nice_mr64_init(&p,bad,2)==3 && p.max_rank==UINT64_MAX);
    CHECK(niron_nice_mr64_init(&p,zero,1)==2 && p.width==64);
    CHECK(niron_nice_mr64_init(&p,NULL,0)==0 && p.width==0);
    CHECK(niron_nice_mr64_encode(&p,NULL,NULL,0,0)==0);
    CHECK(niron_nice_mr64_decode(&p,NULL,0,0,NULL)==0);
    CHECK(niron_nice_mr64_decode(&p,NULL,0,1,NULL)==3);
    for(unsigned i=0;i<100000;++i) {
        uint64_t d=random64()|1u;
        uint64_t digits[2]={random64()%d,0};
        CHECK(niron_nice_mr64_init(&p,&d,1)==0);
        CHECK(niron_nice_mr64_rank(&p,digits,&x)==0 && x==digits[0]);
        CHECK(niron_nice_mr64_unrank(&p,x,out)==0 && out[0]==x);
        uint64_t div=random64()%UINT32_MAX+1;
        uint64_t bases[]={div,UINT64_MAX/div};
        CHECK(niron_nice_mr64_init(&p,bases,2)==0);
        x=random64();
        if(x>p.max_rank) x=p.max_rank;
        CHECK(niron_nice_mr64_unrank(&p,x,out)==0);
        CHECK(out[0]==x%div && out[1]==x/div);
        uint64_t back=0;
        CHECK(niron_nice_mr64_rank(&p,out,&back)==0 && back==x);
    }
    uint8_t cat[8],decoded[8];
    unsigned w=99;
    CHECK(niron_nice_sparse8_width(8,0,&w)==0 && w==0);
    CHECK(niron_nice_sparse8_width(8,1,&w)==0 && w==8);
    CHECK(niron_nice_sparse8_width(8,8,&w)==0 && w==35);
    for(unsigned i=0;i<194481;++i) {
        unsigned z=i,s=0;
        for(unsigned j=0;j<4;++j) { cat[j]=(uint8_t)(z%21); z/=21; s+=cat[j]!=0; }
        CHECK(niron_nice_sparse8_rank(4,s,cat,&x)==0);
        CHECK(niron_nice_sparse8_unrank(4,s,x,decoded)==0 && !memcmp(cat,decoded,4));
    }
    for(unsigned i=0;i<50000;++i) {
        unsigned s=0,n=(unsigned)(random64()%9);
        for(unsigned j=0;j<n;++j) { cat[j]=(uint8_t)(random64()%21); s+=cat[j]!=0; }
        CHECK(niron_nice_sparse8_rank(n,s,cat,&x)==0);
        CHECK(niron_nice_sparse8_unrank(n,s,x,decoded)==0 && !memcmp(cat,decoded,n));
    }
    memset(decoded,0xa5,sizeof decoded);
    CHECK(niron_nice_sparse8_unrank(8,1,160,decoded)==2 && decoded[0]==0xa5);
    puts("Exact MR64, 62-bit blocks, full u64 product, bit canaries and sparse ranking passed");
    return 0;
}
