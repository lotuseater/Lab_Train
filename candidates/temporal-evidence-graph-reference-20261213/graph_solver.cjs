"use strict";
/**
 * Read-only, exact graph reference for public temporal evidence predicates.
 *
 * SAME/DIFFERENT links constrain binary first-flash colors by XOR, not
 * probabilities. Under consistent evidence the connected components are
 * independent free/fixed bits. We therefore do NOT enumerate 2^N histories.
 * Complexity O((intervals + relations) * inverse-Ackermann(intervals)).
 *
 * This is a diagnostic oracle for *synthetic* facts, not a calibrated sensor
 * model, multimodal encoder, training pipeline, or license to alter v2 data.
 */
const CLASSES = Object.freeze({
  first_color:["blue","red"], parity:["even","odd"],
  endpoints:["different","same"], majority:["no","yes"]
});
function check(cond, name) {if (!cond) throw new Error(name);}
function infer(s) {
  check(s && typeof s==="object" && !Array.isArray(s), "INVALID_INPUT");
  const n=s.pairs,task=s.task;
  check(Number.isInteger(n) && n>=1 && n<=100000, "INTERVALS_OUT_OF_RANGE");
  check(Object.prototype.hasOwnProperty.call(CLASSES,task), "UNKNOWN_TASK");
  check(Array.isArray(s.observed) && s.observed.length===n, "INVALID_OBSERVATIONS");
  check(Array.isArray(s.relations) && s.relations.length<=300000, "RELATION_LIMIT");
  if (task==="first_color")check(Number.isInteger(s.query_index)&&s.query_index>=0&&s.query_index<n,"INVALID_QUERY");
  else check(s.query_index===null || s.query_index===undefined,"UNUSED_QUERY");
  const parent=new Int32Array(n),size=new Int32Array(n),xorToParent=new Uint8Array(n);
  for(let i=0;i<n;i++){parent[i]=i;size[i]=1;}
  function find(x){
    let r=x,p=0;while(parent[r]!==r){p ^= xorToParent[r];r=parent[r];}
    let node=x,remaining=p;
    while(parent[node]!==node){
      const next=parent[node],edge=xorToParent[node];
      parent[node]=r;xorToParent[node]=remaining;
      remaining ^= edge;node=next;
    }
    return [r,p];
  }
  for(const link of s.relations){
    check(Array.isArray(link)&&link.length===3, "MALFORMED_RELATION");
    const [i,j,equal]=link;
    check(Number.isInteger(i)&&Number.isInteger(j)&&i>=0&&j>=0&&i<j&&j<n&&
          typeof equal==="boolean", "MALFORMED_RELATION");
    const [ri,pi]=find(i),[rj,pj]=find(j),flip=pi^pj^(equal?0:1);
    if(ri===rj){check(flip===0,"CONTRADICTORY_RELATIONS");continue;}
    if(size[ri]<size[rj]){parent[ri]=rj;xorToParent[ri]=flip;size[rj]+=size[ri];}
    else{parent[rj]=ri;xorToParent[rj]=flip;size[ri]+=size[rj];}
  }
  const anchored=new Int8Array(n).fill(-1);
  const componentSizes=new Int32Array(n),onesWhenZero=new Int32Array(n);
  const finalRoots=new Int32Array(n),finalOffsets=new Uint8Array(n);
  let offsetParity=0;
  for(let i=0;i<n;i++){
    const v=s.observed[i];
    check(v===null||v===0||v===1,"INVALID_OBSERVATION_VALUE");
    const [root,offset]=find(i);
    finalRoots[i]=root;finalOffsets[i]=offset;
    componentSizes[root]++;onesWhenZero[root]+=offset;offsetParity ^= offset;
    if(v!==null){
      const rootValue=v^offset;
      if(anchored[root]===-1)anchored[root]=rootValue;
      else check(anchored[root]===rootValue,"CONTRADICTORY_OBSERVATIONS");
    }
  }
  let components=0,free=0,redMin=0,redMax=0,knownParity=offsetParity,parityVariable=false;
  for(let i=0;i<n;i++)if(componentSizes[i]){
    components++;
    const len=componentSizes[i],off=onesWhenZero[i];
    if(anchored[i]===-1){
      free++;redMin+=Math.min(off,len-off);redMax+=Math.max(off,len-off);
      if(len%2)parityVariable=true;
    }else{
      const reds=anchored[i]===0?off:len-off;
      redMin+=reds;redMax+=reds;
      if(len%2)knownParity ^= anchored[i];
    }
  }
  let answer=null;
  if(task==="first_color"){
    const root=finalRoots[s.query_index],offset=finalOffsets[s.query_index];
    answer=anchored[root]===-1?null:((anchored[root]^offset)===1?"red":"blue");
  }else if(task==="parity"){
    answer=parityVariable?null:(knownParity?"odd":"even");
  }else if(task==="endpoints"){
    const r0=finalRoots[0],r1=finalRoots[n-1],delta=finalOffsets[0]^finalOffsets[n-1];
    if(r0===r1)answer=delta?"different":"same";
    else if(anchored[r0]!==-1&&anchored[r1]!==-1)
      answer=(delta^anchored[r0]^anchored[r1])?"different":"same";
  }else if(task==="majority"){
    answer=redMin>n/2?"yes":redMax<=n/2?"no":null;
  }
  const known=answer!==null;
  return {
    answer:known?answer:"unknown",
    distinct_answers:known?[answer]:[...CLASSES[task]].sort(),
    compatible_histories:free<=52?2**free:null,
    compatible_histories_power_of_two:free,
    count_exact_as_number:free<=52,
    red_count_range:[redMin,redMax],
    components,free_components:free
  };
}
if(typeof module!=="undefined")module.exports={infer};
