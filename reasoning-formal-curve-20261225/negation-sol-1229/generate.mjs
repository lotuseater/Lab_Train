import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
function generate(wordings) {
  const out = {}, truth = {true:"false",false:"true",unknown:"unknown"};
  const trainNames=["Arin","Bela","Ciro","Dara","Evan","Faro","Gila","Hera"], heldNames=["Iona","Jori","Kavi","Luma","Mira","Nilo","Orin","Pera"];
  const labels={en:["amber","blue","round","striped","smooth","matte","tall","light"], uk:["бурштиновий","синій","круглий","смугастий","гладкий","матовий","високий","легкий"]};
  const heldLabels={en:["golden","violet","oval","dotted","rough","glossy","short","heavy"],uk:["золотистий","фіолетовий","овальний","крапчастий","шорсткий","глянсовий","низький","важкий"]};
  function infer(facts,rules,n,t){
    const plus=new Set(facts.filter(f=>f[0]===n && f[2]===true).map(f=>f[1]));
    const minus=new Set(facts.filter(f=>f[0]===n && f[2]===false).map(f=>f[1]));
    let changed=true;while(changed){changed=false;for(const [a,b] of rules)if(plus.has(a)&&!plus.has(b)){plus.add(b);changed=true;}}
    if(plus.has(t)&&minus.has(t))throw Error("inconsistent world");return plus.has(t)?"true":minus.has(t)?"false":"unknown";
  }
  for(const split of ["train","held"]){
    const order=split==="train"?["true","false","unknown"]:["unknown","true","false"];
    const fams=wordings.families.filter(f=>f.split===split), names=split==="train"?trainNames:heldNames, lex=split==="train"?labels:heldLabels;
    const nworlds=split==="train"?512:128, rows=[];
    for(let i=0;i<nworlds;i++){
      const n=names[i%8]+"-"+String(i).padStart(3,"0"), m=names[(i+3)%8]+"-other-"+String(i).padStart(3,"0"), depth=1+(Math.floor(i/(fams.length*4))%4);
      // Permute eight trait indices deterministically. The target and proof chain vary.
      const perm=Array.from({length:8},(_,k)=>(i%8+3*k)%8), path=perm.slice(0,depth+1), t=path[depth], source=path[0], other=perm[depth+1];
      const family=fams[i%fams.length], form=family.forms[Math.floor(i/fams.length)%family.forms.length];
      for(const status of order){
        const facts=[[n,source,status==="true" || (status==="unknown" && i%2===0)],[m,source,true],[m,t,true],[n,other,true]];
        if(status==="false")facts.push([n,t,false]);
        else facts.push([m,other,false]);
        const rules=path.slice(0,-1).map((a,k)=>[a,path[k+1]]);
        // Unknown: remove the final supporting rule. Add an unrelated distractor rule to preserve length.
        if(status==="unknown")rules[depth-1]=[perm[depth+2],perm[depth+3]];
        if(infer(facts,rules,n,t)!==status)throw Error("incorrect truth assignment");
        // Rotate list order independently of polarity and language.
        const evidence=[...facts.map(f=>["fact",...f]),...rules.map(r=>["rule",...r])], shift=(i*5+depth)%evidence.length, rotated=evidence.slice(shift).concat(evidence.slice(0,shift));
        for(const lang of ["en","uk"])for(const negated of [false,true]){
          const label=negated?truth[status]:status, L=lex[lang];
          const rendered=rotated.map(e=>e[0]==="fact"?(lang==="en"?e[1]+(e[3]?" has":" does not have")+" the property "+L[e[2]]+".":'«'+e[1]+'»'+(e[3]?' має ознаку «':' не має ознаки «')+L[e[2]]+'».'):(lang==="en"?"Every item with "+L[e[1]]+" also has "+L[e[2]]+".":'Кожен об’єкт, що має ознаку «'+L[e[1]]+'», також має ознаку «'+L[e[2]]+'».'));
          const prop=form[(lang==="uk"?2:0)+(negated?1:0)].replaceAll("{n}",lang==="uk"?'«'+n+'»':n).replaceAll("{t}",L[t]);
          const instruction=lang==="en"?"Evaluate the following proposition using only the facts and rules. Unknown means neither it nor its complement follows; the logical negation of unknown remains unknown. Answer exactly one word: true, false or unknown.":"Оцініть судження лише за фактами і правилами. Невідомо означає, що не випливає ані судження, ані його заперечення; логічне заперечення невідомого лишається невідомим. Дайте одне слово: true, false або unknown.";
          const world=split+"/"+i, pair=world+"/"+status+"/"+lang;
          rows.push({id:pair+"/"+(negated?"neg":"pos"),split,group_id:world,pair_id:pair,language:lang,family:family.id,form:Math.floor(i/fams.length)%family.forms.length,query_negated:negated,positive_status:status,depth,target_entity:n,target_trait:L[t],prompt:rendered.join(" ")+"\n"+instruction+"\n"+prop+"\nAnswer:",answer:label});
        }
      }
    }
    out[split]=rows;
  }
  return out;
}
export {generate};
if(process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  const dir=path.dirname(fileURLToPath(import.meta.url));
  const out=process.argv[2]||path.join(dir,'data'); fs.mkdirSync(out,{recursive:true});
  const data=generate(JSON.parse(fs.readFileSync(path.join(dir,'QUERY_WORDINGS.json'),'utf8')));
  for(const sp of ['train','held'])for(let i=0;i<data[sp].length;i+=384)fs.writeFileSync(path.join(out,sp+'-'+String(i/384).padStart(2,'0')+'.jsonl'),data[sp].slice(i,i+384).map(x=>JSON.stringify(x)).join('\n')+'\n');
}
