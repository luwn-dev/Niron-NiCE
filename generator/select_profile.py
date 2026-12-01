#!/usr/bin/env python3
"""Offline measured selection; no runtime probing or change to wire format."""
import argparse
import json
import math
from pathlib import Path
from schema import generate

PROFILES={"nice":"","tree":"_tree","simd":"_simd"}

def select(case, objective="speed", max_bytes=None, max_ns=None):
    """Select a measured non-dominated same-wire decoder under hard limits."""
    if objective not in ("speed","size"):raise ValueError("invalid objective")
    candidates=[]
    for mode,suffix in PROFILES.items():
        p=case["profiles"].get(mode)
        if p is None:continue
        ns=p["ns_per_row"];size=p["object_bytes"]
        if not math.isfinite(ns) or ns<=0 or type(size) is not int or size<=0:
            raise ValueError("invalid measurement")
        if max_bytes is not None and size>max_bytes:continue
        if max_ns is not None and ns>max_ns:continue
        candidates.append(((ns,size,mode) if objective=="speed" else (size,ns,mode),mode))
    if not candidates:raise ValueError("no measured profile satisfies constraints")
    return min(candidates)[1]

def header(report,case_name,name,objective,max_bytes,max_ns):
    if report["version"]!=1:raise ValueError("unsupported measurement version")
    case=report["cases"][case_name]
    mode=select(case,objective,max_bytes,max_ns)
    code=generate(case["schema"],case["word"],name)
    # Reject accidental compilation of a selected vector profile without
    # the measured ISA. Other CPU/compiler differences still require remeasure.
    guard=""
    if mode=="simd":
        if "-mavx2" in report["flags"]:
            guard='#if !defined(__AVX2__)\n#error "Selected profile requires AVX2"\n#endif\n'
        elif report["machine"] in ("aarch64","arm64"):
            guard='#if !defined(__aarch64__) || !(defined(__ARM_NEON) || defined(__ARM_NEON__))\n#error "Selected profile requires AArch64 NEON"\n#endif\n'
        else:
            raise ValueError("unknown SIMD measurement ISA")
    entry=f"static inline int {name}_unpack_selected(const uint8_t *src,size_t len,size_t n,uint64_t *out,size_t elements) {{\n    return {name}_unpack{PROFILES[mode]}(src,len,n,out,elements);\n}}\n"
    if not code.endswith("#endif\n"):raise ValueError("unexpected generator output")
    return code[:-7]+f"/* Offline measured profile: {mode}. Remeasure on a different target. */\n"+guard+entry+"#endif\n",mode

def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path);p.add_argument("case");p.add_argument("output",type=Path)
    p.add_argument("--name",default="nice_schema")
    p.add_argument("--objective",choices=("speed","size"),default="speed")
    p.add_argument("--max-bytes",type=int)
    p.add_argument("--max-ns",type=float)
    a=p.parse_args()
    if a.max_bytes is not None and a.max_bytes<1:p.error("positive byte limit required")
    if a.max_ns is not None and (not math.isfinite(a.max_ns) or a.max_ns<=0):p.error("positive finite time limit required")
    code,mode=header(json.loads(a.report.read_text()),a.case,a.name,a.objective,a.max_bytes,a.max_ns)
    a.output.write_text(code,encoding="utf-8")
    print("Selected",mode)

if __name__=="__main__":main()
