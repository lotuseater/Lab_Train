// Original synthetic training candidate, no private data.
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function generate(oldRows){
  const avoid=new Set(oldRows.map(r=>r.bits)),used=new Set(avoid),out=[];
  let state=0xd18ca721;
  const rng=()=>{state^=state<<13;state^=state>>>17;state^=state<<5;return state>>>0};
  const complement=b=>[...b].map(x=>x==="1"?"0":"1").join("");
  for(const n of [9,12,15,18,23,28,33,38]){
    for(let k=0;k<=Math.floor((n-1)/2);k++){
      let quartet=null;
      for(let attempt=0;attempt<20000;attempt++){
        const a=Array.from({length:n},(_,i)=>i<k?"1":"0");
        for(let i=n-1;i>0;i--){let j=rng()%(i+1);[a[i],a[j]]=[a[j],a[i]];}
        const z=a.flatMap((x,i)=>x==="0"?[i]:[]),flip=z[rng()%z.length],b=a.slice();b[flip]="1";
        const x=a.join(""),y=b.join(""),q=[x,y,complement(x),complement(y)];
        if(new Set(q).size===4&&q.every(s=>!used.has(s))){quartet=q;break;}
      }
      if(!quartet)throw Error(`no fresh quartet n=${n},k=${k}`);
      quartet.forEach(x=>used.add(x));
      const group=`parity-count-n${n}-e${k}`;
      for(let i=0;i<4;i++)for(const lang of ["en","uk"]){
        const bits=quartet[i],count=[...bits].reduce((s,b)=>s+(b==="1"),0),odd=count%2===1,parity=odd?"odd":"even";
        const prompt=lang==="en"?`Binary string: ${bits}\nIs the number of ones even or odd?`:`Двійковий рядок: ${bits}\nКількість одиниць парна чи непарна?`;
        const answer=lang==="en"?parity:(odd?"непарна":"парна");
        const worked=lang==="en"?`Number of ones: ${count}.\nAnswer: ${answer}`:`Кількість одиниць: ${count}.\nВідповідь: ${answer}`;
        out.push({schema:"lab.parity-count-coverage-candidate.v1",id:`${group}-v${i}-${lang}`,group_id:group,lang,topic:"logic-probability-reasoning",family:"parity-count-coverage",split:"train",prompt,answer,worked_response:worked,bits,count,parity,view:i,orbit_key:`${n}:${count}`,admission:"candidate_not_admitted"});
      }
    }
  }
  // Shuffle without conditioning on labels, avoiding the old fixed row-order cue.
  for(let i=out.length-1;i>0;i--){let j=rng()%(i+1);[out[i],out[j]]=[out[j],out[i]];}
  return out;
}
function audit(rows,oldRows){
  let assertions=0;
  const check=(b,m)=>{assertions++;if(!b)throw Error(m);};
  const old=new Set(oldRows.map(r=>r.bits)),ids=new Set(),strings=new Map(),prompts=new Set(),groups=new Map(),stats=new Map();
  for(const r of rows){
    check(r.schema==="lab.parity-count-coverage-candidate.v1"&&r.split==="train"&&r.admission==="candidate_not_admitted"&&["en","uk"].includes(r.lang),"schema");
    check(!ids.has(r.id)&&!prompts.has(r.prompt),"duplicates");ids.add(r.id);prompts.add(r.prompt);
    const m=r.prompt.match(/^Binary string: ([01]+)\nIs the number of ones even or odd\?$/)||r.prompt.match(/^Двійковий рядок: ([01]+)\nКількість одиниць парна чи непарна\?$/);
    check(m&&m[1]===r.bits,"prompt");const n=m[1].length,k=(m[1].match(/1/g)||[]).length,odd=k%2===1;
    check(k===r.count&&r.orbit_key===`${n}:${k}`&&r.parity===(odd?"odd":"even"),"count/parity");
    const a=r.lang==="en"?(odd?"odd":"even"):(odd?"непарна":"парна");
    check(r.answer===a&&r.worked_response===(r.lang==="en"?`Number of ones: ${k}.\nAnswer: ${a}`:`Кількість одиниць: ${k}.\nВідповідь: ${a}`),"target");
    check(!old.has(r.bits),"PR5 exact collision");
    if(strings.has(r.bits))check(strings.get(r.bits)===r.group_id,"cross-group duplicates");else strings.set(r.bits,r.group_id);
    if(!groups.has(r.group_id))groups.set(r.group_id,[]);groups.get(r.group_id).push(r);
    if(!stats.has(n))stats.set(n,{n,even:0,odd:0,counts:new Map(),en:0,uk:0});
    const s=stats.get(n);s[r.parity]++;s[r.lang]++;s.counts.set(k,(s.counts.get(k)||0)+1);
  }
  const hd=(a,b)=>[...a].reduce((s,x,i)=>s+(x!==b[i]),0);
  for(const [g,rs] of groups){
    check(rs.length===8,"group length");
    const v=[0,1,2,3].map(i=>{let a=rs.find(r=>r.view===i&&r.lang==="en"),b=rs.find(r=>r.view===i&&r.lang==="uk");check(a&&b&&a.bits===b.bits,"language pairing");return a});
    check(new Set(v.map(r=>r.bits)).size===4,"distinct group views");
    check(v.every(r=>r.bits.length===v[0].bits.length),"group lengths");
    check(hd(v[0].bits,v[1].bits)===1&&hd(v[2].bits,v[3].bits)===1,"single flip");
    check(hd(v[0].bits,v[2].bits)===v[0].bits.length&&hd(v[1].bits,v[3].bits)===v[0].bits.length,"complement");
    check(v[0].parity!==v[1].parity&&v[2].parity!==v[3].parity,"flip label");
    for(const [a,b] of [[v[0],v[2]],[v[1],v[3]]])check(a.bits.length%2?(a.parity!==b.parity):(a.parity===b.parity),"complement label");
  }
  let out=[];
  for(const s of [...stats.values()].sort((a,b)=>a.n-b.n)){
    check(s.even===s.odd&&s.en===s.uk,"length label/language balance");
    for(let k=0;k<=s.n;k++)check(s.counts.has(k)&&s.counts.get(k)===s.counts.get(s.n-k),"complete symmetric support");
    out.push({n:s.n,rows:s.en+s.uk,groups:(s.en+s.uk)/8,distinct_counts:s.counts.size,missing_counts:[],even:s.even,odd:s.odd,low_density:s.counts.size?Array.from(s.counts).filter(([k])=>4*k<=s.n).reduce((x,[,v])=>x+v,0):0,high_density:Array.from(s.counts).filter(([k])=>4*k>=3*s.n).reduce((x,[,v])=>x+v,0)});
  }
  check(rows.length===720&&groups.size===90&&strings.size===360&&stats.size===8,"population");
  const hist={};rows.forEach((r,i)=>{const k=i%4;const h=hist[k]||[0,0];h[Number(r.parity==="odd")]++;hist[k]=h});
  return {assertions,rows:rows.length,groups:groups.size,distinct_bitstrings:strings.size,count_classes:out.reduce((s,x)=>s+x.distinct_counts,0),lengths:out,shuffled_index_mod4_majority:Object.values(hist).reduce((s,h)=>s+Math.max(...h),0)/rows.length};
}
const [oldPath,newPath]=process.argv.slice(2);
if(!oldPath)throw Error("usage: node generate.mjs PR5_JSONL [NEW_JSONL]");
const oldBytes=readFileSync(oldPath);if(createHash("sha256").update(oldBytes).digest("hex")!=="b15f38fdefccad56b995e46f77f847c8dd0857b9db67dac9f1f4bf0f5e5dc96d")throw Error("original candidate digest mismatch");
const old=oldBytes.toString("utf8").trimEnd().split("\n").map(JSON.parse);
const rows=generate(old);const data=rows.map(r=>JSON.stringify(r)).join("\n")+"\n";
const stats=audit(rows,old);if(newPath)writeFileSync(newPath,data,{flag:"wx"});console.log(JSON.stringify({sha256:createHash("sha256").update(data).digest("hex"),...stats},null,2));
