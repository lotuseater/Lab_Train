"""Score literal long2 replies by task, length and matched bilingual world."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from build import HERE, load


def label(text):
    text = text.strip().casefold().removesuffix(".")
    chance = re.fullmatch(r"(100|[0-9]0|0)\s*(?:%|percent)", text)
    return f"{chance[1]} percent" if chance else text


def score(keys, replies):
    expected = {r["id"]: r for r in keys}
    predictions = {}
    for row in replies:
        ident, answer = row["id"], row["answer"]
        if ident not in expected or ident in predictions or not isinstance(answer, str):
            raise ValueError(f"invalid reply: {ident}")
        predictions[ident] = label(answer)
    cells, pairs = defaultdict(Counter), defaultdict(list)
    for ident, row in expected.items():
        lang = ident.rsplit("/", 1)[1]
        subject = row["subject"]
        answer = predictions.get(ident)
        correct = answer == label(row["answer"])
        for cell in (lang, f"{lang}/{subject}", f"{lang}/{subject}/{row['statement_count']}"):
            cells[cell].update(rows=1, exact=int(correct), missing=int(ident not in predictions))
            if subject == "counts" and "prefix8" in row:
                cells[cell].update(prefix8_wrong=int(answer == str(row["prefix8"]) and not correct))
        pairs[subject, row["world_id"]].append(correct)
    paired = defaultdict(Counter)
    for (subject, _), values in pairs.items():
        if len(values) != 2:
            raise ValueError("incomplete bilingual key")
        paired[subject].update(worlds=1, both_right=int(all(values)))
    return dict(cells=cells, bilingual=paired)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--predictions", type=Path, required=True)
    args = cli.parse_args()
    module = load("w72-tollens")
    manifest = json.loads((HERE / "data/MANIFEST.json").read_text())["files"]
    keys = []
    for name in ("long2.jsonl.gz", "long2-uk-key.jsonl.gz"):
        path = HERE / "data" / name
        if module.sha(path) != manifest[name]["sha256"]:
            cli.error(f"changed key: {name}")
        keys.extend(module.read(path))
    print(json.dumps(score(keys, module.read(args.predictions)), indent=2, sort_keys=True))
