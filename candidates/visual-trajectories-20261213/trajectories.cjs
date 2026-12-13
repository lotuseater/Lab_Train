function trajectoryKit(){
  "use strict";
  const W=32, T=18, cells=["clear","crowd","edge","stripe","tiny"];
  function check(ok, why){ if(!ok) throw Error(why); }
  function random(seed){
    let x=seed>>>0;
    return n=>{
      x=(x+0x6d2b79f5)>>>0;
      let a=Math.imul(x^(x>>>15),1|x);
      a^=a+Math.imul(a^(a>>>7),61|a);
      return Math.floor((((a^(a>>>14))>>>0)/4294967296)*n);
    };
  }
  function encode(map){
    const runs=[];
    for(let i=0;i<map.length;){
      let j=i+1;
      while(j<map.length && map[j]===map[i] && j-i<255) j++;
      runs.push(j-i,map[i]);
      i=j;
    }
    return Uint8Array.prototype.toBase64 ? Uint8Array.from(runs).toBase64() : Buffer.from(runs).toString('base64');
  }
  function unpack(blob,n){
    const runs=Uint8Array.fromBase64 ? Uint8Array.fromBase64(blob) : Buffer.from(blob,'base64'), out=new Uint8Array(W*W*T);
    let at=0;
    for(let i=0;i<runs.length;i+=2){
      const len=runs[i], id=runs[i+1];
      check(len>0 && (id<=n || id===255) && at+len<=out.length,"invalid run");
      out.fill(id,at,at+len);
      at+=len;
    }
    check(at===out.length && encode(out)===blob,"bad encoding");
    return out;
  }
  function timing(bits){
    const spans=[];
    for(let i=0;i<bits.length;i++){
      if(!bits[i]) continue;
      const start=i;
      while(i+1<bits.length && bits[i+1]) i++;
      spans.push([start,i+1]);
    }
    if(spans.length!==2) return null;
    const [[a,b],[c,d]]=spans;
    return [b-a,c-b,d-c];
  }
  function targets(map,classes){
    const counts=[], disks=[];
    for(let t=0;t<T;t++){
      const seen=new Set(map.subarray(t*W*W,(t+1)*W*W));
      seen.delete(0); seen.delete(255);
      counts.push(seen.size);
      disks.push([...seen].filter(id=>classes[id-1]==="D").length);
    }
    return {counts,disks,timing:timing(disks)};
  }
  // All input colors are shared across classes. Occluders use the same gray
  // background texture as empty pixels. Never pass instance bytes to a sensor.
  function rgb(map,phase){
    const out=new Uint8Array(3*map.length);
    for(let i=0;i<map.length;i++){
      const x=i%W, y=Math.floor(i/W)%W, t=Math.floor(i/(W*W));
      const gray=32+(x*11+y*5+phase+7*t)%98;
      const fg=map[i]!==0 && map[i]!==255;
      out[3*i]=fg?221:gray;
      out[3*i+1]=fg?52:gray;
      out[3*i+2]=fg?78:gray;
    }
    return out;
  }
  function decode(row,clip){
    check(/^[DP]{2,4}$/.test(clip.classes),"invalid classes");
    const map=unpack(clip.rle,clip.classes.length);
    const target=targets(map,clip.classes);
    check(JSON.stringify(target)===JSON.stringify(clip.target),"target mismatch");
    return {frames:rgb(map,row.phase),map,target};
  }
  function scene(seed,cell,shift=false){
    const rng=random(seed), small=cell==="tiny";
    check(cells.includes(cell),"unknown cell");
    const phase=rng(98), low=2+rng(2), high=4+rng(2);
    // Both schedules occupy the same number of frames but differ in duration and gap.
    const lead=1+rng(2), gap=shift?5:2+rng(3);
    const schedules=[[lead,low,gap,high],[lead+1,high,gap+1,low]];
    const n=cell==="clear"?2:3+rng(2);
    const slots=[[8,8],[23,22],[23,8],[8,22]];
    for(let i=slots.length-1;i;i--){
      const j=rng(i+1);
      [slots[i],slots[j]]=[slots[j],slots[i]];
    }
    const ids=Array.from({length:n},(_,i)=>i+1);
    for(let i=n-1;i;i--){
      const j=rng(i+1);
      [ids[i],ids[j]]=[ids[j],ids[i]];
    }
    const actors=ids.map((id,i)=>({id,xy:slots[i],offset:rng(16),spin:rng(4),
      radius:small?8+rng(5):14+rng(6),vx:rng(2)?1:-1,vy:rng(2)?1:-1}));
    const tri=t=>Math.abs((t%16)-8)-4;
    const clips=[];
    for(const disk of [0,1]){
      const map=new Uint8Array(W*W*T), classes=Array(n).fill("P");
      classes[ids[disk]-1]="D";
      // A second disk can share the primary object's visible interval.
      if(n===4 && seed%2===0) classes[ids[3]-1]="D";
      let overlap=0, hidden=0;
      for(let t=0;t<T;t++){
        const live=schedules.map(([l,a,g,b])=>(t>=l&&t<l+a)||(t>=l+a+g&&t<l+a+g+b));
        for(let i=0;i<n;i++){
          const a=actors[i], isDisk=classes[a.id-1]==="D";
          if(i<2?!live[i]:isDisk?!(live[0]&&live[1]):(t+a.offset)%7===0) continue;
          let cx=4*a.xy[0]+a.vx*tri(t+a.offset)*3;
          let cy=4*a.xy[1]+a.vy*tri(t+(shift?2*t:0)+a.offset+4)*2;
          if(shift) cx+=a.vy*tri(2*t+a.offset);
          if(cell==="crowd" && i===2){
            cx=4*actors[0].xy[0]+4*(t-8);
            cy=4*actors[0].xy[1]+6;
          }
          if(cell==="edge" && i<2) cx=(a.xy[0]<16?1:123)+a.vx*tri(t+a.offset);
          const r=a.radius;
          const [u,v]=(shift?[[4,-3],[3,-4],[-4,3],[-3,4]]:[[5,0],[4,3],[3,4],[0,5]])[(a.spin+Math.floor(t/(shift?2:4)))%4];
          for(let y=0;y<W;y++) for(let x=0;x<W;x++){
            const dx=4*x-cx,dy=4*y-cy;
            if(Math.abs(dx)>2*r || Math.abs(dy)>2*r) continue;
            const m=Math.abs(u*dx+v*dy),p=Math.abs(u*dy-v*dx);
            if(isDisk?dx*dx+dy*dy<=r*r:Math.max(m,p)<=5*r && Math.min(m,p)*2<=5*r){
              const k=(t*W+y)*W+x;
              if(map[k]) overlap++;
              map[k]=a.id;
            }
          }
        }
        if(cell==="stripe"){
          const x0=4+(t*2+phase)%23;
          for(let y=0;y<W;y++) for(let x=x0;x<x0+3;x++){
            const k=(t*W+y)*W+x;
            if(map[k]) hidden++;
            map[k]=255;
          }
        }
      }
      clips.push({classes:classes.join(""),rle:encode(map),target:targets(map,classes),overlap,hidden});
    }
    if(rng(2)) clips.reverse();
    return {group:seed,cell,phase,clips};
  }
  function panel(base,size,shift=false){
    return cells.flatMap((cell,j)=>Array.from({length:size},(_,i)=>scene(base+1000*j+i,cell,shift)));
  }
  return {W,T,cells,encode,unpack,timing,targets,rgb,decode,scene,panel,check};
}
module.exports=trajectoryKit();
