"""Independently verify paired photo conditions and the fixed gold joins."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from PIL import Image

from pack import LANGUAGES, SPLITS, jsonl, load_parent, require, sha


def point_in(point, mask):
    require(len(point)==2 and all(isinstance(x,int) and 0<=x<=1000 for x in point), "invalid anchor")
    x,y = (round(v*(s-1)/1000) for v,s in zip(point,mask.size,strict=True))
    return bool(mask.getpixel((x,y)))


def verify(parent, data, referents):
    sources,pins = load_parent(parent)
    manifest = json.loads((data/"MANIFEST.json").read_text())
    require(manifest["referent_annotation_sha256"]==sha(referents),"annotation source mismatch")
    for p,h in manifest["files"].items():
        require(h==sha(data/p),f"sidecar checksum mismatch for {p}")
    seen_photos = set()
    receipt=Counter()
    for split in SPLITS:
        originals = {k["id"]:k for k in jsonl(parent/split/"key.jsonl")}
        target_rows = {t["target_id"]:t for t in jsonl(parent/split/"targets.jsonl")}
        inputs = {r["id"]:r for r in jsonl(data/split/"input.jsonl")}
        keys = {r["id"]:r for r in jsonl(data/split/"key.jsonl")}
        conditions = {r["id"]:r["variants"] for r in jsonl(data/split/"anchor-interventions.jsonl")}
        require(inputs.keys()==keys.keys()==conditions.keys(),f"conditions do not join in {split}")
        used_photos={k["photo_id"] for k in keys.values()}
        require(not seen_photos & used_photos,"source crossed between train and held")
        seen_photos.update(used_photos)
        for photo_id in used_photos:
            photo=sources[photo_id]
            require(photo["split"]==split and pins[photo["image"]]==sha(parent/photo["image"]),
                    "different source photograph")
        arms = defaultdict(set)
        exact_pairs=Counter()
        for uid,k in keys.items():
            source=originals[k["source_row_id"]]
            inp,variants=inputs[uid],conditions[uid]
            require(set(inp)=={"id","image","prompt"} and inp["image"]==sources[k["photo_id"]]["image"],
                    "gold, coordinates or provenance in model inputs")
            require(not re.search(r"\d|\([^)]*\)|0–1000",inp["prompt"]), "coordinate leaked into prompt")
            require(k["language"] in LANGUAGES and
                    all(source[f]==k[f] for f in ("photo_id","group_id","class_id","status","target_id","language")),
                    "label, photo or language changed")
            arms[uid.rsplit("-",1)[0]].add(k["language"])
            require(variants.get("no_anchor") is None and "no_anchor" in variants,"missing null arm")
            if k["status"]=="outlined":
                target=target_rows[k["target_id"]]
                mask=Image.open(parent/target["mask"])
                require(sha(parent/target["mask"])==target["mask_sha256"]==pins[target["mask"]]
                        and target["photo_id"]==k["photo_id"] and point_in(variants["gold_point"],mask)
                        and variants["gold_point"]==source["point"]==target["point"],"gold mask or pixel mismatch")
                if "wrong_point_target_id" in k:
                    other=target_rows[k["wrong_point_target_id"]]
                    require(other["photo_id"]==k["photo_id"] and other["target_id"]!=target["target_id"]
                            and pins[other["mask"]]==sha(parent/other["mask"])==other["mask_sha256"]
                            and point_in(variants["same_photo_wrong_point"], Image.open(parent/other["mask"]))
                            and not point_in(variants["same_photo_wrong_point"],mask)
                            and not point_in(variants["gold_point"],Image.open(parent/other["mask"])),
                            "wrong-point is not a distinct same-photo donor")
                    require(set(variants)=={"no_anchor","gold_point","same_photo_wrong_point"},"unexpected donor arm")
                else:
                    require(set(variants)=={"no_anchor","gold_point"},"unexpected positive arm")
            elif k["status"]=="target_absent":
                require(set(variants)=={"no_anchor","misleading_point"} and variants["misleading_point"]==source["point"]
                        and k["absence_annotation"]==source["absence_annotation"] and source["target_id"] is None,
                        "unsupported absence or absent arm mismatch")
                if "same_text_positive_id" in k:
                    positive_id=k["same_text_positive_id"]
                    pos=keys[positive_id]
                    require(inp["prompt"].encode()==inputs[positive_id]["prompt"].encode()
                            and pos["photo_id"]!=k["photo_id"] and pos["status"]=="outlined"
                            and (pos["language"],pos["class_id"])==(k["language"],k["class_id"]),
                            "photo swap does not preserve exact prompt")
                    exact_pairs["same_text_positive_absent_rows"]+=1
            else:
                require(k["status"]=="ambiguous_target" and set(variants)=={"no_anchor"} and k["target_id"] is None,
                        "ambiguous scene has an arbitrary gold anchor")
            receipt[split+"/"+k["status"]]+=1
        require(all(langs==set(LANGUAGES) for langs in arms.values()),"unpaired language variants")
        for pair in jsonl(data/split/"same-photo-pairs.jsonl"):
            a,b=pair["rows"]
            require(keys[a]["photo_id"]==keys[b]["photo_id"]==pair["photo_id"]
                    and keys[a]["language"]==keys[b]["language"]==pair["language"]
                    and keys[a]["target_id"]!=keys[b]["target_id"] and inputs[a]["prompt"]!=inputs[b]["prompt"],
                    "invalid same-photo text switch")
            receipt[split+"/same_photo_text_swaps"]+=1
        receipt[split+"/source_photos"]=len(used_photos)
        for name,n in exact_pairs.items():
            receipt[split+"/"+name]=n
    return dict(receipt, parent_photos_verified=len(seen_photos))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("parent","data","referents"):
        cli.add_argument(n,type=Path)
    a=cli.parse_args()
    print(json.dumps(verify(a.parent,a.data,a.referents),indent=2,sort_keys=True))
