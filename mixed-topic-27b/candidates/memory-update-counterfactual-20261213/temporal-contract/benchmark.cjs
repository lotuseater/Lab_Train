function run(){
let seed=180673;function rand(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed>>>12)%n;}
let rows=[],checks=0;
for(const K of [64,4096])for(const N of [20,500,2000])for(const lookback of [0,8,64,512]){
let total=0,latestOK=0,tailOK=0,tailKnown=0,unknown=0,live=0,peak=0,known=0;
for(let ep=0;ep<48;ep++){
 const events=Array.from({length:N},()=>[rand(K),rand(5)]), curr=new Map(),versions=new Map();
 for(let i=0;i<N;i++){const [k,v]=events[i];if(v===0)curr.delete(k);else curr.set(k,v);if(!versions.has(k))versions.set(k,[]);versions.get(k).push([i,v]);peak=Math.max(peak,curr.size);}
 live+=curr.size;
 for(let j=0;j<64;j++){const t=Math.max(0,N-1-lookback),k=j%4===0?K+rand(K):j%4===1?events[t][0]:rand(K);let truth=0;for(let i=0;i<=t;i++)if(events[i][0]===k)truth=events[i][1];
 const hist=versions.get(k)||[];let lo=0,hi=hist.length;while(lo<hi){const m=(lo+hi)>>1;if(hist[m][0]<=t)lo=m+1;else hi=m;}let exact=lo?hist[lo-1][1]:0;if(exact!==truth)throw Error('version mismatch');checks++;
 const latest=curr.get(k)||0;latestOK+=+(latest===truth);unknown+=+(truth===0);known+=+(truth!==0);
 // Last 32 events plus latest state can answer if no later modification, or retained predecessor exists. Otherwise abstain.
 const last=hist.at(-1);let answer;
 if(!last||last[0]<=t)answer=latest;
 else {const prev=hist.filter(([i])=>i>=N-32&&i<=t).at(-1);if(prev)answer=prev[1];}
 if(answer!==undefined){if(answer!==truth)throw Error('tail certificate mismatch');tailKnown++;tailOK++;checks++;}
 total++;
 }
}
rows.push({K,N,lookback,total,latest_correct:latestOK,unknown,known,tail_certified:tailKnown,tail_correct:tailOK,mean_live:live/48,peak_live:peak});
}
return {checks,rows};}
if(require.main===module)console.log(JSON.stringify(run(),null,2));
module.exports={run};
