#!/usr/bin/env python3
"""Offline C99 schema compiler for known finite Cartesian-product domains.

Outputs a self-contained header. No runtime generator, heap or schema tags.
Contiguous buckets minimize exact bit count for a fixed word cap and field order.
"""
import argparse
import json
import math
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




def quotient_magic(d, w, max_rank):
    """Choose exact correction-free ceil multiplier when possible.

    With B=2**w and m=ceil(B/d), the approximate quotient never
    underestimates. On each quotient interval the error grows with x;
    at complete interval ends it grows with the quotient because d*m>=B.
    Therefore checking the last complete interval and the final endpoint
    is necessary and sufficient on the entire range [0,max_rank].
    """
    assert 1 < d < 2**w and d <= max_rank < 2**w
    b = 2**w
    m = (b+d-1)//d
    q = max_rank//d
    endpoints = [max_rank, q*d-1]
    if all((x*m)//b == x//d for x in endpoints):
        return m, False
    return b//d, True



def factor_tree(radices):
    """Exact optimizer within contiguous binary split trees.

    Cost lexicographically minimizes wide non-power-of-two divisions,
    all non-power-of-two divisions, then split dependency depth. A child
    whose cardinality is one can be erased. This is a structural cost
    model, not a proof of minimum machine cycles.
    """
    if not radices or any(type(r) is not int or r<1 for r in radices) or math.prod(radices)>2**64:
        raise ValueError("nonempty bounded bucket required")
    n=len(radices)
    dp={}
    for i,r in enumerate(radices):
        dp[i,i+1]=((0,0,0),i)
    for length in range(2,n+1):
        for i in range(n-length+1):
            j=i+length
            p=math.prod(radices[i:j])
            candidates=[]
            for k in range(i+1,j):
                a=math.prod(radices[i:k]); b=p//a
                lc,l=dp[i,k]; rc,r=dp[k,j]
                split=int(a>1 and b>1)
                div=int(bool(split and a&(a-1)))
                cost=(lc[0]+rc[0]+int(div and p>2**32),
                      lc[1]+rc[1]+div,
                      max(lc[2],rc[2])+split)
                candidates.append((cost,k,l,r))
            cost,k,l,r=min(candidates,key=lambda x:(x[0],x[1]))
            dp[i,j]=(cost,(k,l,r))
    return dp[0,n]


def emit_tree(pre,g,typ):
    cost,tree=factor_tree(g)
    lines=[f"#define {pre.upper()}_TREE_WIDE {cost[0]}u",
           f"#define {pre.upper()}_TREE_DIV {cost[1]}u",
           f"#define {pre.upper()}_TREE_DEPTH {cost[2]}u",
           f"static inline void {pre}_tree_unchecked({typ} x,{typ} *out,size_t stride) {{"]
    def walk(i,j,t,x):
        p=math.prod(g[i:j])
        if p==1:
            for k in range(i,j):
                lines.append(f"    out[{k}u*stride]=0;")
            return
        if j==i+1:
            lines.append(f"    out[{i}u*stride]=({typ}){x};")
            return
        k,l,r=t
        a=math.prod(g[i:k]); b=p//a
        if a==1:
            walk(i,k,l,"0"); walk(k,j,r,x)
            return
        if b==1:
            walk(i,k,l,x); walk(k,j,r,"0")
            return
        w=32 if p<=2**32 else 64
        lt="uint32_t" if a<=2**32 else "uint64_t"
        rt="uint32_t" if b<=2**32 else "uint64_t"
        wt=f"uint{w}_t"
        q=f"q_{i}_{j}"; lo=f"lo_{i}_{j}"; hi=f"hi_{i}_{j}"
        expr=f"(({wt}){x}>>{a.bit_length()-1})" if not a&(a-1) else f"(({wt}){x}/UINT{w}_C({a}))"
        lines.extend([f"    const {wt} {q}={expr};",
                      f"    const {lt} {lo}=({lt})(({wt}){x}-{q}*UINT{w}_C({a}));",
                      f"    const {rt} {hi}=({rt}){q};"])
        walk(i,k,l,lo); walk(k,j,r,hi)
    if math.prod(g)==1:
        lines.append("    (void)x;")
    walk(0,len(g),tree,"x")
    lines += ["}",f"static inline int {pre}_decode_batch_tree(const {typ} *x,size_t n,{typ} *out,size_t capacity) {{",
              f"    if(n>SIZE_MAX/sizeof({typ})/{len(g)}u || capacity<n*{len(g)}u) return 3;",
              "    if(n && (!x || !out)) return 2;"]
    p=math.prod(g); w=32 if p<=2**32 else 64
    if p<2**w:
        lines.append(f"    for(size_t i=0;i<n;++i) if(x[i]>UINT{w}_C({p-1})) return 2;")
    lines += [f"    for(size_t i=0;i<n;++i) {pre}_tree_unchecked(x[i],out+i,n);","    return 0;","}"]
    return lines



def emit_vector_tree(pre,g,typ):
    """Two wide vectors become one narrow vector at each proven width boundary."""
    p=math.prod(g)
    root=32 if p<=2**32 else 64
    _,tree=factor_tree(g)
    lines=[]
    for avx in (True,False):
        lines += ["#if defined(__AVX2__)" if avx else
                  "#elif defined(__aarch64__) && (defined(__ARM_NEON) || defined(__ARM_NEON__))"]
        vt=lambda w: "__m256i" if avx else f"uint{w}x{128//w}_t"
        c=lambda w,x:f"UINT{w}_C({x})"
        lanes=8 if avx else 4
        def splat(w,x):
            return (f"_mm256_set1_epi{w}"+("x" if w==64 else "")+f"(({ 'long long' if w==64 else 'int'}){c(w,x)})") if avx else f"vdupq_n_u{w}({c(w,x)})"
        def sub(w,a,b):
            return f"_mm256_sub_epi{w}({a},{b})" if avx else f"vsubq_u{w}({a},{b})"
        def mul(w,a,b):
            if w==64: return f"{pre}_lo({a},{splat(w,b)})"
            return f"_mm256_mullo_epi32({a},{splat(w,b)})" if avx else f"vmulq_n_u32({a},{c(w,b)})"
        # For a 64-bit bucket the direct vector code already defines high/low
        # 64-bit multiplication. Supply its missing 32-bit equivalents here.
        if root==64:
            if avx:
                lines += [f"static inline __m256i {pre}_tree_hi32(__m256i x,uint32_t m) {{",
                          "    __m256i a=_mm256_set1_epi32((int)m);",
                          "    __m256i e=_mm256_mul_epu32(x,a),o=_mm256_mul_epu32(_mm256_srli_epi64(x,32),a);",
                          "    return _mm256_or_si256(_mm256_srli_epi64(e,32),_mm256_and_si256(o,_mm256_set1_epi64x(-4294967296LL)));","}",
                          f"static inline __m256i {pre}_tree_div32(__m256i x,uint32_t d,uint32_t m) {{",
                          f"    __m256i q={pre}_tree_hi32(x,m),r=_mm256_sub_epi32(x,_mm256_mullo_epi32(q,_mm256_set1_epi32((int)d)));",
                          "    __m256i sign=_mm256_set1_epi32(INT32_MIN);",
                          "    __m256i ge=_mm256_cmpgt_epi32(_mm256_xor_si256(r,sign),_mm256_xor_si256(_mm256_set1_epi32((int)(d-1)),sign));",
                          "    return _mm256_sub_epi32(q,ge);","}",
                          f"static inline __m256i {pre}_narrow(__m256i a,__m256i b) {{",
                          "    const __m256i idx=_mm256_setr_epi32(0,2,4,6,0,2,4,6);",
                          "    return _mm256_inserti128_si256(_mm256_castsi128_si256(_mm256_castsi256_si128(_mm256_permutevar8x32_epi32(a,idx))),_mm256_castsi256_si128(_mm256_permutevar8x32_epi32(b,idx)),1);","}"]
            else:
                lines += [f"static inline uint32x4_t {pre}_tree_hi32(uint32x4_t x,uint32_t m) {{",
                          "    return vcombine_u32(vshrn_n_u64(vmull_n_u32(vget_low_u32(x),m),32),vshrn_n_u64(vmull_n_u32(vget_high_u32(x),m),32));","}",
                          f"static inline uint32x4_t {pre}_tree_div32(uint32x4_t x,uint32_t d,uint32_t m) {{",
                          f"    uint32x4_t q={pre}_tree_hi32(x,m),r=vsubq_u32(x,vmulq_n_u32(q,d));",
                          "    return vsubq_u32(q,vcgeq_u32(r,vdupq_n_u32(d)));","}"]
        def quotient(w,x,d,bound):
            if not d&(d-1):
                return f"_mm256_srli_epi{w}({x},{d.bit_length()-1})" if avx else f"vshrq_n_u{w}({x},{d.bit_length()-1})"
            m,correct=quotient_magic(d,w,bound)
            if w==64:
                return f"{pre}_div64({x},{c(w,d)},{c(w,m)})" if correct else f"{pre}_hi({x},{splat(w,m)})"
            hi=f"{pre}_tree_hi32" if root==64 else f"{pre}_hi32"
            div=f"{pre}_tree_div32" if root==64 else f"{pre}_vdiv"
            return f"{div}({x},{c(w,d)},{c(w,m)})" if correct else f"{hi}({x},{c(w,m)})"
        lines += [f"static inline void {pre}_tree_vec(const {typ} *x,{typ} *out,size_t stride) {{"]
        def load(w,ptr):
            return f"_mm256_loadu_si256((const __m256i *)(const void *)({ptr}))" if avx else f"vld1q_u{w}({ptr})"
        def store(w,ptr,expr):
            return f"    _mm256_storeu_si256((__m256i *)(void *)({ptr}),{expr});" if avx else f"    vst1q_u{w}({ptr},{expr});"
        rootvars=["v0"] if root==32 else ["v0","v1"]
        for z,v in enumerate(rootvars):
            lines.append(f"    {vt(root)} {v}={load(root,'x' if z==0 else f'x+{lanes//2}')};")
        if p==1:
            lines.append("    (void)v0;")
        def output(i,w,vs):
            ptr=f"out+{i}u*stride"
            if root==32:
                lines.append(store(32,ptr,vs[0]))
            elif w==64:
                for z,v in enumerate(vs):
                    lines.append(store(64,ptr+f"+{z*lanes//2}",v))
            else:
                v=vs[0]
                low=f"_mm256_cvtepu32_epi64(_mm256_castsi256_si128({v}))" if avx else f"vmovl_u32(vget_low_u32({v}))"
                high=f"_mm256_cvtepu32_epi64(_mm256_extracti128_si256({v},1))" if avx else f"vmovl_u32(vget_high_u32({v}))"
                lines.extend([store(64,ptr,low),store(64,ptr+f"+{lanes//2}",high)])
        def walk(i,j,t,w,vs):
            prod=math.prod(g[i:j])
            if prod==1:
                for k in range(i,j):
                    output(k,32,[splat(32,0)])
                return
            if w==64 and prod<=2**32:
                v=f"n_{i}_{j}"
                expr=f"{pre}_narrow({vs[0]},{vs[1]})" if avx else f"vcombine_u32(vmovn_u64({vs[0]}),vmovn_u64({vs[1]}))"
                lines.append(f"    {vt(32)} {v}={expr};")
                w,vs=32,[v]
            if j==i+1:
                output(i,w,vs)
                return
            k,l,r=t
            a=math.prod(g[i:k]); b=prod//a
            if a==1:
                walk(i,k,l,w,vs);walk(k,j,r,w,vs);return
            if b==1:
                walk(i,k,l,w,vs);walk(k,j,r,w,vs);return
            lows=[]; highs=[]
            for z,v in enumerate(vs):
                q=f"tq_{i}_{j}_{z}"; lo=f"tl_{i}_{j}_{z}"
                lines.extend([f"    {vt(w)} {q}={quotient(w,v,a,prod-1)};",
                              f"    {vt(w)} {lo}={sub(w,v,mul(w,q,a))};"])
                lows.append(lo);highs.append(q)
            walk(i,k,l,w,lows);walk(k,j,r,w,highs)
        walk(0,len(g),tree,root,rootvars)
        lines.append("}")
    lines += ["#endif",
              f"static inline int {pre}_decode_batch_tree_simd(const {typ} *x,size_t n,{typ} *out,size_t capacity) {{",
              f"    if(n>SIZE_MAX/sizeof({typ})/{len(g)}u || capacity<n*{len(g)}u) return 3;",
              "    if(n && (!x || !out)) return 2;"]
    if p<2**root:
        lines.append(f"    for(size_t i=0;i<n;++i) if(x[i]>UINT{root}_C({p-1})) return 2;")
    lines += ["    size_t i=0;","#if defined(__AVX2__)",
              f"    for(;n-i>=8;i+=8) {pre}_tree_vec(x+i,out+i,n);",
              "#elif defined(__aarch64__) && (defined(__ARM_NEON) || defined(__ARM_NEON__))",
              f"    for(;n-i>=4;i+=4) {pre}_tree_vec(x+i,out+i,n);","#endif",
              f"    for(;i<n;++i) {pre}_tree_unchecked(x[i],out+i,n);",
              "    return 0;","}"]
    return lines


def dense_api(name, groups, bits):
    """Fixed schema, record-major packed LSB-first ranks; no frame header."""
    nfields = sum(map(len, groups))
    lines = [f"#define {name.upper()}_FIELDS {nfields}u",
             f"static inline int {name}_size(size_t n,size_t *bytes) {{",
             "    if (!bytes) return 2;"]
    if bits:
        lines += [f"    if(n>SIZE_MAX/{bits}u) return 3;",
                  f"    size_t b=n*{bits}u;",
                  "    *bytes=b/8+(b%8!=0);"]
    else:
        lines += ["    (void)n; *bytes=0;"]
    lines += ["    return 0;", "}"]
    if bits:
        lines += [
            f"static inline void {name}_put(uint8_t *dst,size_t pos,unsigned w,uint64_t x) {{",
            "    while(w) { unsigned sh=(unsigned)(pos%8),k=8-sh;",
            "        if(k>w) k=w;",
            "        unsigned m=(1u<<k)-1u;",
            "        dst[pos/8]=(uint8_t)(dst[pos/8]|(((unsigned)x&m)<<sh));",
            "        x>>=k; pos+=k; w-=k;",
            "    }", "}",
            f"static inline uint64_t {name}_get(const uint8_t *src,size_t pos,unsigned w) {{",
            "    if(!w) return 0;",
            "    size_t i=pos/8;",
            "    unsigned sh=(unsigned)(pos%8),count=(sh+w+7)/8;",
            "    uint64_t x=0;",
            "    for(unsigned j=0;j<count && j<8;++j) x|=(uint64_t)src[i+j]<<(8*j);",
            "    x>>=sh;",
            "    if(count==9) x|=(uint64_t)src[i+8]<<(64-sh);",
            "    return w==64 ? x : x&((UINT64_C(1)<<w)-1);", "}"]
    lines += [f"static inline int {name}_pack(const uint64_t *v,size_t n,size_t elements,uint8_t *dst,size_t capacity,size_t *written) {{",
              "    size_t bytes=0;",
              "    if(!written) return 2;",
              f"    int status={name}_size(n,&bytes);",
              "    if(status) return status;",
              "    if(capacity<bytes) return 3;",
              "    if(bytes && !dst) return 2;"]
    if nfields:
        lines += [f"    if(n>SIZE_MAX/sizeof(uint64_t)/{nfields}u || elements<n*{nfields}u) return 3;",
                  "    if(n && !v) return 2;"]
        if any(r<2**64 for g in groups for r in g):
            lines += ["    for(size_t row=0;row<n;++row) {"]
        for i,r in enumerate(r for g in groups for r in g):
            if r < 2**64:
                lines += [f"        if(v[row*{nfields}u+{i}u]>=UINT64_C({r})) return 2;"]
        if any(r<2**64 for g in groups for r in g):
            lines += ["    }"]
    else:
        lines += ["    (void)v; (void)elements;"]
    if bits:
        lines += ["    for(size_t j=0;j<bytes;++j) dst[j]=0;",
                  "    for(size_t row=0;row<n;++row) {"]
        offset=field=0
        for g in groups:
            p=math.prod(g); w=(p-1).bit_length()
            prefix=1; terms=[]
            for j,r in enumerate(g):
                if r>1:
                    terms.append(f"v[row*{nfields}u+{field+j}u]*UINT64_C({prefix})")
                prefix*=r
            if w:
                lines += [f"        {name}_put(dst,row*{bits}u+{offset}u,{w}u,"+"+".join(terms)+");"]
            offset+=w;field+=len(g)
        lines += ["    }"]
    lines += ["    *written=bytes; return 0;", "}",
              f"static inline int {name}_unpack(const uint8_t *src,size_t len,size_t n,uint64_t *out,size_t elements) {{",
              "    size_t bytes=0;",
              f"    int status={name}_size(n,&bytes);",
              "    if(status) return status;",
              "    if(len!=bytes || (bytes && !src)) return 2;"]
    if nfields:
        lines += [f"    if(n>SIZE_MAX/sizeof(uint64_t)/{nfields}u || elements<n*{nfields}u) return 3;",
                  "    if(n && !out) return 2;"]
    else:
        lines += ["    (void)out; (void)elements;"]
    if bits:
        lines += [f"    unsigned tail=(unsigned)((n*{bits}u)%8);",
                  "    if(tail && (src[bytes-1]>>tail)) return 2;"]
        offset=0
        for g in groups:
            p=math.prod(g); w=(p-1).bit_length()
            if w and p!=2**w:
                lines += [f"    for(size_t row=0;row<n;++row) if({name}_get(src,row*{bits}u+{offset}u,{w}u)>UINT64_C({p-1})) return 2;"]
            offset+=w

    # Share the validation prefix so every profile rejects the same wire.
    # SIMD tiles preserve the public row-major uint64_t layout; no full
    # intermediate rank array. Width-specific temporary arrays are bounded.
    validate_start=next(i for i,line in enumerate(lines) if line.startswith(f"static inline int {name}_unpack("))
    validate_end=len(lines)
    if nfields:
        lines += ["    for(size_t row=0;row<n;++row) {"]
        offset=field=0
        for k,g in enumerate(groups):
            p=math.prod(g); w=(p-1).bit_length()
            typ="uint32_t" if p<=2**32 else "uint64_t"
            if w:
                lines += ["        {",f"            {typ} digits[{len(g)}];",
                          f"            {name}_b{k}_unchecked(({typ}){name}_get(src,row*{bits}u+{offset}u,{w}u),digits,1);",
                          f"            for(unsigned j=0;j<{len(g)}u;++j) out[row*{nfields}u+{field}u+j]=digits[j];","        }"]
            else:
                lines += [f"        for(unsigned j=0;j<{len(g)}u;++j) out[row*{nfields}u+{field}u+j]=0;"]
            offset+=w;field+=len(g)
        lines += ["    }"]
    lines += ["    return 0;", "}"]
    # Separate scalar tree profile and SIMD fusion. Retain the old API.
    scalar=lines[validate_start:]
    lines += [line.replace(f"{name}_unpack(",f"{name}_unpack_tree(").replace("_unchecked(","_tree_unchecked(") for line in scalar]
    lines += [line.replace(f"{name}_unpack(",f"{name}_unpack_simd(") for line in lines[validate_start:validate_end]]
    if nfields:
        lines += ["    size_t row=0;",
                  "#if defined(__AVX2__) || (defined(__aarch64__) && (defined(__ARM_NEON) || defined(__ARM_NEON__)))",
                  "#if defined(__AVX2__)", "#define NIRON_NICE_TILE 8u",
                  "#else", "#define NIRON_NICE_TILE 4u", "#endif",
                  "    for(;n-row>=NIRON_NICE_TILE;row+=NIRON_NICE_TILE) {"]
        offset=field=0
        for k,g in enumerate(groups):
            p=math.prod(g); w=(p-1).bit_length()
            typ="uint32_t" if p<=2**32 else "uint64_t"
            if w:
                lines += ["        {",
                          f"            {typ} ranks[NIRON_NICE_TILE],digits[NIRON_NICE_TILE*{len(g)}u];",
                          f"            for(unsigned j=0;j<NIRON_NICE_TILE;++j) ranks[j]=({typ}){name}_get(src,(row+j)*{bits}u+{offset}u,{w}u);",
                          f"            {name}_b{k}_tree_vec(ranks,digits,NIRON_NICE_TILE);",
                          f"            for(unsigned j=0;j<NIRON_NICE_TILE;++j) for(unsigned f=0;f<{len(g)}u;++f) out[(row+j)*{nfields}u+{field}u+f]=digits[f*NIRON_NICE_TILE+j];",
                          "        }"]
            else:
                lines += [f"        for(unsigned j=0;j<NIRON_NICE_TILE;++j) for(unsigned f=0;f<{len(g)}u;++f) out[(row+j)*{nfields}u+{field}u+f]=0;"]
            offset+=w;field+=len(g)
        lines += ["    }", "#undef NIRON_NICE_TILE", "#endif",
                  "    for(;row<n;++row) {"]
        offset=field=0
        for k,g in enumerate(groups):
            p=math.prod(g); w=(p-1).bit_length()
            typ="uint32_t" if p<=2**32 else "uint64_t"
            if w:
                lines += ["        {",f"            {typ} digits[{len(g)}];",
                          f"            {name}_b{k}_tree_unchecked(({typ}){name}_get(src,row*{bits}u+{offset}u,{w}u),digits,1);",
                          f"            for(unsigned j=0;j<{len(g)}u;++j) out[row*{nfields}u+{field}u+j]=digits[j];","        }"]
            else:
                lines += [f"        for(unsigned j=0;j<{len(g)}u;++j) out[row*{nfields}u+{field}u+j]=0;"]
            offset+=w;field+=len(g)
        lines += ["    }"]
    return lines+["    return 0;", "}"]



def vector64(name, pre, prefixes, g, p):
    lines = ["#if defined(__AVX2__)",
             f"static inline __m256i {pre}_lo(__m256i a,__m256i b) {{",
             "    __m256i cross=_mm256_add_epi64(_mm256_mul_epu32(a,_mm256_srli_epi64(b,32)),_mm256_mul_epu32(_mm256_srli_epi64(a,32),b));",
             "    return _mm256_add_epi64(_mm256_mul_epu32(a,b),_mm256_slli_epi64(cross,32));", "}",
             f"static inline __m256i {pre}_hi(__m256i a,__m256i b) {{",
             "    const __m256i mask=_mm256_set1_epi64x(4294967295LL);",
             "    __m256i ah=_mm256_srli_epi64(a,32),bh=_mm256_srli_epi64(b,32);",
             "    __m256i t=_mm256_add_epi64(_mm256_mul_epu32(ah,b),_mm256_srli_epi64(_mm256_mul_epu32(a,b),32));",
             "    __m256i u=_mm256_add_epi64(_mm256_and_si256(t,mask),_mm256_mul_epu32(a,bh));",
             "    return _mm256_add_epi64(_mm256_mul_epu32(ah,bh),_mm256_add_epi64(_mm256_srli_epi64(t,32),_mm256_srli_epi64(u,32)));", "}",
             f"static inline __m256i {pre}_div64(__m256i x,uint64_t d,uint64_t m) {{",
             f"    __m256i b=_mm256_set1_epi64x((long long)d),q={pre}_hi(x,_mm256_set1_epi64x((long long)m));",
             f"    __m256i r=_mm256_sub_epi64(x,{pre}_lo(q,b));",
             "    __m256i sign=_mm256_set1_epi64x(INT64_MIN);",
             "    __m256i ge=_mm256_cmpgt_epi64(_mm256_xor_si256(r,sign),_mm256_xor_si256(_mm256_set1_epi64x((long long)(d-1)),sign));",
             "    return _mm256_sub_epi64(q,ge);","}",
             f"static inline void {pre}_vec(const uint64_t *x,uint64_t *out,size_t stride) {{",
             "    __m256i v=_mm256_loadu_si256((const __m256i *)(const void *)x);"]
    for i,d in enumerate(prefixes):
        if i==len(g) or d>=p: expr="_mm256_setzero_si256()"
        elif d==1: expr="v"
        elif d&(d-1)==0: expr=f"_mm256_srli_epi64(v,{d.bit_length()-1})"
        else:
            m,correct=quotient_magic(d,64,p-1)
            expr=f"{pre}_div64(v,UINT64_C({d}),UINT64_C({m}))" if correct else f"{pre}_hi(v,_mm256_set1_epi64x((long long)UINT64_C({m})))"
        lines += [f"    __m256i q{i}={expr};"]
    for i,r in enumerate(g):
        lines += [f"    _mm256_storeu_si256((__m256i *)(void *)(out+{i}u*stride),_mm256_sub_epi64(q{i},{pre}_lo(q{i+1},_mm256_set1_epi64x((long long)UINT64_C({r%2**64})))));"]
    lines += ["}", "#elif defined(__aarch64__) && (defined(__ARM_NEON) || defined(__ARM_NEON__))",
              f"static inline uint64x2_t {pre}_lo(uint64x2_t a,uint64x2_t b) {{",
              "    uint32x2_t al=vmovn_u64(a),bl=vmovn_u64(b),ah=vshrn_n_u64(a,32),bh=vshrn_n_u64(b,32);",
              "    return vaddq_u64(vmull_u32(al,bl),vshlq_n_u64(vaddq_u64(vmull_u32(ah,bl),vmull_u32(al,bh)),32));","}",
              f"static inline uint64x2_t {pre}_hi(uint64x2_t a,uint64x2_t b) {{",
              "    uint32x2_t al=vmovn_u64(a),bl=vmovn_u64(b),ah=vshrn_n_u64(a,32),bh=vshrn_n_u64(b,32);",
              "    uint64x2_t t=vaddq_u64(vmull_u32(ah,bl),vshrq_n_u64(vmull_u32(al,bl),32));",
              "    uint64x2_t u=vaddq_u64(vandq_u64(t,vdupq_n_u64(UINT64_C(0xffffffff))),vmull_u32(al,bh));",
              "    return vaddq_u64(vmull_u32(ah,bh),vaddq_u64(vshrq_n_u64(t,32),vshrq_n_u64(u,32)));","}",
              f"static inline uint64x2_t {pre}_div64(uint64x2_t x,uint64_t d,uint64_t m) {{",
              f"    uint64x2_t b=vdupq_n_u64(d),q={pre}_hi(x,vdupq_n_u64(m));",
              f"    uint64x2_t r=vsubq_u64(x,{pre}_lo(q,b));",
              "    return vsubq_u64(q,vcgeq_u64(r,b));","}",
              f"static inline void {pre}_vec(const uint64_t *x,uint64_t *out,size_t stride) {{",
              "    uint64x2_t v=vld1q_u64(x);"]
    for i,d in enumerate(prefixes):
        if i==len(g) or d>=p: expr="vdupq_n_u64(0)"
        elif d==1: expr="v"
        elif d&(d-1)==0: expr=f"vshrq_n_u64(v,{d.bit_length()-1})"
        else:
            m,correct=quotient_magic(d,64,p-1)
            expr=f"{pre}_div64(v,UINT64_C({d}),UINT64_C({m}))" if correct else f"{pre}_hi(v,vdupq_n_u64(UINT64_C({m})))"
        lines += [f"    uint64x2_t q{i}={expr};"]
    for i,r in enumerate(g):
        lines += [f"    vst1q_u64(out+{i}u*stride,vsubq_u64(q{i},{pre}_lo(q{i+1},vdupq_n_u64(UINT64_C({r%2**64})))));"]
    return lines+["}","#endif"]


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
                m,correct=quotient_magic(d,w,p-1)
                hi=f"({typ})(((uint64_t)x*{c(m)})>>32)" if w==32 else f"{name}_hi64(x,{c(m)})"
                if correct:
                    lines += [f"    const {typ} t{i}={hi};",
                              f"    const {typ} {q}=t{i}+({typ})(x-t{i}*{c(d)}>={c(d)});"]
                else:
                    lines += [f"    const {typ} {q}={hi};"]
        for i,r in enumerate(g):
            # For full-width radix the next quotient is zero, so multiplication by 0 is exact.
            lines += [f"    out[{i}u*stride]=q{i}-q{i+1}*{c(r%(2**w))};"]
        lines += ["}",f"static inline int {pre}_decode({typ} x, {typ} *out) {{",
                  "    if (!out) return 2;"]
        if p<2**w:
            lines += [f"    if (x>{c(p-1)}) return 2;"]
        lines += [f"    {pre}_unchecked(x,out,1);", "    return 0;", "}"]
        lines += emit_tree(pre,g,typ)
        if w==32:
            # One schema constant per instruction; no lookup table.
            lines += ["#if defined(__AVX2__)",
                      f"static inline __m256i {pre}_hi32(__m256i x,uint32_t m) {{",
                      "    __m256i a=_mm256_set1_epi32((int)m);",
                      "    __m256i ev=_mm256_mul_epu32(x,a);",
                      "    __m256i od=_mm256_mul_epu32(_mm256_srli_epi64(x,32),a);",
                      "    return _mm256_or_si256(_mm256_srli_epi64(ev,32),_mm256_and_si256(od,_mm256_set1_epi64x(-4294967296LL)));", "}",
                      f"static inline __m256i {pre}_vdiv(__m256i x,uint32_t d,uint32_t m) {{",
                      f"    __m256i q={pre}_hi32(x,m),b=_mm256_set1_epi32((int)d);",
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
                else:
                    m,correct=quotient_magic(d,32,p-1)
                    expr=f"{pre}_vdiv(v,{c(d)},{c(m)})" if correct else f"{pre}_hi32(v,{c(m)})"
                lines += [f"    __m256i q{i}={expr};"]
            if p==1: lines += ["    (void)v;"]
            for i,r in enumerate(g):
                lines += [f"    _mm256_storeu_si256((__m256i *)(void *)(out+{i}u*stride),_mm256_sub_epi32(q{i},_mm256_mullo_epi32(q{i+1},_mm256_set1_epi32((int){c(r%2**32)}))));"]
            lines += ["}", "#elif defined(__ARM_NEON) || defined(__ARM_NEON__)",
                      f"static inline uint32x4_t {pre}_hi32(uint32x4_t x,uint32_t m) {{",
                      "    return vcombine_u32(vshrn_n_u64(vmull_n_u32(vget_low_u32(x),m),32),vshrn_n_u64(vmull_n_u32(vget_high_u32(x),m),32));", "}",
                      f"static inline uint32x4_t {pre}_vdiv(uint32x4_t x,uint32_t d,uint32_t m) {{",
                      f"    uint32x4_t q={pre}_hi32(x,m);",
                      "    uint32x4_t r=vsubq_u32(x,vmulq_n_u32(q,d));",
                      "    return vsubq_u32(q,vcgeq_u32(r,vdupq_n_u32(d)));", "}",
                      f"static inline void {pre}_vec(const uint32_t *x,uint32_t *out,size_t stride) {{",
                      "    uint32x4_t v=vld1q_u32(x);"]
            for i,d in enumerate(prefixes):
                if i==len(g) or d>=p: expr="vdupq_n_u32(0)"
                elif d==1: expr="v"
                elif d&(d-1)==0: expr=f"vshrq_n_u32(v,{d.bit_length()-1})"
                else:
                    m,correct=quotient_magic(d,32,p-1)
                    expr=f"{pre}_vdiv(v,{c(d)},{c(m)})" if correct else f"{pre}_hi32(v,{c(m)})"
                lines += [f"    uint32x4_t q{i}={expr};"]
            if p==1: lines += ["    (void)v;"]
            for i,r in enumerate(g):
                lines += [f"    vst1q_u32(out+{i}u*stride,vsubq_u32(q{i},vmulq_n_u32(q{i+1},{c(r%2**32)})));"]
            lines += ["}", "#endif"]
        else:
            lines += vector64(name, pre, prefixes, g, p)
        lines += emit_vector_tree(pre,g,typ)
        lines += [f"static inline int {pre}_decode_batch(const {typ} *x,size_t n,{typ} *out,size_t capacity) {{",
                  f"    if (n>SIZE_MAX/sizeof({typ})/{len(g)}u || capacity<n*{len(g)}u) return 3;",
                  "    if (n && (!x || !out)) return 2;"]
        if p<2**w:
            lines += [f"    for (size_t i=0;i<n;++i) if(x[i]>{c(p-1)}) return 2;"]
        lines += ["    size_t i=0;"]
        if w==32:
            lines += ["#if defined(__AVX2__)",f"    for (;n-i>=8;i+=8) {pre}_vec(x+i,out+i,n);",
                      "#elif defined(__ARM_NEON) || defined(__ARM_NEON__)",f"    for (;n-i>=4;i+=4) {pre}_vec(x+i,out+i,n);","#endif"]
        else:
            lines += ["#if defined(__AVX2__)",f"    for (;n-i>=4;i+=4) {pre}_vec(x+i,out+i,n);",
                      "#elif defined(__aarch64__) && (defined(__ARM_NEON) || defined(__ARM_NEON__))",f"    for (;n-i>=2;i+=2) {pre}_vec(x+i,out+i,n);","#endif"]
        lines += [f"    for (;i<n;++i) {pre}_unchecked(x[i],out+i,n);","    return 0;","}"]
    lines += dense_api(name, groups, bits)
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
