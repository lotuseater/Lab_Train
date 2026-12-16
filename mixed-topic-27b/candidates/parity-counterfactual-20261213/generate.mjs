// Original generated train-only corpus, deterministic. No private input.
import {writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function generate(){
  let state=0x71c9d52b;
  const next=()=>{state^=state<<13;state^=state>>>17;state^=state<<5;return state>>>0;};
  const shuffle=a=>{for(let i=a.length-1;i>0;i--){const j=next()%(i+1);[a[i],a[j]]=[a[j],a[i]];}return a;};
  const seen=new Set(),rows=[];
  for(const n of [9,12,15,18,23,28,33,38]) for(let g=0;g<12;g++){
    const counts=Array.from({length:n-3},(_,i)=>i+2).filter(c=>c%2===0);
    const k=counts[g%counts.length],delta=g%2===0?1:-1;
    let strings,positions;
    for(let attempt=0;attempt<10000;attempt++){
      const a=shuffle(Array.from({length:n},(_,i)=>i<k?"1":"0"));
      const candidates=a.flatMap((b,i)=>b===(delta===1?"0":"1")?[i]:[]);
      const f=candidates[next()%candidates.length],b=a.slice();b[f]=delta===1?"1":"0";
      const p=shuffle(Array.from({length:n},(_,i)=>i));
      strings=[a.join(""),b.join(""),p.map(i=>a[i]).join(""),p.map(i=>b[i]).join("")];
      positions=[f,p.indexOf(f)];
      if(new Set(strings).size===4&&strings.every(s=>!seen.has(s)))break;
      strings=null;
    }
    if(!strings)throw Error("bounded generation exhausted");
    strings.forEach(s=>seen.add(s));
    const group=`parity-cf-n${n}-g${String(g).padStart(2,"0")}`;
    for(let v=0;v<2;v++)for(let c=0;c<2;c++)for(const lang of ["en","uk"]){
      const bits=strings[2*v+c],count=k+(c?delta:0),label=c?"odd":"even";
      const prompt=lang==="en"?`Binary string: ${bits}\nIs the number of ones even or odd?`:`Двійковий рядок: ${bits}\nКількість одиниць парна чи непарна?`;
      const answer=lang==="en"?label:(c?"непарна":"парна");
      const worked=lang==="en"?`Number of ones: ${count}.\nAnswer: ${answer}`:`Кількість одиниць: ${count}.\nВідповідь: ${answer}`;
      rows.push({schema:"lab.parity-counterfactual-candidate.v1",id:`${group}-v${v}-c${c}-${lang}`,group_id:group,lang,topic:"logic-probability-reasoning",family:"parity-counterfactual",split:"train",prompt,answer,worked_response:worked,bits,count,parity:label,view:v,counterfactual:c,flip_index:positions[v],admission:"candidate_not_admitted"});
    }
  }
  return rows;
}
function audit(rows){
  let assertions=0;
  const check=(x,m)=>{assertions++;if(!x)throw Error(m);};
  const groups=new Map(),ids=new Set(),prompts=new Set(),math=new Map(),byLength={};
  const hamming=(a,b)=>[...a].filter((x,i)=>x!==b[i]).length;
  for(const r of rows){
    check(!ids.has(r.id),"duplicate id");ids.add(r.id);
    check(!prompts.has(r.prompt),"duplicate prompt");prompts.add(r.prompt);
    const bits=r.prompt.match(/: ([01]+)\n/)?.[1];
    check(bits===r.bits,"prompt binding");
    const count=(bits.match(/1/g)||[]).length;
    check(count===r.count,"count");
    const odd=count%2===1;
    check(r.parity===(odd?"odd":"even"),"parity");
    const label=r.lang==="en"?(odd?"odd":"even"):(odd?"непарна":"парна");
    check(r.answer===label,"target");
    check(r.worked_response===(r.lang==="en"?`Number of ones: ${count}.\nAnswer: ${label}`:`Кількість одиниць: ${count}.\nВідповідь: ${label}`),"worked target");
    check(r.split==="train"&&r.admission==="candidate_not_admitted","split");
    if(math.has(bits))check(math.get(bits)===r.group_id,"cross-group string duplicate");else math.set(bits,r.group_id);
    const group=groups.get(r.group_id)||[];group.push(r);groups.set(r.group_id,group);
    const cell=byLength[bits.length]||{even:0,odd:0,en:0,uk:0};cell[r.parity]++;cell[r.lang]++;byLength[bits.length]=cell;
  }
  for(const [id,g] of groups){
    check(g.length===8,"group count");
    const lookup=(v,c,l)=>g.find(r=>r.view===v&&r.counterfactual===c&&r.lang===l);
    for(let v=0;v<2;v++)for(let c=0;c<2;c++){
      const a=lookup(v,c,"en"),b=lookup(v,c,"uk");
      check(a&&b&&a.bits===b.bits&&a.count===b.count&&a.parity===b.parity,"translation pair");
    }
    for(let v=0;v<2;v++){
      const a=lookup(v,0,"en"),b=lookup(v,1,"en");
      check(a.bits.length===b.bits.length&&hamming(a.bits,b.bits)===1,"counterfactual");
      check(a.bits[a.flip_index]!==b.bits[a.flip_index]&&a.flip_index===b.flip_index,"flip location");
      check(a.parity==="even"&&b.parity==="odd"&&Math.abs(a.count-b.count)===1,"opposite");
    }
    for(let c=0;c<2;c++){
      const a=lookup(0,c,"en"),b=lookup(1,c,"en");
      check(a.bits!==b.bits&&a.bits.length===b.bits.length&&a.count===b.count,"permutation");
    }
  }
  check(rows.length===768&&groups.size===96&&math.size===384,"total");
  for(const x of Object.values(byLength))check(x.even===48&&x.odd===48&&x.en===48&&x.uk===48,"balance");
  return {assertions,rows:rows.length,groups:groups.size,distinct_bitstrings:math.size,distinct_prompts:prompts.size,by_length:byLength};
}
const rows=generate();
const data=rows.map(r=>JSON.stringify(r)).join("\n")+"\n";
const result=audit(data.trimEnd().split("\n").map(JSON.parse));
const sha256=createHash("sha256").update(data,"utf8").digest("hex");
if(sha256!=="b15f38fdefccad56b995e46f77f847c8dd0857b9db67dac9f1f4bf0f5e5dc96d")throw Error("generated bytes differ");
if(process.argv[2])writeFileSync(process.argv[2],data,{flag:"wx"});
console.log(JSON.stringify({sha256,...result},null,2));
