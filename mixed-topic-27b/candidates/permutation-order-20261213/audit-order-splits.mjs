// Read-only split and shortcut audit for original PR10; no changes to data.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
function audit(groups,rows){
 const id=[1,2,3,4,5,6], key=p=>p.join(""), comp=(a,b)=>a.map(x=>b[x-1]), inv=a=>id.map(x=>a.indexOf(x)+1),perms=a=>a.length?a.flatMap((x,i)=>perms(a.filter((_,j)=>i!==j)).map(p=>[x,...p])):[[]],ren=perms(id).map(p=>[p,inv(p)]);
 const canon=ps=>{let best=null;for(const [p,q] of ren){const k=ps.map(x=>key(comp(comp(q,x),p))).join("-");if(best===null||k<best)best=k}return best};
 const expect=(v,m)=>{if(!v)throw Error(m)}; const bucket=()=>new Map;
 const exact=bucket(),canonical=bucket(),prefixExact=bucket(),prefixCanon=bucket(),chainExact=bucket(),chainCanon=bucket(),answers=bucket(),groupRows=bucket(),allGroup=new Set(groups.map(g=>g.group_id)); 
 const add=(m,k,g)=>{if(!m.has(k))m.set(k,new Set);m.get(k).add(g)};
 const stats=m=>({keys:m.size,cross_group_keys:[...m.values()].filter(v=>v.size>1).length,affected_groups:new Set([...m.values()].filter(v=>v.size>1).flatMap(v=>[...v])).size});
 function closure(m){const parent=new Map([...allGroup].map(x=>[x,x]));const find=x=>{while(parent.get(x)!==x)x=parent.get(x);return x};for(const gs of m.values()){const a=[...gs];for(const b of a.slice(1))parent.set(find(b),find(a[0]))}const out=new Map;for(const g of allGroup){const r=find(g);if(!out.has(r))out.set(r,[]);out.get(r).push(g)}const cs=[...out.values()].map(a=>a.sort()).sort((a,b)=>a[0].localeCompare(b[0]));return {components:cs.length,largest:Math.max(...cs.map(a=>a.length)),non_singletons:cs.filter(a=>a.length>1)}}
 const cycle=p=>{let s=new Set,ns=[];for(const i of id){if(s.has(i))continue;let x=i,n=0;while(!s.has(x)){s.add(x);n++;x=p[x-1]}ns.push(n)}return ns.sort((a,b)=>a-b).join(",")};
 expect(groups.length===64&&allGroup.size===64&&rows.length===256,"frozen candidate counts");
 const seenIds=new Set;for(const r of rows){expect(allGroup.has(r.group_id)&&!seenIds.has(r.id),"unknown group or duplicate id");seenIds.add(r.id);if(!groupRows.has(r.group_id))groupRows.set(r.group_id,[]);groupRows.get(r.group_id).push(r)}
 let caseCount=0,bilingual=0,ignore=0,reverse=0,ignorePair=0,reversePair=0,sameCycle=0;const depth={}; 
 for(const g of groups){const s=g.orders.map(o=>o.map(i=>g.operations[i-1]));const ys=s.map(o=>o.reduce(comp,id));expect(s.length===2&&key(ys[0])!==key(ys[1]),"counterfactual");let pairIgnore=0,pairReverse=0;depth[g.depth]??={groups:0,same_cycle:0};depth[g.depth].groups++;const c=cycle(ys[0])===cycle(ys[1]);sameCycle+=+c;depth[g.depth].same_cycle+=+c;
 const rr=groupRows.get(g.group_id);expect(rr?.length===4,"incomplete group"); 
 for(let j=0;j<2;j++){let q=s[j], y=key(ys[j]);caseCount++;for(const lang of ["en","uk"]){const x=rr.find(x=>x.id===g.group_id+"-o"+(j+1)+"-"+lang);expect(x?.language===lang&&x.semantic_group_key===g.semantic_group_key&&x.answer==="["+ys[j].join(",")+"]","row/target binding");bilingual++}
 add(exact,q.map(key).join("-"),g.group_id);add(canonical,canon(q),g.group_id);add(answers,y,g.group_id);
 const i=key(g.operations.reduce(comp,id))===y, r=key(q.slice().reverse().reduce(comp,id))===y;ignore+=+i;reverse+=+r;pairIgnore+=+i;pairReverse+=+r;
 for(let k=2;k<q.length;k++){let p=q.slice(0,k);add(prefixExact,p.map(key).join("-"),g.group_id);add(prefixCanon,canon(p),g.group_id)}
 for(let i=0;i<q.length;i++)for(let j=i+2;j<=q.length;j++){let p=q.slice(i,j);add(chainExact,p.map(key).join("-"),g.group_id);add(chainCanon,canon(p),g.group_id)}
 }ignorePair+=+(pairIgnore===2);reversePair+=+(pairReverse===2)}
 const out={schema:"lab.permutation-order-split-audit.v1",rows:rows.length,groups:groups.length,ordered_cases:caseCount,row_target_bindings:bilingual,full_exact:stats(exact),full_conjugate:stats(canonical),proper_prefix_exact:stats(prefixExact),proper_prefix_conjugate:stats(prefixCanon),all_contiguous_subchains_including_full_exact:stats(chainExact),all_contiguous_subchains_including_full_conjugate:stats(chainCanon),strict_exact_group_closure:closure(chainExact),strict_conjugate_group_closure:closure(chainCanon),final_label_overlap_not_input_leakage:stats(answers),shortcut:{listed_order_correct:ignore,listed_order_complete_pairs:ignorePair,reversed_order_correct:reverse,reversed_order_complete_pairs:reversePair,same_output_cycle_groups:sameCycle,by_depth:depth,bilingual_twin_lookup_correct_if_counterpart_in_train:bilingual}};
 return out
}
const dir=dirname(fileURLToPath(import.meta.url));
const manifest=JSON.parse(readFileSync(join(dir,'manifest.json'),'utf8'));
function checked(name){const raw=readFileSync(join(dir,name));const want=manifest.files.find(f=>f.path===name)?.sha256;if(createHash('sha256').update(raw).digest('hex')!==want)throw Error('candidate digest mismatch: '+name);return raw.toString('utf8')}
const groups=JSON.parse(checked('groups.json')), rows=checked('train-candidates.jsonl').trim().split('\n').map(JSON.parse);
console.log(JSON.stringify(audit(groups,rows),null,2));
