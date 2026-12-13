"use strict";
// Audit public training data only. No private panel or model calls.
function audit(files) {
  const rows=Object.values(files).flatMap(raw=>raw.trimEnd().split("\n").map(JSON.parse));
  const groups=new Map(),equiv=new Map(), seen=new Set(), shortcuts={};
  let verified=0, knownMultiple=0, missingCells=0, unknownCells=0;
  const stats={};
  function assert(x,m){if(!x)throw Error(m);}
  function worlds(row){
    const {observed,relations}=row.evidence,n=row.pair_count;
    const adj=Array.from({length:n},()=>[]);
    for(const [i,j,equal] of relations){adj[i].push([j,+!equal]);adj[j].push([i,+!equal]);}
    const comp=[],offset=Array(n).fill(null); 
    for(let i=0;i<n;i++)if(offset[i]===null){
      const q=[i];offset[i]=0;
      for(let k=0;k<q.length;k++)for(const [v,d] of adj[q[k]]){
        const required=offset[q[k]]^d;
        if(offset[v]===null){offset[v]=required;q.push(v);}
        else assert(offset[v]===required,"contradictory edge");
      }
      const root=new Set(q.filter(j=>observed[j]!==null).map(j=>observed[j]^offset[j]));
      assert(root.size<=1,"contradictory direct observation");
      comp.push({q,choices:root.size?[...root]:[0,1]});
    }
    let h=[Array(n).fill(0)];
    for(const c of comp)h=h.flatMap(bits=>c.choices.map(root=>{
      const out=bits.slice();for(const j of c.q)out[j]=root^offset[j];return out;
    }));
    return h;
  }
  function lookup(name,key,label){
    const m=shortcuts[name]??(shortcuts[name]=new Map()),k=JSON.stringify(key);
    const b=m.get(k)||{};b[label]=(b[label]||0)+1;m.set(k,b);
  }
  for(const row of rows){
    const {observed,relations,query_index,background}=row.evidence, n=row.pair_count,
          label=row.messages[1].content,prompt=row.messages[0].content,en=row.language==="en";
    assert(!seen.has(prompt),"duplicate prompt");seen.add(prompt);
    const h=worlds(row), answers=new Set();
    for(const bits of h){
      const reds=bits.filter(x=>x===1).length;
      answers.add(row.task==="first_color"?(bits[query_index]?"red":"blue"):
        row.task==="parity"?(reds%2?"odd":"even"):
        row.task==="endpoints"?(bits[0]===bits[n-1]?"same":"different"):(reds>n/2?"yes":"no"));
    }
    assert((answers.size===1?[...answers][0]:"unknown")===label,"graph oracle mismatch "+row.id);
    for(let i=0;i<n;i++){
      const v=observed[i];const fragment=en?
        "Interval "+(i+1)+": "+(v===null?"the first flash was not visible":v?"red was first":"blue was first")+".":
        "Інтервал "+(i+1)+": "+(v===null?"першого спалаху не видно":v?"першим був червоний":"першим був синій")+".";
      assert(prompt.includes(fragment),"missing observed clause");
    }
    for(const [i,j,e] of relations){
      const fragment=en?
        "Intervals "+(i+1)+" and "+(j+1)+" began with "+(e?"the same color":"different colors")+".":
        "Інтервали "+(i+1)+" і "+(j+1)+" почалися "+(e?"з однакового кольору":"з різних кольорів")+".";
      assert(prompt.includes(fragment),"missing relation clause");
    }
    if(row.task==="first_color")assert(prompt.includes(en?"What color was first in interval "+(query_index+1)+"?":"Який колір був першим в інтервалі "+(query_index+1)+"?"),"query binding");
    const arr=groups.get(row.group_id)||[];arr.push(row);groups.set(row.group_id,arr);
    const key=JSON.stringify([n,h.map(b=>b.join("")).sort()]);
    const eg=equiv.get(key)||new Set();eg.add(row.group_id);equiv.set(key,eg);
    if(label!=="unknown"&&h.length>1)knownMultiple++;
    const task=row.task;
    lookup("task_only",[task],label);
    lookup("missing_count",[task,n,observed.filter(v=>v===null).length],label);
    lookup("missing_mask",[task,n,observed.map(v=>v===null),query_index],label);
    lookup("background",[task,n,background],label);
    lookup("relation_count",[task,n,relations.length],label);
    lookup("observations_only",[task,n,observed,query_index],label);
    verified++;
  }
  const contrasts=new Map();
  for(const row of rows){const a=contrasts.get(row.contrast_id)||[];a.push(row);contrasts.set(row.contrast_id,a);}
  for(const c of contrasts.values()){
    assert(c.length===6 && new Set(c.map(r=>r.group_id)).size===3 && new Set(c.map(r=>r.messages[1].content)).size===3,"contrast groups");
    assert(new Set(c.map(r=>JSON.stringify([r.task,r.pair_count,r.evidence.observed.map(x=>x===null),r.evidence.query_index,r.evidence.background]))).size===1,"matched contrast mismatch");
  }
  const parent=new Map([...groups.keys()].map(k=>[k,k]));
  function root(k){while(parent.get(k)!==k){parent.set(k,parent.get(parent.get(k)));k=parent.get(k);}return k;}
  function join(keys){const a=[...keys];for(const k of a.slice(1))parent.set(root(k),root(a[0]));}
  for(const g of equiv.values())join(g);
  for(const c of contrasts.values())join(new Set(c.map(r=>r.group_id)));
  const sizes={};for(const k of groups.keys()){const r=root(k);sizes[r]=(sizes[r]||0)+1;}
  for(const g of groups.values())assert(g.length===2&&g[0].language!==g[1].language&&g[0].messages[1].content===g[1].messages[1].content,"language grouping");
  const score={};for(const [name,m] of Object.entries(shortcuts)){
    const right=[...m.values()].reduce((s,b)=>s+Math.max(...Object.values(b)),0);
    score[name]={correct:right,rows:rows.length,accuracy:right/rows.length,keys:m.size};
  }
  return {rows:rows.length,groups:groups.size,graph_oracle_verified:verified,
    known_with_multiple_histories_rows:knownMultiple,contrast_triplets:contrasts.size,observable_history_sets:equiv.size,
    contrast_and_evidence_closed_components:Object.keys(sizes).length,largest_closed_component_groups:Math.max(...Object.values(sizes)),
    history_sets_shared_across_nominal_groups:[...equiv.values()].filter(s=>s.size>1).length,
    groups_in_shared_sets:[...equiv.values()].filter(s=>s.size>1).reduce((a,s)=>a+s.size,0),
    max_groups_in_one_history_set:Math.max(...[...equiv.values()].map(s=>s.size)),
    in_sample_lookup_ceilings:score,
    split_note:"Keep matched contrasts, both languages and all groups with identical complete compatible-history sets together. Use connected closure of those constraints for a strictly evidence-equivalence-disjoint split. This is not a private heldout overlap check."};
}
if(typeof module!=="undefined")module.exports={audit};
if(typeof require!=="undefined"&&typeof module!=="undefined"&&require.main===module){
  const fs=require("node:fs"),path=require("node:path");
  const folder=process.argv[2]||__dirname;
  const names=["first_color","parity","endpoints","majority"].map(t=>"train-"+t+".jsonl");
  console.log(JSON.stringify(audit(Object.fromEntries(names.map(n=>[n,fs.readFileSync(path.join(folder,n),"utf8")]))),null,2));
}
