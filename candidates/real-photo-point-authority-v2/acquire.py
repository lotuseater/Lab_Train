"""Discover and acquire rights-verified multi-instance photographs."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlparse
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "real-photo-referents-v1"))
from build import rights

FAMILIES = {
    "cats": (("/m/01yrx",), (5, 2)),
    "dogs": (("/m/0bt9lr",), (4, 2)),
    "birds": (("/m/015p6", "/m/09ddx"), (6, 3)),
    "flowers": (("/m/0c9ph5", "/m/06m11"), (5, 2)),
    "tableware": (("/m/02p5f1q", "/m/02jvh9", "/m/04kkgm"), (5, 2)),
    "fruit": (("/m/014j1m", "/m/0cyhj_", "/m/09qck"), (5, 2)),
    "farm-animals": (("/m/03fwl", "/m/03k3r", "/m/07bgp"), (5, 2)),
}
LICENSE = "https://creativecommons.org/licenses/by/2.0/"


def stable(text):
    return hashlib.sha256(text.encode()).hexdigest()


def lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def account(url):
    parts = urlparse(url).path.strip("/").split("/")
    return parts[1].casefold() if len(parts)>2 and parts[0]=="photos" else ""


def author(creator):
    return urlparse(creator).path.strip("/").split("/")[-1].casefold()


def discover(args):
    priors = lines(args.prior1) + lines(args.prior2)
    ids = {p["photo_id"] for p in priors}
    creators = {author(p["source_rights"]["creator_profile"]) for p in priors}
    creators.update(p["source_rights"]["credit_in_open_images"].casefold() for p in priors)
    sources = {r["ImageID"]:r for r in csv.DictReader((args.upstream/"images.csv").open())
               if r["ImageID"] not in ids and r["Rotation"]=="0.0" and r["License"]==LICENSE
               and account(r["OriginalLandingURL"]) and account(r["OriginalLandingURL"]) not in creators
               and r["Author"].casefold() not in creators}
    positive = set()
    keep_labels = {x for category_ids,_ in FAMILIES.values() for x in category_ids}
    for row in csv.DictReader((args.upstream/"labels.csv").open()):
        if row["Source"]=="verification" and row["Confidence"]=="1" and row["LabelName"] in keep_labels:
            positive.add((row["ImageID"],row["LabelName"]))
    by = defaultdict(lambda:defaultdict(list))
    for r in csv.DictReader((args.upstream/"seg.csv").open()):
        i,c = r["ImageID"],r["LabelName"]
        if i not in sources or (i,c) not in positive:
            continue
        w,h = (float(r[b])-float(r[a]) for a,b in (("BoxXMin","BoxXMax"),("BoxYMin","BoxYMax")))
        if min(w,h) < .095 or w*h > .72:
            continue
        for family,(cs,_) in FAMILIES.items():
            if c in cs:
                by[family,c][i].append(r)
    shortlisted = []
    seen = set()
    for family,(_,quota) in FAMILIES.items():
        pool = [(i,rows) for (f,_),photos in by.items() if f==family for i,rows in photos.items() if len(rows)>=2]
        counts=Counter()
        for i,rows in sorted(pool,key=lambda x:stable("point-authority-v2:"+x[0])):
            if i in seen:
                continue
            r=sources[i]
            uid=account(r["OriginalLandingURL"])
            split="held" if int(stable("point-authority-v2-creator:"+uid)[:8],16)%100 < 33 else "train"
            if counts[split]>=quota[split=="held"]*4:
                continue
            counts[split]+=1
            seen.add(i)
            shortlisted.append({"id":i,"family":family,"split":split,"bucket":uid,"source":r,"masks":rows})
    return shortlisted


def fetch(url,path,max_bytes):
    if path.exists():
        return path.read_bytes()
    with urlopen(url,timeout=14) as r:
        blob=r.read(max_bytes+1)
    if len(blob)>max_bytes:
        raise ValueError("source exceeds bound")
    path.write_bytes(blob)
    return blob


def acquire(row,cache):
    i=row["id"]
    try:
        html=fetch(row["source"]["OriginalLandingURL"],cache/f"{i}.html",4_000_000)
        proof=rights(row["source"],html)
        fetch(proof["flickr_photo"],cache/f"{i}.flickr.jpg",8_000_000)
        fetch(f"https://open-images-dataset.s3.amazonaws.com/validation/{i}.jpg",cache/f"{i}.jpg",8_000_000)
        return dict(row,proof=proof,status="rights_verified")
    except (OSError, ValueError, KeyError) as e:
        return {"id":i,"family":row["family"],"split":row["split"],"status":"unavailable_or_unverified","detail":str(e)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ("upstream","prior1","prior2","cache","receipt"):
        parser.add_argument(n,type=Path)
    a=parser.parse_args()
    a.cache.mkdir(parents=True,exist_ok=True)
    entries=discover(a)
    with ThreadPoolExecutor(max_workers=14) as x:
        records=list(x.map(lambda r:acquire(r,a.cache),entries))
    a.receipt.write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in records))
    print(Counter((r["family"],r["split"]) for r in records if r["status"]=="rights_verified"))
    print(Counter(r["status"] for r in records))
