'use strict';
// Read-only two-candidate audit. Run from Lab_Train root: node mixed-topic-27b/candidates/affine-matched-phase-20261213/cross_candidate_laws.cjs
function audit(oldText,newText){
 const assert=(x,m)=>{if(!x)throw Error(m)};
 const gcd=(a,b)=>{a=a<0n?-a:a;b=b<0n?-b:b;while(b){[a,b]=[b,a%b]}return a};
 const rat=(n,d)=>{let g=gcd(n,d);return `${n/g}/${d/g}`};
 const map=e=>{let A=1n,B=0n,D=1n;for(let [h,l] of e){A=BigInt(h-l)*A;B=BigInt(h-l)*B+BigInt(l)*D;D*=10n}return {A,B,D}};
 const law=({A,B,D})=>rat(A,D)+','+rat(B,D);
 const canon=(m)=>[law(m),law({...m,B:m.D-m.A-m.B})].sort()[0];
 const edgeKey=e=>JSON.stringify(e);
 const gauge=e=>{let keys=[];for(let mask=0;mask<(1<<(e.length-1));mask++){let z=e.map(([h,l],i)=>{if(i>0&&(mask&(1<<(i-1))))[h,l]=[l,h];if(i<e.length-1&&(mask&(1<<i)))[h,l]=[10-h,10-l];return [h,l]});keys.push(edgeKey(z))}return keys.sort()[0]};
 const parse=(s,label,size,groupSize)=>{
  assert(s.endsWith('\n'),'missing final newline');
  const rows=s.trimEnd().split('\n').map(JSON.parse);assert(rows.length===size,'row count');
  let groups=new Map,ids=new Set,unique=new Map;
  for(const r of rows){
   assert(!ids.has(r.id),'duplicate id');ids.add(r.id);
   assert(['en','uk'].includes(r.language),'language');
   const lines=r.prompt.split('\n'),starts=lines[0].match(/(?:0\.[0-9]|1\.0)/g)||[];
   assert(starts.length===1,'start grammar '+r.id);
   const tenth=s=>Number(s.replace('.',''));
   const p=tenth(starts[0]),e=[];
   for(let i=1;i<lines.length-1;i++){const m=lines[i].match(/^(\d+)\) h=(0\.[0-9]|1\.0), l=(0\.[0-9]|1\.0)$/);assert(m&&Number(m[1])===i,'edge grammar '+r.id);e.push([tenth(m[2]),tenth(m[3])])}
   assert(e.length===r.depth&&[3,5].includes(e.length),'depth');
   assert(p===r.parameters.start_tenths&&edgeKey(e)===edgeKey(r.parameters.transitions.map(x=>[x.h_tenths,x.l_tenths])),'metadata disagreement');
   const m=map(e),num=m.A*BigInt(p)+10n*m.B,den=10n*m.D;assert(num>=0n&&num<=den,'probability');
   const cent=(200n*num+den)/(2n*den);assert(r.answer===`${cent/100n}.${String(cent%100n).padStart(2,'0')}`,'answer '+r.id);
   const k=edgeKey([p,e]),g=label+':'+r.group;
   if(!groups.has(g))groups.set(g,[]);groups.get(g).push(r);
   const v=unique.get(k)||{g,p,e,m,langs:[]};assert(v.g===g,'numeric case spans groups');v.langs.push(r.language);unique.set(k,v);
  }
  for(const a of groups.values())assert(a.length===groupSize,'group count');
  for(const v of unique.values())assert(v.langs.sort().join(',')==='en,uk','translation alias');
  return {rows:rows.length,groups:[...groups.keys()],cases:[...unique.values()]};
 };
 const old=parse(oldText,'old',384,4),fresh=parse(newText,'new',512,8);
 const signatures={
  ordered_input:v=>edgeKey([v.p,v.e]),
  ordered_chain:v=>edgeKey(v.e),
  law_input:v=>law(v.m)+','+v.p,
  law:v=>law(v.m),
  complement_law:v=>canon(v.m),
  internal_state_relabel_chain:v=>gauge(v.e),
  slope_only:v=>rat(v.m.A,v.m.D)
 };
 function metrics(fn){
  const index=ds=>{let m=new Map;for(const c of ds.cases){const k=fn(c);if(!m.has(k))m.set(k,new Set);m.get(k).add(c.g)}return m};
  let a=index(old),b=index(fresh),shared=[...a.keys()].filter(k=>b.has(k));
  const affected=(m)=>new Set(shared.flatMap(k=>[...m.get(k)]));
  const parents=new Map([...old.groups,...fresh.groups].map(x=>[x,x]));
  const find=x=>{while(parents.get(x)!==x){parents.set(x,parents.get(parents.get(x)));x=parents.get(x)}return x};
  const join=(a,b)=>parents.set(find(a),find(b));
  for(const k of new Set([...a.keys(),...b.keys()])){let all=[...(a.get(k)||[]),...(b.get(k)||[])];for(const g of all.slice(1))join(all[0],g)}
  const components=new Map;for(const g of parents.keys()){let root=find(g);if(!components.has(root))components.set(root,[]);components.get(root).push(g)}
  const mixed=[...components.values()].filter(c=>c.some(g=>g.startsWith('old:'))&&c.some(g=>g.startsWith('new:')));
  return {old_keys:a.size,new_keys:b.size,shared_keys:shared.length,old_groups_touched:affected(a).size,new_groups_touched:affected(b).size,components:components.size,largest_component:Math.max(...[...components.values()].map(x=>x.length)),mixed_components:mixed.length,mixed_group_count:mixed.reduce((s,x)=>s+x.length,0),examples:shared.slice(0,3).map(k=>({key:k,old:[...a.get(k)],new:[...b.get(k)]}))};
 }
 function chains(ds){return [...new Map(ds.cases.map(v=>[v.g+'|'+edgeKey(v.e),v])).values()]}
 const a=chains(old),b=chains(fresh);
 const near={};for(const depth of [3,5]){const aa=a.filter(x=>x.e.length===depth),bb=b.filter(x=>x.e.length===depth),hist={};for(const v of bb){let d=Math.min(...aa.map(w=>w.e.filter((p,i)=>edgeKey(p)!==edgeKey(v.e[i])).length));hist[d]=(hist[d]||0)+1}near[depth]={old_chains:aa.length,new_chains:bb.length,nearest_ordered_edge_hamming_counts:hist}}
 // Exact arithmetic and canonicalization negative/positive controls.
 assert(law(map([[5,1],[7,3],[7,10]]))==='-6/125,449/500','known map');
 const t=[[5,1],[7,3],[7,10]], flipped=[[5,1],[3,7],[7,10]];
 // Flip intermediate state after edge 1, so complement output then swap next input.
 const validFlip=[[5,9],[3,7],[7,10]]; // corrected first h=5 l=9; second h=3 l=7
 assert(law(map(t))===law(map(validFlip))&&gauge(t)===gauge(validFlip),'internal gauge');
 assert(law(map(t))!==law(map(flipped)),'uncompensated flip differs');
 assert(canon(map(t))===canon(map(t.map(([h,l])=>[10-l,10-h]))),'global complement');
 const result={schema:'lab.affine.public-cross-candidate-law-audit.v1',status:'observed_train_candidate_only',old_rows:old.rows,new_rows:fresh.rows,old_groups:old.groups.length,new_groups:fresh.groups.length,old_numeric_cases:old.cases.length,new_numeric_cases:fresh.cases.length,metrics:Object.fromEntries(Object.entries(signatures).map(([k,f])=>[k,metrics(f)])),near,controls:'4 exact map/gauge assertions and all row grammar, metadata, arithmetic, language, group checks',limitations:'Only two public affine candidates. Law equality is not identical prompt or worked trajectory. Complement law changes input/output coordinates. Slope-only and near-chain matches are relatedness diagnostics, not automatic leakage. No private or selected corpus checked, no model/admission.'};
 return result;
}
if(require.main===module){const fs=require('node:fs'),crypto=require('node:crypto');const paths=["mixed-topic-27b/candidates/affine-text-to-structure-20261213/train.jsonl","mixed-topic-27b/candidates/affine-matched-phase-20261213/train.jsonl"],pins=["7144c042af86347a5b77c9c43ea70cbb4eda1962","7ad6c371701ec0531457d4e3d701532948f10a24"];const src=paths.map((p,i)=>{const b=fs.readFileSync(p),h=crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');if(h!==pins[i])throw Error('source blob mismatch '+p);return b.toString('utf8')});console.log(JSON.stringify(audit(...src),null,2));}
module.exports={audit};
