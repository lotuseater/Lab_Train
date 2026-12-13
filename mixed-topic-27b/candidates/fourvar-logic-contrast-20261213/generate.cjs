#!/usr/bin/env node
"use strict";
function build(){
const V=["A","B","C","D"],full=65535,seed=0x91f6b4ac;let s=seed,assertions=0;
const rnd=n=>{s^=s<<13;s^=s>>>17;s^=s<<5;return(s>>>0)%n};
const ck=(x,m)=>{assertions++;if(!x)throw Error(m)};
const lit=()=>({v:rnd(4),neg:!!rnd(2)});
const node=(op,a,b)=>({op,a,b});
const tree=n=>{if(n===1)return lit();let k=1+rnd(n-1);return node(rnd(2)?"&":"|",tree(k),tree(n-k))};
const str=t=>t.op?`(${str(t.a)}${t.op}${str(t.b)})`:`${t.neg?"!":""}${V[t.v]}`;
const ev=(t,a)=>t.op?(t.op==="&"?ev(t.a,a)&&ev(t.b,a):ev(t.a,a)||ev(t.b,a)):!!((a>>>(3-t.v))&1)!==t.neg;
const mask=t=>{let m=0;for(let a=0;a<16;a++)if(ev(t,a))m|=1<<a;return m};
const essential=m=>V.every((_,v)=>Array.from({length:16},(_,a)=>a).some(a=>!!(m&(1<<a))!==!!(m&(1<<(a^(1<<(3-v)))))));
const leaves=t=>t.op?leaves(t.a)+leaves(t.b):1;
function flip(t,k){if(!t.op)return {...t,neg:!t.neg};let l=leaves(t.a);return k<l?node(t.op,flip(t.a,k),t.b):node(t.op,t.a,flip(t.b,k-l))}
function flat(t){return t.op?[...flat(t.a),...flat(t.b)]:[t]}
function setLeaf(t,k,l){if(!t.op)return {...l};let n=leaves(t.a);return k<n?node(t.op,setLeaf(t.a,k,l),t.b):node(t.op,t.a,setLeaf(t.b,k-n,l))}
function exchange(t,i,j){let ls=flat(t);return setLeaf(setLeaf(t,i,ls[j]),j,ls[i])}
function norm(t){if(!t.op)return str(t);let p=[norm(t.a),norm(t.b)].sort();return '('+p[0]+t.op+p[1]+')'}
function bag(t){return flat(t).map(str).sort().join(',')}
function hasSub(t,k){return norm(t)===k||(t.op&&(hasSub(t.a,k)||hasSub(t.b,k)))}
function rewrites(t){if(!t.op)return [];let z=[];for(let a of rewrites(t.a))z.push(node(t.op,a,t.b));for(let b of rewrites(t.b))z.push(node(t.op,t.a,b));for(let [x,y] of [[t.a,t.b],[t.b,t.a]])if(y.op){if(y.op===t.op)z.push(node(t.op,node(t.op,x,y.a),y.b));else z.push(node(y.op,node(t.op,x,y.a),node(t.op,x,y.b)))}return z}
function reform(t){let z=rewrites(t);return z.length?alter(z[rnd(z.length)]):alter(t)}
function negative(f,a,b){let n=leaves(b),ls=flat(b);let choices=[];for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)if(str(ls[i])!==str(ls[j]))choices.push([i,j]);while(choices.length){let k=rnd(choices.length),[i,j]=choices.splice(k,1)[0],c=exchange(b,i,j);if(essential(mask(c))&&!answer(f,a,c).yes&&norm(c)!==norm(b))return c}return null}
function alter(t){if(!t.op)return {...t};let a=alter(t.a),b=alter(t.b);return rnd(2)?node(t.op,b,a):node(t.op,a,b)}
function parse(x){let i=0;function atom(){let c=x[i++];if(c==="("){let a=atom(),op=x[i++],b=atom();if(!["&","|"].includes(op)||x[i++]!==")")throw Error("parse");return {op,a,b}}let neg=c==="!";if(neg)c=x[i++];let v=V.indexOf(c);if(v<0)throw Error("literal");return {v,neg}}let t=atom();if(i!==x.length)throw Error("tail");return t}
const literalMasks=[0xff00,0xf0f0,0xcccc,0xaaaa];
function fast(t){if(t.op){let a=fast(t.a),b=fast(t.b);return t.op==="&"?a&b:a|b}return t.neg?full^literalMasks[t.v]:literalMasks[t.v]}
const perm=[];function perms(a,p=[]){if(!a.length){perm.push(p);return}a.forEach((x,i)=>perms(a.filter((_,j)=>j!==i),[...p,x]))}perms([0,1,2,3]);
const maps=perm.map(p=>Array.from({length:16},(_,x)=>p.reduce((a,v,i)=>a|(((x>>>(3-i))&1)<<(3-v)),0)));
function canon(ms,unordered=false){let out=null;for(let map of maps){let q=ms.map(m=>{let z=0;for(let a=0;a<16;a++)if(m&(1<<a))z|=1<<map[a];return z});if(unordered)q.sort((a,b)=>a-b);let k=q.map(x=>x.toString(16).padStart(4,"0")).join(":");if(out===null||k<out)out=k}return out}
const seen={equivalence:new Set(),entailment:new Set(),satisfiability:new Set()},rows=[],proposals={},groups=32;
const count=m=>{let n=0;for(;m;m&=m-1)n++;return n};
const witness=m=>{for(let i=0;i<16;i++)if(m&(1<<i))return V.map((v,j)=>`${v}=${(i>>>(3-j))&1}`).join(", ");return ""};
function answer(f,a,b){let x=mask(a),y=b?mask(b):0,viol=f==="equivalence"?x^y:f==="entailment"?x&(full^y):0;return {yes:f==="satisfiability"?x!==0:viol===0,x,y,viol}}
function emit(f,g,variant,a,b){let aa=str(a),bb=b?str(b):null,r=answer(f,a,b);ck(fast(parse(aa))===r.x,"independent mask A");if(b)ck(fast(parse(bb))===r.y,"independent mask B");let c=f==="satisfiability"?count(r.x):count(r.viol),w=f==="satisfiability"?witness(r.x):witness(r.viol);
for(let lang of ["en","uk"]){let yes=lang==="en"?(r.yes?"Yes":"No"):(r.yes?"Так":"Ні");let prefix=lang==="en"?"For Boolean A,B,C,D ∈ {0,1}, ! means NOT, & means AND, | means OR.":"Для булевих A,B,C,D ∈ {0,1}: ! — НЕ, & — І, | — АБО.";let q=lang==="en"?{equivalence:"Are F and G logically equivalent?",entailment:"Does F logically imply G?",satisfiability:"Is F satisfiable?"}[f]:{equivalence:"Чи логічно еквівалентні F і G?",entailment:"Чи випливає G логічно з F?",satisfiability:"Чи є F виконуваною?"}[f];
let expl=lang==="en"?(f==="satisfiability"?`Of 16 assignments, ${c} satisfy F.`:`Of 16 assignments, ${c} ${f==="equivalence"?"give different values for F and G":"make F true and G false"}.`):(f==="satisfiability"?`Із 16 наборів значень ${c} задовольняють F.`:`Із 16 наборів значень ${c} ${f==="equivalence"?"дають різні значення F і G":"роблять F істинною, а G хибною"}.`);
if(w)expl+=lang==="en"?` ${f==="satisfiability"?"Witness":"Counterexample"}: ${w}.`:` ${f==="satisfiability"?"Приклад":"Контрприклад"}: ${w}.`;
rows.push({schema:"lab.fourvar-logic-candidate.v1",id:`${g}-${variant}-${lang}`,group_id:g,family:f,variant,lang,topic:"logic-probability-reasoning",split:"train_candidate",prompt:`${prefix}\nF=${aa}${bb?`\nG=${bb}`:""}\n${q} ${lang==="en"?"Explain using the 16 possible assignments.":"Поясніть, використовуючи 16 можливих наборів значень."}`,answer:yes,response:`${expl}\n${lang==="en"?"Answer":"Відповідь"}: ${yes}`,author:"program:fourvar-logic-contrast-1213-v1",admission:"candidate_requires_group_disjointness_and_pack_qualification",verification:{satisfying_F:count(r.x),satisfying_G:b?count(r.y):null,violating_assignments:f==="satisfiability"?null:c,witness:w||null}})}
}
function pair(f,i){let pos,neg;for(let tries=0;tries<150000;tries++){proposals[f]=(proposals[f]||0)+1;
if(f==="equivalence"||f==="entailment"){let a=tree(6+rnd(3)),ma=mask(a);if(!essential(ma))continue;let b=f==="equivalence"?reform(a):reform(node("|",alter(a),tree(2+rnd(3))));let mb=mask(b);if(!essential(mb)||norm(a)===norm(b)||(f==="entailment"&&(ma===mb||hasSub(b,norm(a)))))continue;let c=negative(f,a,b);if(!c)continue;let mc=mask(c);ck(bag(b)===bag(c),"matched literal multiset");ck(answer(f,a,b).yes,"rewrite preserved");let k1=canon([ma,mb],f==="equivalence"),k2=canon([ma,mc],f==="equivalence");if(k1===k2||seen[f].has(k1)||seen[f].has(k2))continue;seen[f].add(k1);seen[f].add(k2);pos=[a,b];neg=[a,c];
}else{let clauses=[];let keys=new Set();while(clauses.length<9){let a=lit(),b=lit();if(a.v===b.v)continue;let k=[str(a),str(b)].sort().join("|");if(keys.has(k))continue;keys.add(k);clauses.push(node("|",a,b))}let combine=x=>x.reduce((a,b)=>node("&",a,b));let a=combine(clauses);if(mask(a)!==0)continue;let cc=null,b=null;let choices=[];for(let i=0;i<18;i++)for(let j=i+1;j<18;j++)if((i>>1)!==(j>>1))choices.push([i,j]);while(choices.length){let [i,j]=choices.splice(rnd(choices.length),1)[0],ls=clauses.flatMap(t=>[t.a,t.b]);if(str(ls[i])===str(ls[j]))continue;[ls[i],ls[j]]=[ls[j],ls[i]];let z=Array.from({length:9},(_,k)=>node("|",ls[2*k],ls[2*k+1]));if(z.some(t=>t.a.v===t.b.v)||new Set(z.map(t=>[str(t.a),str(t.b)].sort().join("|"))).size!==9)continue;let cand=combine(z);if(essential(mask(cand))){cc=z;b=cand;break}}if(!cc)continue;ck(bag(a)===bag(b),"SAT matched literal multiset");let both=x=>V.every((_,i)=>[false,true].every(n=>x.some(t=>[t.a,t.b].some(l=>l.v===i&&l.neg===n))));if(!both(clauses)||!both(cc))continue;let key=x=>perm.map(p=>x.map(t=>[t.a,t.b].map(l=>`${p[l.v]}${+l.neg}`).sort().join("")).sort().join(":")).sort()[0];let k1=key(cc),k2=key(clauses);if(k1===k2||seen[f].has(k1)||seen[f].has(k2))continue;seen[f].add(k1);seen[f].add(k2);pos=[b,null];neg=[a,null]}
ck(answer(f,...pos).yes&&!answer(f,...neg).yes,"label pair");let g=`fourvar-1213-${f}-${String(i).padStart(3,"0")}`;emit(f,g,"positive",...pos);emit(f,g,"negative",...neg);return}throw Error(`generation exhausted ${f} ${i}`)}
for(let f of Object.keys(seen))for(let i=0;i<groups;i++)pair(f,i);
ck(new Set(rows.map(r=>r.id)).size===rows.length,"duplicate id");ck(new Set(rows.map(r=>r.prompt)).size===rows.length,"duplicate prompt");for(let f of Object.keys(seen))for(let lang of ["en","uk"]){let z=rows.filter(r=>r.family===f&&r.lang===lang);ck(z.length===2*groups,"count");ck(z.filter(r=>r.variant==="positive").length===groups,"balance")}
return {rows,stats:{seed:"0x91f6b4ac",groups_per_family:groups,rows:rows.length,groups:groups*3,proposals,assertions,unique_signatures:Object.fromEntries(Object.entries(seen).map(([k,v])=>[k,v.size]))}};
}
const result=build();
if(require.main===module){for(const row of result.rows)process.stdout.write(JSON.stringify(row)+"\n");process.stderr.write(JSON.stringify(result.stats)+"\n");}
module.exports={build};
