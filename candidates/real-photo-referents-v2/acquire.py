"""Acquire a bounded, reviewable candidate pool for the bilingual outline extension."""
import argparse
import csv
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "real-photo-referents-v1"))
from build import rights

TARGETS = {
    "/m/01yrx": ("cat", "кота", (36, 18)),
    "/m/0bt9lr": ("dog", "собаку", (22, 10)),
    "/m/015p6": ("bird", "птаха", (18, 8)),
    "/m/0c9ph5": ("flower", "квітку", (18, 8)),
    "/m/02p5f1q": ("coffee cup", "чашку для кави", (14, 6)),
}
MIRROR = "https://open-images-dataset.s3.amazonaws.com/validation"


def hashed(text):
    return hashlib.sha256(text.encode()).hexdigest()


def account(url):
    parts = urlparse(url).path.strip("/").split("/")
    return parts[-2].casefold() if len(parts) > 2 and parts[0] == "photos" else ""


def skip_prior(prior):
    old = [json.loads(x) for x in (prior / "sources.jsonl").read_text().splitlines()]
    return ({row["photo_id"] for row in old}, {urlparse(row["source_rights"]["creator_profile"]).path.strip("/").split("/")[-1].casefold()
            for row in old}, {row["source_rights"]["credit_in_open_images"].casefold() for row in old})


def selected_pool(inputs, prior, multiple):
    old_ids, old_profiles, old_creators = skip_prior(prior)
    img = {r["ImageID"]: r for r in csv.DictReader((inputs / "images.csv").open())
           if r["ImageID"] not in old_ids and r["Rotation"] == "0.0"
           and r["License"] == "https://creativecommons.org/licenses/by/2.0/"
           and account(r["OriginalLandingURL"]) and account(r["OriginalLandingURL"]) not in old_profiles and r["Author"].casefold() not in old_creators}
    available = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader((inputs / "seg.csv").open()):
        if r["LabelName"] in TARGETS and r["ImageID"] in img:
            w, h = float(r["BoxXMax"])-float(r["BoxXMin"]), float(r["BoxYMax"])-float(r["BoxYMin"])
            if .018 <= w*h <= .76 and min(w,h) >= .12:
                available[r["LabelName"]][r["ImageID"]].append(r)
    selected, seen = [], set()
    for c, (_, _, quota) in TARGETS.items():
        ranked = sorted(available[c], key=lambda i: hashed("openimages-photo-referents-v2/"+i))
        tally = Counter()
        for i in ranked:
            if i in seen:
                continue
            source = img[i]
            owner = account(source["OriginalLandingURL"])
            split = "held" if int(hashed("independent-creator-split-v2/"+owner)[:8],16) % 100 < 32 else "train"
            limit = quota[split=="held"] * multiple
            if tally[split] >= limit:
                continue
            tally[split] += 1
            selected.append({"source": source, "class": c, "masks": available[c][i], "split": split, "author_bucket": owner})
            seen.add(i)
    return selected


def pull(url, path, limit):
    if path.exists():
        return path.read_bytes()
    with urlopen(url, timeout=15) as response:
        blob = response.read(limit+1)
    if len(blob)>limit:
        raise ValueError("oversized source")
    path.write_bytes(blob)
    return blob


def acquire(entry, cache):
    source = entry["source"]
    i = source["ImageID"]
    try:
        html = pull(source["OriginalLandingURL"], cache / f"{i}.html", 4_000_000)
        proof = rights(source, html)
        pull(f"{MIRROR}/{i}.jpg", cache / f"{i}.jpg", 8_000_000)
        pull(proof["flickr_photo"], cache / f"{i}.flickr.jpg", 8_000_000)
    except (HTTPError, URLError, OSError, ValueError, KeyError) as err:
        return {"id":i,"status":"unavailable_or_rights_unconfirmed","error":str(err)}
    return {"id":i,"status":"verified_rights_downloaded","proof":proof,**entry}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("inputs","prior","cache","receipt"):
        p.add_argument(k,type=Path)
    p.add_argument("--pool-multiple",type=int,default=2)
    args=p.parse_args()
    args.cache.mkdir(parents=True,exist_ok=True)
    entries=selected_pool(args.inputs,args.prior,args.pool_multiple)
    with ThreadPoolExecutor(max_workers=14) as executor:
        evidence=list(executor.map(lambda e: acquire(e,args.cache),entries))
    args.receipt.write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in evidence))
    print(Counter(r["status"] for r in evidence))
    print(Counter((r.get("class"),r.get("split")) for r in evidence if "class" in r))
if __name__=="__main__":
    main()
