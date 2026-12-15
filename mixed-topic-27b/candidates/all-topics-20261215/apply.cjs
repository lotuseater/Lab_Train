/* Opt-in target replacement for an existing selected TRAIN JSONL.
 * No training, split construction, admission, or source mutation.
 * Caller must pass the exact selected-input SHA256 and a NEW output path.
 */
"use strict";
function makeOverlay(candidates){
  const must=(b,m)=>{if(!b)throw Error(m)};
  const key=(s,i)=>s+"\0"+i;
  const byKey=new Map(),seen=new Set(),count={input_rows:0,replaced:0,old_trace:0,old_bare_answer:0};
  for(const c of candidates){
    must(c&&c.schema==="lab.symbolic-worked-target-candidate.v1"&&c.split==="train","invalid candidate schema/split");
    must(["L1","L2","L3","L4","L6","M1","P2","P6","S1"].includes(c.family)&&
      c.source==="results/math-train-20261111/data/"+c.family+"/train.jsonl"&&/^[a-f0-9]{40}$/.test(c.source_blob)&&
      typeof c.source_id==="string"&&c.source_id.startsWith(c.family+"-train-"),"candidate source identity");
    const marker=c.lang==="uk"?"Відповідь: ":c.lang==="en"?"Answer: ":null;
    must(marker&&typeof c.prompt==="string"&&c.prompt.endsWith("\n"+marker+"?")&&typeof c.original_answer==="string"&&
      c.original_trace===marker+c.original_answer&&typeof c.worked_response==="string"&&
      c.worked_response.split("\n").at(-1)===c.original_trace&&c.worked_response!==c.original_trace&&
      typeof c.parameter_key==="string"&&c.topic==="logic-probability-reasoning"&&
      c.author==="program:independent-symbolic-verifier-v1","candidate target identity");
    const k=key(c.source,c.source_id);must(!byKey.has(k),"duplicate candidate");byKey.set(k,c);
  }
  must(byKey.size>0,"no candidates");
  function visit(row){
    must(row&&typeof row==="object"&&!Array.isArray(row),"invalid selected record");
    count.input_rows++;
    const k=key(row.source,row.source_id),c=byKey.get(k);
    if(!c)return row;
    must(!seen.has(k),"duplicate selected source ID: "+c.source_id);
    must(row.topic===c.topic&&row.prompt===c.prompt&&(!Object.hasOwn(row,"split")||row.split==="train")&&
      (!Object.hasOwn(row,"lang")||row.lang===c.lang)&&(!Object.hasOwn(row,"parameter_key")||row.parameter_key===c.parameter_key)&&
      typeof row.id==="string"&&row.id.length>0&&!Object.hasOwn(row,"worked_target_provenance"),"selected identity mismatch: "+c.source_id);
    must(typeof row.author==="string"&&/^program(?::|$)/.test(row.author),"source author mismatch: "+c.source_id);
    let mode=row.response===c.original_trace?"old_trace":row.response===c.original_answer?"old_bare_answer":null;
    must(mode,"selected response mismatch: "+c.source_id);
    seen.add(k);count.replaced++;count[mode]++;
    return {...row,response:c.worked_response,author:c.author,worked_target_provenance:{
      schema:c.schema,source_blob:c.source_blob,source_id:c.source_id,parameter_key:c.parameter_key,original_author:row.author,
      original_target_encoding:mode,original_response:row.response
    }};
  }
  function finish(){
    must(seen.size===byKey.size,"missing candidate source IDs: "+[...byKey.keys()].filter(k=>!seen.has(k)).slice(0,5).map(k=>k.split("\0")[1]).join(",")+"; matched "+seen.size+"/"+byKey.size);
    return {...count,candidates:byKey.size};
  }
  return {visit,finish};
}
module.exports=makeOverlay;

if(typeof require==="function"&&require.main===module){
  const fs=require("node:fs"),crypto=require("node:crypto"),path=require("node:path");
  const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
  const args=process.argv.slice(2);
  if(args.length!==3||!/^[a-f0-9]{64}$/.test(args[1])){
    console.error("Usage: node apply.cjs SELECTED_TRAIN.jsonl INPUT_SHA256 NEW_TRAIN.jsonl");process.exit(2);
  }
  const [input,pin,out]=args;
  if(path.resolve(input)===path.resolve(out))throw Error("refuse in-place replacement");
  const raw=fs.readFileSync(input);
  if(sha(raw)!==pin)throw Error("selected input digest mismatch");
  const files={"worked-logic-matrix.jsonl":"c61b913b5762a0f32af23ada6d2965fab5ca4e1c","worked-probability-spatial.jsonl":"c2aef0a4136631f758bfbe77e16da58bad10e6d1"};
  const candidates=Object.entries(files).flatMap(([f,expected])=>{
    const b=fs.readFileSync(path.join(__dirname,"..","symbolic-worked-20261213",f));
    const gitBlob=crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
    if(gitBlob!==expected)throw Error("candidate blob mismatch: "+f);
    return b.toString("utf8").trimEnd().split("\n").map(JSON.parse);
  });
  if(candidates.length!==816)throw Error("candidate census mismatch");
  const overlay=makeOverlay(candidates);
  // Preserve every unmodified line byte for byte for the LF JSONL contract.
  const str=raw.toString("utf8");
  if(!Buffer.from(str,"utf8").equals(raw)||!str.endsWith("\n")||str.includes("\r\n"))throw Error("input must be UTF-8 LF-terminated JSONL");
  const lines=str.slice(0,-1).split("\n").map(line=>{
    const row=JSON.parse(line),changed=overlay.visit(row);return changed===row?line:JSON.stringify(changed);
  });
  const summary=overlay.finish();
  const result=Buffer.from(lines.join("\n")+"\n","utf8");
  fs.writeFileSync(out,result,{flag:"wx"});
  console.log(JSON.stringify({...summary,input_sha256:pin,output_sha256:sha(result),output_bytes:result.length}));
}
