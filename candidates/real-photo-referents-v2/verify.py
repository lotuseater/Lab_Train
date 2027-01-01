"""Verify source lineage, target joins, and lossless local edits for the scaled pack."""
import argparse
from collections import Counter, defaultdict
import csv
import io
from itertools import combinations
import json
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
from PIL import Image

from acquire import TARGETS, skip_prior
from build import digest, estimate_hash, image_bytes, outline
from pack import PROMPT_LABELS, read_jsonl


def require(test, message):
    if not test:
        raise ValueError(message)


def checked(path, sha):
    data = path.read_bytes()
    require(digest(data) == sha, f"digest mismatch: {path}")
    return data


def read_img(data):
    return Image.open(io.BytesIO(data))


def point_pixel(point, size):
    require(len(point) == 2 and all(isinstance(x,int) and 0 <= x <= 1000 for x in point), "invalid reference point")
    return tuple(round(x * (s-1)/1000) for x,s in zip(point,size,strict=True))


def independent_stroke(mask):
    p = np.pad(mask,2,constant_values=False)
    h,w = mask.shape
    core = np.ones_like(mask)
    for j in range(5):
        for i in range(5):
            core &= p[j:j+h,i:i+w]
    return mask & ~core


def audit(root, previous, previous_usfws, source, render):
    manifest=json.loads((root/"MANIFEST.json").read_text())
    for path,sha in manifest["files"].items():
        checked(root/path,sha)
    for filename, sha in manifest["upstream_sha256"].items():
        checked(source/filename,sha)
    human={(x["ImageID"],x["LabelName"],x["Confidence"]) for x in csv.DictReader((source/"labels.csv").open())
           if x["Source"] == "verification"}
    annotations={(x["ImageID"],x["LabelName"],x["MaskPath"],x["BoxID"]): x
                 for x in csv.DictReader((source/"seg.csv").open()) if x["LabelName"] in TARGETS}
    old = read_jsonl(previous/"sources.jsonl")
    old_ids, old_creators, old_names = skip_prior(previous)
    prior_hashes = [int(x["image_dhash64"],16) for x in old]
    old_usfws = sorted(previous_usfws.glob("*.jpg"))
    require(len(old_usfws)==16,"previous pilot files missing")
    prior_hashes.extend(estimate_hash(Image.open(p)) for p in old_usfws)
    photos=read_jsonl(root/"sources.jsonl")
    require(len(photos) == len({p["photo_id"] for p in photos}),"duplicate photo IDs")
    receipts = {r["id"]: r for r in read_jsonl(root/"selection.jsonl")}
    require(set(receipts) == {r["photo_id"] for r in photos}, "selection/source discrepancy")
    images={}
    tally=Counter()
    source_hash={p["archive_jpeg_sha256"] for p in old}
    known_urls={}
    dhash=[]
    if render:
        render.mkdir(parents=True,exist_ok=True)
    for p in photos:
        rid=p["source_rights"]
        receipt = receipts[p["photo_id"]]
        require(receipt["status"] == "verified_rights_downloaded" and receipt["proof"] == rid
                and receipt["split"] == p["split"] and receipt["class"] == p["subject"],
                "source does not match frozen selection")
        c=urlparse(rid["creator_profile"]).path.rstrip("/").split("/")[-1].casefold()
        author=rid["credit_in_open_images"].casefold()
        group = p["source_group"]
        require(p["photo_id"] not in old_ids and c not in old_creators and author not in old_names
                and p["archive_jpeg_sha256"] not in source_hash, "source or creator reused")
        require(p["source_author_bucket"] not in known_urls, "source creator alias reused")
        known_urls[p["source_author_bucket"]]=p["split"]
        require(rid["license"]=="https://creativecommons.org/licenses/by/2.0/"
                and p["flickr_mirror_dhash_distance"] <= 5 and group==f"oi-flickr-{rid['flickr_photo_id']}",
                "invalid rights or source")
        require((p["photo_id"],p["subject"],"1") in human and p["verified_positive"] ==
                {"ImageID":p["photo_id"],"LabelName":p["subject"],"Source":"verification","Confidence":"1"},
                "lack of source positive annotation")
        photo=read_img(checked(root/p["image"],p["image_sha256"]))
        require(photo.mode=="RGB" and photo.size==(p["width"],p["height"]) and max(photo.size)==448,
                "invalid input image frame")
        ph=estimate_hash(photo)
        require(ph==int(p["image_dhash64"],16),"wrong photo perceptual hash")
        dhash.append((p["split"],ph))
        old_ids.add(p["photo_id"])
        old_creators.add(c)
        old_names.add(author)
        source_hash.add(p["archive_jpeg_sha256"])
        images[p["photo_id"]] = p,photo
        tally[f"{p['split']}/{TARGETS[p['subject']][0]}/photos"]+=1

    d_prior=min((a^b).bit_count() for _,a in dhash for b in prior_hashes)
    d_cross=min((a^b).bit_count() for (l,a),(r,b) in combinations(dhash,2) if l!=r)
    d_all = min((a^b).bit_count() for (_,a),(_,b) in combinations(dhash,2))
    require(d_prior>=10 and d_cross>=10 and d_all>=10,"visual split collision")
    for split in ("train","held"):
        keys=read_jsonl(root/f"{split}/key.jsonl")
        inputs=read_jsonl(root/f"{split}/input.jsonl")
        targets=read_jsonl(root/f"{split}/targets.jsonl")
        by_target={r["target_id"]:r for r in targets}
        require(len(targets)==len(by_target),"duplicate target")
        require(len(keys)==len(inputs)==len({r["id"] for r in keys}),"row/key cardinality")
        masks={}
        instances=defaultdict(list)
        for t in targets:
            photo_row,photo=images[t["photo_id"]]
            rec=t["upstream"]
            name=(t["photo_id"],t["class_id"],rec["MaskPath"],rec["BoxID"])
            require(annotations[name]==rec and photo_row["subject"]==t["class_id"],"wrong mask annotation lineage")
            mask=read_img(checked(root/t["mask"],t["mask_sha256"]))
            bits=np.asarray(mask)
            require(mask.mode=="L" and mask.size==photo.size and np.isin(bits,(0,255)).all(),"invalid binary mask")
            fg=bits==255
            x,y=point_pixel(t["point"],photo.size)
            require(min(x,y)>=5 and x+5<photo.width and y+5<photo.height and fg[y-5:y+6,x-5:x+6].all(),
                    "point not safely inside mask")
            identities = rec["BoxID"],rec["MaskPath"]
            require(identities not in [x[0] for x in instances[t["photo_id"]]],"same instruction target repeated")
            instances[t["photo_id"]].append((identities,x,y,fg))
            changed=independent_stroke(fg)
            rendered=image_bytes(outline(photo,mask))
            require(digest(rendered)==t["outline_png_sha256"],"edit byte digest")
            actual=np.asarray(read_img(rendered))
            original=np.asarray(photo)
            require(changed.any() and np.array_equal(actual[~changed],original[~changed])
                    and (actual[changed]==[255,40,183]).all(),"edit changed protected pixels or color")
            tally["protected_pixels_checked"]+=int((~changed).sum())
            tally["masks_checked"]+=1
            masks[t["target_id"]]=t,fg
            if render:
                (render/(t["target_id"]+".png")).write_bytes(rendered)
        for photo_id, group in instances.items():
            for i,(_,x,y,_) in enumerate(group):
                require(all(not alt[y,x] for j,(*_,alt) in enumerate(group) if i!=j),"shared point or duplicate referent")
        key_languages=defaultdict(set)
        for a,k in zip(inputs,keys,strict=True):
            photo=images[k["photo_id"]][0]
            require(set(a)=={"id","image","prompt"} and a["id"]==k["id"] and a["image"]==photo["image"]
                    and split==photo["split"] and k["group_id"]==photo["source_group"],"mispaired input and key")
            require(k["language"] in {"en","uk"},"unknown language")
            key_languages[k["id"].rsplit("-",1)[0]].add(k["language"])
            point=k["point"]
            if point is not None:
                require(f"({point[0]}, {point[1]})" in a["prompt"],"prompt coordinate mismatch")
            status=k["status"]
            if status=="outlined":
                t,_=masks[k["target_id"]]
                require((k["photo_id"],k["class_id"],point)==(t["photo_id"],t["class_id"],t["point"]),"wrong target")
            elif status=="target_absent":
                rec=k["absence_annotation"]
                require(k["target_id"] is None and (k["photo_id"],k["class_id"],"0") in human
                        and rec=={"ImageID":k["photo_id"],"LabelName":k["class_id"],"Source":"verification","Confidence":"0"}
                        and k["class_id"]!=photo["subject"],"absence unsupported")
            else:
                require(status=="ambiguous_target" and k["target_id"] is None and point is None and
                        k["class_id"]==photo["subject"] and len(instances[k["photo_id"]])>=2,"ambiguity unsupported")
            if status == "target_absent":
                tally[f"{split}/absent/{PROMPT_LABELS[k['class_id']][0]}"] += 1
            tally[f"{split}/{status}"]+=1
        require(all(s=={"en","uk"} for s in key_languages.values()),"language pair absent")
    return dict(tally, minimum_dhash_to_previous=d_prior, minimum_train_held_dhash=d_cross, minimum_new_pair_dhash=d_all)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("release","previous","previous_usfws","upstream"):
        p.add_argument(n,type=Path)
    p.add_argument("--render",type=Path)
    a=p.parse_args()
    print(json.dumps(audit(a.release,a.previous,a.previous_usfws,a.upstream,a.render),indent=2,sort_keys=True))
