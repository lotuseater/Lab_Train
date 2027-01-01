"""Discover and freeze licensed single-instance photo candidates."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import sys

V2 = Path(__file__).resolve().parent.parent / "independent-photo-history-v2"
sys.path.insert(0, str(V2))
from acquire_extension import LICENSE, account, acquire, author, digest, git_read, known, stable, write_jsonl

PRIOR_COMMIT = "75e33c7c40e66a0088e70626d5f9c3f8830a69c0"
PRIOR_SOURCES = "candidates/independent-photo-history-v2/assets/sources.jsonl"
GROUPS = {
    "animals": {
        "Cat", "Dog", "Fox", "Tiger", "Lion", "Giraffe", "Elephant", "Bear", "Brown bear",
        "Polar bear", "Monkey", "Zebra", "Squirrel", "Raccoon", "Owl", "Eagle", "Parrot",
        "Penguin", "Turtle", "Crocodile", "Lizard", "Frog", "Rabbit", "Sea lion", "Deer",
        "Butterfly", "Spider", "Swan", "Dolphin", "Goldfish", "Hippopotamus", "Rhinoceros",
    },
    "made objects": {
        "Sculpture", "Clock", "Train", "Airplane", "Car", "Bicycle", "Boat", "Bus", "Truck",
        "Motorcycle", "Skateboard", "Suitcase", "Umbrella", "Backpack", "Bench", "Teapot",
        "Piano", "Guitar", "Camera", "Traffic light", "Fire hydrant", "Kettle",
        "Street light", "Laptop", "Telephone", "Microwave oven", "Wheelchair", "Toaster",
    },
    "buildings": {"Skyscraper", "Lighthouse", "Building", "House", "Office building", "Castle", "Tower"},
}


def history(repo):
    pins, sources, hashes = known(repo)
    archive = git_read(repo, PRIOR_COMMIT, PRIOR_SOURCES)
    later = [json.loads(line) for line in archive.splitlines()]
    pins["504"] = dict(commit=PRIOR_COMMIT, path=PRIOR_SOURCES, sha256=digest(archive))
    return pins, sources + later, hashes | {int(r["image_dhash64"], 16) for r in later}


def discover(repo, upstream, cap):
    _, previous, _ = history(repo)
    ids = {r["photo_id"] for r in previous}
    profiles = {author(r["source_rights"]["creator_profile"]) for r in previous}
    credits = {r["source_rights"]["credit_in_open_images"].casefold() for r in previous}
    originals = {r["source_rights"]["flickr_photo_id"] for r in previous}
    families = {word: family for family, words in GROUPS.items() for word in words}
    with (upstream / "classes.csv").open() as stream:
        classes = {key: word for key, word in csv.reader(stream) if word in families}
    with (upstream / "images.csv").open() as stream:
        sources = {
            r["ImageID"]: r for r in csv.DictReader(stream)
            if r["ImageID"] not in ids and r["Rotation"] == "0.0" and r["License"] == LICENSE
            and account(r["OriginalLandingURL"]) and account(r["OriginalLandingURL"]) not in profiles
            and r["Author"].casefold() not in credits
            and r["OriginalLandingURL"].rstrip("/").rsplit("/", 1)[-1] not in originals
        }
    with (upstream / "labels.csv").open() as stream:
        positives = {
            (r["ImageID"], r["LabelName"]) for r in csv.DictReader(stream)
            if r["ImageID"] in sources and r["LabelName"] in classes
            and r["Source"] == "verification" and r["Confidence"] == "1"
        }
    candidates = defaultdict(list)
    with (upstream / "seg.csv").open() as stream:
        for mask in csv.DictReader(stream):
            image, label = mask["ImageID"], mask["LabelName"]
            if (image, label) not in positives:
                continue
            w = float(mask["BoxXMax"]) - float(mask["BoxXMin"])
            h = float(mask["BoxYMax"]) - float(mask["BoxYMin"])
            if min(w, h) >= .08 and w * h <= .77:
                candidates[image, label].append(mask)
    classes_count = Counter()
    visited = set()
    groups = sorted(candidates.items(), key=lambda row: stable("photo-diverse-v1/" + "/".join(row[0])))
    for (image, label), masks in groups:
        word = classes[label]
        if image in visited or classes_count[word] >= cap:
            continue
        classes_count[word] += 1
        visited.add(image)
        yield dict(id=image, split="train", family=families[word], visual_class=word,
                   source=sources[image], masks=masks, mask_count=1)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("repo", "upstream", "cache", "receipt"):
        cli.add_argument(f"--{name}", type=Path, required=True)
    cli.add_argument("--per-class", type=int, default=15)
    cli.add_argument("--discover-only", action="store_true")
    args = cli.parse_args()
    selected = list(discover(args.repo, args.upstream, args.per_class))
    print(json.dumps(dict(candidates=len(selected), classes=Counter(r["visual_class"] for r in selected))), flush=True)
    if not args.discover_only:
        args.cache.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(max_workers=16) as pool:
            acquired = list(pool.map(lambda row: acquire(row, args.cache), selected))
        write_jsonl(args.receipt, acquired)
        print(json.dumps(Counter(r["status"] for r in acquired)), flush=True)
