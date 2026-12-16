"use strict";
const fs=require("node:fs");
function verify(data){
let assertions=0;const ck=(v,m)=>{assertions++;if(!v)throw Error(m)};
function parse(str){let toks=str.match(/[()&|!A-D]/g);ck(toks.join("")===str,"tokens");let i=0;function p(){let c=toks[i++];if(c==="("){let l=p(),op=toks[i++],rr=p();ck(["&","|"].includes(op)&&toks[i++]===")","operator");return {op,l,r:rr}}if(c==="!"){let v=toks[i++];ck("ABCD".includes(v),"neg var");return {lit:v,neg:true}}ck("ABCD".includes(c),"var");return {lit:c,neg:false}}let t=p();ck(i===toks.length,"parse complete");return t}
function ev(t,env){if(t.lit)return env[t.lit]!==t.neg;return t.op==="&"?(ev(t.l,env)&&ev(t.r,env)):(ev(t.l,env)||ev(t.r,env))}
const vars=["A","B","C","D"],all=Array.from({length:16},(_,i)=>Object.fromEntries(vars.map((v,j)=>[v,Boolean(i&(1<<(3-j)))])));
const m=t=>all.reduce((z,env,i)=>z|(ev(t,env)?1<<i:0),0);
const ordered=t=>t.lit?"x":`(${ordered(t.l)}${t.op}${ordered(t.r)})`,cs=t=>t.lit?"x":`(${[cs(t.l),cs(t.r)].sort().join(t.op)})`,bag=t=>t.lit?[`${t.neg?"!":""}${t.lit}`]:[...bag(t.l),...bag(t.r)];
function perm(a){return a.length?a.flatMap((x,i)=>perm(a.filter((_,j)=>i!==j)).map(p=>[x,...p])):[[]]}
const ps=perm(vars);
function np(t){let k=65536;for(let p of ps)for(let n=0;n<16;n++){let b=all.reduce((z,env,i)=>{let transformed=Object.fromEntries(vars.map((v,j)=>[v,env[p[j]]!==Boolean(n&(1<<j))]));return z|(ev(t,transformed)?1<<i:0)},0);k=Math.min(k,b)}return k}
const pop=x=>x.toString(2).replace(/0/g,"").length;
for(let run of data){let classes=new Set(),shapes=new Set();for(let g of run.groups){let [a,b,c]=[g.F,g.positive,g.negative].map(parse),[x,y,z]=[a,b,c].map(m);ck([x,y,z].join()===g.masks.join(),"masks");ck(g.family==="equivalence"?x===y&&x!==z:x!==y&&(x&~y)===0&&(x&~z)!==0,"labels");ck(ordered(b)===ordered(c)&&bag(b).sort().join()===bag(c).sort().join()&&pop(y)===pop(z),"matched");let k=np(a);ck(k===g.premise_class&&!classes.has(k),"NP class");classes.add(k);ck(cs(a)===g.premise_shape&&cs(b)===g.response_shape&&cs(a)!==cs(b)&&!shapes.has(cs(a))&&!shapes.has(cs(b)),"shape closure");shapes.add(cs(a));shapes.add(cs(b));}}
const cols=[1,2,3,4,5,8];
function fit(train){let rs=train.flatMap(g=>[{x:g.positive_features,y:1},{x:g.negative_features,y:0}]),best=null;for(let c of cols){let vs=[...new Set(rs.map(r=>r.x[c]))].sort((a,b)=>a-b);for(let t of [-1,...vs.map((x,i)=>i+1<vs.length?(x+vs[i+1])/2:2)])for(let d of [0,1]){let predict=x=>+(+(x[c]>t)===d),correct=rs.reduce((n,r)=>n+(predict(r.x)===r.y),0);if(!best||correct>best.correct)best={predict,c,t,d,correct}}}return best}
let transfer=[];for(let [i,j] of [[0,1],[1,0]]){let train=data[i].groups,classes=new Set(train.map(g=>g.premise_class)),shapes=new Set(train.flatMap(g=>[g.premise_shape,g.response_shape]));for(let f of ["equivalence","entailment"]){let tf=train.filter(g=>g.family===f),test=data[j].groups.filter(g=>g.family===f&&!classes.has(g.premise_class)&&!shapes.has(g.premise_shape)&&!shapes.has(g.response_shape)),b=fit(tf),correct=test.reduce((z,g)=>z+b.predict(g.positive_features)+1-b.predict(g.negative_features),0),both=test.filter(g=>b.predict(g.positive_features)&&!b.predict(g.negative_features)).length;transfer.push({train_seed:data[i].seed,test_seed:data[j].seed,family:f,groups:test.length,correct,rows:test.length*2,both,feature:b.c})}}
return {assertions,transfer};
}
console.log(JSON.stringify(verify(JSON.parse(fs.readFileSync(process.argv[2]||"RESULTS.json","utf8"))),null,2));
