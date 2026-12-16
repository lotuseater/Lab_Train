"use strict";
function study(seed){
  let s=seed>>>0,checks=0;const ck=(v,m)=>{checks++;if(!v)throw Error(m)},rnd=n=>{s^=s<<13;s^=s>>>17;s^=s<<5;return(s>>>0)%n},full=65535,V="ABCD",lm=[0xff00,0xf0f0,0xcccc,0xaaaa];
  const tree=n=>{if(n===1)return rnd(8);let k=1+rnd(n-1);return [rnd(2),tree(k),tree(n-k)]};
  const mask=t=>Array.isArray(t)?(t[0]?mask(t[1])|mask(t[2]):mask(t[1])&mask(t[2])):((t&1)?full^lm[t>>1]:lm[t>>1]);
  const render=t=>Array.isArray(t)?`(${render(t[1])}${t[0]?"|":"&"}${render(t[2])})`:`${t&1?"!":""}${V[t>>1]}`;
  const shape=t=>Array.isArray(t)?`(${shape(t[1])}${t[0]?"|":"&"}${shape(t[2])})`:"x";
  const canonShape=t=>Array.isArray(t)?`(${[canonShape(t[1]),canonShape(t[2])].sort().join(t[0]?"|":"&")})`:"x";
  const norm=t=>Array.isArray(t)?`(${[norm(t[1]),norm(t[2])].sort().join(t[0]?"|":"&")})`:render(t);
  const flat=t=>Array.isArray(t)?[...flat(t[1]),...flat(t[2])]:[t],subs=t=>Array.isArray(t)?[norm(t),...subs(t[1]),...subs(t[2])]:[];
  function pop(m){let c=0;for(;m;m&=m-1)c++;return c}
  const essential=m=>[1,2,4,8].every(b=>{for(let a=0;a<16;a++)if(Boolean(m&(1<<a))!==Boolean(m&(1<<(a^b))))return true;return false});
  function parseMask(str){let m=0;for(let a=0;a<16;a++){let i=0;function expr(){let c=str[i++];if(c==="("){let x=expr(),o=str[i++],y=expr();if(str[i++]!==")"||!["&","|"].includes(o))throw Error("syntax");return o==="&"?x&&y:x||y}let neg=c==="!";if(neg)c=str[i++];let v=V.indexOf(c);if(v<0)throw Error("literal");return Boolean((a>>>(3-v))&1)!==neg}let v=expr();if(i!==str.length)throw Error("trailing");if(v)m|=1<<a}return m}
  const perms=a=>a.length?a.flatMap((v,i)=>perms(a.filter((_,j)=>j!==i)).map(p=>[v,...p])):[[]], maps=perms([0,1,2,3]).flatMap(p=>Array.from({length:16},(_,x)=>Array.from({length:16},(_,a)=>p.reduce((z,v,j)=>z|((((a^x)>>j)&1)<<v),0))));
  const cache=new Map();function canon(m){if(!cache.has(m)){let k=65536;for(let p of maps){let z=0;for(let a=0;a<16;a++)if(m&(1<<a))z|=1<<p[a];k=Math.min(k,z)}cache.set(m,k)}return cache.get(m)}
  function overlap(a,b){let c=new Map();for(let v of a)c.set(v,(c.get(v)||0)+1);let n=0;for(let v of b)if(c.get(v)>0){n++;c.set(v,c.get(v)-1)}return 2*n/(a.length+b.length||1)}
  const grams=(a,n)=>Array.from({length:Math.max(0,a.length-n+1)},(_,i)=>Array.isArray(a)?a.slice(i,i+n).join(","):a.slice(i,i+n));
  function lev(a,b){let v=Array.from({length:b.length+1},(_,i)=>i);for(let i=0;i<a.length;i++){let w=[i+1];for(let j=0;j<b.length;j++)w.push(Math.min(w[j]+1,v[j+1]+1,v[j]+(a[i]!==b[j])));v=w}return v[b.length]/Math.max(a.length,b.length)}
  function paths(t,p=""){return Array.isArray(t)?[...paths(t[1],p+t[0]+"L"),...paths(t[2],p+t[0]+"R")]:[p+":"+t]}
  function desc(t){let l=flat(t),str=render(t);return {t,m:mask(t),str,n:norm(t),bag:l.slice().sort((a,b)=>a-b).join(""),l,sub:subs(t),c2:grams(str,2),c3:grams(str,3),l2:grams(l,2),sh:shape(t),cs:canonShape(t),paths:paths(t)}}
  function feat(a,b){return [overlap(a.sub,b.sub),overlap(a.c2,b.c2),lev(a.l,b.l),overlap(a.c3,b.c3),overlap(a.l2,b.l2),lev(a.str,b.str),lev(a.sh,b.sh),overlap(a.l,b.l),overlap(a.paths,b.paths),+(a.cs===b.cs)]}
  function fill(t,ls){let i=0;function go(x){return Array.isArray(x)?[x[0],go(x[1]),go(x[2])]:ls[i++]}return go(t)}
  function shuffle(a){a=a.slice();for(let i=a.length-1;i>0;i--){let j=rnd(i+1);[a[i],a[j]]=[a[j],a[i]]}return a}
  const fpool=new Map(),seenF=new Set();for(let i=0;i<50000;i++){let t=tree(6+rnd(8)),m=mask(t);if(!essential(m))continue;let str=render(t);if(seenF.has(str))continue;seenF.add(str);if(!fpool.has(m))fpool.set(m,[]);fpool.get(m).push(t)}
  const groups=[],usedClasses=new Set(),usedShapes=new Set(),families=["equivalence","entailment"],stats={};
  function yes(f,a,b){return f==="equivalence"?a===b:(a&~b)===0}
  for(let f of families){let templates=0,generated=0,eligible=0,pairs=0,match=0,accepted=0;while(templates<2000&&accepted<24){
    templates++;let template=tree(7+rnd(5)),cs=canonShape(template);if(usedShapes.has(cs))continue;let bag=flat(template);if(new Set(bag.map(v=>v>>1)).size!==4)continue;
    // Each candidate is generated afresh from the common skeleton and original bag, before labels or F are selected.
    let bucket=new Map(),unique=new Set();for(let i=0;i<256;i++){generated++;let t=fill(template,shuffle(bag)),str=render(t);if(unique.has(str))continue;unique.add(str);let m=mask(t);if(!essential(m))continue;eligible++;let k=pop(m);if(!bucket.has(k))bucket.set(k,[]);bucket.get(k).push({t,m})}
    let bins=[...bucket.values()].filter(b=>b.length>1);if(!bins.length)continue;let best=null;
    for(let attempt=0;attempt<40;attempt++){let bin=bins[rnd(bins.length)],bp=bin[rnd(bin.length)],bn=bin[rnd(bin.length)];if(bp.m===bn.m)continue;
      let keys=[];if(f==="equivalence"){if(fpool.has(bp.m))keys=[bp.m]}else{for(let sub=(bp.m-1)&bp.m;sub;sub=(sub-1)&bp.m)if((sub&~bn.m)!==0&&fpool.has(sub))keys.push(sub)}
      if(!keys.length)continue;let fm=keys[rnd(keys.length)],k=canon(fm);if(usedClasses.has(k))continue;let arr=fpool.get(fm),a=desc(arr[rnd(arr.length)]);
      if(a.cs===cs||usedShapes.has(a.cs))continue;let b=desc(bp.t),c=desc(bn.t);if(b.n===c.n||a.n===b.n||a.n===c.n||a.sub.includes(b.n)||a.sub.includes(c.n)||b.sub.includes(a.n)||c.sub.includes(a.n))continue;pairs++;
      let x=feat(a,b),y=feat(a,c);if(x[0]!==y[0])continue;let loss=Math.abs(x[1]-y[1])+Math.abs(x[2]-y[2])+Math.abs(x[3]-y[3])+Math.abs(x[4]-y[4])+Math.abs(x[5]-y[5])+Math.abs(x[8]-y[8]);match++;
      if(!best||loss<best.loss)best={a,b,c,x,y,k,loss};if(loss<0.06)break;
    }
    if(!best||best.loss>0.30)continue;let {a,b,c,x,y,k,loss}=best;
    ck(yes(f,a.m,b.m)&&!yes(f,a.m,c.m),"labels");ck(f!=="entailment"||a.m!==b.m,"strict");ck(b.sh===c.sh&&b.cs===c.cs&&b.bag===c.bag&&pop(b.m)===pop(c.m),"exact matching");ck(x[0]===y[0]&&x[6]===y[6]&&x[7]===y[7]&&x[9]===y[9],"feature matching");ck([a,b,c].every(v=>parseMask(v.str)===v.m&&essential(v.m)),"independent parser");ck(!usedClasses.has(k)&&!usedShapes.has(a.cs)&&!usedShapes.has(b.cs)&&a.cs!==b.cs,"class and shapes");
    usedClasses.add(k);usedShapes.add(a.cs);usedShapes.add(b.cs);groups.push({family:f,id:accepted,premise_class:k,F:a.str,positive:b.str,negative:c.str,masks:[a.m,b.m,c.m],premise_shape:a.cs,response_shape:b.cs,positive_features:x,negative_features:y,loss});accepted++;
   }stats[f]={accepted,templates,generated,eligible,pairs,matched_subtree:match}
  }
  const names=["subtree","char2","leafedit","char3","leaf2","textedit","shapeedit","literal_overlap","leaf_path_overlap","canonical_shape_equal"];
  function audit(train,test,cols){let rows=train.flatMap(g=>[{x:g.positive_features,y:1},{x:g.negative_features,y:0}]),best=null;for(let c of cols){let v=[...new Set(rows.map(r=>r.x[c]))].sort((a,b)=>a-b);for(let t of [-1,...v.map((a,i)=>i+1<v.length?(a+v[i+1])/2:2)])for(let d of [0,1]){let pred=x=>+(x[c]>t)===d?1:0,n=rows.reduce((z,r)=>z+(pred(r.x)===r.y),0);if(!best||n>best.n)best={c,t,d,n,pred}}}let correct=0,both=0;for(let g of test){let n=best.pred(g.positive_features)+1-best.pred(g.negative_features);correct+=n;both+=+(n===2)}return {correct,both,rows:test.length*2,feature:names[best.c]}}
  const audits={};for(let f of families){let gs=groups.filter(g=>g.family===f);let cv={};for(let [name,cols] of Object.entries({shape:[6,9],matched:[0,6,7,9],other:[1,2,3,4,5,8],all:[0,1,2,3,4,5,6,7,8,9]})){let folds=Array.from({length:4},(_,i)=>audit(gs.filter((_,j)=>j%4!==i),gs.filter((_,j)=>j%4===i),cols));cv[name]={correct:folds.reduce((z,r)=>z+r.correct,0),rows:folds.reduce((z,r)=>z+r.rows,0),both:folds.reduce((z,r)=>z+r.both,0),folds}}audits[f]=cv;ck(cv.shape.correct===gs.length&&cv.matched.correct===gs.length,"matched null") }
  ck(usedClasses.size===groups.length&&usedShapes.size===2*groups.length,"global holdout keys");return {seed:seed>>>0,fpool_trees:seenF.size,fpool_masks:fpool.size,stats,checks,audits,groups};
}
const seeds=[0x420fd62b,0x958321e1];
console.log(JSON.stringify(seeds.map(study),null,2));
