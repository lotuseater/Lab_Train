// Original synthetic TRAIN CANDIDATE generator. No external data.
import {writeFileSync} from 'node:fs';
import {dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
function sha256(str){
 const bytes=[];for(const c of str){let n=c.codePointAt(0);if(n<128)bytes.push(n);else if(n<2048)bytes.push(192|(n>>6),128|(n&63));else if(n<65536)bytes.push(224|(n>>12),128|((n>>6)&63),128|(n&63));else bytes.push(240|(n>>18),128|((n>>12)&63),128|((n>>6)&63),128|(n&63));}
 const bit=bytes.length*8;bytes.push(128);while(bytes.length%64!==56)bytes.push(0);for(let i=7;i>=0;i--)bytes.push(Math.floor(bit/2**(8*i))&255);
 const k=[],h=[];for(let n=2;k.length<64;n++){let prime=true;for(let j=2;j*j<=n;j++)if(n%j===0){prime=false;break;}if(prime){if(h.length<8)h.push((Math.sqrt(n)%1*2**32)>>>0);k.push((Math.cbrt(n)%1*2**32)>>>0)}}
 const r=(v,n)=>(v>>>n)|(v<<(32-n));const w=new Uint32Array(64);
 for(let off=0;off<bytes.length;off+=64){for(let j=0;j<16;j++){let i=off+4*j;w[j]=(bytes[i]<<24)|(bytes[i+1]<<16)|(bytes[i+2]<<8)|bytes[i+3]}for(let j=16;j<64;j++){let a=w[j-15],b=w[j-2];w[j]=(w[j-16]+(r(a,7)^r(a,18)^(a>>>3))+w[j-7]+(r(b,17)^r(b,19)^(b>>>10)))>>>0}
 let [a,b,c,d,e,f,g,z]=h;for(let j=0;j<64;j++){let t1=(z+(r(e,6)^r(e,11)^r(e,25))+((e&f)^((~e)&g))+k[j]+w[j])>>>0,t2=((r(a,2)^r(a,13)^r(a,22))+((a&b)^(a&c)^(b&c)))>>>0;z=g;g=f;f=e;e=(d+t1)>>>0;d=c;c=b;b=a;a=(t1+t2)>>>0}let vals=[a,b,c,d,e,f,g,z];for(let j=0;j<8;j++)h[j]=(h[j]+vals[j])>>>0}
 return h.map(v=>v.toString(16).padStart(8,"0")).join("")
}
function build(){
 const n=6, id=[0,1,2,3,4,5], seed=0x85b247cd;let rng=seed, checks=0;
 const assert=(b,msg)=>{checks++;if(!b)throw Error(msg)};
 const rand=()=>{rng^=rng<<13;rng^=rng>>>17;rng^=rng<<5;return rng>>>0};
 const shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){let j=rand()%(i+1);[a[i],a[j]]=[a[j],a[i]]}return a};
 const enc=a=>a.map(x=>x+1).join("");
 const same=(a,b)=>enc(a)===enc(b);
 const valid=a=>a.length===n&&new Set(a).size===n&&a.every(x=>Number.isInteger(x)&&x>=0&&x<n);
 const inv=a=>id.map(x=>a.indexOf(x));
 const compose=(a,b)=>a.map(x=>b[x]);
 const run=(maps,order)=>order.reduce((v,i)=>compose(v,maps[i]),id);
 const backward=(maps,order)=>{const out=Array(n);const inverse=order.slice().reverse().map(i=>inv(maps[i]));for(let y=0;y<n;y++){let x=y;for(const p of inverse)x=p[x];out[x]=y}return out};
 function perms(a){if(a.length===0)return [[]];return a.flatMap((v,i)=>perms(a.filter((_,j)=>j!==i)).map(p=>[v,...p]))}
 const labels=perms(id).map(p=>[p,inv(p)]);
 const groupKey=maps=>{let best=null;for(const [r,ri] of labels){let k=maps.map(p=>enc(compose(compose(ri,p),r))).sort().join("-");if(best===null||k<best)best=k}return best};
 function parsePrompt(s){const maps=[...s.matchAll(/P([1-5])=\[([1-6](?:,[1-6]){5})\]/g)].map(m=>({i:+m[1]-1,p:m[2].split(",").map(x=>+x-1)}));const order=s.match(/P[1-5](?: -> P[1-5])+/);if(!order)throw Error("missing order");return {maps:maps.sort((a,b)=>a.i-b.i).map(x=>x.p),order:[...order[0].matchAll(/P([1-5])/g)].map(m=>+m[1]-1)}}
 const format=a=>"["+a.map(x=>x+1).join(",")+"]";
 const groups=[],rows=[],keys=new Set(),promptSet=new Set(),ids=new Set(),answerSet=new Set(),stats={};
 for(let depth=2;depth<=5;depth++){
  stats[depth]={groups:0,rows:0,different_contrast:0,reverse_whole_order_wrong:0,ordered_cases:0,answer_first_position:[0,0,0,0,0,0]};
  for(let count=0;count<16;count++){
   let maps,order,contrast,answers,key,swap;
   for(let trial=0;trial<10000;trial++){
    maps=Array.from({length:depth},()=>shuffle(id));if(maps.some(p=>same(p,id))||new Set(maps.map(enc)).size!==depth)continue;
    order=shuffle(Array.from({length:depth},(_,i)=>i));contrast=order.slice();swap=rand()%(depth-1);[contrast[swap],contrast[swap+1]]=[contrast[swap+1],contrast[swap]];
    answers=[run(maps,order),run(maps,contrast)];
    if(same(...answers)||answers.some(a=>same(a,id)||maps.some(p=>same(p,a))))continue;
    key=groupKey(maps);if(keys.has(key))continue;break
   }
   assert(key&&!keys.has(key),"group generation failed");keys.add(key);
   const group_id=`perm6-d${depth}-g${String(count+1).padStart(2,"0")}`;
   assert(maps.every(valid)&&new Set(maps.map(enc)).size===depth,"invalid permutation");
   assert(!same(...answers),"order contrast degenerate");
   assert(order.filter((v,i)=>v!==contrast[i]).length===2&&order[swap]===contrast[swap+1]&&order[swap+1]===contrast[swap],"not adjacent swap");
   assert(groupKey(maps.slice().reverse())===key,"multiset grouping");
   groups.push({group_id,semantic_group_key:key,depth,operations:maps.map(p=>p.map(x=>x+1)),orders:[order,contrast].map(o=>o.map(x=>x+1))});
   stats[depth].groups++;stats[depth].different_contrast++;
   for(let v=0;v<2;v++){
    const o=[order,contrast][v], ans=answers[v];let prefix=id;const steps=[];
    assert(same(ans,backward(maps,o)),"independent inverse oracle disagrees");
    assert(valid(ans)&&!same(ans,id)&&maps.every(p=>!same(p,ans)),"copy shortcut");
    for(let t=0;t<o.length;t++){prefix=compose(prefix,maps[o[t]]);assert(same(prefix,backward(maps,o.slice(0,t+1))),"prefix inverse mismatch");steps.push(format(prefix))}
    const reversed=run(maps,o.slice().reverse());if(!same(reversed,ans))stats[depth].reverse_whole_order_wrong++;
    stats[depth].ordered_cases++;stats[depth].answer_first_position[ans[0]]++;answerSet.add(enc(ans));
    const listing=maps.map((p,i)=>`P${i+1}=${format(p)}`).join("; "), orderText=o.map(i=>`P${i+1}`).join(" -> ");
    for(const lang of ["en","uk"]){
     const prompt=lang==="en"?`Each list gives a map on {1,2,3,4,5,6}: its ith entry is the image of i. Apply the maps in the stated order, left to right (the next map acts on the previous image). ${listing}. Order: ${orderText}. Return the six images of 1 through 6 as a list.`:`Кожен список задає відображення на {1,2,3,4,5,6}: його i-й елемент є образом i. Застосуй відображення у вказаному порядку зліва направо (наступне діє на попередній образ). ${listing}. Порядок: ${orderText}. Поверни список шести образів чисел від 1 до 6.`;
     const worked=(lang==="en"?"Images after each application: ":"Образи після кожного застосування: ")+o.map((j,t)=>`P${j+1}: ${steps[t]}`).join("; ")+(lang==="en"?`. Answer: ${format(ans)}`:`. Відповідь: ${format(ans)}`);
     const row={id:`${group_id}-o${v+1}-${lang}`,group_id,semantic_group_key:key,language:lang,topic:"logic-probability-reasoning",depth,prompt,answer:format(ans),worked_response:worked,source:"original_synthetic_permutation_order_v1"};
     assert(!ids.has(row.id)&&!promptSet.has(prompt),"duplicate row");ids.add(row.id);promptSet.add(prompt);
     const parsed=parsePrompt(prompt);assert(parsed.maps.length===maps.length&&parsed.maps.every((p,i)=>same(p,maps[i]))&&parsed.order.join(",")===o.join(","),"prompt transport mismatch");
     assert(row.answer===format(backward(parsed.maps,parsed.order))&&worked.endsWith(row.answer),"target transport mismatch");rows.push(row);stats[depth].rows++
    }
   }
  }
 }
 assert(groups.length===64&&rows.length===256&&keys.size===64&&promptSet.size===256,"counts");
 // Deterministic negative witnesses for the independent inverse oracle and grouping.
 const a=[1,0,2,3,4,5],b=[0,2,1,3,4,5],ren=[5,0,1,2,3,4];
 assert(!same(run([a,b],[0,1]),run([a,b],[1,0])),"noncommuting witness");
 assert(same(run([a,b],[0,1]),backward([a,b],[0,1])),"witness inverse");
 assert(groupKey([a,b])===groupKey([a,b].map(p=>compose(compose(inv(ren),p),ren))),"renaming witness");
 assert(!same(run([a,b],[0,1]),b),"last map witness");
 assert(sha256("abc")==="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","sha vector");
 return {rows,groups,stats,checks,distinct_answers:answerSet.size,seed:"0x85b247cd"}
}
const d=build(), dir=dirname(fileURLToPath(import.meta.url));
const rows=d.rows.map(x=>JSON.stringify(x)).join("\n")+"\n";
const groups=JSON.stringify(d.groups,null,2)+"\n";
writeFileSync(join(dir,"train-candidates.jsonl"),rows);
writeFileSync(join(dir,"groups.json"),groups);
console.log(JSON.stringify({rows:d.rows.length,groups:d.groups.length,checks:d.checks,stats:d.stats,distinct_answers:d.distinct_answers,sha256:sha256(rows),groups_sha256:sha256(groups)},null,2));
