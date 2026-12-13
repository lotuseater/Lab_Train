function run(){
let s=712339;function rand(n){s=(Math.imul(s,1664525)+1013904223)>>>0;return (s>>>12)%n;}
const cells=[];let checks=0,sink=0;
function scan(h,qs){return qs.map(([k,cur])=>{if(cur!==null)return cur;for(let i=h.length-1;i>=0;i--)if(h[i][0]===k)return h[i][1];return -1;});}
function indexed(h,qs){const idx=new Map();for(let i=0;i<h.length;i++){const k=h[i][0];let a=idx.get(k);if(!a)idx.set(k,a=[]);a.push(i);}return qs.map(([k,cur])=>cur!==null?cur:idx.has(k)?h[idx.get(k).at(-1)][1]:-1);}
function online(h,qs){const m=new Map();for(const [k,v] of h){if(v===-1)m.delete(k);else m.set(k,v);}return qs.map(([k,cur])=>cur!==null?cur:m.get(k)??-1);}
const arms={scan,indexed,online};
for(const len of [5,20,100,500,2000])for(const qn of [1,4,16,64]){
const episodes=Array.from({length:32},()=>{const h=Array.from({length:len},()=>[rand(64),rand(5)-1]);const qs=Array.from({length:qn},()=>[rand(80),rand(8)===0?rand(4):null]);return {h,qs};});
for(const {h,qs} of episodes){const expected=scan(h,qs);for(const f of [indexed,online]){const got=f(h,qs);for(let j=0;j<qn;j++){if(got[j]!==expected[j])throw Error('mismatch');checks++;}}}
const reps=Math.max(20,Math.ceil(1000000/(32*(len+qn*64))));
const times={scan:[],indexed:[],online:[]};
for(let b=0;b<7;b++){const order=Object.keys(arms);for(let j=0;j<3;j++){const n=order[(j+b)%3];const f=arms[n];const start=Date.now();for(let k=0;k<reps;k++)for(const {h,qs} of episodes){const a=f(h,qs);for(const v of a)sink+=v+1;}const dt=Date.now()-start;if(b>1)times[n].push(dt);}}
const median=Object.fromEntries(Object.entries(times).map(([k,v])=>[k,v.slice().sort((a,b)=>a-b)[2]]));
cells.push({len,queries:qn,episodes:32,reps,times,median});
}
return {checks,sink,cells,clock:'Date.now ms; pre-parsed synthetic events; build/reset and reads included; generation excluded; 2 warmup and 5 timed batches rotating order. Millisecond resolution limits small cells.'};
}
if(require.main===module)console.log(JSON.stringify(run(),null,2));
module.exports={run};
