#!/usr/bin/env python3
"""Selection policy, constraint failure, generated wrapper round trip."""
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from select_profile import select,header

case={"schema":[21]*7,"word":32,"rows":65536,"profiles":{
    "bitpack":{"ns_per_row":1,"object_bytes":1},
    "nice":{"ns_per_row":10,"object_bytes":500},
    "tree":{"ns_per_row":5,"object_bytes":600},
    "simd":{"ns_per_row":3,"object_bytes":1000}}}
assert select(case)=="simd"
assert select(case,"size")=="nice"
assert select(case,max_bytes=700)=="tree"
assert select(case,max_ns=6)=="simd"
try:select(case,max_bytes=499)
except ValueError:pass
else:raise AssertionError("infeasible budget")
report={"version":1,"machine":"x86_64","flags":["-mavx2"],"cases":{"example":case}}
code,mode=header(report,"example","test","speed",700,None)
assert mode=="tree"
with tempfile.TemporaryDirectory() as d:
    p=Path(d);(p/"selected.h").write_text(code)
    (p/"main.c").write_text(r'''
#include "selected.h"
int main(void){
    uint64_t x[7]={20,1,2,3,4,5,6},v[7]={0};uint8_t b[4];size_t w=0;
    if(test_pack(x,1,7,b,4,&w)||w!=4)return 1;
    if(test_unpack_selected(b,w,1,v,7))return 2;
    for(unsigned i=0;i<7;++i)if(x[i]!=v[i])return 3;
    return 0;
}''')
    sp.run([os.environ.get("CC","cc"),"-std=c99","-Wall","-Wextra","-Werror",str(p/"main.c"),"-o",str(p/"test")],check=True)
    sp.run([str(p/"test")],check=True)
print("Measured profile selection and generated wrapper passed")
