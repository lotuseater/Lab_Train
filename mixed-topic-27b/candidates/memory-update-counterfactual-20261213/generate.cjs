function generate() {
 const keys=['K1','K2','K3','K4','K5'], vals=['A','B','C','D'];
 const rows=[], seen=new Set(); let state=912731, attempts=0, skipped=0;
 function pick(n){state=(Math.imul(state,1664525)+1013904223)>>>0; return (state>>>12)%n;}
 while(rows.length<96*16 && attempts<20000){
  attempts++;
  const k=keys.slice();for(let i=k.length-1;i>0;i--){const j=pick(i+1);[k[i],k[j]]=[k[j],k[i]];}
  const [target,other,noise,absent]=k;
  const old=pick(4), next=(old+1+pick(3))%4, otherVal=pick(4), junk=pick(4), tail=pick(4);
  const g=rows.length/16;
  const prefix=[['SET',target,vals[old]],['SET',other,vals[otherVal]],['SET',noise,vals[junk]]];
  for(let i=prefix.length-1;i>0;i--){const j=pick(i+1);[prefix[i],prefix[j]]=[prefix[j],prefix[i]];}
  const batch=[];
  for(const [variant,evt,q,answer,cur] of [
    ['retain',['SET',other,vals[next]],target,vals[old]],
    ['update',['SET',target,vals[next]],target,vals[next]],
    ['delete',['DEL',target],target,'UNKNOWN'],
    ['irrelevant-delete',['DEL',other],target,vals[old]],
    ['query-other',['SET',target,vals[next]],other,vals[otherVal]],
    ['current-override',['SET',target,vals[next]],target,vals[old],['CURRENT',target,vals[old]]],
    ['never-written',['SET',target,vals[next]],absent,'UNKNOWN'],
    ['current-only',['SET',target,vals[next]],absent,vals[junk],['CURRENT',absent,vals[junk]]]
  ]){
   for(const language of ['en','uk']){
    const rule=language==='en'?'Read the log in order. SET replaces the value of a key; DEL removes it. If a key has no value, answer UNKNOWN. A CURRENT line overrides the log for this question only. Return only the value.':'Читай журнал послідовно. SET замінює значення ключа; DEL видаляє його. Якщо ключ не має значення, відповідь UNKNOWN. Рядок CURRENT має перевагу над журналом лише для цього запитання. Поверни тільки значення.';
    const prompt=[rule,...prefix.map(e=>e.join(' ')),evt.join(' '),'SET '+noise+' '+vals[tail],...(cur?[cur.join(' ')]:[]),'QUERY '+q].join('\n');
    batch.push({id:'memory-update-v1-'+g+'-'+variant+'-'+language,group_id:'memory-update-v1-'+g,language,variant,prompt,answer});
   }
  }
  if(new Set(batch.map(x=>x.prompt)).size!==16||batch.some(x=>seen.has(x.prompt))){skipped++;continue;}
  for(const x of batch){seen.add(x.prompt);rows.push(x);}
 }
 if(rows.length!==1536)throw Error('insufficient distinct scenarios');
 return {rows,attempts,skipped};
}
if(require.main===module)process.stdout.write(generate().rows.map(x=>JSON.stringify(x)).join('\n')+'\n');
module.exports={generate};
