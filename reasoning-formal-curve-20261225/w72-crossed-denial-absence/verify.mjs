import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
function verify(d){
 const out={};const promptSet=new Set(),ids=new Set();
 const utf8=s=>encodeURIComponent(s).replace(/%[\dA-F]{2}/gi,"x").length;
 for(const split of ["train","held"]){
  let groups=new Map(),cells={},nchecks=0,links=0;
  for(const r of d[split]){
   if(r.split!==split||promptSet.has(r.prompt)||ids.has(r.id))throw Error("duplicate "+r.id);promptSet.add(r.prompt);ids.add(r.id);
   const facts=r.statements.filter(([k])=>k==="r_fact"||k==="r_not"),rules=r.statements.filter(([k])=>k!=="r_fact"&&k!=="r_not");
   const traits=[...new Set([...r.statements,r.question].flatMap(([k,a])=>[a.trait,a.trait2,a.trait3].filter(Boolean)))];
   const bit=new Map(traits.map((t,i)=>[t,1<<i])),people=[...new Set([r.question[1].who,...facts.map(([k,a])=>a.who)])];
   for(const who of people){
    let can=[false,false];
    for(let m=0;m<1<<traits.length;m++){
      const has=t=>!!(m&bit.get(t));
      if(!facts.every(([k,a])=>a.who!==who||has(a.trait)===(k==="r_fact")))continue;
      if(!rules.every(([k,a])=>k==="r_if"?(!has(a.trait)||has(a.trait2)):k==="r_ifnot"?(!has(a.trait)||!has(a.trait2)):(!(has(a.trait)&&has(a.trait2))||has(a.trait3))))continue;
      can[+has(r.question[1].trait)]=true;if(can[0]&&can[1])break;
    }
    if(!can[0]&&!can[1])throw Error("unsatisfiable "+r.id+" "+who);
    if(who===r.question[1].who){
      const ans=can[0]&&can[1]?"unknown":can[1]?"true":"false";
      if(ans!==r.answer)throw Error("oracle "+r.id+" "+ans);nchecks++;
    }
   }
   const lines=r.prompt.split("\n");if(lines.length!==3||lines[2]!=="Answer:")throw Error("prompt layout");
   const sentences=lines[0].split(/(?<=\.) /);let end=0;
   if(sentences.length!==r.statements.length||r.statement_ends.length!==sentences.length)throw Error("count");
   for(let i=0;i<sentences.length;i++){end+=utf8(sentences[i]);if(r.statement_ends[i]!==end)throw Error("offset");for(const value of Object.values(r.statements[i][1]))if(!sentences[i].includes(value))throw Error("missing literal field");end++;}
   for(const value of Object.values(r.question[1]))if(!lines[1].includes(value))throw Error("missing question field");if(r.question_end!==utf8(lines[0]+"\n"+lines[1]))throw Error("question offset");
   const a=groups.get(r.group_id)||[];a.push(r);groups.set(r.group_id,a);cells[r.family]=(cells[r.family]||0)+1;
  }
  for(const [g,rows] of groups){
   if(rows.length!==8)throw Error("group "+g);
   for(const lang of ["en","uk"]){
    const a=Object.fromEntries(rows.filter(r=>r.language===lang).map(r=>[r.variant,r]));
    const base=a.complete,variants=["missing","irrelevant","affirmed"];
    for(const v of variants){if(a[v].question_end<1||a[v].statements.length!==base.statements.length||JSON.stringify(a[v].question)!==JSON.stringify(base.question))throw Error("matched structure");}
    if(a.missing.answer!=="unknown"||a.complete.answer!=="false"||a.irrelevant.answer!=="false"||a.affirmed.answer!=="unknown")throw Error("paired labels");
    if(base.family.endsWith("-link")){
      const words=r=>r.prompt.split("\n")[0].match(/[\p{L}\p{N}]+|[^\s\p{L}\p{N}]/gu).sort().join("|");
      if(words(base)!==words(a.missing))throw Error("link token multiset");links++;
    }
   }
  }
  out[split]={rows:d[split].length,worlds:groups.size,exactOracle:nchecks,linkPairsSameLexicalMultiset:links,cells,maxPromptChars:Math.max(...d[split].map(r=>r.prompt.length))};
 }
 if("r_and-fact" in out.train.cells||!("r_and-fact" in out.held.cells))throw Error("withheld cell");
 return out;
}
const dir=process.argv[2]||path.join(path.dirname(fileURLToPath(import.meta.url)),'data');const data={};for(const sp of ['train','held'])data[sp]=fs.readdirSync(dir).filter(n=>n.startsWith(sp+'-')&&n.endsWith('.jsonl')).sort().flatMap(n=>fs.readFileSync(path.join(dir,n),'utf8').trim().split('\n').map(JSON.parse));const r=verify(data);if(r.train.rows!==3648||r.held.rows!==1536)throw Error('incomplete bank');console.log(JSON.stringify(r,null,2));
