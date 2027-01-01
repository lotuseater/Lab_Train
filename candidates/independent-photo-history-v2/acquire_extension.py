"""Find additional rights-verified two-instance photographs and allocate creators."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import sys

HOME = Path(__file__).resolve().parent
sys.path.insert(0, str(HOME.parent/"independent-photo-history-v1"))
from assets import historical, git_read, PATH493, digest
from acquire import account, acquire, author, lines, stable
from pack import write_jsonl

PIN501 = "248b2368172ac0a7380a6937618c6771c6747570"
PATH501 = "candidates/independent-photo-history-v1/assets/sources.jsonl"
LICENSE = "https://creativecommons.org/licenses/by/2.0/"
FAMILIES = {
    "pets": {"Cat","Dog"},
    "birds": {"Bird","Duck","Goose","Swan","Chicken","Magpie"},
    "farm animals": {"Goat","Sheep","Cattle","Horse","Pig","Zebra","Donkey"},
    "flowers and plants": {"Flower","Rose","Houseplant","Flowerpot","Common sunflower","Tree","Palm tree"},
    "tableware and containers": {"Mug","Coffee cup","Bowl","Bottle","Wine glass","Vase","Drinking straw",
                                 "Jug","Teapot","Saucer","Plate","Plastic bottle","Container"},
    "produce": {"Apple","Orange","Banana","Pear","Tomato","Lemon","Strawberry","Bell pepper","Grape","Cucumber"},
    "furniture": {"Chair","Bench","Table","Stool","Couch","Sofa bed"},
    "transport": {"Bicycle","Boat","Car","Bus","Motorcycle","Canoe","Train","Van","Truck"},
    "everyday items": {"Ball","Book","Clock","Suitcase","Backpack","Handbag","Toy","Scissors","Teddy bear","Umbrella"},
}


def known(repo):
    pins, sources, hashes = historical(repo)
    blob = git_read(repo,PIN501,PATH501)
    extra = [json.loads(line) for line in blob.splitlines()]
    pins["501"] = dict(commit=PIN501,path=PATH501,sha256=digest(blob))
    return pins,sources+extra,hashes | {int(r["image_dhash64"],16) for r in extra}


def discover(repo, upstream, limit):
    _, prior, _ = known(repo)
    files = {r["photo_id"] for r in prior}
    profiles = {author(r["source_rights"]["creator_profile"]) for r in prior}
    names = {r["source_rights"]["credit_in_open_images"].casefold() for r in prior}
    original = {r["source_rights"]["flickr_photo_id"] for r in prior}
    with (upstream/"classes.csv").open() as f:
        labels = {cid:family for cid,word in csv.reader(f) for family,words in FAMILIES.items() if word in words}
    with (upstream/"images.csv").open() as f:
        sources = {r["ImageID"]:r for r in csv.DictReader(f)
                   if r["ImageID"] not in files and r["Rotation"] == "0.0" and r["License"] == LICENSE
                   and account(r["OriginalLandingURL"]) and account(r["OriginalLandingURL"]) not in profiles
                   and r["Author"].casefold() not in names and r["OriginalLandingURL"].rstrip("/").rsplit("/",1)[-1] not in original}
    with (upstream/"labels.csv").open() as f:
        verified = {(r["ImageID"],r["LabelName"]) for r in csv.DictReader(f)
                    if r["ImageID"] in sources and r["LabelName"] in labels
                    and r["Source"] == "verification" and r["Confidence"] == "1"}
    group = defaultdict(list)
    with (upstream/"seg.csv").open() as f:
        for r in csv.DictReader(f):
            i,c = r["ImageID"],r["LabelName"]
            if (i,c) not in verified:
                continue
            w = float(r["BoxXMax"]) - float(r["BoxXMin"])
            h = float(r["BoxYMax"]) - float(r["BoxYMin"])
            if min(w,h) < .086 or w*h > .74:
                continue
            group[i,c].append(r)
    counts, seen = Counter(), set()
    selected = []
    for (i,c), masks in sorted(group.items(),key=lambda item:stable("photo-history-v2/"+"/".join(item[0]))):
        if len(masks)<2 or i in seen:
            continue
        src = sources[i]
        bucket = account(src["OriginalLandingURL"])
        split = "held" if int(stable("photo-history-v2-creator/"+bucket)[:8],16)%100 < 27 else "train"
        family = labels[c]
        if counts[split,family] >= limit:
            continue
        counts[split,family] += 1
        seen.add(i)
        selected.append(dict(id=i,family=family,split=split,bucket=bucket,source=src,masks=masks))
    return selected


def main(args):
    items = discover(args.repo,args.upstream,args.per_cell)
    print(json.dumps(dict(candidates=len(items),by_family=dict(Counter(x["split"]+"/"+x["family"] for x in items)))),flush=True)
    if args.discover_only:
        return
    args.cache.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=14) as pool:
        acquired=list(pool.map(lambda item:acquire(item,args.cache),items))
    write_jsonl(args.receipt,acquired)
    print(json.dumps(dict(receipts=Counter(x["status"] for x in acquired))),flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("repo","upstream","cache","receipt"):
        cli.add_argument(f"--{n}",type=Path,required=True)
    cli.add_argument("--per-cell",type=int,default=22)
    cli.add_argument("--discover-only",action="store_true")
    main(cli.parse_args())
