function run(timing=true){
let s=563221;const rand=n=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return (s>>>12)%n;};
const cells=[];let checks=0,sink=0;
function scan(e,k,n){let keys=new Int32Array(n),vals=new Int32Array(n),p=0,z=0;for(const [op,a,b] of e){if(op===0){keys[p]=a;vals[p++]=b;}else{let v=b; if(v===-2){v=-1;for(let i=p-1;i>=0;i--)if(keys[i]===a){v=vals[i];break;}}z=z*31+v|0;}}return z;}
function indexed(e,k,n){let vals=new Int32Array(n),pos=new Int32Array(k),p=0,z=0;pos.fill(-1);for(const [op,a,b] of e){if(op===0){vals[p]=b;pos[a]=p++;}else{let v=b===-2?(pos[a]===-1?-1:vals[pos[a]]):b;z=z*31+v|0;}}return z;}
function dense(e,k,n){let vals=new Int32Array(k),z=0;vals.fill(-1);for(const [op,a,b] of e){if(op===0)vals[a]=b;else{let v=b===-2?vals[a]:b;z=z*31+v|0;}}return z;}
const arms={scan,indexed,dense};
for(const k of [16,128,1024])for(const n of [100,2000])for(const q of [1,8,32]){
const es=Array.from({length:16},()=>{let e=[];for(let i=0;i<n;i++){e.push([0,rand(k),rand(5)-1]);if((i+1)%8===0)for(let j=0;j<q;j++)e.push([1,rand(k),rand(8)===0?rand(4):-2]);}return e;});
for(const e of es){let a=scan(e,k,n);for(const f of [indexed,dense]){if(f(e,k,n)!==a)throw Error('mismatch');checks++;}}
const repeats=Math.max(8,Math.ceil(120000/(16*n*(1+q/8))));const samples={scan:[],indexed:[],dense:[]};
if(timing)for(let b=0;b<7;b++)for(let i=0;i<3;i++){let name=Object.keys(arms)[(i+b)%3],t=Date.now();for(let j=0;j<repeats;j++)for(const e of es)sink=(sink+arms[name](e,k,n))|0;if(b>1)samples[name].push(Date.now()-t);}
const median=Object.fromEntries(Object.entries(samples).map(([k,v])=>[k,v.slice().sort((a,b)=>a-b)[2]]));
cells.push({keys:k,writes:n,queries_per_8_writes:q,queries_per_episode:Math.floor(n/8)*q,episodes:16,repeats,median,samples,backing_bytes:{scan:8*n,indexed:4*(n+k),dense:4*k}});
}return {checks,sink,cells,clock:'local V8 Date.now; 2 warmup, 5 rotated batches; pre-parsed input resident for all arms; allocated typed-array bytes only; checksum equality is not per-query validation.'};}
if(require.main===module)console.log(JSON.stringify(run(),null,2));
module.exports={run};
