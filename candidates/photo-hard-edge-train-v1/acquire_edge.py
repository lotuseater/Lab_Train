"""Discover licensed Open Images test-source photos for a Lab_Train train-only member."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/"photo-coordinate-control-v1"))
from source import history as prior_history

from acquire import account, fetch, rights
from assets import author, digest, git_read, write_jsonl
from acquire_sources import stable

PIN521 = "614b990d4747e89b8b1ddf48aff3764d58b9e137"
PATH521 = "candidates/photo-coordinate-control-v1/assets/sources.jsonl"
LICENSE = "https://creativecommons.org/licenses/by/2.0/"
GROUPS = {
    "buildings": {"Skyscraper", "Lighthouse"},
    "made objects": {
        "Door handle", "Kettle", "Coffee cup", "Microwave oven", "Camera", "Clock", "Sofa bed",
        "Bowl", "Lamp", "Piano", "Guitar", "Laptop", "Backpack", "Fire hydrant", "Sculpture",
        "Train", "Truck", "Toaster", "Bottle", "Suitcase", "Bus", "Couch",
    },
    "animals": {"Cat", "Dog", "Goose", "Elephant", "Giraffe", "Horse", "Owl", "Rabbit"},
}


def history(repo):
    pins, previous, hashes = prior_history(repo)
    raw = git_read(repo, PIN521, PATH521)
    later = [json.loads(line) for line in raw.splitlines()]
    pins["521"] = dict(commit=PIN521, path=PATH521, sha256=digest(raw))
    return pins, previous + later, hashes | {int(row["image_dhash64"],16) for row in later}


def discover(repo, upstream):
    _, previous, _ = history(repo)
    ids = {row["photo_id"] for row in previous}
    seen_creators = {author(row["source_rights"]["creator_profile"]) for row in previous}
    credits = {row["source_rights"]["credit_in_open_images"].casefold() for row in previous}
    flickr = {row["source_rights"]["flickr_photo_id"] for row in previous}
    groups = {label:family for family,names in GROUPS.items() for label in names}
    with (upstream/"classes.csv").open() as stream:
        labels = {i:name for i,name in csv.reader(stream) if name in groups}
    with (upstream/"images.csv").open() as stream:
        sources = {
            row["ImageID"]:row for row in csv.DictReader(stream)
            if row["ImageID"] not in ids and row["Rotation"] == "0.0" and row["License"] == LICENSE
            and account(row["OriginalLandingURL"]) and account(row["OriginalLandingURL"]) not in seen_creators
            and row["Author"].casefold() not in credits
            and row["OriginalLandingURL"].rstrip("/").rsplit("/",1)[-1] not in flickr
        }
    with (upstream/"labels.csv").open() as stream:
        positive = {(r["ImageID"],r["LabelName"]) for r in csv.DictReader(stream)
                    if r["ImageID"] in sources and r["LabelName"] in labels
                    and r["Source"] == "verification" and r["Confidence"] == "1"}
    all_masks, chosen = Counter(), defaultdict(list)
    with (upstream/"seg.csv").open() as stream:
        for row in csv.DictReader(stream):
            p,l = row["ImageID"],row["LabelName"]
            if p not in sources:
                continue
            all_masks[p] += 1
            if (p,l) not in positive:
                continue
            w = float(row["BoxXMax"])-float(row["BoxXMin"])
            h = float(row["BoxYMax"])-float(row["BoxYMin"])
            if min(w,h)>=.065 and w*h<=.74:
                chosen[p,l].append(row)
    def key(item):
        (p,l), masks = item
        family = groups[labels[l]]
        # Priority for cluttered scenes and for more than one labelled instance.
        # Architecture remains broad because its available masks are sparse.
        return family != "buildings", -(min(4,all_masks[p]) if family!="buildings" else 0), stable("edge/"+p+"/"+l)
    counts, used = Counter(),set()
    for (p,l), masks in sorted(chosen.items(),key=key):
        name = labels[l]
        family = groups[name]
        cap = {"animals":5,"made objects":12,"buildings":74}[family]
        if p in used or counts[name] >= cap:
            continue
        counts[name] += 1
        used.add(p)
        yield dict(id=p,split="train",upstream_split="test",family=family,visual_class=name,
                   mask_count=1,source=sources[p],masks=masks,annotation_count=all_masks[p])


def acquire(row,cache):
    p=row["id"]
    try:
        html=fetch(row["source"]["OriginalLandingURL"],cache/f"{p}.html",4_000_000)
        proof=rights(row["source"],html)
        fetch(proof["flickr_photo"],cache/f"{p}.flickr.jpg",8_000_000)
        fetch(f"https://open-images-dataset.s3.amazonaws.com/test/{p}.jpg",cache/f"{p}.jpg",8_000_000)
        return dict(row, proof=proof, status="rights_verified")
    except (OSError,ValueError,KeyError):
        return dict(id=p,family=row["family"],visual_class=row["visual_class"],status="unavailable_or_unverified")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("repo","upstream","cache","receipt"):
        cli.add_argument(f"--{name}",type=Path,required=True)
    args=cli.parse_args()
    items=list(discover(args.repo,args.upstream))
    args.cache.mkdir(parents=True,exist_ok=True)
    print(json.dumps(dict(candidates=len(items),families=Counter(x["family"] for x in items))),flush=True)
    with ThreadPoolExecutor(16) as pool:
        picked=list(pool.map(lambda row:acquire(row,args.cache),items))
    write_jsonl(args.receipt,picked)
    print(json.dumps(Counter(r["status"] for r in picked)),flush=True)
