import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
function verify(wordings, data) {
  const flip={true:"false",false:"true",unknown:"unknown"};
  const allPrompts=new Set(),allIds=new Set(),allTemplates=new Set(),report={};
  for(const f of wordings.families)for(const pair of f.forms)for(const t of pair){
    if(allTemplates.has(t))throw Error("duplicate wording");allTemplates.add(t);
  }
  for(const split of ["train","held"]){
    const groups=new Map(),counts={},familyDepth=new Set();
    for(const r of data[split]){
      if(r.split!==split||allPrompts.has(r.prompt)||allIds.has(r.id))throw Error("duplicate or wrong split "+r.id);
      allPrompts.add(r.prompt);allIds.add(r.id);
      const lines=r.prompt.split("\n");if(lines.length!==4||lines[3]!=="Answer:")throw Error("prompt layout");
      const facts=new Map(),reverse=new Map();
      for(const sentence of lines[0].split(/(?<=\.) /)){
        let m;
        if(r.language==="en"){
          m=sentence.match(/^Every item with (.+) also has (.+)\.$/);
          if(m){(reverse.get(m[2])||reverse.set(m[2],[]).get(m[2])).push(m[1]);continue}
          m=sentence.match(/^([\w-]+) (has|does not have) the property (.+)\.$/);
          if(!m)throw Error("bad EN premise "+sentence);
          facts.set(m[1]+"/"+m[3],m[2]==="has");
        }else{
          m=sentence.match(/^Кожен об’єкт, що має ознаку «(.+)», також має ознаку «(.+)»\.$/);
          if(m){(reverse.get(m[2])||reverse.set(m[2],[]).get(m[2])).push(m[1]);continue}
          m=sentence.match(/^«([\w-]+)» (має ознаку|не має ознаки) «(.+)»\.$/);
          if(!m)throw Error("bad UK premise "+sentence);
          facts.set(m[1]+"/"+m[3],m[2]==="має ознаку");
        }
      }
      const n=r.target_entity,t=r.target_trait,seen=new Set(),todo=[t];let yes=false;
      while(todo.length){const x=todo.pop();if(seen.has(x))continue;seen.add(x);if(facts.get(n+"/"+x)===true){yes=true;break}todo.push(...(reverse.get(x)||[]));}
      const no=facts.get(n+"/"+t)===false;if(yes&&no)throw Error("contradiction");
      const status=yes?"true":no?"false":"unknown";
      if(status!==r.positive_status||r.answer!==(r.query_negated?flip[status]:status))throw Error("independent oracle "+r.id);
      const family=wordings.families.find(x=>x.id===r.family);
      if(!family||family.split!==split)throw Error("family leak");
      const expected=family.forms[r.form][(r.language==="en"?0:2)+(r.query_negated?1:0)].replaceAll("{n}",r.language==="uk"?'«'+n+'»':n).replaceAll("{t}",t);
      if(lines[2]!==expected)throw Error("template mismatch");
      const a=groups.get(r.group_id)||[];a.push(r);groups.set(r.group_id,a);
      const key=r.language+"/"+r.answer+"/"+r.query_negated;counts[key]=(counts[key]||0)+1;
      familyDepth.add(r.family+"/"+r.depth);
    }
    for(const a of groups.values()){
      if(a.length!==12)throw Error("group size");
      for(const lang of ["en","uk"])for(const status of ["true","false","unknown"]){
        const p=a.filter(r=>r.language===lang&&r.positive_status===status);
        if(p.length!==2||p[0].query_negated===p[1].query_negated||p[0].prompt.split("\n").slice(0,2).join("\n")!==p[1].prompt.split("\n").slice(0,2).join("\n")||p[1].answer!==flip[p[0].answer])throw Error("pair mismatch");
      }
    }
    if(Object.keys(counts).length!==12||new Set(Object.values(counts)).size!==1)throw Error("unbalanced labels");
    report[split]={rows:data[split].length,worlds:groups.size,familyDepthCells:familyDepth.size,counts,maxPromptCharacters:Math.max(...data[split].map(x=>x.prompt.length))};
  }
  return {report,distinctPrompts:allPrompts.size,distinctTemplates:allTemplates.size};
}
const dir=path.dirname(fileURLToPath(import.meta.url)), dataDir=process.argv[2]||path.join(dir,'data');
const wordings=JSON.parse(fs.readFileSync(path.join(dir,'QUERY_WORDINGS.json'),'utf8'));
const data={}; for(const sp of ['train','held']) data[sp]=fs.readdirSync(dataDir).filter(n=>n.startsWith(sp+'-')&&n.endsWith('.jsonl')).sort().flatMap(n=>fs.readFileSync(path.join(dataDir,n),'utf8').trim().split('\n').map(JSON.parse));
const result=verify(wordings,data);if(result.report.train.rows!==6144||result.report.held.rows!==1536)throw Error('incomplete bank'); console.log(JSON.stringify(result,null,2));
