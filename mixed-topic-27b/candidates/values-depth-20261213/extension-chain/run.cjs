"use strict";
// Read-only input chain, output exclusively into a new directory. Paths are local and pinned.
const fs=require("fs"),path=require("path"),crypto=require("crypto");
const {extend,verify,parse,jsonl,assert,withSources}=require("./authored-extension.cjs");
const depth=path.resolve(__dirname,"..");
const blob=b=>crypto.createHash("sha1").update(Buffer.from("blob "+b.length+"\0")).update(b).digest("hex");
const sha=s=>crypto.createHash("sha256").update(s).digest("hex");
function within(root,rel){
 assert(typeof rel==="string"&&!path.isAbsolute(rel)&&rel.length>0&&!rel.split(/[\\/]/).includes(".."),"unsafe relative path");
 const p=path.resolve(root,rel);
 assert(p.startsWith(root+path.sep),"path escapes root");
 const real=fs.realpathSync(p),base=fs.realpathSync(root);
 assert(real.startsWith(base+path.sep),"symlink escapes root");return real;
}
function pinned(p,expected){
 assert(/^[a-f0-9]{40}$/.test(expected),"missing Git pin "+p);
 const b=fs.readFileSync(p);assert(blob(b)===expected,"pin mismatch "+p);return b.toString("utf8");
}
function run(parentDir,outRoot){
 const registry=JSON.parse(fs.readFileSync(path.join(__dirname,"stages.json"),"utf8"));
 assert(registry.schema==="lab.values-authored-extension-registry.v1"&&Array.isArray(registry.stages)&&registry.stages.length>0,"registry contract");
 assert(new Set(registry.stages.map(s=>s.id)).size===registry.stages.length,"duplicate stage id");
 assert(fs.statSync(parentDir).isDirectory()&&!fs.existsSync(outRoot),"parent required; output root must not exist");
 fs.mkdirSync(outRoot);
 const reports=[];
 for(const s of registry.stages){
  assert(/^[a-z0-9-]+$/.test(s.id),"invalid stage id");
  const dir=within(depth,s.directory),m=JSON.parse(pinned(within(dir,"manifest.json"),s.manifest_git_blob_sha1));
  assert(m.schema==="lab.values-authored-extension-manifest.v1"&&m.status==="candidate_not_admitted"&&m.stage_id===s.id,"stage manifest contract");
  assert(Array.isArray(m.files)&&new Set(m.files.map(x=>x.path)).size===m.files.length,"manifest files");
  const files=new Map();
  for(const f of m.files){const name=within(dir,f.path),content=pinned(name,f.git_blob_sha1);assert(Buffer.byteLength(content,"utf8")===f.bytes,"manifest bytes "+f.path);files.set(f.path,content);}
  assert(files.has("policy.json")&&files.has("checks.cjs"),"stage sources not pinned");
  const p=JSON.parse(files.get("policy.json"));
  assert(p.stage_id===s.id&&p.expected.output_rows===m.output_rows&&p.expected.output_cases===m.output_cases,"manifest policy mismatch");
  const parent=parse(pinned(path.join(parentDir,"values.jsonl"),p.parent.values_jsonl_git_blob_sha1));
  const sources=withSources(JSON.parse(pinned(path.join(parentDir,"sources.json"),p.parent.sources_json_git_blob_sha1)),p);
  assert(Array.isArray(p.inputs)&&p.inputs.length>0&&new Set(p.inputs.map(x=>x.path)).size===p.inputs.length,"input registry");
  const add=p.inputs.flatMap(x=>{assert(files.has(x.path),"unmanifested input "+x.path);const r=parse(pinned(within(dir,x.path),x.git_blob_sha1));assert(r.length===x.rows,"shard rows");return r;});
  if(p.review_files!==undefined)
   assert(Array.isArray(p.review_files)&&p.review_files.length>0&&p.review_files.every(f=>files.has(f)),"unmanifested review file");
  const check=require(within(dir,"checks.cjs")).checks;assert(typeof check==="function","missing stage checks");
  const evidence=verify(p,parent,sources,add,check),a=extend(p,parent,sources,add),data=jsonl(a.rows),src=JSON.stringify(sources,null,2)+"\n";
  const outputBlob=blob(Buffer.from(data,"utf8"));
  assert(outputBlob===m.output_values_git_blob_sha1&&a.audit.output_groups===m.output_groups,"output identity mismatch "+s.id);
  const dest=path.join(outRoot,s.id);fs.mkdirSync(dest);
  fs.writeFileSync(path.join(dest,"values.jsonl"),data,{flag:"wx"});fs.writeFileSync(path.join(dest,"sources.json"),src,{flag:"wx"});
  const report={stage_id:s.id,...evidence,output_values_git_blob_sha1:outputBlob,values_sha256:sha(data),sources_sha256:sha(src)};
  fs.writeFileSync(path.join(dest,"audit.json"),JSON.stringify(report,null,2)+"\n",{flag:"wx"});reports.push(report);parentDir=dest;
 }
 fs.writeFileSync(path.join(outRoot,"chain-audit.json"),JSON.stringify({schema:"lab.values-authored-extension-chain-audit.v1",reports},null,2)+"\n",{flag:"wx"});
 return {reports};
}
if(require.main===module){if(process.argv.length!==4)throw Error("Usage: node run.cjs PARENT_DIR NEW_OUTPUT_ROOT");console.log(JSON.stringify(run(process.argv[2],process.argv[3]),null,2));}
module.exports={run};
