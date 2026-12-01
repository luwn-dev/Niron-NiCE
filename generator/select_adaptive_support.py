#!/usr/bin/env python3
"""Measured end-to-end support profile selection (no runtime probing)."""
import argparse
import json
import math
from pathlib import Path
from adaptive import generate_adaptive

def select(report,case_name,distribution,objective="speed",max_bytes=None,max_ns=None):
    if report["version"]!=1 or report["isa"] not in ("scalar","avx2","neon"):
        raise ValueError("unsupported report")
    if distribution not in ("uniform","sparse90","sparse50","runs32") or objective not in ("speed","size"):
        raise ValueError("invalid objective or distribution")
    candidates=[]
    for mode,p in report["cases"][case_name]["profiles"].items():
        if mode not in ("scalar","compact","pair","tiled","hybrid"):
            raise ValueError("invalid profile")
        if mode in ("tiled","hybrid") and report["isa"]=="scalar":continue
        ns=p["ns"][distribution];size=p["object_o3_bytes"]
        if not math.isfinite(ns) or ns<=0 or type(size) is not int or size<=0:
            raise ValueError("invalid measurements")
        if max_bytes is not None and size>max_bytes:continue
        if max_ns is not None and ns>max_ns:continue
        candidates.append(((ns,size,mode) if objective=="speed" else (size,ns,mode),mode))
    if not candidates:raise ValueError("no measured profile satisfies constraints")
    return min(candidates)[1]

def header(report,case_name,name,mode):
    case=report["cases"][case_name]
    code=generate_adaptive(case["schema"],case["word"],name,consumer=case["consumer"],support_profile=mode)
    guard=""
    if mode in ("tiled","hybrid"):
        if report["isa"]=="avx2":
            guard='#if !defined(__AVX2__)\n#error "Selected profile requires AVX2"\n#endif\n'
        elif report["isa"]=="neon":
            guard='#if !defined(__aarch64__) || !(defined(__ARM_NEON) || defined(__ARM_NEON__))\n#error "Selected profile requires AArch64 NEON"\n#endif\n'
        else:raise ValueError("invalid SIMD target")
    return "/* Offline measured adaptive support profile: "+mode+"; remeasure on a different target. */\n"+guard+code

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path);p.add_argument("case");p.add_argument("output",type=Path)
    p.add_argument("--name",default="nice_schema")
    p.add_argument("--distribution",choices=("uniform","sparse90","sparse50","runs32"),required=True)
    p.add_argument("--objective",choices=("speed","size"),default="speed")
    p.add_argument("--max-bytes",type=int);p.add_argument("--max-ns",type=float)
    a=p.parse_args()
    if a.max_bytes is not None and a.max_bytes<1:p.error("positive size limit required")
    if a.max_ns is not None and (not math.isfinite(a.max_ns) or a.max_ns<=0):p.error("positive finite time required")
    report=json.loads(a.report.read_text())
    mode=select(report,a.case,a.distribution,a.objective,a.max_bytes,a.max_ns)
    a.output.write_text(header(report,a.case,a.name,mode),encoding="utf-8")
    print("Selected adaptive support profile",mode)
