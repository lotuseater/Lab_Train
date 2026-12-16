function audit(rows){
 const groups=new Map(), patterns=new Map(), seen=new Set(), ids=new Set();
 const cases=[];
 function assert(ok,msg){if(!ok)throw Error(msg);}
 for(const r of rows){
  assert(!seen.has(r.prompt)&&!ids.has(r.id),'duplicate');seen.add(r.prompt);ids.add(r.id);
  assert(['en','uk'].includes(r.language),'language');
  const lines=r.prompt.split('\n').slice(1).map(s=>s.split(' '));
  assert(lines.length>=2&&lines.at(-1)[0]==='QUERY','query');
  for(const [i,e] of lines.entries()){assert(['SET','DEL','CURRENT','QUERY'].includes(e[0])&&e.length===(['SET','CURRENT'].includes(e[0])?3:2)&&/^K[1-5]$/.test(e[1])&&(e.length===2||/^[A-D]$/.test(e[2])),'event');assert(e[0]!=='QUERY'||i===lines.length-1,'query position');}
  const kmap=new Map(),vmap=new Map();
  const key=lines.map(([op,k,v])=>{if(!kmap.has(k))kmap.set(k,kmap.size);if(v!==undefined&&!vmap.has(v))vmap.set(v,vmap.size);return [op,kmap.get(k),v===undefined?'':vmap.get(v)].join(' ')}).join('\n');
  if(!groups.has(r.group_id))groups.set(r.group_id,new Set());groups.get(r.group_id).add(key);
  if(!patterns.has(key))patterns.set(key,new Set());patterns.get(key).add(r.group_id);
  cases.push({lines,answer:r.answer,language:r.language});
 }
 const parent=new Map([...groups.keys()].map(k=>[k,k]));
 function root(k){while(parent.get(k)!==k)k=parent.get(k);return k;}
 for(const v of patterns.values()){const a=[...v].sort();for(const k of a.slice(1))parent.set(root(k),root(a[0]));}
 const components=new Map();for(const k of [...groups.keys()].sort()){const r=root(k);if(!components.has(r))components.set(r,[]);components.get(r).push(k);}
 const parts=[...components.values()].sort((a,b)=>a[0].localeCompare(b[0]));
 function visible(lines){const q=lines.at(-1)[1];for(let i=lines.length-2;i>=0;i--){const [op,k,v]=lines[i];if(k===q)return op==='DEL'?'UNKNOWN':v;}return 'UNKNOWN';}
 function online(lines){const state=new Map();let current;for(let i=0;i<lines.length-1;i++){const [op,k,v]=lines[i];if(op==='SET')state.set(k,v);else if(op==='DEL')state.delete(k);else if(op==='CURRENT')current=[k,v];}const q=lines.at(-1)[1];return current?.[0]===q?current[1]:state.get(q)??'UNKNOWN';}
 for(const c of cases){assert(visible(c.lines)===c.answer,'visible mismatch');assert(online(c.lines)===c.answer,'online mismatch');}
 const sorted=parts.slice().sort((a,b)=>b.length-a.length||a[0].localeCompare(b[0]));
 const hold=[],train=[];let n=0;for(const c of sorted){if(n<19){hold.push(...c);n+=c.length;}else train.push(...c);}
 const held=new Set(hold),trainSet=new Set(train);let overlap=0;
 for(const g of patterns.values())if([...g].some(x=>held.has(x))&&[...g].some(x=>trainSet.has(x)))overlap++;
 assert(overlap===0,'cross split');assert(train.length+hold.length===groups.size,'coverage');
 return {rows:rows.length,groups:groups.size,patterns:patterns.size,shared_patterns:[...patterns.values()].filter(v=>v.size>1).length,components:parts,split:{train:train.sort(),diagnostic:hold.sort(),overlap},correct:{visible:cases.length,online:cases.length},cases,visible,online};
}
if(require.main===module){const fs=require('node:fs');const a=audit(fs.readFileSync(process.argv[2],'utf8').trimEnd().split('\n').map(JSON.parse));delete a.cases;delete a.visible;delete a.online;console.log(JSON.stringify(a,null,2));}
module.exports={audit};
