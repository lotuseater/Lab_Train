function verify(rows) {
 const seen=new Set(), ids=new Set(), groups=new Map(), labels={}, variants={};let checks=0,first=0,last=0,queryLast=0,changed=0;
 function ok(x){checks++;if(!x)throw Error('check '+checks);}
 for(const r of rows){
  ok(!seen.has(r.prompt));seen.add(r.prompt);ok(!ids.has(r.id));ids.add(r.id);
  ok(['en','uk'].includes(r.language));const lines=r.prompt.split('\n').slice(1), q=lines.pop().split(' ');
  ok(q[0]==='QUERY'&&/^K[1-5]$/.test(q[1])&&q.length===2);
  // Independent oracle: forward dictionary, with separate CURRENT overlay.
  const state=new Map(),current=new Map();
  for(const line of lines){const [op,key,value,...extra]=line.split(' ');ok(/^K[1-5]$/.test(key)&&extra.length===0);if(op==='DEL'){ok(value===undefined);state.delete(key);}else{ok(['SET','CURRENT'].includes(op)&&/^[A-D]$/.test(value));(op==='SET'?state:current).set(key,value);}}
  ok((current.get(q[1])??state.get(q[1])??'UNKNOWN')===r.answer);
  const sets=lines.filter(s=>s.startsWith('SET '));first+=+(sets[0].split(' ')[2]===r.answer);last+=+(sets.at(-1).split(' ')[2]===r.answer);
  const relevant=sets.filter(s=>s.split(' ')[1]===q[1]);queryLast+=+((relevant.at(-1)?.split(' ')[2]??'UNKNOWN')===r.answer);
  labels[r.answer]=(labels[r.answer]||0)+1;variants[r.variant]=(variants[r.variant]||0)+1;
  if(!groups.has(r.group_id))groups.set(r.group_id,{});const v=groups.get(r.group_id);const key=r.variant+'-'+r.language;ok(!(key in v));v[key]=r;
 }
 for(const v of groups.values()){
  ok(Object.keys(v).length===16);
  for(const lang of ['en','uk']){
   const get=k=>v[k+'-'+lang].answer;
   ok(get('retain')!==get('update'));changed++;
   ok(get('delete')==='UNKNOWN'&&get('never-written')==='UNKNOWN');
   ok(get('retain')===get('irrelevant-delete')&&get('retain')===get('current-override'));
   ok(get('current-only')!=='UNKNOWN');
  }
  for(const name of Object.keys(variants)){ok(v[name+'-en'].answer===v[name+'-uk'].answer);ok(v[name+'-en'].prompt.split('\n').slice(1).join('\n')===v[name+'-uk'].prompt.split('\n').slice(1).join('\n'));}
 }
 ok(rows.length===1536&&groups.size===96&&Object.keys(variants).length===8);
 return {rows:rows.length,groups:groups.size,unique_prompts:seen.size,checks,labels,variants,constant_best:Math.max(...Object.values(labels)),first_set_correct:first,last_set_correct:last,ignore_delete_current_correct:queryLast,changed_pairs:changed};
}
if(require.main===module)console.log(JSON.stringify(verify(require('node:fs').readFileSync(process.argv[2],'utf8').trimEnd().split('\n').map(JSON.parse)),null,2));
module.exports={verify};
