"""Held-only paired counterpart to #570. Never used for supervised training."""
import argparse, json, hashlib
from pathlib import Path
from collections import defaultdict, Counter
from PIL import Image
import numpy as np
# Reuse the exact #570 functions and source pins. Only the held partition is read here.
base = Path(__file__).resolve().parent.parent / "dual-foreground-photo-history-imagination-v1" / "build.py"
if not base.exists():
    base = Path(__file__).resolve().parent / "base-build.py" # local reproduction with pinned file
if hashlib.sha256(base.read_bytes()).hexdigest()!="9da17d35692f2c4e27789ca642accaeeb30b54530141fb48177fcae9d73f17c5":
    raise ValueError("wrong #570 builder")
import importlib.util
spec=importlib.util.spec_from_file_location("dual_train_builder",base)
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
sha,rows,dump,save,rle,marker,prompt=(getattr(builder,n) for n in ("sha","rows","dump","save","rle","marker","prompt"))
PIN,SOURCE_MANIFEST,PRIOR_SHA,GRID,SIZE,ARMS=(getattr(builder,n) for n in ("PIN","SOURCE_MANIFEST","PRIOR_SHA","GRID","SIZE","ARMS"))
def main(src,prior,out):
    out.mkdir(parents=True,exist_ok=True);(out/"frames").mkdir(exist_ok=True)
    p=(src/"MANIFEST.json").read_bytes(); manifest=json.loads(p)
    if sha(p)!=SOURCE_MANIFEST: raise ValueError("source manifest drift")
    if {f.name:sha(f.read_bytes()) for f in sorted(prior.glob("*.jsonl"))}!=PRIOR_SHA: raise ValueError("missing or changed prior-source manifests")
    def checked(name):
        data=(src/name).read_bytes()
        if sha(data)!=manifest["files"][name]: raise ValueError("source hash drift: "+name)
        return data
    for name in ("sources.jsonl","held/masks.jsonl","held/inputs.jsonl","held/targets.jsonl"):checked(name)
    source= [s for s in rows(src/"sources.jsonl") if s["split"]=="held"]
    history=[r for file in sorted(prior.glob("*.jsonl")) for r in rows(file)]
    # The source's held split remains held. Reject any historical exact source/creator,
    # archive/encoded image, or near-image conflict, even on historical train.
    allprev=history+[r for r in rows(src/"sources.jsonl") if r["split"]!="held"]
    def fingerprints(r):
        rights=r["source_rights"]
        return {key:str(value).casefold().rstrip("/") for key,value in
          {"photo":r["photo_id"],"id":rights["flickr_photo_id"],"creator":rights["creator_profile"],
           "credit":rights["credit_in_open_images"],"archive":r["archive_jpeg_sha256"],
           "flickr":r["flickr_jpeg_sha256"],"image":r["image_sha256"]}.items()}
    priorfp=defaultdict(set)
    for r in allprev:
        for k,v in fingerprints(r).items():priorfp[k].add(v)
    masks=defaultdict(list)
    for r in rows(src/"held/masks.jsonl"): masks[r["photo_id"]].append(r)
    frames=[]; inputs=[]; keys=[]; summaries=[]; refused=Counter(); pairs=0
    for s in sorted(source,key=lambda r:r["photo_id"]):
        world=s["photo_id"]; d=int(s["image_dhash64"],16)
        if any(v in priorfp[k] for k,v in fingerprints(s).items()) or min((d^int(r["image_dhash64"],16)).bit_count() for r in allprev)<10:
            refused["source-overlap"]+=1;continue
        assert s["source_rights"]["license"]=="https://creativecommons.org/licenses/by/2.0/"
        checked(s["image"]); photo=Image.open(src/s["image"]).convert("RGB")
        assert photo.size==tuple(s["size"]) and max(photo.size)<=SIZE
        ox,oy=(SIZE-photo.width)//2,(SIZE-photo.height)//2
        clean=Image.new("RGB",(SIZE,SIZE),(127,127,127));clean.paste(photo,(ox,oy))
        opts=sorted(masks[world],key=lambda m:m["target_id"]);assert len(opts)==2
        M=[]; full=[]; points=[]; ious=[]
        for m in opts:
            checked(m["mask"]);orig=Image.open(src/m["mask"]).convert("L")
            assert orig.size==photo.size and set(orig.get_flattened_data())<={0,255}
            padded=Image.new("L",(SIZE,SIZE));padded.paste(orig,(ox,oy))
            point=tuple(round(q*(side-1)/1000)+off for q,side,off in zip(m["point"],photo.size,(ox,oy),strict=True))
            compact=padded.resize((GRID,GRID),Image.Resampling.BOX).point(lambda x:255 if x>=128 else 0)
            restored=np.asarray(compact.resize((SIZE,SIZE),Image.Resampling.NEAREST))>0
            bit=np.asarray(padded)>0
            iou=np.count_nonzero(bit&restored)/np.count_nonzero(bit|restored)
            full.append(bit);M.append(np.asarray(compact)>0);points.append(point);ious.append(iou)
        if min(ious)<.72 or any(not full[i][y,x] or full[1-i][y,x] or not M[i][y//7,x//7] or M[1-i][y//7,x//7] for i,(x,y) in enumerate(points)):
            refused["codec-or-anchor"]+=1;continue
        # Both transform orders must differ; the two masks must be distinct after each.
        outputs=[[np.rot90(np.fliplr(a),-1),np.fliplr(np.rot90(a,-1)),np.fliplr(a)] for a in M]
        if any(np.array_equal(a[0],a[1]) for a in outputs) or any(np.array_equal(outputs[0][j],outputs[1][j]) for j in range(3)):
            refused["degenerate-transform"]+=1;continue
        def reg(im,role,opt=None):
            ident=sha(im.tobytes());f=out/"frames"/(ident+".png");im.save(f)
            frames.append({"id":ident,"photo_id":world,"role":role,"option":opt,"png_sha256":sha(f.read_bytes())})
            return ident
        cleanid=reg(clean,"clean")
        marks=[reg(marker(clean,p),"marker",i) for i,p in enumerate(points)]
        summaries.append({"world":world,"source_image":s["image"],"source_sha256":s["image_sha256"],"points":points,"target_ids":[m["target_id"] for m in opts],"codec_iou":ious,"original_masks":[rle(a) for a in M],"family":s["family"],"source_rights":s["source_rights"]})
        for lang in ("en","uk"):
          for ordinal in range(2):
            for arm,name in enumerate(ARMS):
              pair=f"{world}/{lang}/{ordinal+1}/{name}";pairs+=1
              for order in range(2):
                selected=order^ordinal; seq=[marks[order],marks[1-order],cleanid]
                ident="dual-held-"+sha(f"{pair}/{order}".encode())[:24]
                inputs.append({"id":ident,"frames":seq,"question":prompt(lang,ordinal,arm)})
                keys.append({"id":ident,"world":world,"pair":pair,"language":lang,"requested_ordinal":ordinal+1,"variant":name,"target_id":opts[selected]["target_id"],"answer":{"status":"outlined","runs":rle(outputs[selected][arm])}})
    assert len(set(x["id"] for x in frames))==len(frames) and len(inputs)==24*len(summaries)
    if len(summaries)!=14:
        raise ValueError("held world exclusion: "+str(dict(refused)))
    worlds=sorted(s["world"] for s in summaries)
    clean={f["photo_id"]:f["id"] for f in frames if f["role"]=="clean"}
    key_by_id={k["id"]:k for k in keys}
    groups=defaultdict(list)
    for k in keys:groups[k["pair"]].append(k["id"])
    long=[]; controls=[]
    for row in inputs:
        k=key_by_id[row["id"]];w=k["world"];i=worlds.index(w)
        first,second,last=row["frames"]
        distractors=[clean[worlds[(i+j)%len(worlds)]] for j in range(1,9)]
        assert len(set(distractors))==8 and last not in distractors
        long.append({**row,"frames":[first,second,*distractors,last]})
        donor=next(x for x in groups[k["pair"]] if x!=row["id"])
        controls.append({"id":row["id"],"donor_id":donor,"no_history_frames":[last,last,last],
                         "first_marker_only_frames":[first,last,last],"second_marker_only_frames":[last,second,last],
                         "gap8_no_history_frames":[last,last,*distractors,last],
                         "gap8_first_marker_only_frames":[first,last,*distractors,last],
                         "gap8_second_marker_only_frames":[last,second,*distractors,last]})
    data={name:save(out/name,value) for name,value in (("held-inputs.jsonl.gz",inputs),("held-key.jsonl.gz",keys),
      ("held-gap8-inputs.jsonl.gz",long),("held-controls.jsonl.gz",controls),
      ("frames.jsonl.gz",frames),("source-audit.jsonl.gz",summaries))}
    manifest={"id":"dual-foreground-photo-history-imagination-held-v1","source_revision":PIN,"source_manifest_sha256":sha(p),"prior_sources":{f.name:sha(f.read_bytes()) for f in sorted(prior.glob("*.jsonl"))},"grid":GRID,"frame_identity":"sha256 of decoded 448x448 RGB bytes","split":"held-only","files":data,"worlds":len(summaries),"source_worlds":len(source),"excluded":dict(refused),"pairs":pairs,"rows":len(inputs),"codec_iou_mean":float(np.mean([x for s in summaries for x in s["codec_iou"]])),"codec_iou_min":min(x for s in summaries for x in s["codec_iou"])}
    (out/"MANIFEST.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(json.dumps(manifest,indent=2))
if __name__=="__main__":
    a=argparse.ArgumentParser()
    for k in ("src","prior","out"):a.add_argument(k,type=Path)
    q=a.parse_args();main(q.src,q.prior,q.out)
