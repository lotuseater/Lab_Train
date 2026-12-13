"use strict";
// Prompt-only exploratory shortcut audit. Gold used only for training/score or separate semantic grouping.
function audit(rows){
const V="ABCD";function parse(s){let i=0;function t(){let c=s[i++];if(c==="("){let a=t(),op=s[i++],b=t();if(s[i++]!==")"||!["&","|"].includes(op))throw Error("parse");return {a,b,op}}let neg=c==="!";if(neg)c=s[i++];if(!c||!V.includes(c))throw Error("lit");return {v:V.indexOf(c),neg}}let a=t();if(i!==s.length)throw Error("trailing");return a}
function mask(t){if(t.op){let a=mask(t.a),b=mask(t.b);return t.op==="&"?a&b:a|b}let m=[0xff00,0xf0f0,0xcccc,0xaaaa][t.v];return t.neg?65535^m:m}
function perms(a){return a.length?a.flatMap((x,i)=>perms(a.filter((_,j)=>i!==j)).map(p=>[x,...p])):[[]]}
const maps=perms([0,1,2,3]).flatMap(p=>Array.from({length:16},(_,x)=>Array.from({length:16},(_,i)=>p.reduce((a,v,j)=>a|((((i^x)>>j)&1)<<v),0))));
function can(m){let z=65536;for(let map of maps){let n=0;for(let i=0;i<16;i++)if(m&(1<<i))n|=1<<map[i];z=Math.min(z,n)}return z}
function parts(t){return t.op?[...parts(t.a),...parts(t.b)]:[`${t.neg?"!":""}${V[t.v]}`]}
function sub(t){return t.op?[norm(t),...sub(t.a),...sub(t.b)]:[]}
function norm(t){return t.op?`(${[norm(t.a),norm(t.b)].sort().join(t.op)})`:parts(t)[0]}
function overlap(a,b){let aa=a.slice(),n=0;for(let v of b){let i=aa.indexOf(v);if(i>=0){n++;aa.splice(i,1)}}return 2*n/(a.length+b.length||1)}
function grams(s,n){return Array.from({length:Math.max(0,s.length-n+1)},(_,i)=>s.slice(i,i+n))}
function lev(a,b){let v=Array.from({length:b.length+1},(_,i)=>i);for(let i=0;i<a.length;i++){let w=[i+1];for(let j=0;j<b.length;j++)w.push(Math.min(w[j]+1,v[j+1]+1,v[j]+(a[i]!==b[j])));v=w}return v[b.length]/Math.max(a.length,b.length)}
function clauses(t){return t.op==="&"?[...clauses(t.a),...clauses(t.b)]:[t]}
const groups={};let assertions=0;const ck=x=>{assertions++;if(!x)throw Error("check "+assertions)};
for(let r of rows.filter(r=>r.lang==="en")){let fs=r.prompt.split("\n").filter(x=>/^[FG]=/.test(x)).map(x=>x.slice(2)),[a,b]=fs.map(parse),m=mask(a),n=b?mask(b):0,y=r.answer==="Yes";ck(y===(r.family==="equivalence"?m===n:r.family==="entailment"?!(m&~n):!!m));let feat={};if(b){let aa=parts(a),bb=parts(b);feat={char2:overlap(grams(fs[0],2),grams(fs[1],2)),char3:overlap(grams(fs[0],3),grams(fs[1],3)),leaf2:overlap(grams(aa,2).map(x=>String(x)),grams(bb,2).map(x=>String(x))),leafedit:lev(aa,bb),tree_overlap:overlap(sub(a),sub(b)),textedit:lev(fs[0],fs[1])}}else{let cls=clauses(a),buckets={};for(let c of cls){let k=[c.a.v,c.b.v].sort().join("");buckets[k]=(buckets[k]||0)+1}let counts=Object.values(buckets);feat={max_pair:Math.max(...counts),covered_pairs:counts.length,three_plus:counts.filter(x=>x>=3).length,two_plus:counts.filter(x=>x>=2).length,opposite_pairs:cls.filter(c=>cls.some(z=>(z.a.v===c.a.v&&z.b.v===c.b.v&&z.a.neg!==c.a.neg&&z.b.neg!==c.b.neg)||(z.a.v===c.b.v&&z.b.v===c.a.v&&z.a.neg!==c.b.neg&&z.b.neg!==c.a.neg))).length}}
(groups[r.group_id]??=[]).push({family:r.family,y,m,n,feat})}
const result={};for(let fam of ["equivalence","entailment","satisfiability"]){let gs=Object.entries(groups).filter(([,g])=>g[0].family===fam).map(([id,g])=>({id,g}));ck(gs.length===32);gs.forEach(({g})=>ck(g.length===2&&g[0].y!==g[1].y));let keys=Object.keys(gs[0].g[0].feat),pairRanks={};for(let k of keys){let win=0,lose=0,tie=0;for(let {g} of gs){let delta=g.find(x=>x.y).feat[k]-g.find(x=>!x.y).feat[k];if(delta>1e-12)win++;else if(delta< -1e-12)lose++;else tie++}pairRanks[k]={positive_higher:win,negative_higher:lose,tie}}
let cv={correct:0,both:0,selected:{}};for(let fold=0;fold<4;fold++){let train=gs.filter((_,i)=>i%4!==fold).flatMap(x=>x.g),test=gs.filter((_,i)=>i%4===fold);let best=null;for(let k of keys){let vals=[...new Set(train.map(x=>x.feat[k]))].sort((a,b)=>a-b),ts=[-Infinity,...vals.map((v,i)=>i+1<vals.length?(v+vals[i+1])/2:Infinity)];for(let t of ts)for(let dir of [1,-1]){let pred=x=>dir===1?x.feat[k]>t:x.feat[k]<=t;let correct=train.filter(x=>pred(x)===x.y).length;if(!best||correct>best.correct)best={k,t,dir,pred,correct}}}let c=0,both=0;for(let {g} of test){let n=g.filter(x=>best.pred(x)===x.y).length;c+=n;both+=n===2}cv.correct+=c;cv.both+=both;cv.selected[fold]={feature:best.k,train_correct:best.correct,test_correct:c,both}}
let canonF=fam==="satisfiability"?null:gs.map(({g})=>can(g[0].m));let uniq=canonF?new Set(canonF).size:null;result[fam]={groups:32,unique_premise_NP_classes:uniq,groups_in_repeated_NP_classes:canonF?canonF.filter(k=>canonF.filter(z=>z===k).length>1).length:null,pairRanks,cv};}return {assertions,result};
}
const fs=require("node:fs"), crypto=require("node:crypto"), path=require("node:path");
const data=fs.readFileSync(process.argv[2]||path.join(__dirname,"train-candidates.jsonl"));
if(crypto.createHash("sha256").update(data).digest("hex")!=="ebb0400b003423b5de667c16da52f0b261885fb6263dcb8928f251adcff8af11")throw Error("unexpected source data");
const rows=data.toString("utf8").trim().split("\n").map(JSON.parse);if(rows.length!==384)throw Error("row count");
console.log(JSON.stringify(audit(rows),null,2));
