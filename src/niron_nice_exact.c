/* SPDX-License-Identifier: Apache-2.0 */
#include "niron_nice_exact.h"

static unsigned width64(uint64_t x) {
    unsigned w=0;
    while (x) { ++w; x>>=1; }
    return w;
}

/* Portable upper half of the 128-bit product, no wide compiler helper. */
static uint64_t mulhi(uint64_t a, uint64_t b) {
    const uint64_t mask=UINT64_C(0xffffffff);
    uint64_t a0=a&mask,a1=a>>32,b0=b&mask,b1=b>>32;
    uint64_t t=a1*b0+((a0*b0)>>32);
    uint64_t u=(t&mask)+a0*b1;
    return a1*b1+(t>>32)+(u>>32);
}

/* m=floor(2^64/d), d>=2. q0 is true quotient or one less. */
static uint64_t quotient(uint64_t x,uint64_t d,uint64_t m,uint64_t *r) {
    uint64_t q=mulhi(x,m);
    uint64_t rem=x-q*d;
    uint64_t correction=(uint64_t)(rem>=d);
    *r=rem-correction*d;
    return q+correction;
}

int niron_nice_mr64_init(niron_nice_mr64 *p,const uint64_t *radix,unsigned n) {
    if (!p || (!radix && n)) return NIRON_NICE_INVALID;
    if (n>NIRON_NICE_MR_MAX_FIELDS) return NIRON_NICE_LIMIT;
    uint64_t max=0;
    for (unsigned i=0;i<n;++i) {
        uint64_t d=radix[i];
        if (!d) return NIRON_NICE_INVALID;
        if (max>(UINT64_MAX-(d-1))/d) return NIRON_NICE_LIMIT;
        max=max*d+(d-1);
    }
    /* Validation before publishing the plan. Unused array entries are not read. */
    for (unsigned i=0;i<n;++i) {
        uint64_t d=radix[i];
        p->radix[i]=d;
        p->reciprocal[i]=d==1 ? 0 : UINT64_MAX/d+(uint64_t)(UINT64_MAX%d==d-1);
    }
    p->max_rank=max; p->count=n; p->width=width64(max);
    return 0;
}

int niron_nice_mr64_rank(const niron_nice_mr64 *p,const uint64_t *v,uint64_t *rank) {
    if (!p || !rank || (!v && p->count)) return 2;
    uint64_t x=0;
    for (unsigned i=p->count;i;--i) {
        uint64_t d=p->radix[i-1],a=v[i-1];
        if (a>=d) return 2;
        x=x*d+a; /* all partial ranks bounded by verified product */
    }
    *rank=x;
    return 0;
}

int niron_nice_mr64_unrank(const niron_nice_mr64 *p,uint64_t x,uint64_t *v) {
    if (!p || (!v && p->count) || x>p->max_rank) return 2;
    for (unsigned i=0;i<p->count;++i) {
        uint64_t d=p->radix[i];
        if (d==1) v[i]=0;
        else x=quotient(x,d,p->reciprocal[i],v+i);
    }
    return 0;
}

/* Never multiply capacity by eight: size_t can be near SIZE_MAX. */
static int fits(size_t len,size_t offset,unsigned w) {
    size_t byte=offset/8;
    unsigned shift=(unsigned)(offset%8);
    if (byte>len || (byte==len && shift)) return 0;
    if (!w) return 1;
    return (size_t)((shift+w+7)/8)<=len-byte;
}
static void put_bits(uint8_t *dst,size_t offset,unsigned w,uint64_t rank) {
    size_t i=offset/8;
    unsigned shift=(unsigned)(offset%8);
    while (w) {
        unsigned k=8-shift;
        if (k>w) k=w;
        unsigned mask=((1u<<k)-1u)<<shift;
        dst[i]=(uint8_t)(((unsigned)dst[i]&~mask)|(((unsigned)rank<<shift)&mask));
        rank>>=k; w-=k; ++i; shift=0;
    }
}
static uint64_t get_bits(const uint8_t *src,size_t offset,unsigned w) {
    size_t i=offset/8;
    unsigned shift=(unsigned)(offset%8),pos=0;
    uint64_t rank=0;
    while (w) {
        unsigned k=8-shift;
        if (k>w) k=w;
        rank|=(uint64_t)(((unsigned)src[i]>>shift)&((1u<<k)-1u))<<pos;
        pos+=k; w-=k; ++i; shift=0;
    }
    return rank;
}
int niron_nice_mr64_encode(const niron_nice_mr64 *p,const uint64_t *v,
                          uint8_t *dst,size_t len,size_t offset) {
    uint64_t rank;
    if ((!dst && len) || !p) return 2;
    int status=niron_nice_mr64_rank(p,v,&rank);
    if (status) return status;
    if (!fits(len,offset,p->width)) return 3;
    put_bits(dst,offset,p->width,rank);
    return 0;
}
int niron_nice_mr64_decode(const niron_nice_mr64 *p,const uint8_t *src,
                          size_t len,size_t offset,uint64_t *v) {
    if ((!src && len) || !p) return 2;
    if (!fits(len,offset,p->width)) return 3;
    return niron_nice_mr64_unrank(p,get_bits(src,offset,p->width),v);
}

/* For n<=8 all binomials and products below are bounded.
 * Combinadic colex rank of support positions; then little-endian base20. */
static unsigned choose8(unsigned n,unsigned k) {
    if (k>n) return 0;
    unsigned c=1;
    for (unsigned i=1;i<=k;++i) c=c*(n-i+1)/i;
    return c;
}
static uint64_t power20(unsigned s) {
    uint64_t p=1;
    while (s) { p*=20; --s; }
    return p;
}
int niron_nice_sparse8_width(unsigned n,unsigned s,unsigned *w) {
    if (!w || n>8 || s>n) return 2;
    *w=width64((uint64_t)choose8(n,s)*power20(s)-1);
    return 0;
}
int niron_nice_sparse8_rank(unsigned n,unsigned s,const uint8_t *cat,uint64_t *rank) {
    if (!rank || (!cat && n) || n>8 || s>n) return 2;
    unsigned j=0,mask_rank=0;
    uint64_t digit_rank=0,m=1;
    for (unsigned i=0;i<n;++i) {
        unsigned a=cat[i];
        if (a>20) return 2;
        if (a) {
            if (++j>s) return 2;
            mask_rank+=choose8(i,j);
            digit_rank+=(uint64_t)(a-1)*m; m*=20;
        }
    }
    if (j!=s) return 2;
    *rank=(uint64_t)mask_rank*m+digit_rank;
    return 0;
}
int niron_nice_sparse8_unrank(unsigned n,unsigned s,uint64_t rank,uint8_t *cat) {
    if ((!cat && n) || n>8 || s>n) return 2;
    uint64_t p=power20(s);
    if (rank>=(uint64_t)choose8(n,s)*p) return 2;
    unsigned support=(unsigned)(rank/p),mask=0,bound=n;
    uint64_t digit_rank=rank%p;
    for (unsigned j=s;j;--j) {
        unsigned i=bound-1;
        while (choose8(i,j)>support) --i;
        support-=choose8(i,j); mask|=1u<<i; bound=i;
    }
    for (unsigned i=0;i<n;++i) {
        if ((mask>>i)&1u) {
            cat[i]=(uint8_t)(digit_rank%20+1); digit_rank/=20;
        } else cat[i]=0;
    }
    return 0;
}
