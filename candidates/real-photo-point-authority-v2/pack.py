"""Build source-disjoint point-authoritative inputs and full-mask targets."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import io
from itertools import combinations
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageChops, ImageFilter, ImageOps

from acquire import FAMILIES, author, lines
from build import digest, estimate_hash, image_bytes, outline, rights, write_image

GRID = 48
MIN_IOU = .72
PROMPTS = {
    "en": "Outline the foreground object at the supplied point. Return JSON with status outlined and runs for a 48 by 48 mask over the entire photo, or status target_absent if the point is on background. Runs alternate background and foreground in row-major order, starting with background.",
    "uk": "Обведіть об’єкт переднього плану у вказаній точці. Поверніть JSON зі status outlined і runs для маски 48 на 48 на всьому фото або status target_absent, якщо точка на тлі. Runs чергують тло й об’єкт по рядках, починаючи з тла.",
}


def checked(test, cause):
    if not test:
        raise ValueError(cause)


def pixel(point,size):
    return tuple(round(coord*(limit-1)/1000) for coord,limit in zip(point,size,strict=True))


def normalize(coords,size):
    return [round(coord*1000/(limit-1)) for coord,limit in zip(coords,size,strict=True)]


def encode(mask,grid):
    compact=mask.resize((grid,grid),Image.Resampling.BOX).point(lambda b:255 if b>=128 else 0)
    restored=compact.resize(mask.size,Image.Resampling.NEAREST)
    runs=[0]
    previous=0
    for value in compact.get_flattened_data():
        if value!=previous:
            runs.append(0)
            previous=value
        runs[-1]+=1
    overlap=ImageChops.darker(mask,restored).histogram()[255]
    union=ImageChops.lighter(mask,restored).histogram()[255]
    return runs,overlap/union,restored


def pick_point(mask,other,restored):
    eligible=np.asarray(mask.filter(ImageFilter.MinFilter(11))) > 0
    eligible[:5,:]=eligible[-5:,:]=eligible[:,:5]=eligible[:,-5:]=False
    eligible &= np.asarray(restored)>0
    eligible &= ~other
    ys,xs=np.nonzero(eligible)
    if not len(xs):
        return None
    cx,cy=xs.mean(),ys.mean()
    idx=int(np.argmin((xs-cx)**2+(ys-cy)**2))
    p=normalize((int(xs[idx]),int(ys[idx])),mask.size)
    return p if eligible[pixel(p,mask.size)[1],pixel(p,mask.size)[0]] else None


def make_masks(entry,archive,frame):
    candidates=[]
    for idx,r in enumerate(entry["masks"]):
        raw=archive.read(r["MaskPath"])
        gray=Image.open(io.BytesIO(raw)).convert("L")
        if abs(gray.width/gray.height-frame.width/frame.height)>.028:
            continue
        mask=gray.point(lambda n:255 if n else 0).resize(frame.size,Image.Resampling.NEAREST)
        arr=np.asarray(mask)>0
        area=int(arr.sum())
        if not .008*arr.size<=area<.70*arr.size:
            continue
        w,h=mask.size
        x0,y0=int(float(r["BoxXMin"])*w),int(float(r["BoxYMin"])*h)
        x1,y1=round(float(r["BoxXMax"])*w),round(float(r["BoxYMax"])*h)
        if arr[max(y0-3,0):y1+3,max(x0-3,0):x1+3].sum()<.96*area:
            continue
        runs,iou,restored=encode(mask,GRID)
        if iou>=MIN_IOU:
            candidates.append((idx,r,raw,mask,arr,runs,iou,restored))
    if entry.get("mask_count", 2) == 1:
        for candidate in sorted(candidates, key=lambda item: item[6], reverse=True):
            point = pick_point(candidate[3], np.zeros_like(candidate[4]), candidate[7])
            if point is not None:
                return False, [(candidate, point)]
        return None
    matches=[]
    for a,b in combinations(candidates,2):
        if np.logical_and(a[4],b[4]).sum()>.04*min(a[4].sum(),b[4].sum()):
            continue
        a_point=pick_point(a[3],b[4],a[7])
        b_point=pick_point(b[3],a[4],b[7])
        if not a_point or not b_point or a[5]==b[5]:
            continue
        if a[7].getpixel(pixel(b_point,frame.size)) or b[7].getpixel(pixel(a_point,frame.size)):
            continue
        near=bool(ImageChops.multiply(a[3].filter(ImageFilter.MaxFilter(25)),b[3]).getbbox())
        matches.append((near,min(a[6],b[6]),a,b,a_point,b_point))
    if not matches:
        return None
    near,_,a,b,x,y = max(matches,key=lambda v:v[:2])
    return near,[(a,x),(b,y)]


def plate(raw):
    return ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")


def write_jsonl(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows))


def pack(args):
    output=args.output
    priors=lines(args.prior1)+lines(args.prior2)
    previous={int(r["image_dhash64"],16) for r in priors}
    previous.update(estimate_hash(Image.open(p)) for p in args.usfws.glob("*.jpg"))
    creators={author(r["source_rights"]["creator_profile"]) for r in priors}
    credits={r["source_rights"]["credit_in_open_images"].casefold() for r in priors}
    buckets=set()
    candidates=[r for r in lines(args.receipt) if r["status"]=="rights_verified"]
    reviewed=json.loads(args.review.read_text())
    counts, refused=Counter(),Counter()
    samples, sources, masks=defaultdict(list),[],defaultdict(list)
    gallery=[]
    with ExitStack() as ctx:
        archives={}
        for entry in candidates:
            i,split,family=entry["id"],entry["split"],entry["family"]
            if i in reviewed["exclude"] or counts[split,family]>=FAMILIES[family][1][split=="held"]:
                continue
            creator=author(entry["proof"]["creator_profile"])
            credit=entry["proof"]["credit_in_open_images"].casefold()
            if creator in creators or credit in credits or entry["bucket"] in buckets:
                refused["author_overlap"]+=1
                continue
            raw=(args.cache/f"{i}.jpg").read_bytes()
            reference=(args.cache/f"{i}.flickr.jpg").read_bytes()
            try:
                photo, flickr=plate(raw),plate(reference)
            except OSError:
                refused["cannot_decode"]+=1
                continue
            checked(rights(entry["source"],(args.cache/f"{i}.html").read_bytes())==entry["proof"],"rights receipt drift")
            rights_distance=(estimate_hash(photo)^estimate_hash(flickr)).bit_count()
            if rights_distance>5 or abs(photo.width/flickr.width-photo.height/flickr.height)>=.02:
                refused["flickr_image_mismatch"]+=1
                continue
            photo.thumbnail((448,448),Image.Resampling.LANCZOS)
            phash=estimate_hash(photo)
            if min((phash^p).bit_count() for p in previous)<10:
                refused["near_duplicate"]+=1
                continue
            if i[0] not in archives:
                archives[i[0]]=ctx.enter_context(ZipFile(args.upstream/"zips"/f"{i[0]}.zip"))
            pair=make_masks(entry,archives[i[0]],photo)
            if pair is None:
                refused["no_codec_safe_pair"]+=1
                continue
            near,targets=pair
            creators.add(creator)
            credits.add(credit)
            buckets.add(entry["bucket"])
            previous.add(phash)
            counts[split,family]+=1
            src=f"{split}/images/{i}.png"
            gold_photo=dict(photo_id=i,split=split,family=family,source_rights=entry["proof"],
                archive_jpeg_sha256=digest(raw),flickr_jpeg_sha256=digest(reference),
                archive_url=f"https://open-images-dataset.s3.amazonaws.com/validation/{i}.jpg",author_bucket=entry["bucket"],
                image=src,image_sha256=write_image(photo,output/src),
                size=photo.size,image_dhash64=f"{phash:016x}",flickr_mirror_dhash_distance=rights_distance,nearby_pair=near)
            sources.append(gold_photo)
            options=[]
            union=np.zeros((photo.height,photo.width),dtype=bool)
            for j,(target,p) in enumerate(targets):
                _,row,source_mask,mask,arr,runs,iou,restored=target
                union|=arr
                k=f"{i}-{j}"
                path=f"{split}/masks/{k}.png"
                masks[split].append(dict(target_id=k,photo_id=i,mask=path,mask_sha256=write_image(mask,output/path),
                    reference_edit_sha256=digest(image_bytes(outline(photo,mask))),upstream=row,
                    upstream_mask_sha256=digest(source_mask),
                    source_zip=f"https://storage.googleapis.com/openimages/v5/validation-masks/validation-masks-{i[0]}.zip",
                    codec_iou=iou,point=p))
                options.append((p,k,{"status":"outlined","runs":runs}))
            if i in reviewed["background"]:
                x,y,note=reviewed["background"][i]
                point=normalize((x,y),photo.size)
                px,py=pixel(point,photo.size)
                checked((px,py)==(x,y) and 8<=x<photo.width-8 and 8<=y<photo.height-8
                        and not union[y-8:y+9,x-8:x+9].any(),f"bad reviewed background {i}")
                options.append((point,None,{"status":"target_absent"}))
                gold_photo["background_review"]={"pixel":[x,y],"surface":note}
            gallery.append(dict(photo_id=i,image=src,targets=[t[0] for t in options],split=split,family=family))
            for lang,prompt in PROMPTS.items():
                for j,(point,target,answer) in enumerate(options):
                    k=f"{i}-{lang}-{j}"
                    inp=dict(id=k,image=src,anchor=point,prompt=prompt)
                    answer_row=dict(id=k,photo_id=i,language=lang,target_id=target,pair_group=f"{i}-{lang}",answer=answer)
                    samples[split].append((inp,answer_row))
    for split,rows in samples.items():
        write_jsonl(output/split/"inputs.jsonl",(x[0] for x in rows))
        write_jsonl(output/split/"targets.jsonl",(x[1] for x in rows))
        write_jsonl(output/split/"masks.jsonl", masks[split])
    write_jsonl(output/"sources.jsonl",sources)
    write_jsonl(args.gallery,gallery)
    print(json.dumps({"photo_counts":{"/".join(k):v for k,v in sorted(counts.items())},
        "mask_counts":{k:len(v) for k,v in masks.items()},"row_counts":{k:len(v) for k,v in samples.items()},
        "screen_rejections":dict(refused)},sort_keys=True,indent=2))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for t in ("upstream","cache","receipt","prior1","prior2","usfws","review","output","gallery"):
        cli.add_argument(t,type=Path)
    pack(cli.parse_args())
