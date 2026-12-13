"use strict";
function direct(prior){
  let checks=0;const ck=(x,m)=>{checks++;if(!x)throw Error(m)},full=65535,pop=m=>{let n=0;for(;m;m&=m-1)n++;return n};
  // Independent orbit construction: breadth-first closure under generating transformations, not the prior permutation enumeration.
  const actions=[...Array.from({length:4},(_,b)=>Array.from({length:16},(_,x)=>x^(1<<b))),...Array.from({length:3},(_,b)=>Array.from({length:16},(_,x)=>{let a=(x>>b)&1,c=(x>>(b+1))&1;return x^((a^c)*((1<<b)|(1<<(b+1))))}))];
  function apply(m,p){let out=0;for(let a=0;a<16;a++)if(m&(1<<a))out|=1<<p[a];return out}
  let table=new Int32Array(65536).fill(-1),orbits=new Map();for(let m=0;m<=full;m++){if(table[m]>=0)continue;let q=[m];table[m]=m;for(let i=0;i<q.length;i++){let n=q[i];for(let z of [full^n,...actions.map(p=>apply(n,p))]){if(table[z]===-1){table[z]=m;q.push(z)}else ck(table[z]===m,"orbit conflict")}}orbits.set(m,q)}ck(orbits.size===prior.census.npn_classes,"NPN class count");
  const isEssential=m=>[1,2,4,8].every(b=>{for(let a=0;a<16;a++)if(Boolean(m&(1<<a))!==Boolean(m&(1<<(a^b))))return true;return false});
  let expected=[...orbits.keys()].filter(isEssential).sort((a,b)=>a-b),seen=prior.partition_classes.flat().slice().sort((a,b)=>a-b);ck(expected.join()===seen.join(),"exact independent essential class representatives");let fold=new Map(prior.partition_classes.flatMap((a,i)=>a.map(k=>[k,i])));
  for(let i=0;i<2;i++)for(let g of prior.runs[i].groups)ck(g.masks.every(m=>fold.get(table[m])===i)&&table[g.masks[0]]===g.premise_class,"prior all-role assignment");
  const hash=(x,s)=>{x=(x^s)>>>0;x=Math.imul(x^(x>>>16),0x7feb352d)>>>0;x=Math.imul(x^(x>>>15),0x846ca68b)>>>0;return (x^(x>>>16))>>>0};
  function sig(m){let a=[pop(m),0,0,0,0];for(let x=0;x<16;x++)if(m&(1<<x))for(let b=0;b<4;b++)a[b+1]+=(x>>b)&1;return a.join(",")}
  let buckets=[new Map(),new Map()];for(let m=0;m<=full;m++){let f=fold.get(table[m]);if(f===undefined)continue;let k=sig(m);if(!buckets[f].has(k))buckets[f].set(k,[]);buckets[f].get(k).push(m)}
  function neg(g,f,forbidden){let ar=buckets[fold.get(table[g])].get(sig(g));return ar.find(n=>table[n]!==table[g]&&(forbidden===null||(forbidden&~n)!==0)&&(!f||!f.has(table[n])))}
  function order(a,s){return a.slice().sort((x,y)=>hash(x,s)-hash(y,s)||x-y)}
  function render(m,cnf,s,balanced){let assignments=order(Array.from({length:16},(_,i)=>i).filter(i=>Boolean(m&(1<<i))!==cnf),s);let vars=order([0,1,2,3],s^0x1a0fce),join=(a,op)=>{if(!a.length)throw Error("empty clause");if(a.length===1)return a[0];let k=balanced?Math.floor(a.length/2):1;return `(${join(a.slice(0,k),op)}${op}${join(a.slice(k),op)})`};return join(assignments.map(x=>join(vars.map(b=>`${Boolean(x&(1<<b))===cnf?"!":""}${"DCBA"[b]}`),cnf?"|":"&")),cnf?"&":"|")}
  function parse(str){let i=0;function p(){let c=str[i++];if(c==="("){let l=p(),o=str[i++],r=p();if(!["&","|"].includes(o)||str[i++]!==")")throw Error("invalid syntax");return [o,l,r]}let neg=c==="!";if(neg)c=str[i++];let v="DCBA".indexOf(c);if(v<0)throw Error("bad var");return v*2+ +neg}let t=p();if(i!==str.length)throw Error("trailing");return t}
  function evaluate(t,x){return Array.isArray(t)?(t[0]==="&"?evaluate(t[1],x)&&evaluate(t[2],x):evaluate(t[1],x)||evaluate(t[2],x)):Boolean(x&(1<<(t>>1)))!==Boolean(t&1)}
  function mask(t){return Array.from({length:16},(_,x)=>evaluate(t,x)?1<<x:0).reduce((a,b)=>a|b,0)}
  const shape=t=>Array.isArray(t)?`(${[shape(t[1]),shape(t[2])].sort().join(t[0])})`:"x";
  const bag=t=>Array.isArray(t)?[...bag(t[1]),...bag(t[2])]:[t];
  function grams(s){let m=new Map();for(let i=0;i+2<s.length;i++){let k=s.slice(i,i+3);m.set(k,(m.get(k)||0)+1)}return m}
  const overlap=(a,b)=>{let n=0,den=0;for(let [k,v] of a){n+=Math.min(v,b.get(k)||0);den+=v}for(let v of b.values())den+=v;return 2*n/(den||1)};
  function groupFeatures(a,b,c){let p=grams(a),q=grams(b),r=grams(c);return [overlap(p,q),overlap(p,r)]}
  const groups=[],stats=[];
  for(let f=0;f<2;f++)for(let family of ["equivalence","entailment"]){let attemptedMasks=0,supersetTrials=0,fail=[],found=0;
    for(let key of prior.partition_classes[f]){let witness=null;for(let m of order(orbits.get(key),0x683d917f^key)){attemptedMasks++;if(family==="equivalence"){let n=neg(m,null,null);if(n!==undefined){witness=[m,m,n];break}}else{let rest=full^m,candidates=[];for(let s=rest;s;s=(s-1)&rest){let g=m|s;if(g!==full&&fold.get(table[g])===f&&table[g]!==key)candidates.push(g)}for(let g of order(candidates,0xbb6f17a9^m)){supersetTrials++;let n=neg(g,new Set([key]),m);if(n!==undefined){witness=[m,g,n];break}}if(witness)break}}
      if(!witness){fail.push(key);continue}let [m,g,n]=witness,base=0x6ce5d021^key^(family==="entailment"?0x789dfe:0);let F=render(m,true,base,f===1),P=render(g,false,base^0x31f501,f===1),N=render(n,false,base^0x1de827,f===1),[a,b,c]=[F,P,N].map(parse);
      ck([mask(a),mask(b),mask(c)].join()===witness.join(),"direct scalar decode");ck(family==="equivalence"?m===g&&m!==n:m!==g&&(m&~g)===0&&(m&~n)!==0,"labels");ck(sig(g)===sig(n)&&bag(b).sort((a,b)=>a-b).join()===bag(c).sort((a,b)=>a-b).join()&&shape(b)===shape(c),"matched shape/bag");ck(witness.every(v=>fold.get(table[v])===f),"all roles in partition");
      groups.push({fold:f,family,premise_class:key,role_classes:witness.map(v=>table[v]),masks:witness,lengths:[F.length,P.length,N.length],shapes:[shape(a),shape(b)],trigram_similarity:groupFeatures(F,P,N)});found++;
    }stats.push({fold:f,family,possible_classes:prior.partition_classes[f].length,accepted:found,failed:fail,attempted_masks:attemptedMasks,superset_trials:supersetTrials})
  }
  function summary(f,family){let gs=groups.filter(g=>g.fold===f&&g.family===family);return {groups:gs.length,role_classes:new Set(gs.flatMap(g=>g.role_classes)).size,mean_premise_chars:gs.reduce((s,g)=>s+g.lengths[0],0)/gs.length,mean_response_chars:gs.reduce((s,g)=>s+g.lengths[1],0)/gs.length}}
  function stump(family){let train=groups.filter(g=>g.fold===0&&g.family===family),test=groups.filter(g=>g.fold===1&&g.family===family),values=[...new Set(train.flatMap(g=>g.trigram_similarity))].sort((a,b)=>a-b);let best=null;for(let t of [-1,...values.map((v,i)=>i+1<values.length?(v+values[i+1])/2:2)])for(let d of [0,1]){let pred=x=>+(+(x>t)===d),n=train.reduce((s,g)=>s+pred(g.trigram_similarity[0])+1-pred(g.trigram_similarity[1]),0);if(!best||n>best.n)best={pred,n,t,d}}return {train_correct:best.n,train_rows:2*train.length,test_correct:test.reduce((s,g)=>s+best.pred(g.trigram_similarity[0])+1-best.pred(g.trigram_similarity[1]),0),test_rows:2*test.length,threshold:best.t,direction:best.d}}
  let tr=groups.filter(g=>g.fold===0),te=groups.filter(g=>g.fold===1),r0=new Set(tr.flatMap(g=>g.role_classes)),r1=new Set(te.flatMap(g=>g.role_classes)),s0=new Set(tr.flatMap(g=>g.shapes)),s1=new Set(te.flatMap(g=>g.shapes));ck([...r0].every(k=>!r1.has(k)),"cross-fold classes");
  let result={checks,stats,summary:[0,1].flatMap(f=>["equivalence","entailment"].map(family=>({fold:f,family,...summary(f,family)}))),shape_overlap:[...s0].filter(x=>s1.has(x)).length,shapes:[s0.size,s1.size],role_classes:[r0.size,r1.size],stump:{equivalence:stump("equivalence"),entailment:stump("entailment")},groups};
  // Publish concise numeric witnesses; rendered expressions can be regenerated using the deterministic recipe.
  return result
}
if(require.main===module){const fs=require("node:fs");console.log(JSON.stringify(direct(JSON.parse(fs.readFileSync(process.argv[2]||"RESULTS.json","utf8"))),null,2));}
