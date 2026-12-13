"use strict";
const fs=require("node:fs"), crypto=require("node:crypto");
const audit=function audit(groups){
"use strict";
let checks=0;const ck=(v,s)=>{checks++;if(!v)throw Error(s)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const X=new Map([["1,0",1n]]),Y=new Map([["0,1",1n]]),constant=c=>c===0n?new Map():new Map([["0,0",c]]);
function add(a,b){const r=new Map(a);for(const [k,v] of b){let q=(r.get(k)||0n)+v;if(q===0n)r.delete(k);else r.set(k,q);}return r}
function scale(a,k){k=BigInt(k);return new Map([...a].filter(()=>k!==0n).map(([p,v])=>[p,v*k]))}
function mult(a,b){let c=new Map();for(let [k,v] of a)for(let [l,w] of b){let [x,y]=k.split(",").map(Number),[i,j]=l.split(",").map(Number),q=`${x+i},${y+j}`,s=(c.get(q)||0n)+v*w;if(s===0n)c.delete(q);else c.set(q,s);}return c;}
const matrices=[[1,0,0,1],[-1,0,0,1],[1,0,0,-1],[-1,0,0,-1],[0,1,1,0],[0,-1,1,0],[0,1,-1,0],[0,-1,-1,0]],rot=[[1,0,0,1],[0,-1,1,0],[-1,0,0,-1],[0,1,-1,0]];
function mat(m,[x,y]){return [add(scale(x,m[0]),scale(y,m[1])),add(scale(x,m[2]),scale(y,m[3]))]}
function step([x,y],o){let [t,a,b]=o;if(t==="R")return mat(rot[a],[x,y]);if(t==="F")return mat(a===0?[1,0,0,-1]:[-1,0,0,1],[x,y]);if(t==="H")return [add(x,scale(mult(y,y),a)),y];if(t==="V")return [x,add(y,scale(mult(x,x),a))];if(t==="T")return [add(x,constant(BigInt(a))),add(y,constant(BigInt(b)))];throw Error("unknown operation")}
function encode(p){return JSON.stringify(p.map(m=>[...m].sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0).map(([k,v])=>[k,String(v)])))}
function evaluate(p,[x,y]){return p.map(m=>Number([...m].reduce((s,[k,c])=>{const [i,j]=k.split(",").map(BigInt);return s+c*BigInt(x)**i*BigInt(y)**j},0n)))}
function direct(p,ops){let [x,y]=p.map(BigInt);for(let [t,a,b] of ops){if(t==="R"){for(let k=0;k<a;k++)[x,y]=[-y,x]}else if(t==="F"){if(a===0)y=-y;else x=-x}else if(t==="H")x+=BigInt(a)*y*y;else if(t==="V")y+=BigInt(a)*x*x;else if(t==="T"){x+=BigInt(a);y+=BigInt(b)}else throw Error("bad op");}return [Number(x),Number(y)]}
function keys(ops,p){const f=ops.reduce(step,[X,Y]);let pairs=matrices.map(m=>{let inv=[m[0],m[2],m[1],m[3]],q=mat(m,ops.reduce(step,mat(inv,[X,Y])));let a=[m[0]*p[0]+m[1]*p[1],m[2]*p[0]+m[3]*p[1]];return [encode(q),JSON.stringify([a,encode(q)])]});return {f,exact:encode(f),conj:pairs.map(a=>a[0]).sort()[0],withStart:pairs.map(a=>a[1]).sort()[0]}}
ck(encode([X,Y])===encode([new Map([["1,0",1n]]),new Map([["0,1",1n]])]),"identity");
ck(keys([["R",1],["R",3]],[1,2]).exact===keys([],[1,2]).exact,"inverse rotations");
ck(keys([["H",2],["H",-2]],[1,2]).exact===keys([],[1,2]).exact,"inverse shear");
ck(keys([["H",2]],[1,2]).conj===keys([["V",-2]],[1,2]).conj,"signed coordinate conjugacy");
ck(keys([["H",1],["V",1]],[1,2]).exact!==keys([["V",1],["H",1]],[1,2]).exact,"noncommutation");
const cases=[],strata={},collisionBuckets={exact:new Map(),conj:new Map(),withStart:new Map()};
let sameAtStartDifferentFunction=0,sameFunction=0;
for(const g of groups){
 const k=g.orders.map(o=>keys(o,g.initial));
 if(!g.order_changes_final){if(k[0].exact===k[1].exact)sameFunction++;else sameAtStartDifferentFunction++;}
 for(let i=0;i<2;i++){
  const ops=g.orders[i],a=k[i];ck(eq(evaluate(a.f,g.initial),g.finals[i]),"candidate exact target");
  for(let x of [-2,-1,0,1,2])for(let y of [-2,-1,0,1,2])ck(eq(evaluate(a.f,[x,y]),direct([x,y],ops)),"independent numeric evaluation");
  const noquad=direct(g.initial,ops.filter(o=>!"HV".includes(o[0]))),reversed=direct(g.initial,ops.slice().reverse()),s=[g.family,g.depth,g.order_changes_final].join("/");
  const stat=strata[s]||{cases:0,ignoring_quadratic_correct:0,reversed_correct:0};stat.cases++;stat.ignoring_quadratic_correct+=Number(eq(noquad,g.finals[i]));stat.reversed_correct+=Number(eq(reversed,g.finals[i]));strata[s]=stat;
  for(const field of ["exact","conj","withStart"]){let b=collisionBuckets[field].get(a[field])||[];b.push({group:g.group_id,case:i});collisionBuckets[field].set(a[field],b);}
  cases.push({group:g.group_id,case:i,exact:a.exact,conj:a.conj,withStart:a.withStart});
 }
}
const stats={};
for(let field of ["exact","conj","withStart"]){
 const ids=groups.map(g=>g.group_id),parent=new Map(ids.map(id=>[id,id]));function root(i){while(parent.get(i)!==i)i=parent.get(i);return i}
 const b=[...collisionBuckets[field].values()];let cross=0,crossCases=0;
 for(const v of b){const distinct=[...new Set(v.map(x=>x.group))];if(distinct.length>1){cross++;crossCases+=v.length;for(let i of distinct.slice(1))parent.set(root(i),root(distinct[0]));}}
 const comp=new Map();for(let id of ids){let rr=root(id),g=comp.get(rr)||[];g.push(id);comp.set(rr,g);}
 const components=[...comp.values()].sort((a,b)=>b.length-a.length||a[0].localeCompare(b[0]));
 stats[field]={distinct_functions_or_start_keys:b.length,cross_group_collision_buckets:cross,cases_in_cross_group_buckets:crossCases,components:components.length,largest_component:components[0].length,component_members:components.filter(x=>x.length>1)};
}
return {groups:groups.length,cases:cases.length,assertions:checks,order_invariant_groups:{same_function:sameFunction,same_at_start_but_different_function:sameAtStartDifferentFunction},strata,collision_summary:stats};
};
const raw=fs.readFileSync("groups.json","utf8");
if(crypto.createHash("sha256").update(raw).digest("hex")!=="e6eb2822232a0609891f66adf3a84257fc58122ae43914118dc73fdce279be9e")throw Error("unexpected group source");
console.log(JSON.stringify(audit(JSON.parse(raw)),null,2));
