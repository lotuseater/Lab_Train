"use strict";
function study(seed,fold,orbit,partition,usedShapes){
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
  function canon(m){return orbit[m]}
  const allowed=m=>partition[canon(m)]===fold;
  function overlap(a,b){let c=new Map();for(let v of a)c.set(v,(c.get(v)||0)+1);let n=0;for(let v of b)if(c.get(v)>0){n++;c.set(v,c.get(v)-1)}return 2*n/(a.length+b.length||1)}
  const grams=(a,n)=>Array.from({length:Math.max(0,a.length-n+1)},(_,i)=>Array.isArray(a)?a.slice(i,i+n).join(","):a.slice(i,i+n));
  function lev(a,b){let v=Array.from({length:b.length+1},(_,i)=>i);for(let i=0;i<a.length;i++){let w=[i+1];for(let j=0;j<b.length;j++)w.push(Math.min(w[j]+1,v[j+1]+1,v[j]+(a[i]!==b[j])));v=w}return v[b.length]/Math.max(a.length,b.length)}
  function paths(t,p=""){return Array.isArray(t)?[...paths(t[1],p+t[0]+"L"),...paths(t[2],p+t[0]+"R")]:[p+":"+t]}
  function desc(t){let l=flat(t),str=render(t);return {t,m:mask(t),str,n:norm(t),bag:l.slice().sort((a,b)=>a-b).join(""),l,sub:subs(t),c2:grams(str,2),c3:grams(str,3),l2:grams(l,2),sh:shape(t),cs:canonShape(t),paths:paths(t)}}
  function feat(a,b){return [overlap(a.sub,b.sub),overlap(a.c2,b.c2),lev(a.l,b.l),overlap(a.c3,b.c3),overlap(a.l2,b.l2),lev(a.str,b.str),lev(a.sh,b.sh),overlap(a.l,b.l),overlap(a.paths,b.paths),+(a.cs===b.cs)]}
  function fill(t,ls){let i=0;function go(x){return Array.isArray(x)?[x[0],go(x[1]),go(x[2])]:ls[i++]}return go(t)}
  function shuffle(a){a=a.slice();for(let i=a.length-1;i>0;i--){let j=rnd(i+1);[a[i],a[j]]=[a[j],a[i]]}return a}
  const fpool=new Map(),seenF=new Set(),poolClassCounts=new Map(),allPoolClasses=new Set();let essentialProposals=0,allowedProposals=0;for(let i=0;i<65000;i++){let t=tree(6+rnd(8)),m=mask(t);if(!essential(m))continue;essentialProposals++;allPoolClasses.add(canon(m));if(!allowed(m))continue;allowedProposals++;let str=render(t);if(seenF.has(str))continue;seenF.add(str);poolClassCounts.set(canon(m),(poolClassCounts.get(canon(m))||0)+1);if(!fpool.has(m))fpool.set(m,[]);fpool.get(m).push(t)}
  const groups=[],usedClasses=new Set(),families=["equivalence","entailment"],stats={};
  function yes(f,a,b){return f==="equivalence"?a===b:(a&~b)===0}
  for(let f of families){let templates=0,generated=0,eligible=0,pairs=0,match=0,accepted=0;while(templates<3000&&accepted<16){
    templates++;let template=tree(7+rnd(5)),cs=canonShape(template);if(usedShapes.has(cs))continue;let bag=flat(template);if(new Set(bag.map(v=>v>>1)).size!==4)continue;
    // Each candidate is generated afresh from the common skeleton and original bag, before labels or F are selected.
    let bucket=new Map(),unique=new Set();for(let i=0;i<256;i++){generated++;let t=fill(template,shuffle(bag)),str=render(t);if(unique.has(str))continue;unique.add(str);let m=mask(t);if(!essential(m)||!allowed(m))continue;eligible++;let k=pop(m);if(!bucket.has(k))bucket.set(k,[]);bucket.get(k).push({t,m})}
    let bins=[...bucket.values()].filter(b=>b.length>1);if(!bins.length)continue;let best=null;
    for(let attempt=0;attempt<40;attempt++){let bin=bins[rnd(bins.length)],bp=bin[rnd(bin.length)],bn=bin[rnd(bin.length)];if(bp.m===bn.m)continue;
      let keys=[];if(f==="equivalence"){if(fpool.has(bp.m))keys=[bp.m]}else{for(let sub=(bp.m-1)&bp.m;sub;sub=(sub-1)&bp.m)if((sub&~bn.m)!==0&&fpool.has(sub))keys.push(sub)}
      if(!keys.length)continue;let fm=keys[rnd(keys.length)],k=canon(fm);if(usedClasses.has(k))continue;let arr=fpool.get(fm),a=desc(arr[rnd(arr.length)]);
      if(a.cs===cs||usedShapes.has(a.cs))continue;let b=desc(bp.t),c=desc(bn.t);if(b.n===c.n||a.n===b.n||a.n===c.n||a.sub.includes(b.n)||a.sub.includes(c.n)||b.sub.includes(a.n)||c.sub.includes(a.n))continue;pairs++;
      let x=feat(a,b),y=feat(a,c);if(x[0]!==y[0])continue;let loss=Math.abs(x[1]-y[1])+Math.abs(x[2]-y[2])+Math.abs(x[3]-y[3])+Math.abs(x[4]-y[4])+Math.abs(x[5]-y[5])+Math.abs(x[8]-y[8]);match++;
      if(!best||loss<best.loss)best={a,b,c,x,y,k,loss};if(loss<0.06)break;
    }
    if(!best||best.loss>0.30)continue;let {a,b,c,x,y,k,loss}=best;
    ck(yes(f,a.m,b.m)&&!yes(f,a.m,c.m),"labels");ck(f!=="entailment"||a.m!==b.m,"strict");ck(b.sh===c.sh&&b.cs===c.cs&&b.bag===c.bag&&pop(b.m)===pop(c.m),"exact matching");ck(x[0]===y[0]&&x[6]===y[6]&&x[7]===y[7]&&x[9]===y[9],"feature matching");ck([a,b,c].every(v=>parseMask(v.str)===v.m&&essential(v.m)),"independent parser");ck(!usedClasses.has(k)&&!usedShapes.has(a.cs)&&!usedShapes.has(b.cs)&&a.cs!==b.cs,"class and shapes");ck([a,b,c].every(v=>allowed(v.m)),"role split");
    usedClasses.add(k);usedShapes.add(a.cs);usedShapes.add(b.cs);groups.push({family:f,id:accepted,premise_class:k,F:a.str,positive:b.str,negative:c.str,masks:[a.m,b.m,c.m],premise_shape:a.cs,response_shape:b.cs,positive_features:x,negative_features:y,loss});accepted++;
   }stats[f]={accepted,templates,generated,eligible,pairs,matched_subtree:match}
  }
  ck(usedClasses.size===groups.length,"premise uniqueness");return {seed:seed>>>0,fold,fpool_trees:seenF.size,fpool_masks:fpool.size,essential_proposals:essentialProposals,allowed_proposals:allowedProposals,all_pool_classes:allPoolClasses.size,pool_class_counts:[...poolClassCounts].sort((a,b)=>b[1]-a[1]||a[0]-b[0]),stats,checks,groups};
}
function experiment(study,old70,old53){
  let checks=0;const ck=(x,m)=>{checks++;if(!x)throw Error(m)},pop=m=>{let z=0;for(;m;m&=m-1)z++;return z},full=65535;
  const essential=m=>[1,2,4,8].every(b=>{for(let a=0;a<16;a++)if(Boolean(m&(1<<a))!==Boolean(m&(1<<(a^b))))return true;return false});
  const perms=a=>a.length?a.flatMap((v,i)=>perms(a.filter((_,j)=>i!==j)).map(p=>[v,...p])):[[]];
  const maps=perms([0,1,2,3]).flatMap(p=>Array.from({length:16},(_,n)=>Array.from({length:16},(_,a)=>p.reduce((z,v,j)=>z|((((a^n)>>j)&1)<<v),0))));
  function table(complement){let table=new Int32Array(65536).fill(-1),orbits=[];for(let m=0;m<=full;m++){if(table[m]>=0)continue;let set=new Set();for(let p of maps){let z=0;for(let i=0;i<16;i++)if(m&(1<<i))z|=1<<p[i];set.add(z);if(complement)set.add(full^z)}for(let v of set){ck(v>=m&&table[v]===-1,"orbit disjoint/min");table[v]=m;ck(essential(v)===essential(m),"essential invariant");ck(complement?Math.min(pop(v),16-pop(v))===Math.min(pop(m),16-pop(m)):pop(v)===pop(m),"weight invariant")}orbits.push({rep:m,size:set.size,essential:essential(m),weight:Math.min(pop(m),16-pop(m))})}ck(!table.includes(-1),"complete");return {table,orbits}}
  let np=table(false),npn=table(true),fix=0,fixc=0;for(let p of maps){let seen=new Set(),lengths=[];for(let i=0;i<16;i++){if(seen.has(i))continue;let k=i,l=0;while(!seen.has(k)){seen.add(k);l++;k=p[k]}lengths.push(l)}fix+=2**lengths.length;if(lengths.every(v=>v%2===0))fixc+=2**lengths.length}ck(fix/maps.length===np.orbits.length,"Burnside NP");ck((fix+fixc)/(2*maps.length)===npn.orbits.length,"Burnside NPN");
  let census={truth_tables:65536,essential_truth_tables:npn.orbits.filter(x=>x.essential).reduce((z,x)=>z+x.size,0),np_classes:np.orbits.length,np_essential_classes:np.orbits.filter(x=>x.essential).length,npn_classes:npn.orbits.length,npn_essential_classes:npn.orbits.filter(x=>x.essential).length,burnside:{input_group:maps.length,fix_sum:fix,complement_fix_sum:fixc}};
  function leakage(train,test,table){let tr=new Set(train.flatMap(g=>g.masks.map(m=>table[m]))),prem=new Set(train.map(g=>table[g.masks[0]])),te=new Set(test.flatMap(g=>g.masks.map(m=>table[m])));return {train_groups:train.length,test_groups:test.length,train_classes:tr.size,test_classes:te.size,shared_classes:[...te].filter(k=>tr.has(k)).length,test_groups_any_role_seen:test.filter(g=>g.masks.some(m=>tr.has(table[m]))).length,test_premises_seen_as_premise:test.filter(g=>prem.has(table[g.masks[0]])).length,test_premises_seen_any_role:test.filter(g=>tr.has(table[g.masks[0]])).length,test_groups_all_roles_seen:test.filter(g=>g.masks.every(m=>tr.has(table[m]))).length}}
  const hist={};for(let [name,a,b] of [["PR70_seed0_to_seed1",old70[0].groups,old70[1].groups],["PR70_seed1_to_seed0",old70[1].groups,old70[0].groups],["PR53_to_PR70",old53.groups,old70.flatMap(x=>x.groups)]])hist[name]={exact:leakage(a,b,Array.from({length:65536},(_,i)=>i)),np:leakage(a,b,np.table),npn:leakage(a,b,npn.table)};
  let partition=new Int8Array(65536).fill(-1),classes=[[],[]];const hash=x=>{x=(x^0xa18f429b)>>>0;x=Math.imul(x^(x>>>16),0x7feb352d)>>>0;x=Math.imul(x^(x>>>15),0x846ca68b)>>>0;return (x^(x>>>16))>>>0};
  let bins=new Map();for(let o of npn.orbits.filter(x=>x.essential)){if(!bins.has(o.weight))bins.set(o.weight,[]);bins.get(o.weight).push(o)}
  for(let [w,b] of bins){b.sort((a,b)=>hash(a.rep)-hash(b.rep)||a.rep-b.rep);for(let i=0;i<b.length;i++){let f=(i+w)%2;classes[f].push(b[i].rep);partition[b[i].rep]=f}}
  ck(classes[0].length+classes[1].length===census.npn_essential_classes,"partition complete");
  const shapes=new Set(),runs=[study(0xc03f531d,0,npn.table,partition,shapes),study(0xa1ed260b,1,npn.table,partition,shapes)];
  let allRoles=r=>new Set(r.groups.flatMap(g=>g.masks.map(m=>npn.table[m]))),a=allRoles(runs[0]),b=allRoles(runs[1]);ck([...a].every(k=>!b.has(k)),"all-role NPN split");let sh=r=>new Set(r.groups.flatMap(g=>[g.premise_shape,g.response_shape])),sa=sh(runs[0]),sb=sh(runs[1]);ck([...sa].every(k=>!sb.has(k)),"shape split");
  for(let i=0;i<2;i++)for(let g of runs[i].groups)ck(g.masks.every(m=>partition[npn.table[m]]===i),"role assigned");
  const names=["subtree","char2","leafedit","char3","leaf2","textedit","shapeedit","literal_overlap","leaf_path_overlap","canonical_shape_equal"];
  function fit(train,test,cols){let rows=train.flatMap(g=>[{x:g.positive_features,y:1},{x:g.negative_features,y:0}]),best=null;for(let c of cols){let v=[...new Set(rows.map(r=>r.x[c]))].sort((a,b)=>a-b);for(let t of [-1,...v.map((a,i)=>i+1<v.length?(a+v[i+1])/2:2)])for(let d of [0,1]){let pred=x=>+(+(x[c]>t)===d),n=rows.reduce((z,r)=>z+(pred(r.x)===r.y),0);if(!best||n>best.n)best={pred,c,t,d,n}}}let correct=0,both=0;for(let g of test){let n=best.pred(g.positive_features)+1-best.pred(g.negative_features);correct+=n;both+=+(n===2)}return {correct,rows:2*test.length,both,feature:names[best.c],train_correct:best.n,train_rows:rows.length,threshold:best.t,direction:best.d}}
  let transfer={};for(let f of ["equivalence","entailment"]){let tr=runs[0].groups.filter(g=>g.family===f),te=runs[1].groups.filter(g=>g.family===f);if(!tr.length||!te.length)continue;transfer[f]={matched:fit(tr,te,[0,6,7,9]),other:fit(tr,te,[1,2,3,4,5,8]),all:fit(tr,te,[0,1,2,3,4,5,6,7,8,9])};ck(transfer[f].matched.correct===te.length,"matched chance")}
  function components(gs){let p=gs.map((_,i)=>i),find=i=>p[i]===i?i:p[i]=find(p[i]),owner=new Map();for(let i=0;i<gs.length;i++)for(let m of gs[i].masks){let k=npn.table[m];if(owner.has(k))p[find(i)]=find(owner.get(k));else owner.set(k,i)}let sizes=new Map();for(let i=0;i<gs.length;i++){let k=find(i);sizes.set(k,(sizes.get(k)||0)+1)}return [...sizes.values()].sort((a,b)=>b-a)}
  return {census,historical_leakage:hist,partition_classes:classes,checks,runs,transfer,role_closure:{train_classes:a.size,heldout_classes:b.size,overlap:0,shape_overlap:0,train_components:components(runs[0].groups),heldout_components:components(runs[1].groups)}}
}
if(typeof require!=="undefined"&&require.main===module){const fs=require("node:fs");if(process.argv.length!==4)throw Error("usage: node study.cjs PR70_RESULTS.json PR53_RESULTS.json");const a=JSON.parse(fs.readFileSync(process.argv[2],"utf8")),b=JSON.parse(fs.readFileSync(process.argv[3],"utf8"));console.log(JSON.stringify(experiment(study,a,b),null,2));}
