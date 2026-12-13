function run(){
let seed=917233;function rnd(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed>>>12)%n;}
const rows=[];let checks=0;
for(const K of [64,512])for(const N of [256,2048])for(const B of [64,256])for(const lag of [8,64,512]){
 const arms=['global','perkey','hybrid'];const tally=Object.fromEntries(arms.map(a=>[a,{answered:0,correct:0,knownAnswered:0,unknownAnswered:0}]));
 let total=0,known=0,unknown=0;
 for(let ep=0;ep<24;ep++){
  // Each slot is the previous value and the time interval during which it was valid.
  const make=()=>({value:new Int32Array(K),start:new Int32Array(K),key:new Int32Array(B).fill(-1),from:new Int32Array(B),to:new Int32Array(B),old:new Int32Array(B),ptr:0});
  const stores=Object.fromEntries(arms.map(a=>[a,make()]));const events=[];
  for(let i=1;i<=N;i++){
   const k=rnd(K),v=rnd(5);events.push([k,v]);
   for(const a of arms){
    const m=stores[a];if(m.value[k]===v)continue;
    let slot;
    if(a==='global'){slot=m.ptr++%B;}
    else if(a==='perkey'){
     // hashed key partition, at least one slot per bucket; no uncharged per-key counters
     const buckets=Math.min(K,B),bucket=k%buckets,lo=Math.floor(bucket*B/buckets),hi=Math.floor((bucket+1)*B/buckets);
     slot=lo;for(let z=lo;z<hi;z++)if(m.to[z]<m.to[slot])slot=z;
    }else{
     // Half global recent; half hashed partition storing an older evicted interval.
     const half=B/2;slot=m.ptr++%half;
     if(m.key[slot]>=0){const buckets=Math.min(K,half),bucket=m.key[slot]%buckets,lo=half+Math.floor(bucket*half/buckets),hi=half+Math.floor((bucket+1)*half/buckets);
      let dst=lo;for(let z=lo;z<hi;z++)if(m.to[z]<m.to[dst])dst=z;
      for(const field of ['key','from','to','old'])m[field][dst]=m[field][slot];
     }
    }
    m.key[slot]=k;m.from[slot]=m.start[k];m.to[slot]=i;m.old[slot]=m.value[k];m.start[k]=i;m.value[k]=v;
   }
  }
  // Store query consumes bounded arrays only, never accesses events.
  function query(m,k,t){if(k>=K)return 0;if(t>=m.start[k])return m.value[k];for(let z=0;z<B;z++)if(m.key[z]===k&&m.from[z]<=t&&t<m.to[z])return m.old[z];return -1;}
  for(let j=0;j<64;j++){
   const t=Math.max(0,N-lag),k=j%4===0?K+rnd(K):j%4===1&&t>0?events[t-1][0]:rnd(K);let truth=0;
   for(let i=0;i<t;i++)if(events[i][0]===k)truth=events[i][1];total++;known+=+(truth!==0);unknown+=+(truth===0);
   for(const a of arms){const v=query(stores[a],k,t);if(v===-1)continue;const x=tally[a];x.answered++;x.correct+=+(v===truth);x.knownAnswered+=+(truth!==0);x.unknownAnswered+=+(truth===0);checks++;if(v!==truth)throw Error('incorrect certificate');}
  }
 }
 rows.push({K,N,B,lag,total,known,unknown,backingBytes:8*K+16*B,scalarCounterBytesExcluded:8,arms:tally});
}
return {checks,rows};
}
if(require.main===module)console.log(JSON.stringify(run(),null,2));
module.exports={run};
