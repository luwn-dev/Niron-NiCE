#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"generator"))
from select_adaptive_support import select,header
r={"version":1,"isa":"avx2","cases":{"s":{"schema":[3]*40,"word":64,"consumer":"u8","profiles":{
    "scalar":{"ns":{"sparse90":10},"object_o3_bytes":4000},
    "compact":{"ns":{"sparse90":12},"object_o3_bytes":3500},
    "tiled":{"ns":{"sparse90":6},"object_o3_bytes":6000}}}}}
assert select(r,"s","sparse90")=="tiled"
assert select(r,"s","sparse90",max_bytes=5000)=="scalar"
assert select(r,"s","sparse90","size")=="compact"
assert "__AVX2__" in header(r,"s","chosen","tiled")
try:select(r,"s","sparse90",max_ns=5)
except ValueError:pass
else:raise AssertionError("infeasible")
r["isa"]="scalar"
assert select(r,"s","sparse90")=="scalar"
print("Adaptive support selection budgets passed")
