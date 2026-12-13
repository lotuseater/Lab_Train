"use strict";
const fs=require("node:fs"),crypto=require("node:crypto");
const verify=function verify(data,groupText){
  "use strict";
  let assertions=0;const ck=(v,s)=>{assertions++;if(!v)throw Error(s)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  ck(data.endsWith("\n")&&groupText.endsWith("\n"),"newline");
  const rows=data.trimEnd().split("\n").map(JSON.parse),groups=JSON.parse(groupText),gm=new Map(),keys=new Set(),ids=new Set(),prompts=new Set(),variants=new Map(),cells={};
  ck(rows.length===576&&groups.length===72,"count");
  const mats=[[1,0,0,1],[-1,0,0,1],[1,0,0,-1],[-1,0,0,-1],[0,1,1,0],[0,-1,1,0],[0,1,-1,0],[0,-1,-1,0]],rot=[[1,0,0,1],[0,-1,1,0],[-1,0,0,-1],[0,1,-1,0]];
  const grid=[-1,0,1].flatMap(x=>[-1,0,1].map(y=>[x,y])),mul=(m,p)=>[m[0]*p[0]+m[1]*p[1],m[2]*p[0]+m[3]*p[1]];
  function step(p,o){
    const [x,y]=p.map(BigInt),a=BigInt(o[1]);
    let out;if(o[0]==="H")out=[x+a*y**2n,y];else if(o[0]==="V")out=[x,y+a*x**2n];else if(o[0]==="T")out=[x+a,y+BigInt(o[2])];
    else {const m=(o[0]==="R"?rot[o[1]]:o[1]===0?[1,0,0,-1]:[-1,0,0,1]).map(BigInt);out=[m[0]*x+m[1]*y,m[2]*x+m[3]*y];}
    return out.map(Number);
  }
  const trace=(p,o)=>o.map(x=>p=step(p,x));
  function key(p,ops){return mats.map(m=>{const inv=[m[0],m[2],m[1],m[3]];return JSON.stringify([mul(m,p),ops.map(o=>JSON.stringify(grid.map(q=>mul(m,step(mul(inv,q),o))))).sort()]);}).sort()[0];}
  function valid(o){return Array.isArray(o)&&o.slice(1).every(Number.isInteger)&&(
    o[0]==="R"?o.length===2&&[1,2,3].includes(o[1]):o[0]==="F"?o.length===2&&[0,1].includes(o[1]):o[0]==="T"?o.length===3&&o.slice(1).every(v=>Math.abs(v)<=2)&&o.slice(1).some(v=>v!==0):["H","V"].includes(o[0])&&o.length===2&&[-2,-1,1,2].includes(o[1]));}
  for(const g of groups){
    ck(!gm.has(g.group_id)&&!keys.has(g.canonical_key),"group duplicate");
    ck(["periodic","polynomial","mixed"].includes(g.family)&&[2,3,4].includes(g.depth),"family/depth");
    ck(g.initial.length===2&&g.initial.every(x=>Number.isInteger(x)&&Math.abs(x)<=3)&&g.initial.some(x=>x!==0),"start");
    ck(g.orders.length===2&&g.orders.every(o=>o.length===g.depth&&o.every(valid)),"operations");
    for(const ops of g.orders){const t=ops.map(o=>o[0]);ck(g.family==="periodic"?t.every(x=>"RF".includes(x)):g.family==="polynomial"?t.every(x=>"HVT".includes(x))&&t.some(x=>"HV".includes(x)):t.some(x=>"RF".includes(x))&&t.some(x=>"HVT".includes(x)),"family binding");}
    let s=g.orders[0].map(o=>o.slice()),j=g.swapped_adjacent_index;ck(Number.isInteger(j)&&j>=0&&j<s.length-1&&!eq(s[j],s[j+1]),"swap index");[s[j],s[j+1]]=[s[j+1],s[j]];ck(eq(s,g.orders[1]),"one adjacent swap");
    const ts=g.orders.map(o=>trace(g.initial,o)),ends=ts.map(t=>t.at(-1));ck(ts.flat(2).every(x=>Number.isSafeInteger(x)&&Math.abs(x)<=120),"bound");ck(eq(ends,g.finals)&&g.order_changes_final===!eq(ends[0],ends[1]),"order result");
    ck(g.canonical_key===key(g.initial,g.orders[0])&&g.canonical_key===key(g.initial,g.orders[1]),"conjugation key");
    let c=[g.family,g.depth,g.order_changes_final].join("/");cells[c]=(cells[c]||0)+1;gm.set(g.group_id,g);keys.add(g.canonical_key);
  }
  ck(Object.keys(cells).length===18&&Object.values(cells).every(x=>x===4),"balance");
  const fmt=p=>`(${p[0]}, ${p[1]})`;
  const ends={en:["Return only the final ordered pair (x, y).","Show the ordered pair after each numbered operation, then give the final ordered pair (x, y)."],uk:["Поверніть лише кінцеву впорядковану пару (x, y).","Покажіть впорядковану пару після кожної пронумерованої операції, а потім наведіть кінцеву впорядковану пару (x, y)."]};
  function parseOp(s,l){
    const n=(s.match(/-?\d+/g)||[]).map(Number);
    if(s.startsWith(l==="en"?"rotate ":"поверніть на ")){ck(n.length===1&&[90,180,270].includes(n[0])&&s.includes(l==="en"?"counterclockwise":"проти годинникової стрілки"),"rotation");return ["R",n[0]/90];}
    if(s.startsWith(l==="en"?"reflect across":"відобразіть відносно")){ck(n.length===0&&/\b[xy](?:-axis)?$/.test(s),"reflection");return ["F",/\bx(?:-axis)?$/.test(s)?0:1];}
    if(s.startsWith(l==="en"?"replace ":"замініть ")){let m=s.match(l==="en"?/^replace ([xy]) by \1 \+ \((-?\d+)\)·([xy])²; keep \3 unchanged$/:/^замініть ([xy]) на \1 \+ \((-?\d+)\)·([xy])²; залиште \3 без змін$/);ck(!!m&&m[1]!==m[3],"quadratic");return [m[1]==="x"?"H":"V",Number(m[2])];}
    ck(s.startsWith(l==="en"?"translate by ":"виконайте паралельне перенесення на вектор ")&&n.length===2,"translation");return ["T",...n];
  }
  let prefixCount=0;
  for(const row of rows){
    const g=gm.get(row.group_id);ck(!!g&&["en","uk"].includes(row.lang)&&[0,1].includes(row.order)&&[0,1].includes(row.view),"variant");
    ck(!ids.has(row.id)&&!prompts.has(row.prompt)&&!prompts.has(row.worked_prompt)&&row.prompt!==row.worked_prompt,"unique prompts");ids.add(row.id);prompts.add(row.prompt);prompts.add(row.worked_prompt);
    ck(row.id===`${g.group_id}-o${row.order}-${row.lang}-v${row.view}`&&row.case_id===`${g.group_id}-o${row.order}`,"id");
    ck(row.split==="train_candidate"&&row.family===g.family&&row.depth===g.depth&&row.order_changes_final===g.order_changes_final,"metadata");
    const l=row.prompt.split("\n");ck(l.length===g.depth+4&&l.at(-1)===ends[row.lang][0]&&row.worked_prompt===l.slice(0,-1).concat(ends[row.lang][1]).join("\n"),"separate answer format");
    const tag=row.lang==="en"?(row.view===0?"amber":"violet"):(row.view===0?"бурштинова":"фіолетова");ck(l.at(-2).includes(tag),"nuisance");
    const m=l[0].match(/\((-?\d+), (-?\d+)\)/);ck(!!m,"start parse");const p=[Number(m[1]),Number(m[2])];
    const ops=l.slice(2,-2).map((x,i)=>{const lead=`${i+1}. `;ck(x.startsWith(lead),"ordered index");return parseOp(x.slice(lead.length),row.lang);});
    ck(eq(p,g.initial)&&eq(ops,g.orders[row.order]),"prompt binding");
    const tr=trace(p,ops);prefixCount+=tr.length;ck(eq(row.structured,{initial:p,operations:ops,prefix_states:tr,final:tr.at(-1)}),"structured trace");
    ck(row.answer===fmt(tr.at(-1)),"final target");
    const work=row.worked_response.split("\n");ck(work.length===tr.length+1&&tr.every((p,i)=>work[i]===`${i+1}: ${fmt(p)}`)&&work.at(-1)===(row.lang==="en"?"Final: ":"Відповідь: ")+row.answer,"worked target");
    const v=variants.get(g.group_id)||new Set();v.add(`${row.order}/${row.lang}/${row.view}`);variants.set(g.group_id,v);
  }
  ck(variants.size===72&&[...variants.values()].every(x=>x.size===8),"group variants complete");
  return {rows:rows.length,groups:groups.length,semantic_order_cases:144,unique_instruction_strings:prompts.size,verified_prefixes:prefixCount,assertions,balanced_cells:cells};
};
const data=fs.readFileSync("train-candidates.jsonl","utf8"),groups=fs.readFileSync("groups.json","utf8");
const manifest=JSON.parse(fs.readFileSync("manifest.json","utf8"));
for(const [name,value] of [["train-candidates.jsonl",data],["groups.json",groups],["generate.cjs",fs.readFileSync("generate.cjs","utf8")]]){const info=manifest.files[name];if(Buffer.byteLength(value)!==info.bytes||crypto.createHash("sha256").update(value).digest("hex")!==info.sha256)throw Error("manifest mismatch: "+name);}
console.log(JSON.stringify(verify(data,groups),null,2));
