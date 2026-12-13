"use strict";
const fs = require("node:fs");
const crypto = require("node:crypto");
const generate = function generate(){
  "use strict";
  const seed=161213, familyNames=["periodic","polynomial","mixed"], depths=[2,3,4], groupsPerCell=4;
  function rng(seed){let x=seed>>>0;return()=>{x=(x+0x6D2B79F5)>>>0;let z=x;z=Math.imul(z^(z>>>15),z|1);z^=z+Math.imul(z^(z>>>7),z|61);return ((z^(z>>>14))>>>0)/4294967296;};}
  const R=rng(seed), int=(a,b)=>a+Math.floor(R()*(b-a+1)), pick=a=>a[int(0,a.length-1)],eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  let assertions=0;
  const check=(ok,msg)=>{assertions++;if(!ok)throw Error(msg)};
  function step(p,o){let [x,y]=p;switch(o[0]){
    case "R":for(let k=0;k<o[1];k++)[x,y]=[-y,x];return [x,y];
    case "F":return o[1]===0?[x,-y]:[-x,y];
    case "H":return [x+o[1]*y*y,y];
    case "V":return [x,y+o[1]*x*x];
    case "T":return [x+o[1],y+o[2]];
    default:throw Error("op");
  }}
  function trace(p,ops){let out=[];for(let o of ops){p=step(p,o);if(p.some(x=>!Number.isSafeInteger(x)||Math.abs(x)>120))return null;out.push(p);}return out;}
  const rotations=[["R",1],["R",2],["R",3],["F",0],["F",1]];
  const polys=[...[-2,-1,1,2].flatMap(c=>[["H",c],["V",c]]),...[-2,-1,0,1,2].flatMap(x=>[-2,-1,0,1,2].filter(y=>x||y).map(y=>["T",x,y]))];
  const transforms=[];
  for(let sw of [false,true])for(let sx of [-1,1])for(let sy of [-1,1])transforms.push({f:p=>sw?[sx*p[1],sy*p[0]]:[sx*p[0],sy*p[1]],inv:p=>sw?[sy*p[1],sx*p[0]]:[sx*p[0],sy*p[1]]});
  const grid=[-1,0,1].flatMap(x=>[-1,0,1].map(y=>[x,y]));
  function canonical(p,ops){
    return transforms.map(({f,inv})=>JSON.stringify([f(p),ops.map(o=>JSON.stringify(grid.map(q=>f(step(inv(q),o))))).sort()])).sort()[0];
  }
  function opText(o,lang){let [t,a,b]=o;
    if(lang==="en"){
      if(t==="R")return `rotate ${90*a}° counterclockwise about the origin`;
      if(t==="F")return `reflect across the ${a===0?"x":"y"}-axis`;
      if(t==="H")return `replace x by x + (${a})·y²; keep y unchanged`;
      if(t==="V")return `replace y by y + (${a})·x²; keep x unchanged`;
      return `translate by (${a}, ${b})`;
    }
    if(t==="R")return `поверніть на ${90*a}° проти годинникової стрілки навколо початку координат`;
    if(t==="F")return `відобразіть відносно осі ${a===0?"x":"y"}`;
    if(t==="H")return `замініть x на x + (${a})·y²; залиште y без змін`;
    if(t==="V")return `замініть y на y + (${a})·x²; залиште x без змін`;
    return `виконайте паралельне перенесення на вектор (${a}, ${b})`;
  }
  const point=p=>`(${p[0]}, ${p[1]})`;
  function render(p,ops,lang,v){
    const lines=ops.map((o,i)=>`${i+1}. ${opText(o,lang)}`).join("\n");
    if(lang==="en")return `Start at ${point(p)} in the standard Cartesian plane.\nApply the operations in this exact order, each to the point produced by the previous operation:\n${lines}\nRecord tag: ${v===0?"amber":"violet"}. The tag is not used in the calculation.\nReturn only the final ordered pair (x, y).`;
    return `Початкова точка ${point(p)} у стандартній декартовій системі координат.\nВиконайте операції саме в наведеному порядку, кожну над точкою, отриманою після попередньої операції:\n${lines}\nМітка запису: ${v===0?"бурштинова":"фіолетова"}. Мітка не використовується в обчисленнях.\nПоверніть лише кінцеву впорядковану пару (x, y).`;
  }
  // Independent parse of the actual rendered instruction and BigInt matrix/arithmetic oracle.
  const rotmat=[[[1,0],[0,1]],[[0,-1],[1,0]],[[-1,0],[0,-1]],[[0,1],[-1,0]]];
  function parsePrompt(prompt,lang){
    const lines=prompt.split("\n"), m=lines[0].match(lang==="en"?/^Start at \((-?\d+), (-?\d+)\) in the standard Cartesian plane\.$/:/^Початкова точка \((-?\d+), (-?\d+)\) у стандартній декартовій системі координат\.$/);
    check(!!m,"parse initial");
    let p=[Number(m[1]),Number(m[2])],ops=[];
    for(let i=2;i<lines.length-2;i++){
      const numbered=lines[i].match(/^(\d+)\. (.+)$/);check(!!numbered&&Number(numbered[1])===i-1,"step index");const s=numbered[2];let t;
      if(t=s.match(lang==="en"?/^rotate (90|180|270)° counterclockwise about the origin$/:/^поверніть на (90|180|270)° проти годинникової стрілки навколо початку координат$/))ops.push(["R",Number(t[1])/90]);
      else if(t=s.match(lang==="en"?/^reflect across the ([xy])-axis$/:/^відобразіть відносно осі ([xy])$/))ops.push(["F",t[1]==="x"?0:1]);
      else if(t=s.match(lang==="en"?/^replace x by x \+ \((-?\d+)\)·y²; keep y unchanged$/:/^замініть x на x \+ \((-?\d+)\)·y²; залиште y без змін$/))ops.push(["H",Number(t[1])]);
      else if(t=s.match(lang==="en"?/^replace y by y \+ \((-?\d+)\)·x²; keep x unchanged$/:/^замініть y на y \+ \((-?\d+)\)·x²; залиште x без змін$/))ops.push(["V",Number(t[1])]);
      else if(t=s.match(lang==="en"?/^translate by \((-?\d+), (-?\d+)\)$/:/^виконайте паралельне перенесення на вектор \((-?\d+), (-?\d+)\)$/))ops.push(["T",Number(t[1]),Number(t[2])]);
      else throw Error("unknown rendered operation: "+s);
    }
    check(lang==="en"?/^Record tag: (amber|violet)\. The tag is not used in the calculation\.$/.test(lines.at(-2)):/^Мітка запису: (бурштинова|фіолетова)\. Мітка не використовується в обчисленнях\.$/.test(lines.at(-2)),"tag parse");
    check(lines.at(-1)===(lang==="en"?"Return only the final ordered pair (x, y).":"Поверніть лише кінцеву впорядковану пару (x, y)."),"answer format");
    return {p,ops};
  }
  function oracle(p,ops){
    let x=BigInt(p[0]),y=BigInt(p[1]),out=[];
    for(let o of ops){let a=BigInt(o[1]),X,Y;
      switch(o[0]){
        case "R":{const m=rotmat[o[1]];X=BigInt(m[0][0])*x+BigInt(m[0][1])*y;Y=BigInt(m[1][0])*x+BigInt(m[1][1])*y;break;}
        case "F":X=(o[1]===0?1n:-1n)*x;Y=(o[1]===0?-1n:1n)*y;break;
        case "H":X=x+a*y**2n;Y=y;break;
        case "V":X=x;Y=y+a*x**2n;break;
        case "T":X=x+a;Y=y+BigInt(o[2]);break;
        default:throw Error("oracle op");
      }
      x=X;y=Y;out.push([Number(x),Number(y)]);
    }return out;
  }
  const rows=[],groups=[],used=new Set(),seenPrompt=new Set(),attemptCounts=[];
  for(let family of familyNames)for(let depth of depths)for(let changed of [false,true]){
    let made=0,attempts=0;
    while(made<groupsPerCell&&attempts++<200000){
      let p=[int(-3,3),int(-3,3)],ops=Array.from({length:depth},()=>pick(family==="periodic"?rotations:family==="polynomial"?polys:R()<.5?rotations:polys).slice());
      if(p.every(x=>x===0))continue;
      if(family==="mixed"&&(!ops.some(o=>"RF".includes(o[0]))||!ops.some(o=>"HVT".includes(o[0]))))continue;
      if(family==="polynomial"&&!ops.some(o=>"HV".includes(o[0])))continue;
      const j=int(0,depth-2);if(eq(ops[j],ops[j+1]))continue;
      const other=ops.map(o=>o.slice());[other[j],other[j+1]]=[other[j+1],other[j]];
      const traces=[trace(p,ops),trace(p,other)];if(traces.some(t=>!t))continue;
      const final=traces.map(t=>t.at(-1));
      if((!eq(final[0],final[1]))!==changed)continue;
      const key=canonical(p,ops);if(used.has(key))continue;
      check(canonical(p,other)===key,"order group binding");
      used.add(key);
      const gid=`st-${String(groups.length+1).padStart(3,"0")}`;
      groups.push({group_id:gid,family,depth,initial:p,swapped_adjacent_index:j,order_changes_final:changed,canonical_key:key,orders:[ops,other],finals:final});
      for(let order=0;order<2;order++)for(let lang of ["en","uk"])for(let view=0;view<2;view++){
        const steps=[ops,other][order],prompt=render(p,steps,lang,view),parsed=parsePrompt(prompt,lang),ind=oracle(parsed.p,parsed.ops);
        check(eq(parsed.p,p)&&eq(parsed.ops,steps),"prompt identity");
        check(eq(ind,traces[order]),"every prefix matches independent oracle");
        check(!seenPrompt.has(prompt),"duplicate prompt");seenPrompt.add(prompt);
        const worked=ind.map((q,i)=>`${i+1}: ${point(q)}`).join("\n")+"\n"+(lang==="en"?"Final: ":"Відповідь: ")+point(final[order]);
        const worked_prompt=prompt.replace(lang==="en"?"Return only the final ordered pair (x, y).":"Поверніть лише кінцеву впорядковану пару (x, y).",lang==="en"?"Show the ordered pair after each numbered operation, then give the final ordered pair (x, y).":"Покажіть впорядковану пару після кожної пронумерованої операції, а потім наведіть кінцеву впорядковану пару (x, y).");check(worked_prompt!==prompt,"worked instruction");
        rows.push({id:`${gid}-o${order}-${lang}-v${view}`,group_id:gid,case_id:`${gid}-o${order}`,family,depth,lang,order,view,order_changes_final:changed,prompt,worked_prompt,answer:point(final[order]),worked_response:worked,structured:{initial:p,operations:steps,prefix_states:ind,final:final[order]},split:"train_candidate"});
      }
      made++;
    }
    check(made===groupsPerCell,"balanced cell exhausted");attemptCounts.push({family,depth,changed,attempts});
  }
  check(groups.length===72&&rows.length===576,"exact corpus");
  const counts={};
  for(const g of groups){let k=`${g.family}/${g.depth}/${g.order_changes_final}`;counts[k]=(counts[k]||0)+1;check(g.canonical_key===canonical(g.initial,g.orders[0]),"canonical");for(const t of transforms){const pts=grid.map(q=>t.f(t.inv(q)));check(eq(pts,grid),"coordinate transform inverse");}}
  const caseRows=rows.filter(x=>x.lang==="en"&&x.view===0);
  const freq={};for(let x of caseRows)freq[x.answer]=(freq[x.answer]||0)+1;
  function baseline(fn){return caseRows.filter(x=>eq(fn(x.structured.initial,x.structured.operations),x.structured.final)).length;}
  const reverse=baseline((p,o)=>oracle(p,o.slice().reverse()).at(-1)),first=baseline((p,o)=>step(p,o[0])),last=baseline((p,o)=>step(p,o.at(-1))),unchanged=baseline(p=>p);
  const ignoreQuad=baseline((p,o)=>o.filter(x=>!"HV".includes(x[0])).reduce(step,p));
  return {rows,groups,counts,checks:assertions,attemptCounts,baseline:{semantic_order_cases:caseRows.length,constant_most_frequent:Math.max(...Object.values(freq)),initial_only:unchanged,first_only:first,last_only:last,reverse_order:reverse,ignore_quadratic:ignoreQuad,order_change_groups:groups.filter(x=>x.order_changes_final).length,order_same_groups:groups.filter(x=>!x.order_changes_final).length}};
};
const t=generate();
const jsonl=t.rows.map(r=>JSON.stringify(r)).join("\n")+"\n";
const groups=JSON.stringify(t.groups,null,2)+"\n";
fs.writeFileSync("train-candidates.jsonl",jsonl);fs.writeFileSync("groups.json",groups);
console.log(JSON.stringify({rows:t.rows.length,groups:t.groups.length,counts:t.counts,checks:t.checks,attemptCounts:t.attemptCounts,baseline:t.baseline,sha256:{data:crypto.createHash("sha256").update(jsonl).digest("hex"),groups:crypto.createHash("sha256").update(groups).digest("hex")}},null,2));
