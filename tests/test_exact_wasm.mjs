import fs from 'node:fs';
import assert from 'node:assert/strict';
const {instance}=await WebAssembly.instantiate(fs.readFileSync('build-wasm/niron_nice_exact.wasm'),{});
const e=instance.exports;
const start=(Number(e.__heap_base.value)+7)&~7;
const plan=start,rad=plan+1040,digits=rad+512,out=digits+512,rank=out+512,buf=rank+8;
const end=buf+32;
if(e.memory.buffer.byteLength<end)e.memory.grow(Math.ceil((end-e.memory.buffer.byteLength)/65536));
const bytes=new Uint8Array(e.memory.buffer),view=new DataView(e.memory.buffer);
const put=(p,v)=>view.setBigUint64(p,v,true),get=p=>view.getBigUint64(p,true);
for(const [bases,values] of [
  [[5376n,5376n,5376n,5376n,5376n],[5375n,123n,0n,42n,5375n]],
  [[2n**32n,2n**32n],[2n**32n-1n,2n**32n-1n]],
  [[1n,1n,1n],[0n,0n,0n]],
  [[2n**64n-1n],[2n**64n-2n]]
]){
  bases.forEach((v,i)=>put(rad+8*i,v));values.forEach((v,i)=>put(digits+8*i,v));
  assert.equal(e.niron_nice_mr64_init(plan,rad,bases.length),0);
  let expected=0n;
  for(let i=bases.length-1;i>=0;i--)expected=expected*bases[i]+values[i];
  assert.equal(e.niron_nice_mr64_rank(plan,digits,rank),0);
  assert.equal(get(rank),expected);
  assert.equal(e.niron_nice_mr64_unrank(plan,expected,out),0);
  values.forEach((v,i)=>assert.equal(get(out+8*i),v));
  for(let offset=0;offset<8;offset++){
    bytes.fill(0xa5,buf,buf+32);
    assert.equal(e.niron_nice_mr64_encode(plan,digits,buf,32,offset),0);
    assert.equal(e.niron_nice_mr64_decode(plan,buf,32,offset,out),0);
    values.forEach((v,i)=>assert.equal(get(out+8*i),v));
    assert.equal(bytes[buf+31],0xa5);
  }
}
bytes.set([0,20,0,0,1,0,0,0],buf);
assert.equal(e.niron_nice_sparse8_rank(8,2,buf,rank),0);
assert.equal(e.niron_nice_sparse8_unrank(8,2,get(rank),out),0);
assert.deepEqual(bytes.slice(buf,buf+8),bytes.slice(out,out+8));
console.log("Freestanding exact WASM: MR64 full range, dense bit packing, sparse ranks");
