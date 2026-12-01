/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NIRON_NICE_SUPPORT_H
#define NIRON_NICE_SUPPORT_H
#include <stdint.h>
#include <stddef.h>
#if defined(__AVX2__)
#include <immintrin.h>
#elif defined(__aarch64__) && (defined(__ARM_NEON) || defined(__ARM_NEON__))
#include <arm_neon.h>
#endif

/* Independent 16-position support ranks. Arrays are live, disjoint,
 * immutable during the checked batch, and have n elements.
 * Return 0 success, 2 invalid, 3 capacity/size. No writes on failure.
 * This is a rank-word kernel, not an interleaved bitstream decoder. */
static const uint16_t niron_nice_support16_total[17]={1,16,120,560,1820,4368,8008,11440,12870,11440,8008,4368,1820,560,120,16,1};
static const uint8_t niron_nice_support16_lo[16][16]={
    {1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {1,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {1,3,3,1,0,0,0,0,0,0,0,0,0,0,0,0},
    {1,4,6,4,1,0,0,0,0,0,0,0,0,0,0,0},
    {1,5,10,10,5,1,0,0,0,0,0,0,0,0,0,0},
    {1,6,15,20,15,6,1,0,0,0,0,0,0,0,0,0},
    {1,7,21,35,35,21,7,1,0,0,0,0,0,0,0,0},
    {1,8,28,56,70,56,28,8,1,0,0,0,0,0,0,0},
    {1,9,36,84,126,126,84,36,9,1,0,0,0,0,0,0},
    {1,10,45,120,210,252,210,120,45,10,1,0,0,0,0,0},
    {1,11,55,165,74,206,206,74,165,55,11,1,0,0,0,0},
    {1,12,66,220,239,24,156,24,239,220,66,12,1,0,0,0},
    {1,13,78,30,203,7,180,180,7,203,30,78,13,1,0,0},
    {1,14,91,108,233,210,187,104,187,210,233,108,91,14,1,0},
    {1,15,105,199,85,187,141,35,35,141,187,85,199,105,15,1}
};
static const uint8_t niron_nice_support16_hi[16][16]={
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0},
    {0,0,0,0,1,1,1,1,0,0,0,0,0,0,0,0},
    {0,0,0,0,1,3,3,3,1,0,0,0,0,0,0,0},
    {0,0,0,1,2,5,6,6,5,2,1,0,0,0,0,0},
    {0,0,0,1,3,7,11,13,11,7,3,1,0,0,0,0},
    {0,0,0,1,5,11,19,25,25,19,11,5,1,0,0,0}
};
static inline unsigned niron_nice_support16_choose(unsigned bit,unsigned k){
    return k<16 ? (unsigned)niron_nice_support16_lo[bit][k]+((unsigned)niron_nice_support16_hi[bit][k]<<8):0;
}
static inline uint16_t niron_nice_support16_scan(unsigned rank,unsigned k){
    unsigned mask=0,bound=16;
    if(k==16)return UINT16_MAX;
    for(unsigned j=k;j;--j){
        unsigned i=bound-1;
        while(niron_nice_support16_choose(i,j)>rank)--i;
        rank-=niron_nice_support16_choose(i,j);mask|=1u<<i;bound=i;
    }
    return (uint16_t)mask;
}
static inline uint16_t niron_nice_support16_fixed(unsigned rank,unsigned k){
    unsigned mask=0;
    for(unsigned bit=16;bit;){
        --bit;
        unsigned c=niron_nice_support16_choose(bit,k),take=rank>=c;
        rank-=c*take;k-=take;mask|=take<<bit;
    }
    return (uint16_t)mask;
}
static inline uint16_t niron_nice_support16_binary(unsigned rank,unsigned k){
    unsigned mask=0,bound=16;
    if(k==16)return UINT16_MAX;
    for(unsigned j=k;j>1;--j){
        unsigned lo=j-1,hi=bound;
        while(hi-lo>1){
            unsigned mid=(lo+hi)/2;
            if(niron_nice_support16_choose(mid,j)<=rank)lo=mid;
            else hi=mid;
        }
        rank-=niron_nice_support16_choose(lo,j);mask|=1u<<lo;bound=lo;
    }
    if(k)mask|=1u<<rank;
    return (uint16_t)mask;
}
#if defined(__AVX2__)
static inline void niron_nice_support16_vec(const uint16_t *ranks,const uint16_t *counts,uint16_t *out){
    __m256i r=_mm256_loadu_si256((const __m256i *)(const void *)ranks);
    __m256i k=_mm256_loadu_si256((const __m256i *)(const void *)counts);
    __m256i mask=_mm256_setzero_si256();
    const __m256i all=_mm256_set1_epi16(-1),one=_mm256_set1_epi16(1);
    for(unsigned bit=16;bit;){
        --bit;
        __m256i index=_mm256_or_si256(k,_mm256_slli_epi16(k,8));
        index=_mm256_or_si256(index,_mm256_and_si256(_mm256_cmpeq_epi16(k,_mm256_set1_epi16(16)),_mm256_set1_epi16((short)0x8080u)));
        __m256i lo=_mm256_broadcastsi128_si256(_mm_loadu_si128((const __m128i *)(const void *)niron_nice_support16_lo[bit]));
        __m256i hi=_mm256_broadcastsi128_si256(_mm_loadu_si128((const __m128i *)(const void *)niron_nice_support16_hi[bit]));
        __m256i c=_mm256_or_si256(_mm256_and_si256(_mm256_shuffle_epi8(lo,index),_mm256_set1_epi16(255)),
                                _mm256_and_si256(_mm256_shuffle_epi8(hi,index),_mm256_set1_epi16((short)0xff00u)));
        /* Every rank and coefficient is below 32768. */
        __m256i take=_mm256_xor_si256(_mm256_cmpgt_epi16(c,r),all);
        r=_mm256_sub_epi16(r,_mm256_and_si256(c,take));
        k=_mm256_sub_epi16(k,_mm256_and_si256(one,take));
        mask=_mm256_or_si256(mask,_mm256_and_si256(take,_mm256_set1_epi16((short)(1u<<bit))));
    }
    _mm256_storeu_si256((__m256i *)(void *)out,mask);
}
#elif defined(__aarch64__) && (defined(__ARM_NEON) || defined(__ARM_NEON__))
static inline void niron_nice_support16_vec(const uint16_t *ranks,const uint16_t *counts,uint16_t *out){
    uint16x8_t r=vld1q_u16(ranks),k=vld1q_u16(counts),mask=vdupq_n_u16(0);
    for(unsigned bit=16;bit;){
        --bit;
        uint8x16_t index=vreinterpretq_u8_u16(vorrq_u16(k,vshlq_n_u16(k,8)));
        uint16x8_t lo=vreinterpretq_u16_u8(vqtbl1q_u8(vld1q_u8(niron_nice_support16_lo[bit]),index));
        uint16x8_t hi=vreinterpretq_u16_u8(vqtbl1q_u8(vld1q_u8(niron_nice_support16_hi[bit]),index));
        uint16x8_t c=vorrq_u16(vandq_u16(lo,vdupq_n_u16(255)),vandq_u16(hi,vdupq_n_u16(0xff00)));
        uint16x8_t take=vcgeq_u16(r,c);
        r=vsubq_u16(r,vandq_u16(c,take));k=vsubq_u16(k,vandq_u16(vdupq_n_u16(1),take));
        mask=vorrq_u16(mask,vandq_u16(take,vdupq_n_u16((uint16_t)(1u<<bit))));
    }
    vst1q_u16(out,mask);
}
#endif
/* Profile 0 scan, 1 binary search, 2 fixed decisions, 3 SIMD with scalar tail.
 * The SIMD implementation is compiled only for the target ISA. */
static inline int niron_nice_support16_batch(const uint16_t *ranks,const uint16_t *counts,size_t n,uint16_t *out,size_t capacity,unsigned profile){
    if(n>SIZE_MAX/sizeof(uint16_t)||capacity<n)return 3;
    if(profile>3||(n&&(!ranks||!counts||!out)))return 2;
    for(size_t i=0;i<n;++i)if(counts[i]>16||ranks[i]>=niron_nice_support16_total[counts[i]])return 2;
    size_t i=0;
    if(profile==3){
#if defined(__AVX2__)
        for(;n-i>=16;i+=16)niron_nice_support16_vec(ranks+i,counts+i,out+i);
#elif defined(__aarch64__) && (defined(__ARM_NEON) || defined(__ARM_NEON__))
        for(;n-i>=8;i+=8)niron_nice_support16_vec(ranks+i,counts+i,out+i);
#endif
    }
    if(profile==0)for(;i<n;++i)out[i]=niron_nice_support16_scan(ranks[i],counts[i]);
    else if(profile==1)for(;i<n;++i)out[i]=niron_nice_support16_binary(ranks[i],counts[i]);
    else for(;i<n;++i)out[i]=niron_nice_support16_fixed(ranks[i],counts[i]);
    return 0;
}
#endif
