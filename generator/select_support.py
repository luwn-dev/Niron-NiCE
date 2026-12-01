#!/usr/bin/env python3
"""Choose a measured exact support kernel under a code-size/time budget."""
import argparse
import json
import math
from pathlib import Path

def select(report,distribution,objective="speed",max_bytes=None,max_ns=None):
    if report["version"]!=1 or report["isa"] not in ("scalar","avx2","neon"):
        raise ValueError("unsupported report")
    if distribution not in ("uniform","sparse") or objective not in ("speed","size"):
        raise ValueError("invalid objective or distribution")
    candidates=[]
    for mode,measure in report["profiles"].items():
        if mode not in ("0","1","2","3"):raise ValueError("unknown profile")
        if mode=="3" and report["isa"]=="scalar":continue
        ns=measure[distribution];size=measure["object_bytes"]
        if not math.isfinite(ns) or ns<=0 or type(size) is not int or size<=0:
            raise ValueError("invalid measurement")
        if max_bytes is not None and size>max_bytes:continue
        if max_ns is not None and ns>max_ns:continue
        candidates.append(((ns,size,int(mode)) if objective=="speed" else (size,ns,int(mode)),int(mode)))
    if not candidates:raise ValueError("no measured profile satisfies constraints")
    return min(candidates)[1]

def header(report,mode):
    guard=""
    if mode==3 and report["isa"]=="avx2":
        guard='#if !defined(__AVX2__)\n#error "Selected support kernel requires AVX2"\n#endif\n'
    if mode==3 and report["isa"]=="neon":
        guard='#if !defined(__aarch64__) || !(defined(__ARM_NEON) || defined(__ARM_NEON__))\n#error "Selected support kernel requires AArch64 NEON"\n#endif\n'
    return ('#ifndef NIRON_NICE_SELECTED_SUPPORT_H\n#define NIRON_NICE_SELECTED_SUPPORT_H\n'
            '#include "niron_nice_support.h"\n'+guard+
            'static inline int niron_nice_support16_selected(const uint16_t*r,const uint16_t*k,size_t n,uint16_t*out,size_t cap){\n'
            f'    return niron_nice_support16_batch(r,k,n,out,cap,{mode}u);\n}}\n#endif\n')

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--distribution",choices=("uniform","sparse"),required=True)
    p.add_argument("--objective",choices=("speed","size"),default="speed")
    p.add_argument("--max-bytes",type=int);p.add_argument("--max-ns",type=float)
    a=p.parse_args()
    if a.max_bytes is not None and a.max_bytes<1:p.error("positive size limit required")
    if a.max_ns is not None and (not math.isfinite(a.max_ns) or a.max_ns<=0):p.error("positive finite time required")
    report=json.loads(a.report.read_text())
    mode=select(report,a.distribution,a.objective,a.max_bytes,a.max_ns)
    a.output.write_text(header(report,mode))
    print("Selected support profile",mode)
