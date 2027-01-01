import {createHash} from "node:crypto";
import {open, readFile} from "node:fs/promises";
import {dirname, resolve} from "node:path";
import {fileURLToPath} from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const ids = new Set(["photo-03-animal-en","photo-07-tree_trunk_left-en","photo-07-tree_trunk_right-en",
  "photo-15-building-en","photo-11-animal-en","photo-03-animal-en-no-image"]);
const read = file => readFile(resolve(here,file),"utf8");
const jsonl = text => text.trim().split("\n").map(line=>JSON.parse(line));

function boxPrompt(direct) {
  const target = direct.split(" Return only JSON",1)[0].replace(/^Mark /,"").replace(/ with one closed outline\.$/,"");
  return 'Locate ' + target + '. If visible, return only a JSON array with one object ' +
    'with "bbox_2d": [left, top, right, bottom] using integer coordinates from 0 to 1000 ' +
    'relative to the full image. If the target is absent return {"status":"target_absent"}; ' +
    'if the image is missing return {"status":"need_image"}.';
}

async function capture({port, model, revision, output, boxes}) {
  const manifest = new Map(JSON.parse(await read("../real-photo-pilot-20261230/manifest.json"))
    .map(p => [p.id,p.derivative_sha256]));
  const rows = [...jsonl(await read("held.jsonl")), ...jsonl(await read("controls.jsonl"))]
    .filter(row=>ids.has(row.id));
  if (rows.length !== ids.size || new Set(rows.map(row=>row.id)).size !== ids.size)
    throw new Error("held smoke rows changed");
  const out = await open(output,"wx");
  const cap = 320;
  try {
    for (const row of rows) {
      const content = [];
      if (row.image !== null) {
        const bytes = await readFile(resolve(here,row.image));
        if (createHash("sha256").update(bytes).digest("hex") !== manifest.get(row.source_group))
          throw new Error("photo digest mismatch: " + row.id);
        content.push({type:"image_url",image_url:{url:"data:image/jpeg;base64,"+bytes.toString("base64")}});
      }
      content.push({type:"text",text:boxes ? boxPrompt(row.prompt) : row.prompt});
      const start = performance.now();
      const rsp = await fetch("http://127.0.0.1:" + port + "/v1/chat/completions",{
        method:"POST",headers:{"content-type":"application/json"},
        body:JSON.stringify({model,messages:[{role:"user",content}],max_tokens:cap,temperature:0,
          seed:0,stream:false,cache_prompt:false,chat_template_kwargs:{enable_thinking:false}}),
        signal:AbortSignal.timeout(300000),
      });
      if (!rsp.ok) throw new Error(row.id + ": inference returned HTTP " + rsp.status);
      const result = await rsp.json(), choice = result.choices?.[0];
      if (typeof choice?.message?.content !== "string" || !Number.isInteger(result.usage?.completion_tokens))
        throw new Error(row.id + ": malformed model response");
      const record = {id:row.id,answer:choice.message.content,model,revision,new_tokens:result.usage.completion_tokens,
        finish_reason:choice.finish_reason,cap,seconds:(performance.now()-start)/1000,device:"cpu",smoke:true,proposal_box:boxes};
      await out.write(JSON.stringify(record)+"\n");
      console.log(JSON.stringify(record));
    }
  } finally {await out.close();}
}

const [port,model,revision,output,mode] = process.argv.slice(2);
if (!/^[0-9]{1,5}$/.test(port) || !model || !/^[a-f0-9]{40}$/.test(revision) ||
    !output || !["direct","box"].includes(mode))
  throw new Error("usage: node capture-llama.mjs PORT MODEL IMMUTABLE_REVISION OUT.jsonl direct|box");
await capture({port,model,revision,output,boxes:mode==="box"});
