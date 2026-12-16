#!/usr/bin/env python3
"""Experimental bounded adaptive schema header, separate from dense wire/A0/A2."""
import argparse
import json
import math
import re
from pathlib import Path
from schema import generate,partition

TEMPLATE=r'''
#define @FIELDS @NFu
#define @ACTIVE @NAu
#define @BITS @NBu
#define @BLOCK 128u
static const uint64_t @maxval[@FIELDS]={@MAX};
static const unsigned @swidth[@FIELDS]={@WIDTH};
static const unsigned @fieldmap[@ACTIVE]={@MAP};
static const uint16_t @binom[17][17]={@BINOM};
static const uint8_t @bwidth[17][17]={@BWIDTH};

/* Known schema/count. 0=dense global; 1=128-row adaptive blocks.
 * Per-block modes: 0=dense, 1=run length + dense row, 2=sparse masks, 3=conditional support.
 * Inputs and outputs are live, disjoint, and immutable during validation.
 * Exact size is selected before writing. No allocations or guard bytes. */
static inline int @adaptive_bound(size_t n,size_t *bytes){
    size_t b=0;
    if(!bytes)return 2;
    if(n>SIZE_MAX/sizeof(uint64_t)/@FIELDS)return 3;
    int rc=@size(n,&b);
    if(rc)return rc;
    *bytes=b+1;
    return 0;
}
static inline int @same(const uint64_t *a,const uint64_t *b){
    for(unsigned j=0;j<@FIELDS;++j)if(a[j]!=b[j])return 0;
    return 1;
}
static inline size_t @sparse_bits(const uint64_t *v,size_t n){
    size_t bits=0;
    for(size_t i=0;i<n;++i)for(unsigned j=0;j<@FIELDS;++j)
        if(v[i*@FIELDS+j])bits+=@swidth[j];
    return bits;
}

/* Read at most a block-sized bitstream without overflowing len*8.
 * Width zero is legal even at end of input. */
static inline int @take(const uint8_t *src,size_t len,size_t *pos,unsigned w,uint64_t *x){
    size_t i=*pos/8;
    unsigned shift=(unsigned)(*pos%8);
    if(i>len || (i==len && shift) || (w && (size_t)((shift+w+7)/8)>len-i))return 2;
    *x=@get(src,*pos,w);*pos+=w;return 0;
}
/* Peek no further than the declared input; a final truncated-unary
 * count may occupy fewer than g bits. */
static inline int @count(const uint8_t *src,size_t len,size_t *pos,unsigned g,unsigned *k){
    size_t i=*pos/8;
    unsigned shift=(unsigned)(*pos%8);
    if(i>=len)return 2;
    size_t avail=len-i;
    unsigned w=avail>=3?g:(unsigned)(8*avail-shift);
    if(w>g)w=g;
    uint64_t x=@get(src,*pos,w);
    unsigned count=0;
    while(count<w&&(x&1u)){++count;x>>=1;}
    if(count==w&&w<g)return 2;
    *pos+=count<g?count+1:g;*k=count;return 0;
}
static inline size_t @index(size_t t){
    return @INDEX;
}
#if defined(__GNUC__) || defined(__clang__)
#define @CTZ(x) ((unsigned)__builtin_ctzll(x))
#else
#define @CTZ(x) @lowbit(x)
#endif
static inline unsigned @lowbit(uint64_t x){
#if defined(__GNUC__) || defined(__clang__)
    return (unsigned)__builtin_ctzll(x);
#else
    unsigned n=0;while(!(x&1u)){++n;x>>=1;}return n;
#endif
}
/* At most 16 active positions per group. Count is truncated unary;
 * support is colex rank among k-subsets; values remain fixed nonzero ranks. */
static inline size_t @conditional_size(const uint64_t *v,size_t n){
    size_t bits=0,total=n*@ACTIVE;
    for(size_t base=0;base<total;){
        unsigned g=(unsigned)(total-base<16?total-base:16),k=0;
@COUNT_VALUES
        bits+=(k<g?k+1:g)+@bwidth[g][k];
        base+=g;
    }
    return (bits+7)/8;
}
static inline size_t @conditional_write(const uint64_t *v,size_t n,uint8_t *dst){
    size_t pos=0,total=n*@ACTIVE;
    for(size_t base=0;base<total;){
        unsigned g=(unsigned)(total-base<16?total-base:16),k=0,rank=0;
        uint64_t mask=0;
        for(unsigned j=0;j<g;++j){
            size_t t=base+j;
            if(v[@index(t)]){
                ++k;rank+=@binom[j][k];mask|=UINT64_C(1)<<j;
            }
        }
        unsigned cw=k<g?k+1:g,w=@bwidth[g][k];
        @put(dst,pos,cw,(UINT64_C(1)<<k)-1);
        @put(dst,pos+cw,w,rank);
        pos+=cw+w;
        while(mask){
            unsigned j=@lowbit(mask);mask&=mask-1;
            size_t t=base+j;unsigned f=@fieldmap[t%@ACTIVE];
            @put(dst,pos,@swidth[f],v[@index(t)]-1);
            pos+=@swidth[f];
        }
        base+=g;
    }
    return (pos+7)/8;
}
@WINDOW_HELPER
static inline int @read_conditional(const uint8_t *src,size_t len,size_t n,uint64_t *out,size_t *used){
    size_t pos=0,total=n*@ACTIVE;
    if(out)for(size_t i=0;i<n*@FIELDS;++i)out[i]=0;
    for(size_t base=0;base<total;){
        unsigned g=(unsigned)(total-base<16?total-base:16),k=0;
        uint64_t x=0;
@READ_GROUP
        uint64_t mask=0;
        if(k==1)mask=UINT64_C(1)<<x;
        else if(k==g)mask=(UINT64_C(1)<<g)-1;
        else if(k){
            unsigned bound=g;
            for(unsigned j=k;j>1;--j){
                unsigned i=bound-1;
                while(@binom[i][j]>x)--i;
                x-=@binom[i][j];mask|=UINT64_C(1)<<i;bound=i;
            }
            mask|=UINT64_C(1)<<x;
        }
@READ_VALUES
        base+=g;
    }
    size_t bytes=(pos+7)/8;
    if(pos%8&&(src[bytes-1]>>(pos%8)))return 2;
    *used=bytes;return 0;
}

static inline size_t @choice(const uint64_t *v,size_t n,unsigned allowed,unsigned *mode){
    size_t dense=0;
    (void)@size(n,&dense);
    *mode=0;
    if(allowed&2u){
        size_t one=0,runs=1;
        (void)@size(1,&one);
        for(size_t i=1;i<n;++i)runs+=!@same(v+(i-1)*@FIELDS,v+i*@FIELDS);
        size_t rle=runs*(1+one);
        if(rle<dense){dense=rle;*mode=1;}
    }
    if(allowed&4u){
        size_t mask=(n*@ACTIVE+7)/8;
        if(mask<dense){
            size_t sparse=mask+(@sparse_bits(v,n)+7)/8;
            if(sparse<dense){dense=sparse;*mode=2;}
        }
    }
    /* Every conditional group consumes at least one count bit.
       A tied lower bound cannot beat the earlier mode. */
    if((allowed&8u)&&((n*@ACTIVE+15)/16+7)/8<dense){
        size_t conditional=@conditional_size(v,n);
        if(conditional<dense){dense=conditional;*mode=3;}
    }
    return dense;
}
static inline int @adaptive_plan_mask(const uint64_t *v,size_t n,size_t elements,unsigned allowed,unsigned *mode,size_t *bytes){
    size_t bound=0;
    if(!mode||!bytes||!(allowed&1u)||(allowed&~@DECODER_MASK))return 2;
    int rc=@adaptive_bound(n,&bound);
    if(rc)return rc;
    if(elements<n*@FIELDS)return 3;
    if(n&&!v)return 2;
    for(size_t i=0;i<n;++i)for(unsigned j=0;j<@FIELDS;++j)
        if(v[i*@FIELDS+j]>@maxval[j])return 2;
    if(allowed==1u){*mode=0;*bytes=bound;return 0;}
    size_t dense=bound-1,total=0;
    unsigned selected=1;
    for(size_t i=0;i<n;){
        size_t k=n-i<@BLOCK?n-i:@BLOCK;unsigned m=0;
        size_t b=1+@choice(v+i*@FIELDS,k,allowed,&m);
        if(b>=dense-total){selected=0;break;}
        total+=b;i+=k;
    }
    if(!n)selected=0;
    *mode=selected;*bytes=1+(selected?total:dense);return 0;
}
static inline int @adaptive_plan(const uint64_t *v,size_t n,size_t elements,unsigned *mode,size_t *bytes){
    return @adaptive_plan_mask(v,n,elements,@DECODER_MASK,mode,bytes);
}
static inline size_t @emit_block(const uint64_t *v,size_t n,unsigned mode,size_t bytes,uint8_t *dst){
    size_t written=0;
    if(mode==0){
        size_t size=0;(void)@size(n,&size);
        (void)@pack(v,n,n*@FIELDS,dst,size,&written);
        return written;
    }
    if(mode==1){
        size_t one=0;(void)@size(1,&one);
        size_t pos=0,i=0;
        while(i<n){
            size_t end=i+1;
            while(end<n&&@same(v+i*@FIELDS,v+end*@FIELDS))++end;
            dst[pos++]=(uint8_t)(end-i-1);
            (void)@pack(v+i*@FIELDS,1,@FIELDS,dst+pos,one,&written);
            pos+=one;i=end;
        }
        return pos;
    }
    if(mode==3){
        for(size_t i=0;i<bytes;++i)dst[i]=0;
        return @conditional_write(v,n,dst);
    }
    size_t mask=(n*@ACTIVE+7)/8,bits=@sparse_bits(v,n),pos=0,flag=0;
    for(size_t i=0;i<mask+(bits+7)/8;++i)dst[i]=0;
    for(size_t i=0;i<n;++i)for(unsigned j=0;j<@FIELDS;++j){
        if(!@maxval[j])continue;
        uint64_t x=v[i*@FIELDS+j];
        if(x){
            dst[flag/8]|=(uint8_t)(1u<<(flag%8));
            @put(dst+mask,pos,@swidth[j],x-1);pos+=@swidth[j];
        }
        ++flag;
    }
    return mask+(bits+7)/8;
}
static inline int @adaptive_pack_mask(const uint64_t *v,size_t n,size_t elements,unsigned allowed,uint8_t *dst,size_t cap,size_t *written){
    size_t bytes=0;unsigned mode=0;
    if(!written||(!dst&&cap))return 2;
    int rc=@adaptive_plan_mask(v,n,elements,allowed,&mode,&bytes);
    if(rc)return rc;
    if(cap<bytes)return 3;
    dst[0]=(uint8_t)mode;
    if(!mode){
        size_t w=0;(void)@pack(v,n,elements,dst+1,bytes-1,&w);
    }else{
        size_t pos=1;
        for(size_t i=0;i<n;){
            size_t k=n-i<@BLOCK?n-i:@BLOCK;unsigned m=0;
            size_t payload=@choice(v+i*@FIELDS,k,allowed,&m);
            dst[pos++]=(uint8_t)m;
            pos+=@emit_block(v+i*@FIELDS,k,m,payload,dst+pos);i+=k;
        }
    }
    *written=bytes;return 0;
}
static inline int @adaptive_pack(const uint64_t *v,size_t n,size_t elements,uint8_t *dst,size_t cap,size_t *written){
    return @adaptive_pack_mask(v,n,elements,@DECODER_MASK,dst,cap,written);
}
@DENSE_WRITE
/* Independent dense validation without writing any output. */
static inline int @dense_valid(const uint8_t *src,size_t len,size_t n){
    size_t size=0;
    if(@size(n,&size)||len<size)return 2;
    unsigned tail=(unsigned)((n*@BITS)%8);
    if(tail&&(src[size-1]>>tail))return 2;
@RANK_CHECKS
    return 0;
}
static inline int @read_block(const uint8_t *src,size_t len,size_t n,unsigned mode,uint64_t *out,size_t *used){
    if(mode==0){
        size_t b=0;(void)@size(n,&b);
        if(len<b)return 2;
        if(out)@dense_write(src,n,out);
        else if(@dense_valid(src,len,n))return 2;
        *used=b;return 0;
    }
    if((@DECODER_MASK&2u)&&mode==1){
        size_t one=0,pos=0,i=0;(void)@size(1,&one);
        uint64_t row[@FIELDS];
        while(i<n){
            if(pos>=len)return 2;
            size_t k=(size_t)src[pos++]+1;
            if(k>n-i||one>len-pos||(!out&&@dense_valid(src+pos,one,1)))return 2;
            if(out){
                @dense_write(src+pos,1,row);
                for(size_t t=0;t<k;++t)for(unsigned j=0;j<@FIELDS;++j)out[(i+t)*@FIELDS+j]=row[j];
            }
            pos+=one;i+=k;
        }
        *used=pos;return 0;
    }
    if((@DECODER_MASK&8u)&&mode==3)return @read_conditional(src,len,n,out,used);
    if(!(@DECODER_MASK&4u)||mode!=2)return 2;
    size_t maskbits=n*@ACTIVE,mask=(maskbits+7)/8;
    if(mask>len)return 2;
    if(maskbits%8&&(src[mask-1]>>(maskbits%8)))return 2;
    if(out)for(size_t i=0;i<n*@FIELDS;++i)out[i]=0;
    size_t pos=0;
    for(size_t i=0;i<n;++i){
        uint64_t flags=@get(src,i*@ACTIVE,@ACTIVE);
        while(flags){
            unsigned j=@lowbit(flags),f=@fieldmap[j];
            flags&=flags-1;
            uint64_t rank=0;
            if(@take(src+mask,len-mask,&pos,@swidth[f],&rank)||rank>=@maxval[f])return 2;
            if(out)out[i*@FIELDS+f]=rank+1;
        }
    }
    size_t size=(pos+7)/8;
    if(pos%8&&(src[mask+size-1]>>(pos%8)))return 2;
    *used=mask+size;return 0;
}
static inline int @read_adaptive(const uint8_t *src,size_t len,size_t n,uint64_t *out){
    if(!src||!len)return 2;
    if(src[0]==0){
        size_t size=0;(void)@size(n,&size);
        if(len-1!=size)return 2;
        if(out)@dense_write(src+1,n,out);
        else if(@dense_valid(src+1,len-1,n))return 2;
        return 0;
    }
    if(src[0]!=1||!n)return 2;
    size_t pos=1;
    for(size_t i=0;i<n;){
        size_t k=n-i<@BLOCK?n-i:@BLOCK,used=0;
        if(pos>=len)return 2;
        unsigned mode=src[pos++];
        if(mode>3||!(@DECODER_MASK&(1u<<mode)))return 2;
        int rc=@read_block(src+pos,len-pos,k,mode,out?out+i*@FIELDS:NULL,&used);
        if(rc)return rc;
        pos+=used;i+=k;
    }
    return pos==len?0:2;
}
static inline int @adaptive_unpack(const uint8_t *src,size_t len,size_t n,uint64_t *out,size_t elements){
    size_t bound=0;
    int rc=@adaptive_bound(n,&bound);
    if(rc)return rc;
    if(elements<n*@FIELDS)return 3;
    if(n&&!out)return 2;
    if(src&&len&&src[0]==0)return @unpack_tree(src+1,len-1,n,out,elements);
    rc=@read_adaptive(src,len,n,NULL);
    if(rc)return rc;
    return @read_adaptive(src,len,n,out);
}
'''

def generate_adaptive(rad,cap,name,decoder_mask=15,fast_window=True,consumer="u64",support_profile="scalar"):
    if type(decoder_mask) is not int or not 1<=decoder_mask<=15 or not decoder_mask&1:
        raise ValueError("decoder mask must include dense mode and fit four bits")
    groups,bits=partition(rad,cap)
    if not rad or not bits:
        raise ValueError("adaptive profile requires at least one nonconstant field")
    if consumer not in ("u8","u16","u32","u64","sum"):
        raise ValueError("invalid consumer")
    if consumer!="sum" and max(rad)>2**int(consumer[1:]):
        raise ValueError("field exceeds consumer width")
    output_type="uint64_t" if consumer=="sum" else f"uint{consumer[1:]}_t"
    source=generate(rad,cap,name)
    checks=[]
    off=0
    for g in groups:
        p=math.prod(g);w=(p-1).bit_length()
        if w and p!=2**w:
            checks.append(f"    for(size_t i=0;i<n;++i)if({name}_get(src,i*{bits}u+{off}u,{w}u)>UINT64_C({p-1}))return 2;")
        off+=w
    write=[f"static inline void {name}_a_dense_write(const uint8_t *src,size_t n,{output_type} *out){{",
           "    for(size_t row=0;row<n;++row){"]
    off=field=0
    for k,g in enumerate(groups):
        p=math.prod(g);w=(p-1).bit_length()
        typ="uint32_t" if p<=2**32 else "uint64_t"
        if w:
            assignment="*out+=digits[j];" if consumer=="sum" else f"out[row*{len(rad)}u+{field}u+j]=({output_type})digits[j];"
            write += ["        {",f"            {typ} digits[{len(g)}];",
                      f"            {name}_b{k}_tree_unchecked(({typ}){name}_get(src,row*{bits}u+{off}u,{w}u),digits,1);",
                      f"            for(unsigned j=0;j<{len(g)}u;++j)"+assignment,"        }"]
        elif consumer!="sum":
            write += [f"        for(unsigned j=0;j<{len(g)}u;++j)out[row*{len(rad)}u+{field}u+j]=0;"]
        off+=w;field+=len(g)
    write+=["    }","}"]
    binom=[[math.comb(i,j) if j<=i else 0 for j in range(17)] for i in range(17)]
    matrix=lambda a:",".join("{"+",".join(map(str,row))+"}" for row in a)
    # Specialize uniform nonzero power-of-two alphabets. A group of at
    # most 16 ranks fits a u64 for widths 0..4, and has no invalid digits.
    active=[r for r in rad if r>1]
    widths={(r-2).bit_length() for r in active}
    if len(widths)==1:
        width=next(iter(widths))
        count_values=f"""        for(unsigned j=0;j<g;++j)k+=v[@index(base+j)]!=0;
        bits+=k*{width}u;"""
    else:
        count_values="""        for(unsigned j=0;j<g;++j){
            size_t t=base+j;
            unsigned present=v[@index(t)]!=0;
            k+=present;
            bits+=present*@swidth[@fieldmap[t%@ACTIVE]];
        }"""
    uniform=len(set(active))==1 and (active[0]-1)&(active[0]-2)==0 and (active[0]-2).bit_length()<=4
    if uniform:
        w=(active[0]-2).bit_length()
        fast=f"        uint64_t values=0;\n        if(@take(src,len,&pos,k*{w}u,&values))return 2;\n        if(!out){{base+=g;continue;}}"
        read=f"""        while(mask){{
            unsigned j=@lowbit(mask);mask&=mask-1;
            out[@index(base+j)]=(values&UINT64_C({(1<<w)-1}))+1;
            values>>={w}u;
        }}"""
    else:
        fast=""
        read="""        while(mask){
            unsigned j=@lowbit(mask);mask&=mask-1;
            size_t t=base+j;unsigned f=@fieldmap[t%@ACTIVE];
            if(@take(src,len,&pos,@swidth[f],&x)||x>=@maxval[f])return 2;
            if(out)out[@index(t)]=x+1;
        }"""
    # For small uniform alphabets a whole group occupies <=57 bits
    # (including its unary count), so one 64-bit window suffices at
    # every possible starting bit offset. Prove this from all g,k.
    group_reader="""        if(@count(src,len,&pos,g,&k))return 2;
        if(@take(src,len,&pos,@bwidth[g][k],&x)||x>=@binom[g][k])return 2;
"""+fast
    window_helper=""
    if uniform and fast_window and max(min(k+1,g)+(math.comb(g,k)-1).bit_length()+k*w for g in range(1,17) for k in range(g+1))<=57:
        window_helper="""static inline uint64_t @window(const uint8_t *src,size_t bytes){
    uint64_t x=0;
    if(bytes>=8){
        return (uint64_t)src[0]|((uint64_t)src[1]<<8)|((uint64_t)src[2]<<16)|((uint64_t)src[3]<<24)|
               ((uint64_t)src[4]<<32)|((uint64_t)src[5]<<40)|((uint64_t)src[6]<<48)|((uint64_t)src[7]<<56);
    }
    for(size_t j=0;j<bytes;++j)x|=(uint64_t)src[j]<<(8*j);
    return x;
}"""
        group_reader=f"""        size_t i=pos/8;
        if(i>=len)return 2;
        unsigned shift=(unsigned)(pos%8);
        size_t remain=len-i;
        unsigned avail=(unsigned)((remain>=8?64:remain*8)-shift);
        uint64_t window=@window(src+i,remain)>>shift;
        unsigned cw=avail<g?avail:g;
        k=@CTZ((~window)|(UINT64_C(1)<<cw));
        if(k==cw&&cw<g)return 2;
        unsigned countbits=k<g?k+1:g;
        unsigned width=@bwidth[g][k],need=countbits+width+k*{w}u;
        if(need>avail)return 2;
        x=(window>>countbits)&((UINT64_C(1)<<width)-1);
        if(x>=@binom[g][k])return 2;
        uint64_t values=window>>(countbits+width);
        pos+=need;
        if(!out){{base+=g;continue;}}"""
    if support_profile not in ("scalar","compact","pair","tiled","hybrid"):
        raise ValueError("invalid support profile")
    if support_profile in ("tiled","hybrid") and (consumer=="sum" or not uniform or not window_helper):
        raise ValueError("tiled supports require a uniform bounded-window materializing consumer")
    t=TEMPLATE
    if support_profile=="compact":
        # Store only legal Pascal coefficients; derive bit widths from
        # cardinality. Exact table size: sum(g+1,g=0..16)*2 = 306 bytes.
        compact=",".join(str(math.comb(g,k)) for g in range(17) for k in range(g+1))
        t=t.replace("static const uint16_t @binom[17][17]={@BINOM};\nstatic const uint8_t @bwidth[17][17]={@BWIDTH};",
                    "static const uint16_t @coeff[153]={"+compact+"};\n"+
                    """static inline unsigned @choose(unsigned g,unsigned k){
    return k<=g?@coeff[g*(g+1u)/2u+k]:0;
}
static inline unsigned @rank_width(unsigned g,unsigned k){
    unsigned x=@choose(g,k)-1u;
#if defined(__GNUC__) || defined(__clang__)
    return x?(unsigned)(sizeof(unsigned)*8u-__builtin_clz(x)):0;
#else
    unsigned w=0;while(x){++w;x>>=1;}return w;
#endif
}""")
        def compact_reads(source):
            source=re.sub(r"@binom\[([a-z]+)\]\[([a-z]+)\]",r"@choose(\1,\2)",source)
            return re.sub(r"@bwidth\[([a-z]+)\]\[([a-z]+)\]",r"@rank_width(\1,\2)",source)
        t=compact_reads(t)
        group_reader=compact_reads(group_reader)
    if support_profile in ("pair","hybrid"):
        # Exactly 120 two-element supports; pack two positions per byte.
        pairs=[(j<<4)|i for j in range(1,16) for i in range(j)]
        pair_table="static const uint8_t @pair[120]={"+",".join(map(str,pairs))+"};\n"
        t=pair_table+t
        t=t.replace("        else if(k){\n            unsigned bound=g;","        else if(k==2){unsigned p=@pair[x];mask=(UINT64_C(1)<<(p&15u))|(UINT64_C(1)<<(p>>4));}\n        else if(k){\n            unsigned bound=g;")
    if support_profile in ("tiled","hybrid"):
        # The checked parser still determines variable-length boundaries.
        # On the write pass collect independent groups in one bounded tile.
        # A partial final group has the same colex rank in a 16-position
        # superset: its already-validated rank implies all higher bits zero.
        begin=t.index("static inline int @read_conditional")
        end=t.index("\n}\n",begin)+3
        function=t[begin:end]
        vec_guard="#if defined(__AVX2__) || (defined(__aarch64__) && (defined(__ARM_NEON) || defined(__ARM_NEON__)))"
        tiled=function.replace("    for(size_t base=0;base<total;){","""#if defined(__AVX2__)
    enum {tile=16};
#else
    enum {tile=8};
#endif
    uint16_t ranks[tile],counts[tile],masks[tile];
    uint64_t packed[tile];
    unsigned fill=0;size_t first=0;
    for(size_t base=0;base<total;){""")
        a=tiled.index("        uint64_t mask=0;")
        b=tiled.index("        base+=g;",a)+len("        base+=g;")
        tiled=tiled[:a]+f"""        if(!fill)first=base;
        ranks[fill]=(uint16_t)x;counts[fill]=(uint16_t)k;packed[fill]=values;
        ++fill;base+=g;
        if(fill==tile||base==total){{
            if(fill==tile)niron_nice_support16_vec(ranks,counts,masks);
            else for(unsigned z=0;z<fill;++z)masks[z]=niron_nice_support16_binary(ranks[z],counts[z]);
            for(unsigned z=0;z<fill;++z){{
                uint64_t mask=masks[z],v=packed[z];
                while(mask){{
                    unsigned j=@lowbit(mask);mask&=mask-1;
                    out[@index(first+16u*z+j)]=(v&UINT64_C({(1<<w)-1}))+1;
                    v>>={w}u;
                }}
            }}
            fill=0;
        }}"""+tiled[b:]
        if support_profile=="hybrid":
            # Low-population and full masks are cheaper to reconstruct
            # immediately. Buffer only expensive groups, with their
            # actual positions, and flush any remainder at block end.
            tiled=tiled.replace("    unsigned fill=0;size_t first=0;","    unsigned fill=0;size_t positions[tile];")
            tiled=tiled.replace("""        if(!fill)first=base;
        ranks[fill]=(uint16_t)x;counts[fill]=(uint16_t)k;packed[fill]=values;
        ++fill;base+=g;
        if(fill==tile||base==total){""",f"""        if(k<=2||k==g){{
            uint64_t mask=0,v=values;
            if(k==g)mask=(UINT64_C(1)<<g)-1;
            else if(k==1)mask=UINT64_C(1)<<x;
            else if(k==2){{unsigned p=@pair[x];mask=(UINT64_C(1)<<(p&15u))|(UINT64_C(1)<<(p>>4));}}
            while(mask){{
                unsigned j=@lowbit(mask);mask&=mask-1;
                out[@index(base+j)]=(v&UINT64_C({(1<<w)-1}))+1;
                v>>={w}u;
            }}
        }}else{{
            positions[fill]=base;
            ranks[fill]=(uint16_t)x;counts[fill]=(uint16_t)k;packed[fill]=values;
            ++fill;
        }}
        base+=g;
        if(fill&&(fill==tile||base==total)){{""").replace("first+16u*z+j","positions[z]+j")
            assert "first" not in tiled and "positions[fill]=base" in tiled
        t=t[:begin]+vec_guard+"\n"+tiled+"#else\n"+function+"#endif\n"+t[end:]
        t='#include "niron_nice_support.h"\n'+t
    if consumer!="u64":
        # Encoder and input contracts remain u64. Only generated consumer
        # functions have a different destination type.
        t=t.replace("uint64_t *out",output_type+" *out")
        t=t.replace("uint64_t row[@FIELDS]",output_type+" row[@FIELDS]")
        t=t.replace("    if(src&&len&&src[0]==0)return @unpack_tree(src+1,len-1,n,out,elements);\n","")
    if consumer=="sum":
        t=t.replace("    if(out)for(size_t i=0;i<n*@FIELDS;++i)out[i]=0;\n","")
        t=t.replace("if(out)out[i*@FIELDS+f]=rank+1;","if(out)*out+=rank+1;")
        t=t.replace("uint64_t row[@FIELDS];","uint64_t row=0;")
        t=t.replace("if(k>n-i||one>len-pos||(!out&&@dense_valid(src+pos,one,1)))return 2;","if(k>n-i||one>len-pos||@dense_valid(src+pos,one,1))return 2;")
        t=t.replace("@dense_write(src+pos,1,row);\n                for(size_t t=0;t<k;++t)for(unsigned j=0;j<@FIELDS;++j)out[(i+t)*@FIELDS+j]=row[j];","row=0;@dense_write(src+pos,1,&row);\n                *out+=k*row;")
        t=t.replace("if(out)@dense_write(src,n,out);\n        else if(@dense_valid(src,len,n))return 2;","if(@dense_valid(src,len,n))return 2;\n        if(out)@dense_write(src,n,out);")
        t=t.replace("if(out)@dense_write(src+1,n,out);\n        else if(@dense_valid(src+1,len-1,n))return 2;","if(@dense_valid(src+1,len-1,n))return 2;\n        if(out)@dense_write(src+1,n,out);")
        t=t.replace("out?out+i*@FIELDS:NULL","out")
        read=read.replace("out[@index(base+j)]=", "*out+=").replace("if(out)out[@index(t)]=", "if(out)*out+=")
        if uniform:
            # Values determine sum independently of support positions.
            # Do not reconstruct the support, even for an arbitrary rank.
            value_sum=f"        if(out){{for(unsigned j=0;j<k;++j){{*out+=(values&UINT64_C({(1<<w)-1}))+1;values>>={w}u;}}}}\n        base+=g;continue;"
            if w==0:
                value_sum="        (void)values;\n        if(out)*out+=k;\n        base+=g;continue;"
            elif w==1:
                value_sum="""        if(out){
#if defined(__GNUC__) || defined(__clang__)
            *out+=k+(unsigned)__builtin_popcountll(values);
#else
            uint64_t v=values;while(v){*out+=1;v&=v-1;}*out+=k;
#endif
        }
        base+=g;continue;"""
                # The fast window contains bits from the following group.
                value_sum=value_sum.replace("if(out){","if(out){\n            values&=(UINT64_C(1)<<k)-1;",1)
            group_reader=group_reader.replace("if(!out){base+=g;continue;}",value_sum)
            # Avoid generating unreachable support reconstruction and
            # per-position writes when the entire group can be reduced.
            a=t.index("        uint64_t mask=0;",t.index("static inline int @read_conditional"))
            b=t.index("        base+=g;",a)
            t=t[:a]+t[b:]
        start=t.index("static inline int @adaptive_unpack(")
        t=t[:start]+"""static inline int @adaptive_sum(const uint8_t *src,size_t len,size_t n,uint64_t *result){
    size_t bound=0;
    if(!result)return 2;
    int rc=@adaptive_bound(n,&bound);
    if(rc)return rc;
    uint64_t acc=0;
    rc=@read_adaptive(src,len,n,&acc);
    if(!rc)*result=acc;
    return rc;
}
"""
    replacements={"@NF":str(len(rad)),"@NA":str(sum(r>1 for r in rad)),"@NB":str(bits),
                  "@MAX":",".join(f"UINT64_C({r-1})" for r in rad),
                  "@WIDTH":",".join(str((r-2).bit_length() if r>1 else 0) for r in rad),
                  "@MAP":",".join(str(i) for i,r in enumerate(rad) if r>1),
                  "@INDEX":"t" if len(active)==len(rad) else "(t/@ACTIVE)*@FIELDS+@fieldmap[t%@ACTIVE]",
                  "@READ_GROUP":group_reader,"@WINDOW_HELPER":window_helper,"@READ_VALUES":read,
                  "@COUNT_VALUES":count_values,
                  "@DECODER_MASK":str(decoder_mask)+"u",
                  "@BINOM":matrix(binom),"@BWIDTH":matrix([[(max(1,x)-1).bit_length() for x in row] for row in binom]),
                  "@DENSE_WRITE":"\n".join(write),"@RANK_CHECKS":"\n".join(checks)}
    for k,v in replacements.items():t=t.replace(k,v)
    t=t.replace("@",name+"_a_")
    # Base generator has schema_size/pack/get/put/unpack_tree names.
    for suffix in ("size","pack","get","put","unpack_tree"):
        t=t.replace(f"{name}_a_{suffix}(",f"{name}_{suffix}(")
    return source[:-7]+t+"#endif\n"

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("schema",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--word",type=int,choices=(32,64),default=32)
    p.add_argument("--name",default="nice_schema")
    p.add_argument("--modes",type=int,default=15,choices=range(1,16,2))
    p.add_argument("--no-fast-window",action="store_true")
    p.add_argument("--support-profile",choices=("scalar","compact","pair","tiled","hybrid"),default="scalar")
    p.add_argument("--consumer",choices=("u8","u16","u32","u64","sum"),default="u64")
    a=p.parse_args()
    a.output.write_text(generate_adaptive(json.loads(a.schema.read_text()),a.word,a.name,a.modes,not a.no_fast_window,a.consumer,a.support_profile),encoding="utf-8")
