#!/usr/bin/env python3
"""Measure constant-profile support decoders and matching optimized objects."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess as sp
import tempfile
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument("--avx2",action="store_true")
p.add_argument("--json",type=Path,required=True)
a=p.parse_args()
cc=os.environ.get("CC","cc")
flags=["-O3","-fno-tree-vectorize"]+(["-mavx2"] if a.avx2 else [])
profiles={str(i):{} for i in range(4)}
with tempfile.TemporaryDirectory() as d:
    t=Path(d)
    common=[cc,"-std=c99",*flags,"-I",str(ROOT/"include")]
    exe=t/"bench"
    sp.run([*common,str(ROOT/"benchmarks/support_bench.c"),"-o",str(exe)],check=True)
    output=sp.check_output([exe],text=True)
    print(output,end="",flush=True)
    for dist,mode,ns in re.findall(r"^SUPPORT (\w+) profile(\d) ([\d.]+) ns/group",output,re.M):
        profiles[mode][dist]=float(ns)
    for mode,data in profiles.items():
        src=t/"unit.c";obj=t/"unit.o"
        src.write_text('#include "niron_nice_support.h"\nint entry(const uint16_t*r,const uint16_t*k,size_t n,uint16_t*out,size_t cap){return niron_nice_support16_batch(r,k,n,out,cap,'+mode+');}\n')
        sp.run([*common,"-ffreestanding","-fno-builtin","-fno-stack-protector","-c",str(src),"-o",str(obj)],check=True)
        sections=sp.check_output(["size",str(obj)],text=True).splitlines()[-1].split()
        data["object_bytes"]=sum(map(int,sections[:3]))
        if set(data)!={"uniform","sparse","object_bytes"}:raise ValueError("incomplete benchmark")
        print("SUPPORT_SIZE",mode,data["object_bytes"],flush=True)
isa="avx2" if a.avx2 else "neon" if platform.machine() in ("aarch64","arm64") else "scalar"
a.json.write_text(json.dumps({"version":1,"isa":isa,"machine":platform.machine(),"compiler":sp.check_output([cc,"--version"],text=True).splitlines()[0],"flags":flags,"profiles":profiles},indent=2)+"\n")
