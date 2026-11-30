"""Compare portable C with the exact native Genesis A2 reference."""
import ctypes as C
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/"reference/genesis/adaptive/blocks"
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    lib=tmp/"libniron_nice.so"
    sp.run(["cc","-std=c99","-O2","-shared","-fPIC","-I",str(ROOT/"include"),
            str(ROOT/"src/niron_nice.c"),"-o",str(lib)],check=True)
    d=C.CDLL(str(lib))
    d.niron_nice_encode.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]
    d.niron_nice_decode.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]
    def materialize(path,name):
        p=tmp/name
        p.write_bytes(bytes.fromhex(path.read_text()))
        p.chmod(0o700)
        return p
    enc=materialize(REF/"x86_64-linux.hex","encode")
    dec=materialize(REF/"decode/x86_64-linux.hex","decode")
    rng=random.Random(826)
    cases=0
    for n in [*range(33),127,255,256,257,511,512,513,1024,21845]:
        for p in (0,.15,.3,1,"cluster"):
            raw=bytes(x for i in range(n) for x in (rng.randrange(256),rng.randrange(1,21) if ((i//256)%2 if p=="cluster" else rng.random()<p) else 0))
            for mask in (1,2,4,8,16,31):
                want=sp.run([enc],input=struct.pack("<3Q",n,46430,mask)+raw,capture_output=True,check=False)
                buf=C.create_string_buffer(46430)
                w=C.c_size_t()
                rc=d.niron_nice_encode(raw,len(raw),mask,buf,len(buf),C.byref(w))
                assert (rc,buf.raw[:w.value])==(want.returncode,want.stdout),(n,p,mask,rc,want.returncode)
                if rc==0:
                    out=C.create_string_buffer(43690)
                    assert d.niron_nice_decode(want.stdout,len(want.stdout),out,len(out),C.byref(w))==0
                    assert out.raw[:w.value]==raw
                    assert sp.check_output([dec],input=want.stdout)==raw
                cases+=1
    print("Exact Genesis A2 interoperability:",cases,"cases")
