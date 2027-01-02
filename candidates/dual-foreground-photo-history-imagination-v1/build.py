"""Train-only two-foreground photo history/imagination derivative of Lab_Train #467."""
import argparse, hashlib, json, gzip
from pathlib import Path
from collections import defaultdict, Counter
from PIL import Image, ImageDraw
import numpy as np

PIN="934943c705f48eda573c00b12cb4cb4b10bc3d60"
SOURCE_MANIFEST='1062f60809fa0e5e9c9bb1264599cde3f5e747bc00638c91e336f497e6d51b25'
PRIOR_SHA={'501.jsonl': '268b0abcb790fb756e0546fa24aeee09dcb44817b49cb43cecd805ab3efbd6c8', '513.jsonl': 'f1bcce1f05c5aaaa2d875806385c1dcb5a55387e4bd68f5a0417a3a4daf5481f', '521.jsonl': 'a36a244032077ea2e62609aac410bf551473e71b637d063dd38ad600d5d0f7aa', '534.jsonl': '114f33acda81b9f89fcb710fcd5b3e0f9584b60b4c12f4ebf4aaa2e395ae6ccc', '566.jsonl': '160de50dcd8e09c3b23ba54522a5ea565ff287be43db767e96b1e6574a9d9a0e'}
GRID=64
SIZE=448
ARMS=("mirror-then-rotate","rotate-then-mirror","undo-last-rotation")
def sha(b): return hashlib.sha256(b).hexdigest()
def rows(p): return [json.loads(s) for s in p.read_text().splitlines()]
def dump(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def save(p,entries):
    raw=("".join(dump(x)+"\n" for x in entries)).encode()
    p.write_bytes(gzip.compress(raw,mtime=0))
    return {"rows":len(entries),"sha256":sha(p.read_bytes())}
def rle(m):
    flat=m.ravel().astype(np.uint8)
    cuts=np.flatnonzero(flat[1:]!=flat[:-1])+1
    out=np.diff(np.r_[0,cuts,len(flat)]).tolist()
    return ([0]+out) if flat[0] else out
def marker(im, p):
    im=im.copy();draw=ImageDraw.Draw(im);x,y=p
    for d,col in ((8,"black"),(6,"white"),(4,"#ff00ce")):
        draw.rectangle((x-d,y-d,x+d,y+d),outline=col,width=2)
    return im
def prompt(lang,ordinal,arm):
    if lang=="en":
        return ("Select the object indicated by the ring in the "+("first" if ordinal==0 else "second")+
           " marked photo. Retain that selection. Imagine a copy of the final photo on a 64×64 square grid. "+
           ("Mirror the copy left-to-right, then rotate it 90° clockwise. " if arm==0 else
            "Rotate the copy 90° clockwise, then mirror it left-to-right. " if arm==1 else
            "Mirror the copy left-to-right, rotate it 90° clockwise, then undo only that rotation. ")+
           "Outline the same object in the final imagined state. Return JSON with status outlined and runs for a 64×64 row-major mask, alternating background and object, beginning with background. If the ring indicates background, return status target_absent.")
    return ("Виберіть об’єкт, на який вказує кільце на "+("першому" if ordinal==0 else "другому")+
           " позначеному фото. Збережіть цей вибір. Уявіть копію фінального фото на квадратній сітці 64×64. "+
           ("Віддзеркальте копію зліва направо, а потім поверніть на 90° за годинниковою стрілкою. " if arm==0 else
            "Поверніть копію на 90° за годинниковою стрілкою, а потім віддзеркальте зліва направо. " if arm==1 else
            "Віддзеркальте копію зліва направо, поверніть на 90° за годинниковою стрілкою, потім скасуйте лише поворот. ")+
           "Обведіть той самий об’єкт у кінцевому уявному стані. Поверніть JSON зі статусом outlined і runs для маски 64×64 по рядках, чергуючи тло й об’єкт, починаючи з тла. Якщо кільце вказує на тло, поверніть статус target_absent.")
def main(src,prior,out):
    out.mkdir(parents=True,exist_ok=True);(out/"frames").mkdir(exist_ok=True)
    p=(src/"MANIFEST.json").read_bytes(); manifest=json.loads(p)
    if sha(p)!=SOURCE_MANIFEST: raise ValueError("source manifest drift")
    if {f.name:sha(f.read_bytes()) for f in sorted(prior.glob("*.jsonl"))}!=PRIOR_SHA: raise ValueError("missing or changed prior-source manifests")
    def checked(name):
        data=(src/name).read_bytes()
        if sha(data)!=manifest["files"][name]: raise ValueError("source hash drift: "+name)
        return data
    for name in ("sources.jsonl","train/masks.jsonl","train/inputs.jsonl","train/targets.jsonl"):checked(name)
    source= [s for s in rows(src/"sources.jsonl") if s["split"]=="train"]
    history=[r for file in sorted(prior.glob("*.jsonl")) for r in rows(file)]
    # The source's held split remains held. Reject any historical exact source/creator,
    # archive/encoded image, or near-image conflict, even on historical train.
    allprev=history+[r for r in rows(src/"sources.jsonl") if r["split"]!="train"]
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
    for r in rows(src/"train/masks.jsonl"): masks[r["photo_id"]].append(r)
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
                ident="dual-"+sha(f"{pair}/{order}".encode())[:24]
                inputs.append({"id":ident,"frames":seq,"question":prompt(lang,ordinal,arm)})
                keys.append({"id":ident,"world":world,"pair":pair,"language":lang,"requested_ordinal":ordinal+1,"variant":name,"target_id":opts[selected]["target_id"],"answer":{"status":"outlined","runs":rle(outputs[selected][arm])}})
    assert len(set(x["id"] for x in frames))==len(frames) and len(inputs)==24*len(summaries)
    data={name:save(out/name,value) for name,value in (("train-inputs.jsonl.gz",inputs),("train-key.jsonl.gz",keys),("frames.jsonl.gz",frames),("source-audit.jsonl.gz",summaries))}
    manifest={"id":"dual-foreground-photo-history-imagination-v1","source_revision":PIN,"source_manifest_sha256":sha(p),"prior_sources":{f.name:sha(f.read_bytes()) for f in sorted(prior.glob("*.jsonl"))},"grid":GRID,"frame_identity":"sha256 of decoded 448x448 RGB bytes","split":"train-only","files":data,"worlds":len(summaries),"source_worlds":len(source),"excluded":dict(refused),"pairs":pairs,"rows":len(inputs),"codec_iou_mean":float(np.mean([x for s in summaries for x in s["codec_iou"]])),"codec_iou_min":min(x for s in summaries for x in s["codec_iou"])}
    (out/"MANIFEST.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(json.dumps(manifest,indent=2))
if __name__=="__main__":
    a=argparse.ArgumentParser()
    for k in ("src","prior","out"):a.add_argument(k,type=Path)
    q=a.parse_args();main(q.src,q.prior,q.out)
