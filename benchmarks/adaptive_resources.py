#!/usr/bin/env python3
"""Isolated generated adaptive object and compiler per-function stack reports."""
import math
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from adaptive import generate_adaptive
from wire_bench import CASES

cc=os.environ.get("CC","cc")
print("HOST",platform.machine(),sp.check_output([cc,"--version"],text=True).splitlines()[0],flush=True)
wrappers={
    "dense_decode":"int entry(const uint8_t*s,size_t l,size_t n,uint64_t*d,size_t c){return s_unpack_tree(s,l,n,d,c);}",
    "adaptive_decode":"int entry(const uint8_t*s,size_t l,size_t n,uint64_t*d,size_t c){return s_a_adaptive_unpack(s,l,n,d,c);}",
    "adaptive_encode":"int entry(const uint64_t*s,size_t n,size_t e,uint8_t*d,size_t c,size_t*w){return s_a_adaptive_pack(s,n,e,d,c,w);}",
    "mask3_encode":"int entry(const uint64_t*s,size_t n,size_t e,uint8_t*d,size_t c,size_t*w){return s_a_adaptive_pack_mask(s,n,e,3,d,c,w);}",
}
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,rad in CASES.items():
        (p/"codec.h").write_text(generate_adaptive(rad,32 if math.prod(rad)<=2**32 else 64,"s"))
        for mode,body in wrappers.items():
            src=p/"unit.c";obj=p/"unit.o";su=p/"unit.su"
            src.write_text('#include "codec.h"\n'+body+'\n')
            sp.run([cc,"-std=c99","-Os","-ffreestanding","-fno-builtin","-fno-stack-protector",
                    "-fno-tree-vectorize","-fstack-usage","-c",str(src),"-o",str(obj)],check=True)
            data=sp.check_output(["size",str(obj)],text=True).splitlines()[-1].split()
            stacks=[]
            for line in su.read_text().splitlines():
                parts=line.split("\t")
                if len(parts)!=3:raise ValueError(line)
                stacks.append((parts[0],int(parts[1]),parts[2]))
            if not stacks:raise ValueError("missing stack report")
            print("RESOURCE",name,mode,"text/data/bss",*data[:3],
                  "max_function_stack",max(x[1] for x in stacks),
                  "sum_function_stack",sum(x[1] for x in stacks),
                  "stack_kinds",",".join(sorted(set(x[2] for x in stacks))),flush=True)
            print("UNDEFINED",name,mode,repr(sp.check_output(["nm","-u",str(obj)],text=True).strip()),flush=True)
