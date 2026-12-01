#!/usr/bin/env python3
"""Experimental bounded adaptive schema header, separate from dense wire/A0/A2."""
import argparse
import json
import math
from pathlib import Path
from schema import generate,partition

TEMPLATE=r'''
#define @FIELDS @NFu
#define @ACTIVE @NAu
#define @BITS @NBu
#define @BLOCK 128u
static const uint64_t @maxval[@FIELDS]={@MAX};
static const unsigned @swidth[@FIELDS]={@WIDTH};

/* Known schema/count. 0=dense global; 1=128-row adaptive blocks.
 * Per-block modes: 0=dense, 1=run length + dense row, 2=sparse masks.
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
static inline size_t @choice(const uint64_t *v,size_t n,unsigned *mode){
    size_t dense=0,one=0,runs=1;
    (void)@size(n,&dense);(void)@size(1,&one);
    for(size_t i=1;i<n;++i)runs+=!@same(v+(i-1)*@FIELDS,v+i*@FIELDS);
    size_t rle=runs*(1+one);
    size_t sparse=(n*@ACTIVE+7)/8+(@sparse_bits(v,n)+7)/8;
    *mode=0;
    if(rle<dense){dense=rle;*mode=1;}
    if(sparse<dense){dense=sparse;*mode=2;}
    return dense;
}
static inline int @adaptive_plan(const uint64_t *v,size_t n,size_t elements,unsigned *mode,size_t *bytes){
    size_t bound=0;
    if(!mode||!bytes)return 2;
    int rc=@adaptive_bound(n,&bound);
    if(rc)return rc;
    if(elements<n*@FIELDS)return 3;
    if(n&&!v)return 2;
    for(size_t i=0;i<n;++i)for(unsigned j=0;j<@FIELDS;++j)
        if(v[i*@FIELDS+j]>@maxval[j])return 2;
    size_t dense=bound-1,total=0;
    unsigned selected=1;
    for(size_t i=0;i<n;){
        size_t k=n-i<@BLOCK?n-i:@BLOCK;unsigned m=0;
        size_t b=1+@choice(v+i*@FIELDS,k,&m);
        if(b>=dense-total){selected=0;break;}
        total+=b;i+=k;
    }
    if(!n)selected=0;
    *mode=selected;*bytes=1+(selected?total:dense);return 0;
}
static inline size_t @emit_block(const uint64_t *v,size_t n,unsigned mode,uint8_t *dst){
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
static inline int @adaptive_pack(const uint64_t *v,size_t n,size_t elements,uint8_t *dst,size_t cap,size_t *written){
    size_t bytes=0;unsigned mode=0;
    if(!written||(!dst&&cap))return 2;
    int rc=@adaptive_plan(v,n,elements,&mode,&bytes);
    if(rc)return rc;
    if(cap<bytes)return 3;
    dst[0]=(uint8_t)mode;
    if(!mode){
        size_t w=0;(void)@pack(v,n,elements,dst+1,bytes-1,&w);
    }else{
        size_t pos=1;
        for(size_t i=0;i<n;){
            size_t k=n-i<@BLOCK?n-i:@BLOCK;unsigned m=0;
            (void)@choice(v+i*@FIELDS,k,&m);
            dst[pos++]=(uint8_t)m;
            pos+=@emit_block(v+i*@FIELDS,k,m,dst+pos);i+=k;
        }
    }
    *written=bytes;return 0;
}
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
        if(@dense_valid(src,len,n))return 2;
        if(out)(void)@unpack_tree(src,b,n,out,n*@FIELDS);
        *used=b;return 0;
    }
    if(mode==1){
        size_t one=0,pos=0,i=0;(void)@size(1,&one);
        uint64_t row[@FIELDS];
        while(i<n){
            if(pos>=len)return 2;
            size_t k=(size_t)src[pos++]+1;
            if(k>n-i||one>len-pos||@dense_valid(src+pos,one,1))return 2;
            if(out){
                (void)@unpack_tree(src+pos,one,1,row,@FIELDS);
                for(size_t t=0;t<k;++t)for(unsigned j=0;j<@FIELDS;++j)out[(i+t)*@FIELDS+j]=row[j];
            }
            pos+=one;i+=k;
        }
        *used=pos;return 0;
    }
    if(mode!=2)return 2;
    size_t maskbits=n*@ACTIVE,mask=(maskbits+7)/8,bits=0,flag=0;
    if(mask>len)return 2;
    if(maskbits%8&&(src[mask-1]>>(maskbits%8)))return 2;
    for(size_t i=0;i<n;++i)for(unsigned j=0;j<@FIELDS;++j){
        if(!@maxval[j])continue;
        if((src[flag/8]>>(flag%8))&1u)bits+=@swidth[j];
        ++flag;
    }
    size_t size=(bits+7)/8;
    if(size>len-mask)return 2;
    if(bits%8&&(src[mask+size-1]>>(bits%8)))return 2;
    size_t pos=0;flag=0;
    for(size_t i=0;i<n;++i)for(unsigned j=0;j<@FIELDS;++j){
        uint64_t x=0;
        if(@maxval[j]){
            if((src[flag/8]>>(flag%8))&1u){
                uint64_t rank=@get(src+mask,pos,@swidth[j]);pos+=@swidth[j];
                if(rank>=@maxval[j])return 2;
                x=rank+1;
            }
            ++flag;
        }
        if(out)out[i*@FIELDS+j]=x;
    }
    *used=mask+size;return 0;
}
static inline int @read_adaptive(const uint8_t *src,size_t len,size_t n,uint64_t *out){
    if(!src||!len)return 2;
    if(src[0]==0){
        size_t size=0;(void)@size(n,&size);
        if(len-1!=size||@dense_valid(src+1,len-1,n))return 2;
        if(out)(void)@unpack_tree(src+1,size,n,out,n*@FIELDS);
        return 0;
    }
    if(src[0]!=1||!n)return 2;
    size_t pos=1;
    for(size_t i=0;i<n;){
        size_t k=n-i<@BLOCK?n-i:@BLOCK,used=0;
        if(pos>=len)return 2;
        unsigned mode=src[pos++];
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
    rc=@read_adaptive(src,len,n,NULL);
    if(rc)return rc;
    return @read_adaptive(src,len,n,out);
}
'''

def generate_adaptive(rad,cap,name):
    groups,bits=partition(rad,cap)
    if not rad or not bits:
        raise ValueError("adaptive profile requires at least one nonconstant field")
    source=generate(rad,cap,name)
    checks=[]
    off=0
    for g in groups:
        p=math.prod(g);w=(p-1).bit_length()
        if w and p!=2**w:
            checks.append(f"    for(size_t i=0;i<n;++i)if({name}_get(src,i*{bits}u+{off}u,{w}u)>UINT64_C({p-1}))return 2;")
        off+=w
    t=TEMPLATE
    replacements={"@NF":str(len(rad)),"@NA":str(sum(r>1 for r in rad)),"@NB":str(bits),
                  "@MAX":",".join(f"UINT64_C({r-1})" for r in rad),
                  "@WIDTH":",".join(str((r-2).bit_length() if r>1 else 0) for r in rad),
                  "@RANK_CHECKS":"\n".join(checks)}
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
    a=p.parse_args()
    a.output.write_text(generate_adaptive(json.loads(a.schema.read_text()),a.word,a.name),encoding="utf-8")
