"use strict";
/* Add only compatible, label-recomputed counterfactuals to the pinned public
   temporal-evidence TRAIN candidate. No latent truth, private eval or model run.
   Run: node counterfactuals.cjs /new/nonexisting/output-directory
*/
function normalize_prompt(x){return x.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();}
function derive(api, seed=20261213) {
  if(seed!==20261213)throw Error("source seed is pinned");
  const original=api.generate(seed);
  const seenPrompt=new Set(),seenId=new Set(),sourceByGroup=new Map();
  for(const task of api.TASKS)for(const row of original.byTask[task]){
    seenPrompt.add(normalize_prompt(row.messages[0].content));
    seenId.add(row.id);
    if(row.language==="en")sourceByGroup.set(row.group_id,row);
  }
  const flips=[],reveals=[];
  const flipByTask=Object.fromEntries(api.TASKS.map(t=>[t,0]));
  const revealByTask=Object.fromEntries(api.TASKS.map(t=>[t,{}]));
  function candidate(base,scenario,kind) {
    const rows=["en","uk"].map(lang=>({
      prompt:api.render(scenario,lang),
      id:base.group_id+"-"+kind+"-"+lang,
      language:lang
    }));
    return rows.every(x=>!seenPrompt.has(normalize_prompt(x.prompt))&&!seenId.has(x.id)) &&
      normalize_prompt(rows[0].prompt)!==normalize_prompt(rows[1].prompt);
  }
  function add(base,s,answer,kind,index) {
    if(!candidate(base,s,kind))throw Error("internal collision");
    const out=[];
    for(const language of ["en","uk"]){
      const prompt=api.render(s,language),id=base.group_id+"-"+kind+"-"+language;
      seenId.add(id);seenPrompt.add(normalize_prompt(prompt));
      out.push({
        schema:"lab.temporal-evidence-counterfactual.v1",
        id,group_id:base.group_id,source_id:base.group_id+"-"+language,
        language,task:base.task,pair_count:base.pair_count,
        intervention:{kind,index},
        evidence:{observed:s.observed,relations:s.relations,
          query_index:s.query_index,background:s.background},
        messages:[{role:"user",content:prompt},{role:"assistant",content:answer}]
      });
    }
    return out;
  }
  for(const base of sourceByGroup.values()) {
    const s={task:base.task,pairs:base.pair_count,...base.evidence};
    const answer=api.solve(s).answer;
    if(answer!=="unknown") {
      for(let i=0;i<s.relations.length;i++){
        const relations=s.relations.map((e,j)=>j===i?[e[0],e[1],!e[2]]:[...e]);
        const changed={...s,relations};
        let v;try{v=api.solve(changed);}catch(e){continue;}
        if(v.answer==="unknown"||v.answer===answer||!candidate(base,changed,"relation_flip"))continue;
        flips.push(...add(base,changed,v.answer,"relation_flip",i));
        flipByTask[base.task]++;
        break;
      }
    } else {
      const options=[];
      for(let i=0;i<s.observed.length;i++){
        if(s.observed[i]!==null||i===s.query_index)continue;
        for(const bit of [0,1]){
          const observed=[...s.observed];observed[i]=bit;
          if(!observed.includes(null))continue;
          const changed={...s,observed};
          let v;try{v=api.solve(changed);}catch(e){continue;}
          if(v.answer!=="unknown"&&candidate(base,changed,"visibility_reveal"))
            options.push({scenario:changed,answer:v.answer,index:i,bit});
        }
      }
      if(!options.length)continue;
      const counts=revealByTask[base.task];
      options.sort((a,b)=>(counts[a.answer]||0)-(counts[b.answer]||0)||a.index-b.index||a.bit-b.bit);
      const choice=options[0];counts[choice.answer]=(counts[choice.answer]||0)+1;
      reveals.push(...add(base,choice.scenario,choice.answer,"visibility_reveal",choice.index));
    }
  }
  return {
    files:{
      "train-relation-flips.jsonl":flips.map(x=>JSON.stringify(x)).join("\n")+"\n",
      "train-visibility-reveals.jsonl":reveals.map(x=>JSON.stringify(x)).join("\n")+"\n"
    },
    stats:{
      original_groups:sourceByGroup.size,relation_flip_groups:flips.length/2,
      visibility_reveal_groups:reveals.length/2,total_new_rows:flips.length+reveals.length,
      flip_by_task:flipByTask,reveal_answer_counts:revealByTask,
      note:"Some valid interventions are excluded to avoid duplicating an original or new prompt."
    }
  };
}
if(typeof module!=="undefined")module.exports={derive};
if(typeof require!=="undefined"&&typeof module!=="undefined"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path");
  const dest=process.argv[2];
  if(!dest||fs.existsSync(dest)){console.error("provide a nonexisting output directory");process.exit(2);}
  const api=require("./generate.cjs"),out=derive(api);
  fs.mkdirSync(dest,{recursive:false,mode:0o700});
  for(const [name,content]of Object.entries(out.files))fs.writeFileSync(path.join(dest,name),content,{flag:"wx",mode:0o600});
  console.log(JSON.stringify(out.stats,null,2));
}
