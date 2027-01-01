"""Presence-only negative control. The predictor reads three 8x8 gray thumbnails."""
import gzip
import json
from collections import defaultdict
from pathlib import Path

from PIL import Image
from build import digest, read
from build_sequences import marker

HOME = Path(__file__).resolve().parent
ASSETS = HOME.parent / "independent-photo-history-v2/assets"


def require(ok):
    if not ok:
        raise ValueError("invalid photo history assets or pair contract")


def decide(first, second, final, question):
    one = "first marked" in question or "першому" in question
    two = "second marked" in question or "другому" in question
    require(one != two)
    def distance(frame):
        return sum(abs(a-b) for a,b in zip(frame,final))
    chosen, other = (first,second) if one else (second,first)
    return distance(chosen) < distance(other)


def main():
    inventory = json.loads((HOME/"data/MANIFEST.json").read_bytes())
    base = (ASSETS/"MANIFEST.json").read_bytes()
    require(digest(base) == inventory["source_asset_manifest_sha256"])
    for key, expected in json.loads(base)["files"].items():
        require(digest((ASSETS/key).read_bytes()) == expected)
    frames = {}
    def add(im):
        frames[digest(im.tobytes())] = im.convert("L").resize((8,8),Image.Resampling.BOX).tobytes()
    masks = read(ASSETS/"masks.jsonl")
    for src in read(ASSETS/"sources.jsonl"):
        require(src["split"]=="train")
        with Image.open(ASSETS/src["image"]) as image:
            clean = image.convert("RGB")
        add(clean)
        for row in masks:
            if row["photo_id"] == src["photo_id"]:
                for alternate in (True,False):
                    add(marker(clean,row["anchor"],alternate))
    for gap in (0,8,64):
        def records(kind):
            path = f"train/gap-{gap}/{kind}.jsonl.gz"
            raw = (HOME/"data"/path).read_bytes()
            require(digest(raw)==inventory["files"][path]["sha256"])
            result = {x["id"]:x for x in map(json.loads,gzip.decompress(raw).splitlines())}
            require(len(result)==704)
            return result
        inputs,controls = records("inputs"),records("controls")
        def predict(ids,q):
            return decide(frames[ids[0]],frames[ids[1]],frames[ids[-1]],q)
        predicted = {}
        for k,x in inputs.items():
            c = controls[k]
            predicted[k] = [predict(ids,x["question"]) for ids in
                (x["frames"],c["withheld_frames"],c["sham_frames"],inputs[c["donor_id"]]["frames"])]
        labels = records("key")
        result = {}
        for j,arm in enumerate(("own","withheld","sham","opposite_against_original")):
            groups = defaultdict(list)
            for k,p in predicted.items():
                groups[labels[k]["group"]].append(p[j]==(labels[k]["answer"]["status"]=="outlined"))
            require(len(groups)==176 and all(len(v)==4 for v in groups.values()))
            result[arm] = {"rows_correct":sum(sum(v) for v in groups.values()),
                           "quartets_correct":sum(all(v) for v in groups.values())}
        print(json.dumps({"gap":gap,"presence_only":result},sort_keys=True))


if __name__=="__main__":
    main()
