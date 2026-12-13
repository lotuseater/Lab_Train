// Original synthetic public TRAIN candidate; no private inputs.
import {writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function pc(x){let c=0;while(x){x&=x-1;c++}return c}
function span(A){let m=new Map();for(let c=0;c<16;c++){let x=0;for(let i=0;i<4;i++)if(c>>i&1)x^=A[i];m.set(x,c)}return m}
function features(A,n){return Array.from({length:n},(_,j)=>A.reduce((s,x)=>s+(x>>j&1),0)).sort((a,b)=>a-b).join(",")}
function oracle(A,b,n){
 let first=[null,null],num=0;
 for(let x=0;x<2**n;x++)if(A.every((a,i)=>(pc(a&x)&1)===(b>>i&1))){
  num++;const p=pc(x)&1;if(first[p]===null)first[p]=x;
 }
 if(num===0)throw Error("inconsistent");
 return {count:num,label:first.every(x=>x!==null)?"unknown":first[0]!==null?"even":"odd",witnesses:first};
}
function render(A,b,n,lang){
 const eq=A.map((a,i)=>`XOR(${Array.from({length:n},(_,j)=>j).filter(j=>a>>j&1).map(j=>`x${j+1}`).join(", ")}) = ${b>>i&1}`).join("\n");
 return lang==="en"?`The ${n} bits x1 through x${n} are unknown. XOR is addition modulo 2. All four equations are true:\n${eq}\nIs the number of ones among all ${n} bits even, odd, or impossible to determine?`:`${n} бітів від x1 до x${n} невідомі. XOR — додавання за модулем 2. Усі чотири рівняння істинні:\n${eq}\nКількість одиниць серед усіх ${n} бітів парна, непарна чи її неможливо визначити?`;
}
function worked(A,b,n,lang){
 const o=oracle(A,b,n),cert=span(A).get((1<<n)-1);
 const answer=lang==="en"?o.label:({even:"парна",odd:"непарна",unknown:"неможливо визначити"})[o.label];
 if(o.label==="unknown"){
  const bits=x=>Array.from({length:n},(_,i)=>String(x>>i&1)).join("");
  return lang==="en"?`Both assignments (x1 through x${n}) ${bits(o.witnesses[0])} and ${bits(o.witnesses[1])} satisfy all four equations, with even and odd parity respectively.\nAnswer: ${answer}`:`Обидва набори значень (від x1 до x${n}) ${bits(o.witnesses[0])} та ${bits(o.witnesses[1])} задовольняють усі чотири рівняння й мають відповідно парну та непарну кількість одиниць.\nВідповідь: ${answer}`;
 }
 const equations=Array.from({length:4},(_,i)=>i).filter(i=>cert>>i&1).map(i=>i+1).join(", ");
 const bit=pc(cert&b)&1;
 return lang==="en"?`XOR equations ${equations} to obtain XOR(x1 through x${n}) = ${bit}; repeated variables cancel.\nAnswer: ${answer}`:`Додаємо за модулем 2 рівняння ${equations}: XOR(від x1 до x${n}) = ${bit}; повторні входження змінних скорочуються.\nВідповідь: ${answer}`;
}
function orbit(A,n){
 const vals=[];
 for(let a=0;a<4;a++)for(let b=0;b<4;b++)if(b!==a)for(let c=0;c<4;c++)if(c!==a&&c!==b){
  let d=6-a-b-c;const perm=[a,b,c,d];
  let columns=Array.from({length:n},(_,j)=>perm.reduce((x,r,i)=>x|((A[r]>>j&1)<<i),0)).sort((x,y)=>x-y);
  vals.push(columns.map(x=>x.toString(16)).join(""));
 }
 return `${n}:${vals.sort()[0]}`;
}
function generate(){
 let s=0xd10b9f31;
 const rng=()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return s>>>0};
 const shuffle=x=>{for(let i=x.length-1;i>0;i--){let j=rng()%(i+1);[x[i],x[j]]=[x[j],x[i]]}return x};
 const rows=[];
 for(const [n,w] of [[6,3],[8,4],[10,4],[12,6]]){
  const all=(1<<n)-1,buckets=new Map(),matrixSeen=new Set();
  for(let attempt=0;attempt<20000;attempt++){
   const A=[];for(let i=0;i<4;i++){let x=0;while(pc(x)<w)x|=1<<(rng()%n);A.push(x)}
   const key=A.join(",");if(matrixSeen.has(key)||A.reduce((a,b)=>a|b)!==all)continue;matrixSeen.add(key);
   const sp=span(A);if(sp.size!==16)continue;
   const f=features(A,n),cert=sp.get(all),bucket=buckets.get(f)||{known:new Map(),unknown:[]};
   if(cert===undefined)bucket.unknown.push(A);else{const x=bucket.known.get(cert)||[];x.push(A);bucket.known.set(cert,x)}
   buckets.set(f,bucket);
  }
  const usable=[...buckets].filter(([f,b])=>b.known.size>=2&&b.unknown.length>0).sort((a,b)=>a[0]<b[0]?-1:1);
  if(!usable.length)throw Error("no matched structure");
  const usedMatrix=new Set(),usedAugmented=new Set();
  for(let g=0;g<16;g++){
   let pair=null;
   for(let trial=0;trial<10000;trial++){
    const [f,bucket]=usable[(g+trial)%usable.length];
    const certs=shuffle([...bucket.known.keys()]);
    const c1=certs[0],c2=certs[1];
    const get=x=>x[rng()%x.length];
    const A=get(bucket.known.get(c1)),B=get(bucket.known.get(c2)),C=get(bucket.unknown);
    if([A,B,C].some(x=>usedMatrix.has(x.join(","))))continue;
    const possible=Array.from({length:16},(_,i)=>i).filter(b=>(pc(b&c1)&1)!==(pc(b&c2)&1));
    const b0=get(possible),b1=get(possible.filter(b=>(pc(b&c1)&1)!==(pc(b0&c1)&1)));
    const aug=[A,B,C].flatMap(M=>[b0,b1].map(b=>M.map((r,i)=>`${r}:${b>>i&1}`).sort().join(";")));
    if(new Set(aug).size!==6||aug.some(k=>usedAugmented.has(k)))continue;
    pair={matrices:[A,B,C],rhs:[b0,b1],f,aug};break;
   }
   if(!pair)throw Error("unique group exhausted");
   pair.matrices.forEach(x=>usedMatrix.add(x.join(",")));pair.aug.forEach(x=>usedAugmented.add(x));
   const group=`xor-rank-n${n}-g${String(g).padStart(2,"0")}`;
   for(let v=0;v<2;v++)for(let a=0;a<3;a++){
    const A=pair.matrices[a],b=pair.rhs[v],o=oracle(A,b,n);
    for(const lang of ["en","uk"]){
     const answer=lang==="en"?o.label:({even:"парна",odd:"непарна",unknown:"неможливо визначити"})[o.label];
     rows.push({schema:"lab.parity-xor-rank-candidate.v1",id:`${group}-v${v}-a${a}-${lang}`,group_id:group,lang,topic:"logic-probability-reasoning",family:"parity-xor-rank",split:"train",prompt:render(A,b,n,lang),answer,worked_response:worked(A,b,n,lang),n,rows:A,rhs:b,parity:o.label,view:v,case:a,structure_orbit:orbit(A,n),admission:"candidate_not_admitted"});
    }
   }
  }
 }
 return shuffle(rows);
}
function audit(rows){
 let checks=0;
 const check=(b,m)=>{checks++;if(!b)throw Error(m)};
 const ids=new Set(),prompts=new Set(),groups=new Map(),semantic=new Map(),matrixOrbits=new Map(),counts={},cues=new Map(),seenByN=new Map();
 function parse(prompt,lang){
  const lines=prompt.split("\n");if(lines.length!==6)throw Error("bad prompt lines");
  const m=lang==="en"?lines[0].match(/^The (\d+) bits x1 through x(\d+) are unknown\. XOR is addition modulo 2\. All four equations are true:$/):lines[0].match(/^(\d+) бітів від x1 до x(\d+) невідомі\. XOR — додавання за модулем 2\. Усі чотири рівняння істинні:$/);
  if(!m||m[1]!==m[2])throw Error("prompt header");
  const n=Number(m[1]);if(![6,8,10,12].includes(n))throw Error("bad length");
  const A=[];let rhs=0;
  for(let i=0;i<4;i++){
   const m=lines[i+1].match(/^XOR\((x\d+(?:, x\d+)*)\) = ([01])$/);if(!m)throw Error("equation");
   const indices=m[1].split(", ").map(x=>Number(x.slice(1)));if(indices.some(j=>j<1||j>n)||new Set(indices).size!==indices.length||indices.some((x,j)=>j&&x<=indices[j-1]))throw Error("variable indices");
   A.push(indices.reduce((s,x)=>s|(1<<(x-1)),0));rhs|=Number(m[2])<<i;
  }
  const q=lang==="en"?`Is the number of ones among all ${n} bits even, odd, or impossible to determine?`:`Кількість одиниць серед усіх ${n} бітів парна, непарна чи її неможливо визначити?`;
  if(lines[5]!==q)throw Error("question");
  return {n,A,rhs};
 }
 for(const r of rows){
  check(r.schema==="lab.parity-xor-rank-candidate.v1"&&r.split==="train"&&r.admission==="candidate_not_admitted"&&["en","uk"].includes(r.lang),"schema");
  check(typeof r.id==="string"&&typeof r.group_id==="string"&&!ids.has(r.id)&&!prompts.has(r.prompt),"duplicate");ids.add(r.id);prompts.add(r.prompt);
  const {n,A,rhs}=parse(r.prompt,r.lang);
  check(n===r.n&&JSON.stringify(A)===JSON.stringify(r.rows)&&rhs===r.rhs,"prompt binding");
  const sp=span(A),cert=sp.get((1<<n)-1),o=oracle(A,rhs,n);
  check(sp.size===16&&o.count===2**(n-4),"full rank");
  check(A.every(a=>pc(a)===({6:3,8:4,10:4,12:6})[n])&&A.reduce((x,y)=>x|y)===(1<<n)-1,"weight/coverage");
  check(o.label===(cert===undefined?"unknown":pc(cert&rhs)&1?"odd":"even"),"span vs enumeration");
  const expected=r.lang==="en"?o.label:({even:"парна",odd:"непарна",unknown:"неможливо визначити"})[o.label];
  check(r.parity===o.label&&r.answer===expected,"label");
  check(r.worked_response===worked(A,rhs,n,r.lang),"worked certificate");
  if(o.label==="unknown"){
   check(o.witnesses.every(x=>x!==null)&&o.witnesses.every(x=>A.every((a,i)=>(pc(a&x)&1)===(rhs>>i&1)))&&pc(o.witnesses[0])%2===0&&pc(o.witnesses[1])%2===1,"opposite witnesses");
  }else{
   check(A.reduce((x,a,i)=>x^((cert>>i&1)?a:0),0)===(1<<n)-1,"row-span certificate");
  }
  check(r.structure_orbit===orbit(A,n),"orbit");
  const aug=n+":"+A.map((a,i)=>`${a}:${rhs>>i&1}`).sort().join(";");
  if(semantic.has(aug))check(semantic.get(aug)===r.group_id,"cross-group semantic duplicate");else semantic.set(aug,r.group_id);
  const oo=matrixOrbits.get(r.structure_orbit)||new Set();oo.add(r.group_id);matrixOrbits.set(r.structure_orbit,oo);
  const g=groups.get(r.group_id)||[];g.push(r);groups.set(r.group_id,g);
  const h=counts[n]||{even:0,odd:0,unknown:0,en:0,uk:0};h[o.label]++;h[r.lang]++;counts[n]=h;
  const key=`${n}:${features(A,n)}:${rhs}`;const c=cues.get(key)||{even:0,odd:0,unknown:0};c[o.label]++;cues.set(key,c);
 }
 const usedMatrices=new Map();
 for(const [gid,g] of groups){
  check(g.length===12,"group size");
  const get=(v,a,l)=>g.find(x=>x.view===v&&x.case===a&&x.lang===l);
  for(let v=0;v<2;v++){
   const a=[0,1,2].map(i=>{const en=get(v,i,"en"),uk=get(v,i,"uk");check(en&&uk&&en.n===uk.n&&JSON.stringify(en.rows)===JSON.stringify(uk.rows)&&en.rhs===uk.rhs&&en.parity===uk.parity,"language pairing");return en});
   check(new Set(a.map(r=>r.parity)).size===3,"three-way contrast");
   check(a.every(r=>r.n===a[0].n&&features(r.rows,r.n)===features(a[0].rows,a[0].n)&&r.rhs===a[0].rhs),"matched nuisance features");
   check(new Set(a.map(r=>r.rows.join(","))).size===3,"distinct matrices");
  }
  for(let i=0;i<3;i++){
   const a=get(0,i,"en"),b=get(1,i,"en"),k=`${a.n}:${a.rows.join(",")}`;
   check(JSON.stringify(a.rows)===JSON.stringify(b.rows)&&a.rhs!==b.rhs,"RHS counterfactual");
   check(i===2?a.parity==="unknown"&&b.parity==="unknown":a.parity!==b.parity&&a.parity!=="unknown"&&b.parity!=="unknown","label counterfactual");
   check(!usedMatrices.has(k),"matrix reused in another group");usedMatrices.set(k,gid);
  }
 }
 check(rows.length===768&&groups.size===64&&semantic.size===384&&usedMatrices.size===192,"population");
 for(const n of [6,8,10,12]){const h=counts[n];check(h.even===64&&h.odd===64&&h.unknown===64&&h.en===96&&h.uk===96,"per-length balance")}
 const lookup=[...cues.values()].reduce((s,c)=>s+Math.max(c.even,c.odd,c.unknown),0)/rows.length;
 check(Math.abs(lookup-1/3)<1e-12,"matched feature shortcut");
 // Group closure through all row/column permutation orbits, regardless of RHS.
 const neighbor=new Map([...groups.keys()].map(x=>[x,new Set()]));
 for(const gs of matrixOrbits.values())for(const g of gs)for(const h of gs)neighbor.get(g).add(h);
 let seen=new Set(),components=[];
 for(const g of neighbor.keys()){if(seen.has(g))continue;let q=[g];seen.add(g);for(let i=0;i<q.length;i++)for(const h of neighbor.get(q[i]))if(!seen.has(h)){seen.add(h);q.push(h)}components.push(q.sort())}
 components.sort((a,b)=>b.length-a.length||a[0].localeCompare(b[0]));
 return {checks,rows:rows.length,groups:groups.size,distinct_semantic_cases:semantic.size,unique_ordered_matrices:usedMatrices.size,structural_orbits:matrixOrbits.size,orbits_shared_across_groups:[...matrixOrbits.values()].filter(g=>g.size>1).length,orbit_group_components:components,counts_by_length:counts,matched_feature_lookup_max_accuracy:lookup};
}
const rows=generate();const data=rows.map(r=>JSON.stringify(r)).join("\n")+"\n";const result=audit(data.trimEnd().split("\n").map(JSON.parse));const digest=createHash("sha256").update(data).digest("hex");if(digest!=="e4d6d25c1cd109115a4c656efdc9451c4d2ecff2db449f6f3023064808859085")throw Error("data digest mismatch");if(process.argv[2])writeFileSync(process.argv[2],data,{flag:"wx"});console.log(JSON.stringify({sha256:digest,...result},null,2));
