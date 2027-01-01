"""Build a coordinate-free photo-grounding sidecar on the immutable #452 splits."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re

PARENT_MANIFEST_SHA = "9e7238d87a7bf7b9df377d31fd2820187191e6287ef5c28f56bb58a03301d18e"
PARENT_COMMIT = "36e37729515fc9757e29dbe62e5e433c10686aee"
SPLITS = ("train", "held")
LANGUAGES = ("en", "uk")
CATEGORIES = {"/m/015p6": "bird", "/m/01yrx": "cat", "/m/02p5f1q": "coffee cup",
              "/m/0bt9lr": "dog", "/m/0c9ph5": "flower", "/m/07j7r": "tree"}
ACTION = {"en": "Outline", "uk": "Обведіть"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def dump_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")


def load_parent(parent):
    require(sha(parent / "MANIFEST.json") == PARENT_MANIFEST_SHA, "expected the pinned #452 manifest")
    pins = json.loads((parent / "MANIFEST.json").read_text())["files"]
    sources = {r["photo_id"]: r for r in jsonl(parent / "sources.jsonl")}
    names = ["sources.jsonl"]
    names.extend(f"{split}/{part}.jsonl" for split in SPLITS for part in ("input","key","targets"))
    for path in names:
        require(sha(parent / path) == pins[path], f"parent registry mismatch: {path}")
    return sources, pins


def build(parent, text_path, output):
    sources, original_pins = load_parent(parent)
    text_rows = list(csv.DictReader(text_path.open(), delimiter="\t"))
    stats, class_data = Counter(), Counter()
    for split in SPLITS:
        target_rows = jsonl(parent / split / "targets.jsonl")
        targets = {r["target_id"]: r for r in target_rows}
        by_photo = defaultdict(list)
        for t in target_rows:
            by_photo[t["photo_id"]].append(t)
        original_inputs = {r["id"]:r for r in jsonl(parent / split / "input.jsonl")}
        original_keys = jsonl(parent / split / "key.jsonl")
        source_positive = {(k["target_id"],k["language"]):k for k in original_keys if k["status"]=="outlined"}
        texts = {}
        for desc in (d for d in text_rows if d["split"]==split):
            prefix, suffix = desc["target_prefix"].rsplit("-",1)
            matches = [key for key in targets if key.startswith(prefix) and key.endswith("-"+suffix)]
            require(len(matches)==1, f"unresolved target: {desc['target_prefix']}")
            key = matches[0]
            require(key not in texts, f"duplicate description of {key}")
            for phrase in (desc["english"],desc["ukrainian"]):
                require(len(phrase.split())>=3 and not re.search(r"[0-9]|\([^)]+\)|0–1000",phrase),
                        "reference point or coordinate leaked into description")
            texts[key] = {lang: f"{ACTION[lang]} {desc[col]}." for lang,col in zip(LANGUAGES,("english","ukrainian"))}

        inputs, keys, interventions = [],[],[]
        counterpart_roundrobin = Counter()
        positive_by_class = defaultdict(list)
        for target_id in texts:
            positive_by_class[targets[target_id]["class_id"]].append(target_id)

        def row(source_key, prompt, stem):
            uid = stem + "-" + source_key["language"]
            photo = sources[source_key["photo_id"]]
            require(photo["split"] == split, "parent split drift")
            inputs.append({"id":uid,"image":photo["image"],"prompt":prompt})
            key = {k:source_key[k] for k in ("photo_id","group_id","class_id","status","target_id","language")}
            key.update(id=uid,source_row_id=source_key["id"])
            keys.append(key)
            stats[f"{split}/{key['status']}"]+=1
            class_data[f"{split}/{CATEGORIES[key['class_id']]}/{key['status']}"]+=1
            intervention = {"id":uid,"variants":{"no_anchor":None}}
            interventions.append(intervention)
            return key, intervention["variants"]

        for target_id,prompts in texts.items():
            t = targets[target_id]
            possible_donors = [x for x in by_photo[t["photo_id"]] if x["target_id"] != target_id]
            donor = min(possible_donors,key=lambda x:x["target_id"],default=None)
            for lang,prompt in prompts.items():
                source_key = source_positive[target_id,lang]
                key,variants = row(source_key,prompt,"semantic-"+target_id)
                variants["gold_point"] = t["point"]
                if donor:
                    variants["same_photo_wrong_point"] = donor["point"]
                    key["wrong_point_target_id"] = donor["target_id"]
                    stats[f"{split}/wrong_point_rows"] += 1

        absent_photos = set()
        for original in original_keys:
            if original["status"] == "outlined":
                continue
            lang = original["language"]
            stem = "semantic-" + original["id"].rsplit("-",1)[0]
            prompt = original_inputs[original["id"]]["prompt"]
            counterpart = None
            if original["status"] == "target_absent":
                choices = positive_by_class[original["class_id"]]
                if choices:
                    cursor = (original["class_id"],lang)
                    counterpart = choices[counterpart_roundrobin[cursor] % len(choices)]
                    counterpart_roundrobin[cursor] += 1
                    prompt = texts[counterpart][lang]
                else:
                    require(original["class_id"] == "/m/07j7r","unexpected negative without matched positives")
                    prompt = f"{ACTION[lang]} " + ("the tree." if lang=="en" else "дерево.")
            key,variants = row(original,prompt,stem)
            if key["status"] == "target_absent":
                key["absence_annotation"] = original["absence_annotation"]
                variants["misleading_point"] = original["point"]
                if counterpart is not None:
                    key["same_text_positive_id"] = "semantic-"+counterpart+"-"+lang
                    stats[f"{split}/same_text_absence_rows"] += 1
                    absent_photos.add(key["photo_id"])
        stats[f"{split}/same_text_absence_photos"] = len(absent_photos)
        stats[f"{split}/photos"] = len({k["photo_id"] for k in keys})
        stats[f"{split}/positive_targets"] = len(texts)
        stats[f"{split}/positive_photos"] = len({targets[t]["photo_id"] for t in texts})
        causal_pairs = []
        for photo_id, masks in by_photo.items():
            selected = [t["target_id"] for t in masks if t["target_id"] in texts]
            for a,b in combinations(selected,2):
                for lang in LANGUAGES:
                    causal_pairs.append({"photo_id":photo_id,"language":lang,"rows":[f"semantic-{t}-{lang}" for t in (a,b)]})
        stats[f"{split}/same_photo_text_swap_photos"] = len({x["photo_id"] for x in causal_pairs})
        stats[f"{split}/same_photo_text_swap_pairs"] = len(causal_pairs)
        dump_jsonl(output/split/"input.jsonl",inputs)
        dump_jsonl(output/split/"key.jsonl",keys)
        dump_jsonl(output/split/"anchor-interventions.jsonl",interventions)
        dump_jsonl(output/split/"same-photo-pairs.jsonl",causal_pairs)
    manifest = {"parent_commit":PARENT_COMMIT,"parent_manifest_sha256":PARENT_MANIFEST_SHA,
                "referent_annotation_sha256":sha(text_path), "rows":dict(stats), "by_class":dict(class_data),
                "files":{str(p.relative_to(output)):sha(p) for p in sorted(output.rglob("*.jsonl"))}}
    (output/"MANIFEST.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("parent","referents","output"):
        cli.add_argument(n,type=Path)
    a=cli.parse_args()
    build(a.parent,a.referents,a.output)
