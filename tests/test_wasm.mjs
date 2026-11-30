import fs from 'node:fs';
import assert from 'node:assert/strict';
const {instance}=await WebAssembly.instantiate(fs.readFileSync('build-wasm/niron_nice.wasm'),{});
const e=instance.exports;
const start=(Number(e.__heap_base.value)+7)&~7;
const src=start, dst=start+43696, out=dst+46432, result=out+43696;
const needed=result+8;
if(e.memory.buffer.byteLength<needed) e.memory.grow(Math.ceil((needed-e.memory.buffer.byteLength)/65536));
const b=new Uint8Array(e.memory.buffer);
const view=new DataView(e.memory.buffer);
for(let n of [0,1,5,8,256,257,1024,21845]){
    for(let i=0;i<n;i++){b[src+2*i]=i&255;b[src+2*i+1]=(Math.floor(i/256)%2)?20:0;}
    assert.equal(e.niron_nice_encode(src,n*2,31,dst,46430,result),0);
    const size=view.getUint32(result,true);
    assert.equal(e.niron_nice_validate(dst,size,result),0);
    assert.equal(view.getUint32(result,true),n);
    assert.equal(e.niron_nice_decode(dst,size,out,43690,result),0);
    assert.equal(view.getUint32(result,true),n*2);
    assert.deepEqual(b.slice(out,out+n*2),b.slice(src,src+n*2));
    assert.equal(e.niron_nice_validate(dst,size-1,result),2);
}
console.log("Freestanding WASM round trips and truncation checks passed");
