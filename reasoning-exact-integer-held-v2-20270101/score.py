"""Score exact held-v2 answers and report complete independent clusters."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from audit import read

CANONICAL = re.compile(r"(?:0|-?[1-9][0-9]*|unknown)")


def score(predictions):
    keys = read("held-key.jsonl")
    guesses = {}
    for prediction in predictions:
        identifier = prediction["id"]
        if identifier in guesses:
            raise ValueError(f"Duplicate ID: {identifier}")
        answer = prediction["answer"]
        guesses[identifier] = answer.strip() if isinstance(answer, str) else ""
    if guesses.keys() != {key["id"] for key in keys}:
        raise ValueError("Prediction IDs must exactly cover the held panel")
    strata = defaultdict(Counter)
    clusters = defaultdict(list)
    for key in keys:
        answer = guesses[key["id"]]
        valid = bool(CANONICAL.fullmatch(answer))
        right = valid and answer == key["answer"]
        classes = "unknown" if key["answer"] == "unknown" else "decided"
        arm = "alias" if key["source_alias"] else "nonalias"
        for name in ("all", classes, f'{key["lang"]}/{key["band"]}/{key["gap_bucket"]}/{key["op"]}/{arm}/{classes}'):
            strata[name].update(rows=1, exact=int(right), valid_format=int(valid))
        clusters[key["cluster"]].append(right)
    return {"strata": dict(strata), "clusters": len(clusters),
            "complete_clusters": sum(all(correct) for correct in clusters.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    args = parser.parse_args()
    with args.predictions.open(encoding="utf-8") as stream:
        print(json.dumps(score(map(json.loads, stream)), sort_keys=True, indent=2))
