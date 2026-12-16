function run(){
let seed=0;
function rnd(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed>>>8)%n;}
const rows=[];let checks=0;
const arms=['fifo','partition','adaptive'];
const N=1024;
for(const K of [64,256])for(const B of [128,256])for(const mode of ['uniform','aligned-hot','opposed-hot','query-shift','write-query-shift']){
 const tallies=Object.fromEntries(arms.map(a=>[a,[0,1].map(()=>({answered:0,correct:0,knownAnswered:0,unknownAnswered:0}))]));
 const denominators=[0,1].map(()=>({total:0,known:0,unknown:0}));
 let costs=Object.fromEntries(arms.map(a=>[a,{candidates:0,scored:0,retained:0}]));
 for(let ep=0;ep<16;ep++){
  seed=(Math.imul(ep+1,0x9e3779b1)^Math.imul(K,7919)^Math.imul(B,65537)^Math.imul(['uniform','aligned-hot','opposed-hot','query-shift','write-query-shift'].indexOf(mode)+1,54321))>>>0;
  const make=a=>{const slots=B-(a==='adaptive'?K/4:0);return {slots,value:new Int32Array(K),start:new Int32Array(K),key:new Int32Array(slots).fill(-1),from:new Int32Array(slots),to:new Int32Array(slots),old:new Int32Array(slots),demand:a==='adaptive'?new Float32Array(K):null,ptr:0};};
  const stores=Object.fromEntries(arms.map(a=>[a,make(a)]));
  const events=[];
  function hot(group){return rnd(5)<4?group*(K/8)+rnd(K/8):rnd(K);}
  function score(m,k,f,t,now){return (1+m.demand[k])*(1+Math.min(t-f,256)/32)/(1+(now-t)/128);}
  function query(m,k,t){if(k>=K)return 0;if(t>=m.start[k])return m.value[k];for(let z=0;z<m.slots;z++)if(m.key[z]===k&&m.from[z]<=t&&t<m.to[z])return m.old[z];return -1;}
  for(let i=1;i<=N;i++){
   const phase=+(i>N/2);
   const wgroup=mode==='write-query-shift'&&phase?4:0;
   const qgroup=mode==='opposed-hot'?4:((mode==='query-shift'||mode==='write-query-shift')&&phase?4:0);
   const k=mode==='uniform'?rnd(K):hot(wgroup),v=rnd(5);events.push([k,v]);
   for(const a of arms){
    const m=stores[a];if(m.value[k]===v)continue;
    const c=costs[a];c.candidates++;
    let slot=-1;
    if(a==='fifo')slot=m.ptr++%m.slots;
    else if(a==='partition'){
     const buckets=Math.min(K,m.slots),bucket=k%buckets,lo=Math.floor(bucket*m.slots/buckets),hi=Math.floor((bucket+1)*m.slots/buckets);slot=lo;
     for(let z=lo;z<hi;z++)if(m.to[z]<m.to[slot])slot=z;
    }else{
     let low=Infinity;
     for(let z=0;z<m.slots;z++){
      if(m.key[z]<0){slot=z;low=-Infinity;break;}
      const s=score(m,m.key[z],m.from[z],m.to[z],i);c.scored++;
      if(s<low){slot=z;low=s;}
     }
     const candidate=score(m,k,m.start[k],i,i);c.scored++;
     if(candidate<low)slot=-1;
    }
    if(slot>=0){m.key[slot]=k;m.from[slot]=m.start[k];m.to[slot]=i;m.old[slot]=m.value[k];c.retained++;}
    m.start[k]=i;m.value[k]=v;
   }
   if(i%16!==0)continue;
   const m=stores.adaptive;
   for(let z=0;z<K;z++)m.demand[z]*=0.9;
   for(let j=0;j<8;j++){
    const lag=[8,64,256,512][j%4],t=Math.max(0,i-lag);
    const key=j===0?K+rnd(K):(mode==='uniform'?rnd(K):hot(qgroup));
    let truth=0;for(let z=0;z<t;z++)if(events[z][0]===key)truth=events[z][1];
    const d=denominators[phase];d.total++;d.known+=+(truth!==0);d.unknown+=+(truth===0);
    for(const a of arms){
     const got=query(stores[a],key,t);if(got===-1)continue;
     if(got!==truth)throw Error('incorrect certificate');checks++;
     const x=tallies[a][phase];x.answered++;x.correct++;x.knownAnswered+=+(truth!==0);x.unknownAnswered+=+(truth===0);
    }
    // Only observed query key, never oracle answer or future query, updates demand.
    if(key<K)m.demand[key]++;
   }
  }
 }
 rows.push({K,B,N,mode,episodes:16,queriesPerEpisode:512,backingBytes:8*K+16*B,adaptiveSlots:B-K/4,denominators,tallies,costs});
}
return {checks,rows,score:'(1+decayed observed query count)*(1+min(interval length,256)/32)/(1+age/128); fixed prospectively, no tuning',memory:'FIFO/partition 8K+16B; adaptive 12K+16*(B-K/4), equal backing bytes; scalar overhead excluded',oracle:'forward replay through requested t; query arms have bounded arrays only'};
}

if(require.main===module)console.log(JSON.stringify(run(),null,2));
module.exports={run};
