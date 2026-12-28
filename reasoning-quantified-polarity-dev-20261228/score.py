"""Score polarity classes, both counterfactual answers, and complete worlds."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import unicodedata


def read(path):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def index(rows):
    table = {r["id"]: r for r in rows}
    if len(table) != len(rows):
        raise ValueError("duplicate ID")
    return table


def score(keys, predictions):
    keys, pred = index(keys), index(predictions)
    if pred.keys()-keys.keys():
        raise ValueError("unexpected prediction")
    cells, buckets, complete = defaultdict(dict), defaultdict(Counter), defaultdict(list)
    for identifier,k in keys.items():
        answer = pred.get(identifier,{}).get("answer","")
        line = next((x.strip() for x in answer.splitlines() if x.strip()),"")
        guessed = unicodedata.normalize("NFC",line).casefold().strip(' «»\".!')
        right = guessed==k["label"]
        for name in ("all",k["language"],f"mode/{k['mode']}",f"{k['mode']}/{k['verdict']}"):
            buckets[name].update({"rows":1,"class_correct":right,
                                  "literal_correct":answer.strip()==k["label"],
                                  "missing":identifier not in pred})
        cells[k["world"],k["condition"],k["mode"],k["language"]][k["arm"]] = guessed,right
        complete[k["world"]].append(right)
    pairs = Counter()
    for v in cells.values():
        if set(v)!={0,1}:
            raise ValueError("incomplete pair")
        a,b = v[0],v[1]
        pairs.update({"pairs":1,"both_correct":a[1] and b[1],"response_changes":a[0]!=b[0]})
    if any(len(v)!=48 for v in complete.values()):
        raise ValueError("incomplete world")
    return {"rows":buckets,"pairs":pairs,"worlds":len(complete),
            "complete_worlds":sum(all(r) for r in complete.values())}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key",type=Path,required=True)
    p.add_argument("--predictions",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(score(read(a.key),read(a.predictions)),indent=2,sort_keys=True))
