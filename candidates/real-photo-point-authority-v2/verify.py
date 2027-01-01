"""Verify split, raw and compact masks, anchor separation and local edit integrity."""
import argparse
from collections import Counter, defaultdict
import csv
import io
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from PIL import Image

from acquire import author, lines
from build import digest, estimate_hash, image_bytes, outline
from pack import GRID, MIN_IOU, PROMPTS, checked, pixel


def read_mask(path,sha,size):
    raw=path.read_bytes()
    checked(digest(raw)==sha,"mask digest")
    mask=Image.open(io.BytesIO(raw))
    checked(mask.mode=="L" and mask.size==size and set(np.unique(np.asarray(mask)))=={0,255},
            "malformed binary mask")
    return mask,np.asarray(mask)==255


def restore(small,w,h):
    # Pillow NEAREST specifies the restoration used for the release receipt.
    source=Image.fromarray(small.astype(np.uint8)*255)
    return np.asarray(source.resize((w,h),Image.Resampling.NEAREST))==255


def raw_metrics(mask,p):
    w,h=mask.size
    orig=np.asarray(mask)==255
    result={}
    for n in (24,32,48):
        grid=np.asarray(mask.resize((n,n),Image.Resampling.BOX))>=128
        restored=restore(grid,w,h)
        x,y=pixel(p,mask.size)
        result[n]=(float(np.logical_and(orig,restored).sum()/np.logical_or(orig,restored).sum()),
                   bool(restored[y,x]))
    return result


def validate(args):
    root=args.release
    frozen=json.loads((root/"MANIFEST.json").read_text())
    for p,h in frozen["files"].items():
        checked(digest((root/p).read_bytes())==h,f"wrong package checksum {p}")
    for p,h in frozen["upstream"].items():
        checked(digest((args.upstream/p).read_bytes())==h,f"wrong upstream checksum {p}")
    rights={x["id"]:x for x in lines(root/"selection.jsonl")}
    prior=lines(args.prior1)+lines(args.prior2)
    source_ids={p["photo_id"] for p in prior}
    credits={p["source_rights"]["credit_in_open_images"].casefold() for p in prior}
    creators={author(p["source_rights"]["creator_profile"]) for p in prior}
    old_hashes=[int(r["image_dhash64"],16) for r in prior]+[
        estimate_hash(Image.open(p)) for p in args.usfws.glob("*.jpg")]
    original_hashes={r["archive_jpeg_sha256"] for r in prior}
    bucket=set()
    rows=lines(root/"sources.jsonl")
    checked(set(rights)=={r["photo_id"] for r in rows},"selection/source mismatch")
    photos={}
    sha_set=set()
    c=Counter()
    signatures=[]
    meta={r["MaskPath"]:r for r in csv.DictReader((args.upstream/"seg.csv").open())}
    human={(r["ImageID"],r["LabelName"]) for r in csv.DictReader((args.upstream/"labels.csv").open())
           if r["Source"]=="verification" and r["Confidence"]=="1"}
    for row in rows:
        i,split,family=row["photo_id"],row["split"],row["family"]
        r=row["source_rights"]
        username=author(r["creator_profile"])
        name=r["credit_in_open_images"].casefold()
        checked(i not in source_ids and name not in credits and username not in creators
                and row["author_bucket"] not in bucket and row["archive_jpeg_sha256"] not in original_hashes
                and row["image_sha256"] not in sha_set,"reused original photo or creator")
        source_ids.add(i)
        credits.add(name)
        creators.add(username)
        bucket.add(row["author_bucket"])
        original_hashes.add(row["archive_jpeg_sha256"])
        sha_set.add(row["image_sha256"])
        checked(r["license"]=="https://creativecommons.org/licenses/by/2.0/"
                and rights[i]["proof"]==r and rights[i]["split"]==split
                and row["flickr_mirror_dhash_distance"]<=5,"unverified Flickr identity")
        raw=(root/row["image"]).read_bytes()
        img=Image.open(io.BytesIO(raw))
        checked(digest(raw)==row["image_sha256"] and img.mode=="RGB" and list(img.size)==row["size"],"photo shape or digest")
        signature=estimate_hash(img)
        checked(signature==int(row["image_dhash64"],16),"image dHash mismatch")
        signatures.append(signature)
        photos[i]=row,img
        c[f"{split}/photos"]+=1
        c[f"{split}/{family}/photos"]+=1
        c[f"{split}/nearby"]+=int(row["nearby_pair"])
    new_min=min((a^b).bit_count() for a,b in combinations(signatures,2))
    old_min=min((a^b).bit_count() for a in signatures for b in old_hashes)
    checked(new_min>=10 and old_min>=10,"near duplicate")
    comparisons=defaultdict(list)
    for split in ("train","held"):
        keys=lines(root/split/"targets.jsonl")
        inputs=lines(root/split/"inputs.jsonl")
        source_masks=lines(root/split/"masks.jsonl")
        checked(len(inputs)==len(keys)==len({r["id"] for r in keys}),"row/key cardinality")
        labels,region={},defaultdict(list)
        for t in source_masks:
            i=t["photo_id"]
            source,im=photos[i]
            m=t["upstream"]
            checked(meta[m["MaskPath"]]==m and (i,m["LabelName"]) in human and m["ImageID"]==i,
                    "unverified upstream annotation")
            mask,arr=read_mask(root/t["mask"],t["mask_sha256"],im.size)
            m24_32_48=raw_metrics(mask,t["point"])
            for grid,quality in m24_32_48.items():
                comparisons[split,grid].append(quality)
            original=np.asarray(im)
            edited=image_bytes(outline(im,mask))
            checked(digest(edited)==t["reference_edit_sha256"],"edit checksum mismatch")
            output=np.asarray(Image.open(io.BytesIO(edited)))
            padded=np.pad(arr,2,constant_values=False)
            h,w=arr.shape
            inner=np.ones_like(arr)
            for y in range(5):
                for x in range(5):
                    inner &= padded[y:y+h,x:x+w]
            stroke=arr & ~inner
            checked(np.array_equal(output[~stroke],original[~stroke]) and (output[stroke]==[255,40,183]).all(),
                    "change to protected pixels or missing outline")
            c["protected_pixels_verified"]+=int((~stroke).sum())
            labels[t["target_id"]]=(t,arr,mask)
            region[i].append(t["target_id"])
        seen=defaultdict(list)
        for a,k in zip(inputs,keys,strict=True):
            i=k["photo_id"]
            source,im=photos[i]
            pt=a["anchor"]
            checked(a["id"]==k["id"] and a["image"]==source["image"] and source["split"]==split
                    and set(a)=={"id","image","anchor","prompt"} and a["prompt"]==PROMPTS[k["language"]],
                    "model inputs leak source/target or prompt varies within point bank")
            checked(all(isinstance(x,int) and 0<=x<=1000 for x in pt),"invalid normalized anchor")
            x,y=pixel(pt,im.size)
            seen[k["pair_group"]].append((i,tuple(pt),k["target_id"]))
            if k["target_id"] is not None:
                t,arr,mask=labels[k["target_id"]]
                runs=k["answer"]["runs"]
                checked(runs and all(isinstance(n,int) and n>0 for n in runs[1:])
                        and runs[0]>=0 and sum(runs)==GRID*GRID,"bad RLE")
                grid=np.repeat(np.arange(len(runs),dtype=np.int32)%2,runs).reshape((GRID,GRID)).astype(bool)
                expected=np.asarray(mask.resize((GRID,GRID),Image.Resampling.BOX))>=128
                checked(np.array_equal(grid,expected),"answer is not a plain full-frame mask quantization")
                up=restore(grid,*im.size)
                iou=float(np.logical_and(up,arr).sum()/np.logical_or(up,arr).sum())
                checked(t["photo_id"]==i and t["point"]==pt and arr[y,x] and up[y,x]
                        and abs(iou-t["codec_iou"])<1e-9 and iou>=MIN_IOU,"unsafe encoded target")
                for other in region[i]:
                    if other!=k["target_id"]:
                        _,alt,alt_mask=labels[other]
                        alt_grid=np.asarray(alt_mask.resize((GRID,GRID),Image.Resampling.BOX))>=128
                        checked(not alt[y,x] and not restore(alt_grid,*im.size)[y,x],"point hits the wrong instance")
                c[f"{split}/positive_rows"]+=1
            else:
                checked(k["answer"]=={"status":"target_absent"} and source["background_review"]["surface"]
                        and [x,y]==source["background_review"]["pixel"],"unreviewed background")
                checked(all(not labels[j][1][y-8:y+9,x-8:x+9].any() for j in region[i]), "foreground on background point")
                c[f"{split}/background_rows"]+=1
        for rows in seen.values():
            checked(len({i for i,_,_ in rows})==1 and len({p for _,p,_ in rows})==len(rows)
                    and len({t for _,_,t in rows if t is not None})==2,"missing same-text point contrast")
            c[f"{split}/positive_pair_language_groups"]+=1
        c[f"{split}/rows"]=len(inputs)
    quality={f"{k}/{g}":{"masks":len(v),"mean_iou":sum(q for q,_ in v)/len(v),"min_iou":min(q for q,_ in v),
                        "anchor_hits":sum(hit for _,hit in v)} for (k,g),v in comparisons.items()}
    return dict(c,codec=quality,min_dhash_between_new=new_min,min_dhash_to_pilots=old_min)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("release","upstream","prior1","prior2","usfws"):
        p.add_argument(n,type=Path)
    print(json.dumps(validate(p.parse_args()),indent=2,sort_keys=True))
