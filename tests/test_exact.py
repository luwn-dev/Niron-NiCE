"""Independent arbitrary-precision oracle; no shared ranking implementation."""
import ctypes as C
from pathlib import Path
import math
import random
import itertools
import subprocess as sp
import tempfile
ROOT=Path(__file__).resolve().parents[1]
U=C.c_uint64
class Plan(C.Structure):
    _fields_=[("radix",U*64),("reciprocal",U*64),("max_rank",U),("count",C.c_uint),("width",C.c_uint)]
with tempfile.TemporaryDirectory() as tmp:
    so=Path(tmp)/"exact.so"
    sp.run(["cc","-std=c99","-O2","-shared","-fPIC","-I",str(ROOT/"include"),str(ROOT/"src/niron_nice_exact.c"),"-o",str(so)],check=True)
    lib=C.CDLL(str(so))
    init=lib.niron_nice_mr64_init; init.argtypes=[C.POINTER(Plan),C.POINTER(U),C.c_uint]
    rank=lib.niron_nice_mr64_rank; rank.argtypes=[C.POINTER(Plan),C.POINTER(U),C.POINTER(U)]
    unrank=lib.niron_nice_mr64_unrank; unrank.argtypes=[C.POINTER(Plan),U,C.POINTER(U)]
    sr=lib.niron_nice_sparse8_rank; sr.argtypes=[C.c_uint,C.c_uint,C.c_void_p,C.POINTER(U)]
    su=lib.niron_nice_sparse8_unrank; su.argtypes=[C.c_uint,C.c_uint,U,C.c_void_p]
    sw=lib.niron_nice_sparse8_width; sw.argtypes=[C.c_uint,C.c_uint,C.POINTER(C.c_uint)]
    rng=random.Random(826)
    p=Plan(); result=U(); cases=0
    schemas=[[],[1]*64,[2]*64,[2**32]*2,[2**64-1],[5376]*5,[21]*14,[3,5,7,11,13,17,19]]
    for _ in range(3000):
        rad=[]; product=1
        for _ in range(rng.randrange(1,65)):
            d=rng.randrange(1,min(2**64-1,2**64//product)+1)
            rad.append(d);product*=d
        schemas.append(rad)
    for rad in schemas:
        n=len(rad); a=(U*n)(*rad)
        product=math.prod(rad)
        assert init(C.byref(p),a,n)==0
        assert p.max_rank==product-1 and p.width==(product-1).bit_length()
        for i,d in enumerate(rad):
            assert p.reciprocal[i]==(0 if d==1 else 2**64//d)
        for x in [0,product-1,rng.randrange(product),rng.randrange(product)]:
            out=(U*n)()
            assert unrank(C.byref(p),x,out)==0
            want=[]; rest=x
            for d in rad: rest,v=divmod(rest,d);want.append(v)
            assert list(out)==want and rest==0
            assert rank(C.byref(p),out,C.byref(result))==0 and result.value==x
            cases+=1
    for n in range(9):
        for s in range(n+1):
            total=math.comb(n,s)*20**s
            w=C.c_uint()
            assert sw(n,s,C.byref(w))==0 and w.value==(total-1).bit_length()
            # Independent colex ordering from sorted binary masks.
            masks=sorted(sum(1<<i for i in p) for p in itertools.combinations(range(n),s))
            for _ in range(100):
                cat=bytearray(n); mask=rng.choice(masks); ds=[]
                for i in range(n):
                    if mask>>i&1: cat[i]=rng.randrange(1,21);ds.append(cat[i]-1)
                wanted=masks.index(mask)*20**s+sum(d*20**i for i,d in enumerate(ds))
                out=C.create_string_buffer(n)
                assert sr(n,s,bytes(cat),C.byref(result))==0 and result.value==wanted
                assert su(n,s,wanted,out)==0 and out.raw==bytes(cat)
                cases+=1
    print("Independent exact-ranking oracle:",cases,"cases")
