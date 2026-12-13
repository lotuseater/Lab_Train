function run(timing=true){
const modes=['uniform','aligned-hot','opposed-hot','query-shift','write-query-shift'], names=['fifo','sample8','sample16','scan8reduced','index8'], rows=[];
let checks=0, sink=0;
function gen(K,B,mode,ep){
 let seed=(Math.imul(ep+101,0x9e3779b1)^Math.imul(K,7919)^Math.imul(B,65537)^Math.imul(modes.indexOf(mode)+1,54321))>>>0;
 function rnd(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed>>>8)%n;}
 function hot(group){return rnd(5)<4?group*(K/8)+rnd(K/8):rnd(K);}
 const events=[], batches=[], truth=[];
 for(let i=1;i<=1024;i++){
  const phase=+(i>512),wg=mode==='write-query-shift'&&phase?4:0,qg=mode==='opposed-hot'?4:((mode==='query-shift'||mode==='write-query-shift')&&phase?4:0);
  events.push([mode==='uniform'?rnd(K):hot(wg),rnd(5)]);
  if(i%16)continue;
  const qs=[];
  for(let j=0;j<8;j++){const t=Math.max(0,i-[8,64,256,512][j%4]),k=j===0?K+rnd(K):(mode==='uniform'?rnd(K):hot(qg));
   let v=0;for(let z=0;z<t;z++)if(events[z][0]===k)v=events[z][1];
   qs.push([k,t]);truth.push(v);
  }batches.push(qs);
 }return {input:{events,batches},truth};
}
function arm(input,K,B,name,episode){
 const adaptive=name!=='fifo',indexed=name==='index8',reduced=indexed||name==='scan8reduced',slots=reduced?Math.floor((16*B-8*K)/24):B-(adaptive?K/4:0), value=new Int32Array(K),start=new Int32Array(K),key=new Int32Array(slots).fill(-1),from=new Int32Array(slots),to=new Int32Array(slots),old=new Int32Array(slots),demand=adaptive?new Float32Array(K):null;
 const head=indexed?new Int32Array(K).fill(-1):null,next=indexed?new Int32Array(slots).fill(-1):null,prev=indexed?new Int32Array(slots).fill(-1):null;const padding=reduced?new Uint8Array(8*K+16*B-(12*K+16*slots+(indexed?4*K+8*slots:0))):null;let visits=0,links=0;let ptr=0,filled=0,seed=(Math.imul(episode+1,2246822519)^K^B)>>>0,scored=0,changes=0,retained=0;
 function rnd(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed>>>8)%n;}
 function score(k,f,t,now){scored++;return (1+demand[k])*(1+Math.min(t-f,256)/32)/(1+(now-t)/128);}
 function get(k,t){if(k>=K)return 0;if(t>=start[k])return value[k];if(indexed){for(let z=head[k];z!==-1;z=next[z]){visits++;if(from[z]<=t&&t<to[z])return old[z];}}else for(let z=0;z<slots;z++){visits++;if(key[z]===k&&from[z]<=t&&t<to[z])return old[z];}return -1;}
 const out=[];
 for(let i=1;i<=1024;i++){
  const [k,v]=input.events[i-1];
  if(value[k]!==v){
   changes++;let slot=-1;
   if(!adaptive)slot=ptr++%slots;
   else if(filled<slots){slot=filled++;score(k,start[k],i,i);/* full baseline counts earlier occupied entries while filling */if(name==='full')for(let z=0;z<slot;z++)score(key[z],from[z],to[z],i);}
   else{
    let low=Infinity;const count=name==='full'?slots:(reduced?8:Number(name.slice(6)));
    for(let j=0;j<count;j++){const z=name==='full'?j:rnd(slots),s=score(key[z],from[z],to[z],i);if(s<low){slot=z;low=s;}}
    if(score(k,start[k],i,i)<low)slot=-1;
   }
   if(slot>=0){if(indexed){const prior=key[slot];if(prior>=0){const a=prev[slot],b=next[slot];if(a<0)head[prior]=b;else next[a]=b;if(b>=0)prev[b]=a;links++;}const h=head[k];prev[slot]=-1;next[slot]=h;if(h>=0)prev[h]=slot;head[k]=slot;links++;}key[slot]=k;from[slot]=start[k];to[slot]=i;old[slot]=value[k];retained++;}
   start[k]=i;value[k]=v;
  }
  if(i%16===0){if(adaptive)for(let z=0;z<K;z++)demand[z]*=.9;
   for(const [q,t] of input.batches[i/16-1]){out.push(get(q,t));if(adaptive&&q<K)demand[q]++;}
  }
 }
 return {out,scored,changes,retained,visits,links,slots,bytes:value.byteLength+start.byteLength+key.byteLength+from.byteLength+to.byteLength+old.byteLength+(demand?.byteLength||0)+(head?.byteLength||0)+(next?.byteLength||0)+(prev?.byteLength||0)+(padding?.byteLength||0)};
}
for(const K of [64,256])for(const B of [128,256])for(const mode of modes){
 const eps=Array.from({length:16},(_,ep)=>gen(K,B,mode,ep));
 const denom=[0,1].map(()=>({total:0,known:0,unknown:0}));
 for(const e of eps)for(let j=0;j<e.truth.length;j++){const d=denom[+(j>=256)];d.total++;d.known+=+(e.truth[j]!==0);d.unknown+=+(e.truth[j]===0);}
 const stats={};for(let ep=0;ep<eps.length;ep++){const x=arm(eps[ep].input,K,B,'index8',ep),y=arm(eps[ep].input,K,B,'scan8reduced',ep);if(JSON.stringify(x.out)!==JSON.stringify(y.out)||x.scored!==y.scored||x.retained!==y.retained)throw Error('index changes retention');}
 for(const name of names){
  const s=stats[name]={phase:[0,1].map(()=>({answered:0,known:0,unknown:0})),scored:0,changes:0,retained:0,visits:0,links:0,slots:null,times:[]};
  for(let ep=0;ep<eps.length;ep++){
   const a=arm(eps[ep].input,K,B,name,ep);if(a.bytes!==8*K+16*B||a.out.length!==512)throw Error('budget or output length');
   s.scored+=a.scored;s.changes+=a.changes;s.retained+=a.retained;s.visits+=a.visits;s.links+=a.links;s.slots=a.slots;
   for(let j=0;j<a.out.length;j++){const v=a.out[j];if(v<0)continue;if(v!==eps[ep].truth[j])throw Error('oracle mismatch');checks++;const p=s.phase[+(j>=256)];p.answered++;p.known+=+(v!==0);p.unknown+=+(v===0);}
  }
 }
 if(timing)for(let repeat=0;repeat<3;repeat++)for(let offset=0;offset<names.length;offset++){
  const name=names[(repeat+offset)%names.length],t=Date.now();
  for(let ep=0;ep<eps.length;ep++){const a=arm(eps[ep].input,K,B,name,ep);for(const v of a.out)sink=(sink+v)|0;}
  stats[name].times.push(Date.now()-t);
 }
 for(const name of names)stats[name].median=timing?stats[name].times.slice().sort((a,b)=>a-b)[1]:null;
 rows.push({K,B,mode,bytes:8*K+16*B,denom,stats});
}
return {checks,sink,rows,freshSeedOffset:100,clock:'Date.now ms, 3 rotated timed batches after correctness warmup; pre-generated inputs, arm-only replay including state allocation, output and demand decay; excludes oracle and generation'};
}


if(require.main===module)console.log(JSON.stringify(run(),null,2));
module.exports={run};
