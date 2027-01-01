"""Freeze licensed photos, paired language inputs, and masked edit references."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import csv
import io
import json
from pathlib import Path
from urllib.parse import urlparse
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from acquire import TARGETS, MIRROR, hashed, skip_prior
from build import digest, estimate_hash, image_bytes, outline, rights, write_image

LABELS_URL = "https://storage.googleapis.com/openimages/v5/validation-annotations-human-imagelabels-boxable.csv"
ANNOTATION_LICENSE = "https://creativecommons.org/licenses/by/4.0/"
PROMPT_LABELS = {**{k: v[:2] for k, v in TARGETS.items()}, "/m/07j7r": ("tree", "дерево")}
MASK_ROOT = "https://storage.googleapis.com/openimages/v5/validation-masks"


def read_jsonl(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def output_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in rows))


def open_rgb(data):
    return ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")


def calibrate_mask(data, size, row):
    im = Image.open(io.BytesIO(data)).convert("L")
    width, height = size
    if abs(im.width / im.height - width / height) > .028:
        return None
    mask = im.point(lambda v: 255 if v else 0).resize(size, Image.Resampling.NEAREST)
    arr = np.asarray(mask) > 0
    area = int(arr.sum())
    if not .009 * (width*height) <= area <= .70 * width*height:
        return None
    x0, y0 = int(float(row["BoxXMin"])*width), int(float(row["BoxYMin"])*height)
    x1, y1 = int(float(row["BoxXMax"])*width+.99), int(float(row["BoxYMax"])*height+.99)
    support = int(arr[max(0,y0-3):y1+3, max(0,x0-3):x1+3].sum())/area
    if support < .96 or area < .21*(x1-x0)*(y1-y0):
        return None
    return mask, arr, support


def locate_point(mask, competing):
    width,height = mask.size
    valid = np.asarray(mask.filter(ImageFilter.MinFilter(11))) > 0
    valid[:6,:] = valid[-6:,:] = valid[:,:6] = valid[:,-6:] = False
    if competing:
        valid &= ~np.logical_or.reduce(competing)
    ys,xs = np.nonzero(valid)
    if not len(xs):
        return None
    box = mask.getbbox()
    x,y = (box[0]+box[2])/2,(box[1]+box[3])/2
    chosen = np.argmin((xs-x)**2+(ys-y)**2)
    coordinate = [round(int(xs[chosen])*1000/(width-1)),round(int(ys[chosen])*1000/(height-1))]
    decoded = (round(coordinate[0]*(width-1)/1000),round(coordinate[1]*(height-1)/1000))
    if not valid[decoded[1],decoded[0]]:
        return None
    return coordinate


def target_prompts(category, point):
    en,uk = PROMPT_LABELS[category]
    if point is None:
        return f"Outline the {en}.", f"Обведіть {uk}."
    x,y = point
    return (f"Outline the {en} at ({x}, {y}) on a 0–1000 image grid. If that object is absent, say so.",
            f"Обведіть {uk} у точці ({x}, {y}) на сітці зображення від 0 до 1000. Якщо такого об’єкта немає, вкажіть це.")


def licensed_mask_set(entry, zip_file, frame):
    viable = []
    for row in entry["masks"]:
        blob = zip_file.read(row["MaskPath"])
        geom = calibrate_mask(blob, frame.size, row)
        if geom is not None:
            viable.append((row, blob, *geom))
    instances = []
    for index,(row,blob,mask,arr,support) in enumerate(viable):
        other = [x[3] for j,x in enumerate(viable) if j!=index]
        point = locate_point(mask,other)
        if point and all(np.logical_and(arr,b).sum()/min(arr.sum(),b.sum()) < .06 for b in other):
            instances.append((row,blob,mask,point,support))
    return instances


def make_pack(args):
    pool = read_jsonl(args.receipt)
    visual_exclusions = json.loads(Path(__file__).with_name("visual_exclusions.json").read_text())
    old = read_jsonl(args.previous / "sources.jsonl")
    _, creators, authors = skip_prior(args.previous)
    prior_hashes = [int(p["image_dhash64"],16) for p in old]
    prior_hashes.extend(estimate_hash(Image.open(p)) for p in args.previous_usfws.glob("*.jpg"))
    release, counts, rejection = defaultdict(list), Counter(), Counter()
    author_buckets = set()
    exact_source_hashes = {p["archive_jpeg_sha256"] for p in old}
    human = defaultdict(dict)
    for label in csv.DictReader((args.inputs/"labels.csv").open()):
        if label["Source"] == "verification" and label["LabelName"] in PROMPT_LABELS:
            old_label = human[label["ImageID"]].get(label["LabelName"])
            if old_label is not None and old_label["Confidence"] != label["Confidence"]:
                raise ValueError("conflicting human image labels")
            human[label["ImageID"]][label["LabelName"]] = label

    def add(photo_id, split, image, group, class_id, point, status, target=None, neg=None):
        stem = f"{photo_id}-{class_id.rsplit('/',1)[-1]}-{target or status}"
        en,uk = target_prompts(class_id,point)
        for language,prompt in [("en",en),("uk",uk)]:
            uid = stem+"-"+language
            release[split,"input"].append(dict(id=uid,image=image,prompt=prompt))
            key = dict(id=uid,photo_id=photo_id,group_id=group,language=language,status=status,
                       class_id=class_id,target_id=target,point=point)
            if neg:
                key["absence_annotation"] = neg
            release[split,"key"].append(key)

    with ExitStack() as ctx:
        masks = {}
        for entry in pool:
            if entry["status"] != "verified_rights_downloaded":
                rejection[entry["status"]] += 1
                continue
            i, class_id, split = entry["id"], entry["class"], entry["split"]
            if i in visual_exclusions:
                rejection["visual_scope_or_mask_review"] += 1
                continue
            quota = TARGETS[class_id][2][split=="held"]
            if counts[class_id,split] >= quota:
                continue
            creator = urlparse(entry["proof"]["creator_profile"]).path.rstrip("/").split("/")[-1].casefold()
            author = entry["proof"]["credit_in_open_images"].casefold()
            if creator in creators or author in authors or entry["author_bucket"] in author_buckets:
                rejection["creator_overlap"] += 1
                continue
            if human[i].get(class_id,{}).get("Confidence") != "1":
                rejection["no_verified_positive_image_label"] += 1
                continue
            jpg = (args.cache/f"{i}.jpg").read_bytes()
            ref_jpg = (args.cache/f"{i}.flickr.jpg").read_bytes()
            try:
                original = open_rgb(jpg)
                reference = open_rgb(ref_jpg)
            except (OSError,ValueError):
                rejection["decode_error"] += 1
                continue
            require_rights = rights(entry["source"],(args.cache/f"{i}.html").read_bytes())
            if require_rights != entry["proof"]:
                raise ValueError("acquisition and rights receipt diverge")
            hash_original = estimate_hash(original)
            rights_distance = (hash_original ^ estimate_hash(reference)).bit_count()
            if rights_distance > 5 or abs(original.width/reference.width-original.height/reference.height) >= .02:
                rejection["different_flickr_rendition"] += 1
                continue
            frame = original.copy()
            frame.thumbnail((448,448),Image.Resampling.LANCZOS)
            h = estimate_hash(frame)
            if digest(jpg) in exact_source_hashes or min((h ^ p).bit_count() for p in prior_hashes) < 10:
                rejection["near_duplicate"] += 1
                continue
            if i[0] not in masks:
                masks[i[0]] = ctx.enter_context(ZipFile(args.inputs/"zips"/f"{i[0]}.zip"))
            instances = licensed_mask_set(entry,masks[i[0]],frame)
            if not instances:
                rejection["mask_or_reference_point_rejected"] += 1
                continue
            counts[class_id,split] += 1
            creators.add(creator)
            authors.add(author)
            author_buckets.add(entry["author_bucket"])
            exact_source_hashes.add(digest(jpg))
            prior_hashes.append(h)
            group = f"oi-flickr-{entry['proof']['flickr_photo_id']}"
            path = f"{split}/images/{i}.png"
            release["sources"].append(dict(photo_id=i,source_group=group,split=split,subject=class_id,
                 image=path,image_sha256=write_image(frame,args.output/path),width=frame.width,height=frame.height,
                 original_size=original.size,archive_jpeg_sha256=digest(jpg),flickr_jpeg_sha256=digest(ref_jpg),
                 source_rights=entry["proof"],source_url=f"{MIRROR}/{i}.jpg",source_author_bucket=entry["author_bucket"],
                 image_dhash64=f"{h:016x}",flickr_mirror_dhash_distance=rights_distance,
                 verified_positive=human[i][class_id]))
            for index,(upstream,blob,mask,point,support) in enumerate(instances):
                target=f"{i}-{index}"
                target_path=f"{split}/masks/{target}.png"
                release[split,"targets"].append(dict(target_id=target,photo_id=i,class_id=class_id,
                    mask=target_path,mask_sha256=write_image(mask,args.output/target_path),
                    outline_png_sha256=digest(image_bytes(outline(frame,mask))),point=point,
                    upstream=upstream,upstream_mask_sha256=digest(blob),
                    upstream_zip=f"{MASK_ROOT}/validation-masks-{i[0]}.zip",annotation_license=ANNOTATION_LICENSE))
                add(i,split,path,group,class_id,point,"outlined",target=target)
            if len(instances)>1:
                add(i,split,path,group,class_id,None,"ambiguous_target")
            alternatives = [label for c,label in human[i].items()
                            if c in TARGETS and c!=class_id and label["Confidence"] == "0"]
            if alternatives:
                negative = min(alternatives,key=lambda r: hashed(i+r["LabelName"]))
                add(i,split,path,group,negative["LabelName"],instances[0][3],"target_absent",neg=negative)
            tree_negative = human[i].get("/m/07j7r",{})
            if tree_negative.get("Confidence") == "0":
                add(i,split,path,group,"/m/07j7r",instances[0][3],"target_absent",neg=tree_negative)

    for name,value in release.items():
        dest = "/".join(name) if isinstance(name,tuple) else name
        output_jsonl(args.output/(dest+".jsonl"),value)
    print(json.dumps({"counts":{"/".join(k):v for k,v in sorted(counts.items())},"rejections":rejection,
                      "files":{str(p.relative_to(args.output)): digest(p.read_bytes()) for p in sorted(args.output.rglob("*")) if p.is_file()}},
                     sort_keys=True,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("inputs","previous","previous_usfws","cache","receipt","output"):
        p.add_argument(name,type=Path)
    make_pack(p.parse_args())
