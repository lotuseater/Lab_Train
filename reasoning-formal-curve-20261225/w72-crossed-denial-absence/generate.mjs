import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
function build() {
 const slots={r_fact:["who","trait"],r_not:["who","trait"],r_if:["trait","trait2"],r_ifnot:["trait","trait2"],r_and:["trait","trait2","trait3"],q_logic:["who","trait"]};
 const utf8=s=>Array.from(s).reduce((a,c)=>a+(c.codePointAt(0)<128?1:c.codePointAt(0)<2048?2:c.codePointAt(0)<65536?3:4),0);
 const vocab={train:["amber","blue","circle","stripe","smooth","matte","tall","light","green","square","flat","warm"],held:["gold","purple","oval","dot","rough","gloss","short","heavy","orange","triangle","curved","cool"]};
 const uk={amber:"бурштиновий",blue:"синій",circle:"круглий",stripe:"смугастий",smooth:"гладкий",matte:"матовий",tall:"високий",light:"легкий",green:"зелений",square:"квадратний",flat:"плаский",warm:"теплий",gold:"золотистий",purple:"фіолетовий",oval:"овальний",dot:"крапчастий",rough:"шорсткий",gloss:"глянсовий",short:"низький",heavy:"важкий",orange:"помаранчевий",triangle:"трикутний",curved:"вигнутий",cool:"прохолодний"};
 const rec=(k,...v)=>[k,Object.fromEntries(slots[k].map((f,i)=>[f,v[i]]))];
 const clone=x=>JSON.parse(JSON.stringify(x));
 function render([k,a],lang,form){
  let n=a.who,t=a.trait,u=a.trait2,v=a.trait3;
  if(lang==="en"){
    if(k==="r_fact")return form%2?n+" belongs to the "+t+" class.":n+" has the property "+t+".";
    if(k==="r_not")return form%2?n+" is outside the "+t+" class.":n+" does not have the property "+t+".";
    if(k==="r_if")return form%2?"An item in "+t+" also belongs to "+u+".":"Every item with "+t+" has "+u+".";
    if(k==="r_ifnot")return form%2?"Membership in "+t+" excludes "+u+".":"Every item with "+t+" lacks "+u+".";
    if(k==="r_and")return form%2?"Joint membership in "+t+" and "+u+" entails "+v+".":"Every item with both "+t+" and "+u+" has "+v+".";
    return "Using only the rules and facts, is "+n+" in class "+t+"? Answer true, false or unknown.";
  }
  t=uk[t];u=uk[u];v=uk[v];
  if(k==="r_fact")return form%2?'«'+n+'» належить до класу «'+t+'».':'«'+n+'» має ознаку «'+t+'».';
  if(k==="r_not")return form%2?'«'+n+'» перебуває поза класом «'+t+'».':'«'+n+'» не має ознаки «'+t+'».';
  if(k==="r_if")return form%2?'Належність до класу «'+t+'» означає належність до класу «'+u+'».':'Кожен об’єкт з ознакою «'+t+'» має ознаку «'+u+'».';
  if(k==="r_ifnot")return form%2?'Належність до класу «'+t+'» виключає належність до «'+u+'».':'Кожен об’єкт з ознакою «'+t+'» не має ознаки «'+u+'».';
  if(k==="r_and")return form%2?'Спільна належність до класів «'+t+'» і «'+u+'» означає належність до «'+v+'».':'Кожен об’єкт, що має обидві ознаки «'+t+'» і «'+u+'», має ознаку «'+v+'».';
  return 'За наведеними фактами й правилами, чи належить «'+n+'» до класу «'+t+'»? Дайте одне слово: true, false або unknown.';
 }
 function materialize(g,split,denial,absence,variant,records,question,label,lang,form){
   const strings=records.map((r,i)=>render(r,lang,form+i)),ends=[];let offset=0;
   for(const s of strings){offset+=utf8(s);ends.push(offset);offset++;}
   const body=strings.join(" ")+"\n"+render(question,lang,form);
   if(lang==="uk"){const local=([k,a])=>[k,Object.fromEntries(Object.entries(a).map(([key,val])=>[key,key.startsWith("trait")?uk[val]:val]))];records=records.map(local);question=local(question);}
   return {id:g+"/"+variant+"/"+lang,world_id:g,group_id:g,family:denial+"-"+absence,variant,split,subject:"logic",language:lang,answer:label,response:label,statements:records,question,formal:[...records,question].map(([k,a])=>k+"("+slots[k].map(s=>a[s]).join(", ")+")").join("; ")+" => "+label+".",prompt:body+"\nAnswer:",statement_ends:ends,question_end:utf8(body),wording:{language:lang,templates:[...records,question].map(([k],i)=>[k,2000+((form+i)%2),"crossed-denial"])}};
 }
 const out={train:[],held:[]};
 for(const split of ["train","held"]){
  let index=0;for(const denial of ["r_not","r_ifnot","r_and","mixed"])for(const absence of ["rule","link","fact"]){
   if(split==="train"&&denial==="r_and"&&absence==="fact")continue;
   const count=split==="train"?(denial==="mixed"?24:48):16;
   for(let i=0;i<count;i++,index++){
    const g=split+"/"+denial+"/"+absence+"/"+i, n=(split==="train"?"t":"h")+"person"+index, other=(split==="train"?"t":"h")+"distractor"+index;
    const lex=vocab[split],p=Array.from({length:12},(_,j)=>lex[(i*7+j*5)%12]);
    const [q,a,b,x,y,z,c,d,e,f,k,l]=p,depth=1+i%3;
    const chain=[q,...[a,b].slice(0,depth-1),x];const base=chain.slice(0,-1).map((t,j)=>rec("r_if",t,chain[j+1]));
    const distractor=base.length;base.push(rec("r_if",d,e));
    let factIndex,ruleIndex=0,affirmIndex;
    if(denial==="r_not"){
       base.push(rec("r_if",x,z));ruleIndex=base.length-1;factIndex=affirmIndex=base.length;base.push(rec("r_not",n,z));
    }else if(denial==="r_ifnot"){
       ruleIndex=base.length;base.push(rec("r_ifnot",x,z));factIndex=affirmIndex=base.length;base.push(rec("r_fact",n,z));
    }else if(denial==="r_and"){
       ruleIndex=base.length;base.push(rec("r_and",x,c,z));factIndex=base.length;base.push(rec("r_fact",n,c));affirmIndex=base.length;base.push(rec("r_not",n,z));
    }else{
       base.push(rec("r_and",x,c,y));ruleIndex=base.length;base.push(rec("r_ifnot",y,z));factIndex=base.length;base.push(rec("r_fact",n,c));affirmIndex=base.length;base.push(rec("r_fact",n,z));
    }
    const irrel=base.length;base.push(rec("r_fact",other,k));base.push(rec("r_not",other,l));
    const removed=clone(base);
    if(absence==="rule"){const [type]=removed[ruleIndex];removed[ruleIndex]=type==="r_and"?rec(type,d,f,e):rec(type,d,f);}
    else if(absence==="link"){const x=removed[0][1],z=removed[distractor][1];[x.trait2,z.trait2]=[z.trait2,x.trait2];}
    else {const [type,attrs]=removed[factIndex];removed[factIndex]=rec(type,other,attrs.trait);}
    const irrelevant=clone(base);irrelevant[irrel]=rec("r_fact",other,f);
    const affirmed=clone(base);const [old,att]=affirmed[affirmIndex];affirmed[affirmIndex]=rec(old==="r_not"?"r_fact":"r_not",n,att.trait);
    const question=rec("q_logic",n,q);
    // Rotate consistently across variants: no position marks the modified member.
    const shift=(3*i+depth)%base.length,rot=x=>x.slice(shift).concat(x.slice(0,shift));
    for(const [variant,records,label] of [["complete",base,"false"],["missing",removed,"unknown"],["irrelevant",irrelevant,"false"],["affirmed",affirmed,"unknown"]])for(const lang of ["en","uk"])out[split].push(materialize(g,split,denial,absence,variant,rot(records),question,label,lang,i));
   }
  }
 }
 return out;
}
export {build};
if(process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
const out=process.argv[2]||path.join(path.dirname(fileURLToPath(import.meta.url)),'data');fs.mkdirSync(out,{recursive:true});const d=build();for(const sp of ['train','held'])for(let i=0;i<d[sp].length;i+=192)fs.writeFileSync(path.join(out,sp+'-'+String(i/192).padStart(2,'0')+'.jsonl'),d[sp].slice(i,i+192).map(x=>JSON.stringify(x)).join('\n')+'\n');}
