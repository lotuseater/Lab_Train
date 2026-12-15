"use strict";
// Offline, deterministic expansion of bilingual, case-specific alternatives.
const assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const sha=x=>crypto.createHash("sha256").update(x).digest("hex");
const norm=x=>x.normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]/gu,"");
const serial=r=>JSON.stringify(r)+"\n";
function expand(pattern){
  const keys=new Set();
  const parsed=pattern.split(/(\[[ab]:[^\[\]]*\])/g).map((x,i)=>{
    if(i%2===0){assert(!/\[[ab]:/.test(x),"unclosed choice");return x;}
    const key=x[1],parts=x.slice(3,-1).split("|");
    assert.equal(parts.length,3,"choice arity");
    keys.add(key);
    return {key,parts};
  });
  assert.equal(keys.size,2,"both choice axes required");
  return Array.from({length:9},(_,i)=>parsed.map(x=>typeof x==="string"?x:
    x.parts[x.key==="a"?Math.floor(i/3):i%3]).join("").trim().replace(/ +/g," "));
}
function loadPatterns(p){
  const m=new Map();
  for(const f of p.review_files){
    assert(/^patterns\/\d{4}-\d{4}\.tsv$/.test(f));
    const [header,...lines]=fs.readFileSync(path.join(__dirname,f),"utf8").trimEnd().split("\n");
    assert.equal(header,"case_id\ten\tuk");
    for(const line of lines){
      const cols=line.split("\t");assert.equal(cols.length,3,"bilingual pattern required");
      const [id,en,uk]=cols;
      assert(id && !m.has(id),"duplicate or empty case key");
      m.set(id,{en,uk});
    }
  }
  return m;
}
function generate(rows,patterns,write=()=>{}){
  const prompts=new Set(),ids=new Set(),cases=new Set(),groups=new Set();
  const hash=crypto.createHash("sha256");
  let count=0;
  assert.equal(patterns.size*2,rows.length,"pattern count");
  for(let i=0;i<rows.length;i+=2){
    const pair=rows.slice(i,i+2), [en,uk]=pair,k=en.case_id;
    assert(en.language==="en" && uk.language==="uk" && uk.case_id===k && !cases.has(k),"pair order");
    assert.equal(en.group_id,uk.group_id,"group split");
    assert.deepEqual(en.source_refs,uk.source_refs,"reference split");
    cases.add(k);groups.add(en.group_id);
    assert(patterns.has(k),"missing pattern "+k);
    const versions=pair.map(r=>[r.prompt,...expand(patterns.get(k)[r.language])]);
    for(let v=0;v<10;v++){
      const example_id=k+"-v"+String(v+1).padStart(2,"0");
      for(let j=0;j<2;j++){
        const r=pair[j],prompt=versions[j][v],key=norm(prompt);
        assert(key&&!prompts.has(key),"duplicate or empty prompt "+example_id+" "+r.language);
        prompts.add(key);
        const id=example_id+"-"+r.language;
        assert(!ids.has(id),"duplicate row id");ids.add(id);
        const row={...r,id,example_id,source_row_id:r.id,source_origin:r.origin,
          source_variant:r.variant,variant:v?"paraphrase":r.variant,
          origin:v?"authored_recombination":r.origin,paraphrase_id:v+1,
          wording:v?"rephrased":"original",prompt};
        const line=serial(row);
        hash.update(line);write(line,row);count++;
      }
    }
  }
  return {schema:"lab.values-augmentation-audit.v1",status:"candidate_not_admitted",
    cases:cases.size,groups:groups.size,wordings_per_language:10,bilingual_examples:count/2,
    rows:count,original_rows:rows.length,derived_rows:count-rows.length,
    normalized_unique_prompts:prompts.size,values_sha256:hash.digest("hex")};
}
function publish(dest){
  const manifest=require("./manifest.json"),p=require("./policy.json");
  const blob=b=>crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
  const full=path.resolve(dest),dir=path.dirname(full);assert(!fs.existsSync(full),"destination exists");
  const tmp=fs.mkdtempSync(path.join(dir,".values-aug-"));
  try{
    const source=path.join(tmp,"base"),out=path.join(tmp,"result");
    require("../materialize-latest.cjs").materialize(source);
    const input=fs.readFileSync(path.join(source,"values.jsonl"));
    assert.equal(blob(input),manifest.output_values_git_blob_sha1,"unexpected base revision");
    fs.mkdirSync(out);
    const fd=fs.openSync(path.join(out,"values.jsonl"),"wx");
    let report;
    try{
      report=generate(input.toString("utf8").trimEnd().split("\n").map(JSON.parse),
        loadPatterns(p),line=>fs.writeFileSync(fd,line));
    }finally{fs.closeSync(fd);}
    assert.deepEqual(report,require("./audit-results.json").augmentation);
    assert.equal(sha(fs.readFileSync(path.join(out,"values.jsonl"))),report.values_sha256);
    fs.copyFileSync(path.join(source,"sources.json"),path.join(out,"sources.json"));
    const audit={...report,base_sha256:sha(input),sources_sha256:sha(fs.readFileSync(path.join(out,"sources.json")))};
    fs.writeFileSync(path.join(out,"audit.json"),JSON.stringify(audit,null,2)+"\n");
    fs.mkdirSync(full);
    for(const name of ["values.jsonl","sources.json","audit.json"])
      fs.copyFileSync(path.join(out,name),path.join(full,name),fs.constants.COPYFILE_EXCL);
    return audit;
  }finally{fs.rmSync(tmp,{recursive:true,force:true});}
}
module.exports={expand,loadPatterns,generate};
if(require.main===module){
  assert(process.argv.length===3,"Usage: node augment.cjs NEW_OUTPUT_DIRECTORY");
  console.log(JSON.stringify(publish(process.argv[2]),null,2));
}
