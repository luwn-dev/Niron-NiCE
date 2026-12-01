#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from select_support import select,header
r={"version":1,"isa":"avx2","profiles":{"0":{"uniform":10,"sparse":2,"object_bytes":300},"1":{"uniform":8,"sparse":3,"object_bytes":450},"2":{"uniform":7,"sparse":7,"object_bytes":400},"3":{"uniform":1,"sparse":1.5,"object_bytes":900}}}
assert select(r,"uniform")==3
assert select(r,"sparse","size")==0
assert select(r,"uniform",max_bytes=500)==2
assert select(r,"sparse",max_bytes=500)==0
assert select(r,"uniform","size",max_ns=8)==2
assert "__AVX2__" in header(r,3)
try:select(r,"uniform",max_bytes=299)
except ValueError:pass
else:raise AssertionError("infeasible")
r["isa"]="scalar"
assert select(r,"uniform")==2
print("Measured support selection budgets passed")
