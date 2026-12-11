#!/usr/bin/env python3
"""Compare optional tiled and scalar consumers on exact-size streams."""
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from adaptive import generate_adaptive
ROOT=Path(__file__).resolve().parents[1]
CASES=[([3]*40,64,"u8"),([2]*64,64,"u8"),([5]*11,64,"u8"),
       ([1,3,1,3,3],32,"u16"),([3]*17,32,"u64"),([1,5,21,256,1],32,"u8"),([2**32,1,7],64,"u32")]
CODE=r'''
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "wide.h"
#include "scalar.h"
#include "tiled.h"
#define CHECK(c) do{if(!(c)){fprintf(stderr,"tile test line %d\n",__LINE__);return 1;}}while(0)
static uint64_t state=UINT64_C(0xb3729a89132);
static uint64_t next(void){state^=state<<13;state^=state>>7;state^=state<<17;return state;}
int main(void){
    enum{N=257};const uint64_t rad[F]={RAD};
    uint64_t v[N*F]; OUT x[N*F+2],y[N*F+2];
    uint8_t buf[N*F*9+1024],other[N*F*9+1024];
    const size_t rows[]={0,1,3,7,8,15,16,17,31,32,63,64,127,128,129,257};
    for(unsigned ci=0;ci<sizeof(rows)/sizeof(rows[0]);++ci)for(unsigned dist=0;dist<4;++dist){
        size_t n=rows[ci],count=n*F;
        for(size_t i=0;i<n;++i)for(unsigned j=0;j<F;++j){
            uint64_t d=rad[j];
            v[i*F+j]=dist==0?next()%d:dist==1?(next()%15?0:next()%d):dist==2?d-1:0;
        }
        for(unsigned mode=0;mode<5;++mode){
            size_t w=0;
            if(mode==4||!n){CHECK(wide_a_adaptive_pack(v,n,count,buf,sizeof buf,&w)==0);}
            else{
                buf[0]=1;w=1;
                for(size_t i=0;i<n;){
                    size_t k=n-i<128?n-i:128;
                    size_t payload=mode==3?wide_a_conditional_size(v+i*F,k):0;
                    buf[w++]=(uint8_t)mode;w+=wide_a_emit_block(v+i*F,k,mode,payload,buf+w);i+=k;
                }
            }
            size_t w2=0;
            if(mode==4||!n){CHECK(tiled_a_adaptive_pack(v,n,count,other,sizeof other,&w2)==0);}
            else{
                other[0]=1;w2=1;
                for(size_t i=0;i<n;){
                    size_t k=n-i<128?n-i:128;
                    size_t payload=mode==3?tiled_a_conditional_size(v+i*F,k):0;
                    other[w2++]=(uint8_t)mode;w2+=tiled_a_emit_block(v+i*F,k,mode,payload,other+w2);i+=k;
                }
            }
            CHECK(w==w2&&!memcmp(buf,other,w));
            uint8_t *exact=malloc(w);CHECK(exact);memcpy(exact,buf,w);
            x[0]=x[count+1]=42;y[0]=y[count+1]=42;
            CHECK(scalar_a_adaptive_unpack(exact,w,n,x+1,count)==0);
            CHECK(tiled_a_adaptive_unpack(exact,w,n,y+1,count)==0);
            CHECK(x[0]==42&&x[count+1]==42&&y[0]==42&&y[count+1]==42);
            for(size_t i=0;i<count;++i)CHECK(x[i+1]==v[i]&&y[i+1]==v[i]);
            for(size_t i=0;i<count+2;++i)y[i]=42;
            CHECK(tiled_a_adaptive_unpack(exact,w-1,n,y+1,count)==2);
            for(size_t i=0;i<count+2;++i)CHECK(y[i]==42);
            if(w>1){
                exact[0]=255;CHECK(tiled_a_adaptive_unpack(exact,w,n,y+1,count)==2);
                for(size_t i=0;i<count+2;++i)CHECK(y[i]==42);
            }
            free(exact);
        }
    }
    puts("tiled consumer wire checks passed");return 0;
}'''
flags=["-mavx2"] if "--avx2" in sys.argv else []
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for rad,cap,kind in CASES:
      for candidate in (("compact","pair","tiled","hybrid") if len(set(r for r in rad if r>1))==1 else ("compact","pair")):
        for name,c,profile in (("wide","u64","scalar"),("scalar",kind,"scalar"),("tiled",kind,candidate)):
            (p/(name+".h")).write_text(generate_adaptive(rad,cap,name,consumer=c,support_profile=profile))
        (p/"main.c").write_text("#define F "+str(len(rad))+"\n#define OUT uint"+kind[1:]+"_t\n#define RAD "+",".join(map(str,rad))+"\n"+CODE)
        sp.run([os.environ.get("CC","cc"),"-std=c99","-O1","-Wall","-Wextra","-Werror",
                "-fsanitize=address,undefined","-fno-omit-frame-pointer",*flags,"-I",str(ROOT/"include"),str(p/"main.c"),"-o",str(p/"test")],check=True)
        sp.run([str(p/"test")],check=True)
for args in (([3,5],32,"u8"),([3]*16,32,"sum"),([17]*16,64,"u8")):
    rad,cap,kind=args
    try:generate_adaptive(rad,cap,"invalid",consumer=kind,support_profile="tiled")
    except ValueError:pass
    else:raise AssertionError("unsupported tiled profile")
print("7680 alternate support profile cases, scalar equivalence, exact buffers and forced modes")
