#!/usr/bin/env python3
"""Offline C99 schema compiler for known finite Cartesian-product domains.

Outputs a self-contained header. No runtime generator, heap or schema tags.
Contiguous buckets minimize exact bit count for a fixed word cap and field order.
"""
import argparse
import json
import re
from pathlib import Path


def partition(radices, cap):
    if cap not in (32, 64) or len(radices) > 64 or any(type(r) is not int or not 1 <= r <= 2**cap for r in radices):
        raise ValueError("schema requires 0..64 valid radices and cap 32 or 64")
    n = len(radices)
    dp = [(0, 0, ())] + [None] * n
    for end in range(1, n+1):
        p = 1
        for start in range(end-1, -1, -1):
            p *= radices[start]
            if p > 2**cap:
                break
            cost, count, path = dp[start]
            candidate = (cost+(p-1).bit_length(), count+1, path+(end,))
            if dp[end] is None or candidate < dp[end]:
                dp[end] = candidate
    start = 0
    groups = []
    for end in dp[n][2]:
        groups.append(radices[start:end])
        start = end
    return groups, dp[n][0]


def generate(radices, cap, name):
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise ValueError("invalid C identifier")
    groups, bits = partition(radices, cap)
    guard = name.upper()+"_SCHEMA_H"
    lines = ["/* SPDX-License-Identifier: Apache-2.0 */",
             "/* Generated NiCE schema; known context, no runtime format metadata. */",
             f"#ifndef {guard}", f"#define {guard}", "#include <stdint.h>", "#include <stddef.h>",
             "#if defined(__AVX2__)", "#include <immintrin.h>",
             "#elif defined(__ARM_NEON) || defined(__ARM_NEON__)", "#include <arm_neon.h>", "#endif",
             f"#define {name.upper()}_BITS {bits}u",
             f"#define {name.upper()}_BUCKETS {len(groups)}u"]
    if any(__import__("math").prod(g)>2**32 for g in groups):
        lines += [f"static inline uint64_t {name}_hi64(uint64_t a, uint64_t b) {{",
                  "    const uint64_t mask=UINT64_C(0xffffffff);",
                  "    uint64_t a0=a&mask,a1=a>>32,b0=b&mask,b1=b>>32;",
                  "    uint64_t t=a1*b0+((a0*b0)>>32),u=(t&mask)+a0*b1;",
                  "    return a1*b1+(t>>32)+(u>>32);", "}"]
    for k,g in enumerate(groups):
        import math
        p = math.prod(g)
        w = 32 if p<=2**32 else 64
        typ = f"uint{w}_t"
        pre = f"{name}_b{k}"
        c = lambda v: f"UINT{w}_C({v})"
        prefixes=[1]
        for r in g:
            prefixes.append(prefixes[-1]*r)
        lines += [f"#define {pre.upper()}_BITS {(p-1).bit_length()}u",
                  f"#define {pre.upper()}_FIELDS {len(g)}u",
                  f"static inline int {pre}_rank(const {typ} *v, {typ} *out) {{",
                  "    if (!v || !out) return 2;"]
        for i,r in enumerate(g):
            if r < 2**w:
                lines += [f"    if (v[{i}] >= {c(r)}) return 2;"]
        terms=[f"v[{i}]*{c(prefixes[i])}" for i,r in enumerate(g) if r>1]
        lines += ["    *out="+(" + ".join(terms) or c(0))+";", "    return 0;", "}"]
        # Direct quotients of the original rank; no digit-to-digit dependency.
        lines += [f"static inline void {pre}_unchecked({typ} x, {typ} *out, size_t stride) {{"]
        if p==1:
            lines += ["    (void)x;"]
        for i,d in enumerate(prefixes):
            q=f"q{i}"
            if i==len(g) or d>=p:
                lines += [f"    const {typ} {q}=0;"]
            elif d==1:
                lines += [f"    const {typ} {q}=x;"]
            elif d&(d-1)==0:
                lines += [f"    const {typ} {q}=x>>{d.bit_length()-1};"]
            else:
                m=2**w//d
                hi=f"({typ})(((uint64_t)x*{c(m)})>>32)" if w==32 else f"{name}_hi64(x,{c(m)})"
                lines += [f"    const {typ} t{i}={hi};",
                          f"    const {typ} {q}=t{i}+({typ})(x-t{i}*{c(d)}>={c(d)});"]
        for i,r in enumerate(g):
            # For full-width radix the next quotient is zero, so multiplication by 0 is exact.
            lines += [f"    out[{i}u*stride]=q{i}-q{i+1}*{c(r%(2**w))};"]
        lines += ["}",f"static inline int {pre}_decode({typ} x, {typ} *out) {{",
                  "    if (!out) return 2;"]
        if p<2**w:
            lines += [f"    if (x>{c(p-1)}) return 2;"]
        lines += [f"    {pre}_unchecked(x,out,1);", "    return 0;", "}"]
        if w==32:
            # One schema constant per instruction; no lookup table.
            lines += ["#if defined(__AVX2__)",
                      f"static inline __m256i {pre}_vdiv(__m256i x,uint32_t d,uint32_t m) {{",
                      "    __m256i a=_mm256_set1_epi32((int)m), b=_mm256_set1_epi32((int)d);",
                      "    __m256i ev=_mm256_mul_epu32(x,a);",
                      "    __m256i od=_mm256_mul_epu32(_mm256_srli_epi64(x,32),a);",
                      "    __m256i q=_mm256_or_si256(_mm256_srli_epi64(ev,32),_mm256_and_si256(od,_mm256_set1_epi64x(-4294967296LL)));",
                      "    __m256i r=_mm256_sub_epi32(x,_mm256_mullo_epi32(q,b));",
                      "    __m256i sign=_mm256_set1_epi32(INT32_MIN);",
                      "    __m256i ge=_mm256_cmpgt_epi32(_mm256_xor_si256(r,sign),_mm256_xor_si256(_mm256_set1_epi32((int)(d-1)),sign));",
                      "    return _mm256_sub_epi32(q,ge);", "}",
                      f"static inline void {pre}_vec(const uint32_t *x,uint32_t *out,size_t stride) {{",
                      "    __m256i v=_mm256_loadu_si256((const __m256i *)(const void *)x);"]
            for i,d in enumerate(prefixes):
                if i==len(g) or d>=p: expr="_mm256_setzero_si256()"
                elif d==1: expr="v"
                elif d&(d-1)==0: expr=f"_mm256_srli_epi32(v,{d.bit_length()-1})"
                else: expr=f"{pre}_vdiv(v,{c(d)},{c(2**32//d)})"
                lines += [f"    __m256i q{i}={expr};"]
            if p==1: lines += ["    (void)v;"]
            for i,r in enumerate(g):
                lines += [f"    _mm256_storeu_si256((__m256i *)(void *)(out+{i}u*stride),_mm256_sub_epi32(q{i},_mm256_mullo_epi32(q{i+1},_mm256_set1_epi32((int){c(r%2**32)}))));"]
            lines += ["}", "#elif defined(__ARM_NEON) || defined(__ARM_NEON__)",
                      f"static inline uint32x4_t {pre}_vdiv(uint32x4_t x,uint32_t d,uint32_t m) {{",
                      "    uint32x4_t q=vcombine_u32(vshrn_n_u64(vmull_n_u32(vget_low_u32(x),m),32),vshrn_n_u64(vmull_n_u32(vget_high_u32(x),m),32));",
                      "    uint32x4_t r=vsubq_u32(x,vmulq_n_u32(q,d));",
                      "    return vsubq_u32(q,vcgeq_u32(r,vdupq_n_u32(d)));", "}",
                      f"static inline void {pre}_vec(const uint32_t *x,uint32_t *out,size_t stride) {{",
                      "    uint32x4_t v=vld1q_u32(x);"]
            for i,d in enumerate(prefixes):
                if i==len(g) or d>=p: expr="vdupq_n_u32(0)"
                elif d==1: expr="v"
                elif d&(d-1)==0: expr=f"vshrq_n_u32(v,{d.bit_length()-1})"
                else: expr=f"{pre}_vdiv(v,{c(d)},{c(2**32//d)})"
                lines += [f"    uint32x4_t q{i}={expr};"]
            if p==1: lines += ["    (void)v;"]
            for i,r in enumerate(g):
                lines += [f"    vst1q_u32(out+{i}u*stride,vsubq_u32(q{i},vmulq_n_u32(q{i+1},{c(r%2**32)})));"]
            lines += ["}", "#endif"]
        lines += [f"static inline int {pre}_decode_batch(const {typ} *x,size_t n,{typ} *out,size_t capacity) {{",
                  f"    if (n>SIZE_MAX/{len(g)}u || capacity<n*{len(g)}u) return 3;",
                  "    if (n && (!x || !out)) return 2;"]
        if p<2**w:
            lines += [f"    for (size_t i=0;i<n;++i) if(x[i]>{c(p-1)}) return 2;"]
        lines += ["    size_t i=0;"]
        if w==32:
            lines += ["#if defined(__AVX2__)",f"    for (;n-i>=8;i+=8) {pre}_vec(x+i,out+i,n);",
                      "#elif defined(__ARM_NEON) || defined(__ARM_NEON__)",f"    for (;n-i>=4;i+=4) {pre}_vec(x+i,out+i,n);","#endif"]
        lines += [f"    for (;i<n;++i) {pre}_unchecked(x[i],out+i,n);","    return 0;","}"]
    return "\n".join(lines+["#endif",""])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("schema",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--word",type=int,choices=(32,64),default=32)
    parser.add_argument("--name",default="nice_schema")
    a=parser.parse_args()
    a.output.write_text(generate(json.loads(a.schema.read_text()),a.word,a.name),encoding="utf-8")


if __name__=="__main__":
    main()
