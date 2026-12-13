function run(){
let seed=713213;function rnd(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed>>>12)%n;}
const cells=[];let checks=0,sink=0;
function evalArm(ep,mode,K){const {events,queries}=ep,N=events.length;
 const hk=mode==='online'?null:new Int32Array(N),hv=mode==='online'?null:new Int32Array(N), state=mode==='scan'?null:new Int32Array(K);
 let j=0;const out=[];for(let i=0;i<N;i++){const [key,val]=events[i];
 if(hk){hk[i]=key;hv[i]=val;}if(mode==='index')state[key]=i+1;else if(mode==='online')state[key]=val;
 while(j<queries.length&&queries[j][0]===i){const [,q,override]=queries[j++];let v=0;
 if(override!==0)v=override;else if(q<K){if(mode==='online')v=state[q];else if(mode==='index'){const pos=state[q];v=pos?hv[pos-1]:0;}else{for(let p=i;p>=0;p--)if(hk[p]===q){v=hv[p];break;}}}
 out.push(v);}}
 if(j!==queries.length)throw Error('lost query');return out;
}
function oracle(ep){return ep.queries.map(([i,k,o])=>{if(o)return o;let v=0;for(let j=0;j<=i;j++)if(ep.events[j][0]===k)v=ep.events[j][1];return v;});}
for(const K of [64,4096])for(const N of [20,500,2000])for(const Q of [1,16,64])for(const mix of ['uniform','recent']){
 const episodes=Array.from({length:24},()=>{const events=Array.from({length:N},()=>[rnd(K),rnd(5)]);const queries=Array.from({length:Q},(_,j)=>{const i=Math.ceil((j+1)*N/Q)-1;const k=rnd(5)===0?K+rnd(K):mix==='recent'?events[Math.max(0,i-rnd(8))][0]:rnd(K);return [i,k,rnd(8)===0?1+rnd(4):0]});return {events,queries};});
 const arms=['scan','index','online'];let count={deleted:0,miss:0,override:0};
 for(const ep of episodes){const truth=oracle(ep);count.deleted+=ep.events.filter(e=>!e[1]).length;count.miss+=truth.filter(x=>!x).length;count.override+=ep.queries.filter(q=>q[2]).length;for(const m of arms){const got=evalArm(ep,m,K);if(got.length!==truth.length)throw Error('length');for(let i=0;i<Q;i++){if(got[i]!==truth[i])throw Error('mismatch');checks++;}}}
 const reps=Math.max(16,Math.ceil(550000/(24*(N+Q*32+K/4))));
 const times={scan:[],index:[],online:[]};for(let b=0;b<7;b++)for(let j=0;j<3;j++){const m=arms[(j+b)%3];const start=Date.now();for(let r=0;r<reps;r++)for(const ep of episodes)for(const v of evalArm(ep,m,K))sink+=v;if(b>=2)times[m].push(Date.now()-start);}
 const median=Object.fromEntries(arms.map(m=>[m,times[m].slice().sort((a,b)=>a-b)[2]]));
 cells.push({K,N,Q,mix,episodes:24,reps,count,bytes:{scan:8*N,index:8*N+4*K,online:4*K},times,median});
}
return {checks,sink,cells,clock:'Date.now ms; pre-parsed stream; every arm builds/reset state, processes every event, interleaves queries; 2 warmup and 5 rotating-order measured batches; output materialization counted; typed-array backing bytes only, excludes JS headers, input/output and runtime.'};
}
if(require.main===module)console.log(JSON.stringify(run(),null,2));
module.exports={run};
