"use strict";
function gcd(a,b){while(b){[a,b]=[b,a%b]}return Math.abs(a)}

function ratio(a,b){const g=gcd(a,b);return b/g===1?String(a/g):`${a/g}/${b/g}`}

function makeRow(family,g,v,lang,statement,question,answer,reason){
 const prefix=lang==="en"?"Answer: ":"Відповідь: ";
 return {schema:"lab.operation-selection-candidate.v1",id:`opsel-1213-${family}-${String(g).padStart(3,"0")}-${v}-${lang}`,group_id:`opsel-1213-${family}-${String(g).padStart(3,"0")}`,family,variant:v,lang,topic:"logic-probability-reasoning",split:"train_candidate",prompt:statement+"\n"+question,answer,response:reason+"\n"+prefix+answer,author:"program:operation-selection-1213-v1",admission:"candidate_requires_group_disjointness_and_pack_qualification"};
}

function prob(g,v,lang,p,cond){
 const [a,b,c,d]=p,uk=lang==="uk",q=cond==="E"?[a,b]:[c,d],ans=ratio(q[0],q[0]+q[1]);
 const statement=`N(H ∩ E)=${a}; N(¬H ∩ E)=${b}; N(H ∩ ¬E)=${c}; N(¬H ∩ ¬E)=${d}.`;
 const question=uk?`Знайдіть умовну ймовірність P(H|${cond==="E"?"E":"¬E"}). Подайте точний нескоротний дріб або ціле число.`:`Find the conditional probability P(H|${cond==="E"?"E":"¬E"}). Give an exact reduced fraction or integer.`;
 const reason=(uk?"Умовна сукупність містить ":"The conditioning set contains ")+`${q[0]} + ${q[1]} = ${q[0]+q[1]}`+(uk?" елементів. ":" elements. ")+`P(H|${cond==="E"?"E":"¬E"}) = ${q[0]}/${q[0]+q[1]} = ${ans}.`;
 return makeRow("conditional",g,v,lang,statement,question,ans,reason)
}

function poly(g,v,lang,p,deriv){
 const [a,b,c,x]=p,uk=lang==="uk",ans=String(deriv?2*a*x+b:a*x*x+b*x+c);
 const statement=`f(x) = (${a})*x^2 + (${b})*x + (${c}); x0 = ${x}.`;
 const question=deriv?(uk?"Знайдіть f'(x0), тобто значення похідної в точці x0.":"Find f'(x0), the derivative at x0."):(uk?"Знайдіть f(x0), тобто значення функції в точці x0.":"Find f(x0), the function value at x0.");
 const reason=deriv?`f'(x) = 2*(${a})*x + (${b}); f'(${x}) = 2*(${a})*(${x}) + (${b}) = ${ans}.`:`f(${x}) = (${a})*(${x})^2 + (${b})*(${x}) + (${c}) = ${ans}.`;
 return makeRow("polynomial",g,v,lang,statement,question,ans,reason)
}

function limit(g,v,lang,p){
 const [a,b,c,r]=p,uk=lang==="uk",residue=a*r*r+b*r+c,ans=residue===0?String(2*a*r+b):uk?"НЕМАЄ СКІНЧЕННОЇ ГРАНИЦІ":"NO FINITE LIMIT";
 const statement=`lim(x -> ${r}) [((${a})*x^2 + (${b})*x + (${c}))/(x - (${r}))].`;
 const question=uk?"Знайдіть скінченну двосторонню границю. Якщо її не існує, напишіть НЕМАЄ СКІНЧЕННОЇ ГРАНИЦІ.":"Find the finite two-sided limit. If none exists, write NO FINITE LIMIT.";
 const evaluation=`N(${r}) = (${a})*(${r})^2 + (${b})*(${r}) + (${c}) = ${residue}. `;
 const reason=evaluation+(residue===0?(uk?"Для x ≠ ":"For x ≠ ")+`${r}, N(x)/(x - (${r})) = (${a})*x + (${a*r+b}); `+(uk?"границя ":"limit ")+`= ${ans}.`:(uk?"Чисельник має ненульову границю, а знаменник прямує до нуля з різними знаками. Скінченної двосторонньої границі немає.":"The numerator has a nonzero limit while the denominator tends to zero with opposite signs. No finite two-sided limit exists."));
 return makeRow("limit",g,v,lang,statement,question,ans,reason)
}

function generate(){
 let state=0x4b17c9d3;const rand=n=>{state^=state<<13;state^=state>>>17;state^=state<<5;return (state>>>0)%n};
 const pos=()=>2+rand(39),nonzero=()=>{let a=1+rand(12);return rand(2)?a:-a},langs=["en","uk"],families=["conditional","polynomial","limit"],out={conditional:[],polynomial:[],limit:[]},attempts={}; 
 for(const family of families){
 const used=new Set();let g=0,tries=0;while(g<64&&tries++<10000){
 let rows=[];
 if(family==="conditional"){
 const a=pos(),b=pos(),c=pos(),d=pos(),a2=pos(),b2=pos(),c2=pos(),d2=pos();
 if(a*d===b*c||a2*b===b2*a||c2*d===d2*c)continue;
 for(const lang of langs)rows.push(prob(g,"condition-E",lang,[a,b,c,d],"E"),prob(g,"condition-E-nuisance",lang,[a,b,c2,d2],"E"),prob(g,"condition-not-E",lang,[a,b,c,d],"notE"),prob(g,"condition-not-E-nuisance",lang,[a2,b2,c,d],"notE"));
 }else if(family==="polynomial"){
 const a=nonzero(),b=nonzero(),c=nonzero(),x=nonzero(),delta=nonzero(),c2=c+delta,der=2*a*x+b,y=a*x*x+b*x+c;
 if(der===y||der===y+delta)continue;
 for(const lang of langs)rows.push(poly(g,"derivative",lang,[a,b,c,x],true),poly(g,"derivative-nuisance",lang,[a,b,c2,x],true),poly(g,"value",lang,[a,b,c,x],false),poly(g,"value-changed",lang,[a,b,c2,x],false));
 }else{
 const a=nonzero(),b=nonzero(),r=nonzero(),delta=1+rand(23),db=nonzero(),c=-a*r*r-b*r,c2=-a*r*r-(b+db)*r;
 for(const lang of langs)rows.push(limit(g,"removable",lang,[a,b,c,r]),limit(g,"pole-positive",lang,[a,b,c+delta,r]),limit(g,"removable-changed",lang,[a,b+db,c2,r]),limit(g,"pole-negative",lang,[a,b+db,c2-delta,r]));
 }
 const keys=rows.map(r=>r.prompt);
 if(new Set(keys).size!==8||keys.some(k=>used.has(k)))continue;
 for(const k of keys)used.add(k);out[family].push(...rows);g++;
 }if(g!==64)throw Error("generation bound "+family);attempts[family]=tries;
 }return {out,attempts}
}

function verify(data){
 let assertions=0;const chk=(b,m)=>{assertions++;if(!b)throw Error(m)},id=new Set(),prompts=new Set(),groups=new Map(),counts={},langs={en:0,uk:0};
 for(const [family,rows] of Object.entries(data)){
 chk(rows.length===512,"family count "+family);counts[family]={rows:0,groups:0,lang:{en:0,uk:0}};
 for(const row of rows){
 const {prompt,response,answer,lang,variant,group_id}=row,uk=lang==="uk";
 chk(["en","uk"].includes(lang)&&row.family===family&&row.split==="train_candidate"&&row.schema==="lab.operation-selection-candidate.v1","schema");
 chk(!id.has(row.id)&&!prompts.has(prompt),"duplicate");id.add(row.id);prompts.add(prompt);
 chk(row.id===group_id+"-"+variant+"-"+lang,"id binding");
 const m=/^opsel-1213-(conditional|polynomial|limit)-(\d{3})$/.exec(group_id);chk(m&&m[1]===family&&Number(m[2])<64,"group binding");
 const [statement,question,...extra]=prompt.split("\n");chk(extra.length===0,"prompt lines");
 let expected,expectedRow;const g=Number(m[2]);
 if(family==="conditional"){
 const p=/^N\(H ∩ E\)=(\d+); N\(¬H ∩ E\)=(\d+); N\(H ∩ ¬E\)=(\d+); N\(¬H ∩ ¬E\)=(\d+)\.$/.exec(statement);chk(!!p,"probability syntax");
 const a=p.slice(1).map(Number),cond=question.includes("P(H|¬E)")?"notE":"E";
 const population=a.flatMap((n,i)=>Array.from({length:n},()=>({H:i%2===0,E:i<2})));const subset=population.filter(x=>x.E===(cond==="E")),hits=subset.filter(x=>x.H).length;
 chk(hits>0&&hits<subset.length,"nondegenerate population");
 // Independently find exact lowest denominator by enumeration, not generator gcd.
 let fraction=null;for(let d=1;d<=subset.length&&fraction===null;d++)if((hits*d)%subset.length===0)fraction=d===1?String(hits*d/subset.length):`${hits*d/subset.length}/${d}`;
 expected=fraction;expectedRow=prob(g,variant,lang,a,cond);
 }else if(family==="polynomial"){
 const p=/^f\(x\) = \((-?\d+)\)\*x\^2 \+ \((-?\d+)\)\*x \+ \((-?\d+)\); x0 = (-?\d+)\.$/.exec(statement);chk(!!p,"poly syntax");const [a,b,c,x]=p.slice(1).map(Number),deriv=question.includes("f'(x0)");const f=t=>(a*t+b)*t+c;
 expected=String(deriv?(f(x+1)-f(x-1))/2:f(x));expectedRow=poly(g,variant,lang,[a,b,c,x],deriv);
 }else if(family==="limit"){
 const p=/^lim\(x -> (-?\d+)\) \[\(\((-?\d+)\)\*x\^2 \+ \((-?\d+)\)\*x \+ \((-?\d+)\)\)\/\(x - \((-?\d+)\)\)\]\.$/.exec(statement);chk(!!p,"limit syntax");
 const [r,a,b,c,r2]=p.slice(1).map(Number);chk(r===r2&&a!==0,"limit denominator");const f=x=>(a*x+b)*x+c;
 if(f(r)!==0){expected=uk?"НЕМАЄ СКІНЧЕННОЇ ГРАНИЦІ":"NO FINITE LIMIT"}else{
 // Synthetic division and independent exact nearby-point check: q(r±1) extrapolate linearly.
 const left=f(r-1)/(-1),right=f(r+1);expected=String((left+right)/2);chk((right-left)/2===a,"quotient slope");
 }
 expectedRow=limit(g,variant,lang,[a,b,c,r]);
 }else throw Error("unknown family");
 chk(answer===expected,"independent answer "+row.id);
 chk(prompt===expectedRow.prompt&&response===expectedRow.response&&answer===expectedRow.answer,"full target binding "+row.id);
 chk(response.endsWith((uk?"Відповідь: ":"Answer: ")+answer),"terminal");
 if(!groups.has(group_id))groups.set(group_id,[]);groups.get(group_id).push(row);
 counts[family].rows++;counts[family].lang[lang]++;langs[lang]++;
 }}
 let groupChecks=0;
 for(const [key,rows] of groups){
 chk(rows.length===8,"group size");const family=rows[0].family;counts[family].groups++;
 const en=Object.fromEntries(rows.filter(r=>r.lang==="en").map(r=>[r.variant,r])),uk=Object.fromEntries(rows.filter(r=>r.lang==="uk").map(r=>[r.variant,r]));
 chk(Object.keys(en).length===4&&Object.keys(uk).length===4,"language pairing");
 for(const k of Object.keys(en)){chk(uk[k]&&en[k].prompt.split("\n")[0]===uk[k].prompt.split("\n")[0],"same problem across languages");if(family!=="limit"||!en[k].answer.startsWith("NO "))chk(en[k].answer===uk[k].answer,"bilingual gold");else chk(uk[k].answer==="НЕМАЄ СКІНЧЕННОЇ ГРАНИЦІ","bilingual pole");}
 const a=k=>en[k].answer;
 if(family==="conditional"){chk(a("condition-E")===a("condition-E-nuisance")&&a("condition-not-E")===a("condition-not-E-nuisance")&&a("condition-E")!==a("condition-not-E"),"probability invariance/sensitivity");}
 if(family==="polynomial"){chk(a("derivative")===a("derivative-nuisance")&&a("value")!==a("value-changed")&&a("derivative")!==a("value")&&a("derivative")!==a("value-changed"),"polynomial invariance/sensitivity");}
 if(family==="limit"){chk(a("pole-positive")==="NO FINITE LIMIT"&&a("pole-negative")==="NO FINITE LIMIT"&&a("removable")!==a("removable-changed")&&!a("removable").startsWith("NO ")&&!a("removable-changed").startsWith("NO "),"limit sensitivity");}
 groupChecks++;
 }
 chk(id.size===1536&&groups.size===192&&langs.en===768&&langs.uk===768,"total");
 return {rows:id.size,groups:groups.size,counts,langs,assertions,groupChecks}
}

module.exports = {generate,verify};
