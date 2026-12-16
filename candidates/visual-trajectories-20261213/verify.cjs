"use strict";
const k=require("./trajectories.cjs");
const read=name=>require("node:fs").readFileSync(require("node:path").join(__dirname,name),"utf8");
const sha=s=>require("node:crypto").createHash("sha256").update(s).digest("hex");
function verifyCandidate(k,read,sha){
  const {check,W,T,cells}=k, manifest=JSON.parse(read("manifest.json"));
  const ids=new Set(),clipsSeen=new Set(),rows=[];
  check(manifest.schema==="visual-trajectories-v1" && manifest.status==="train_candidate","wrong manifest");
  check(sha(read("trajectories.cjs"))===manifest.generator,"changed generator");
  for(const [j,cell] of cells.entries()){
    const filename=cell+".json", raw=read(filename);
    check(sha(raw)===manifest.files[filename],"changed payload");
    const records=JSON.parse(raw);
    check(records.length===12,"bad shard size");
    for(const [i,row] of records.entries()){
      const seed=21510000+1000*j+i;
      check(!ids.has(seed) && JSON.stringify(row)===JSON.stringify(k.scene(seed,cell)),"changed scene");
      ids.add(seed);
      const [a,b]=row.clips;
      check(a.target.counts.join()===b.target.counts.join(),"count shortcut");
      check(a.target.timing.join()!==b.target.timing.join(),"equal paired target");
      for(const clip of row.clips){
        const {frames,map,target}=k.decode(row,clip);
        const fingerprint=sha(frames.toHex?frames.toHex():Buffer.from(frames).toString("hex"));
        check(!clipsSeen.has(fingerprint),"duplicate RGB");
        clipsSeen.add(fingerprint);
        const runs=[];
        let previous=false;
        for(let t=0;t<T;t++){
          let active=false;
          const seen=new Set();
          for(let i=t*W*W;i<(t+1)*W*W;i++){
            const id=map[i], fg=id!==0 && id!==255;
            check((frames[3*i]!==frames[3*i+1])===fg,"RGB mask disagreement");
            if(fg){
              seen.add(id);
              if(clip.classes[id-1]==="D") active=true;
            }
          }
          check(seen.size===target.counts[t],"bad count");
          if(active!==previous) runs.push(t);
          previous=active;
        }
        if(previous) runs.push(T);
        const [l,r,u,v]=runs;
        check(runs.length===4 && [r-l,u-r,v-u].join()===target.timing.join(),"bad timing");
      }
      rows.push(row);
    }
  }
  check(ids.size===60 && clipsSeen.size===120,"bad cardinality");
  return rows;
}
function checkFailures(k,verify,read,sha){
  function rejects(action){
    let refused=false;
    try{action();}catch{refused=true;}
    k.check(refused,"missing rejection");
  }
  rejects(()=>verify(k,n=>read(n)+(n==="clear.json"?" ":""),sha));
  rejects(()=>verify(k,n=>read(n)+(n==="trajectories.cjs"?" ":""),sha));
  rejects(()=>k.unpack("AQ==",2));
  rejects(()=>k.unpack("AQo=",2));
  const row=k.scene(21510000,"clear"),clip=row.clips[0];
  rejects(()=>k.decode(row,{...clip,classes:"X"}));
  rejects(()=>k.decode(row,{...clip,target:{...clip.target,timing:[0,0,0]}}));
  k.check(k.timing([1,1,1])===null,"touching runs");
  k.check(k.timing([1,0,0,1,1]).join()==="1,2,2","run edges");
}
function load(){return verifyCandidate(k,read,sha);}
if(require.main===module){
  const rows=load();
  checkFailures(k,verifyCandidate,read,sha);
  console.log(rows.length,"pairs verified");
}
module.exports=load;
