"""Score signed outputs, decisive swaps and irrelevant-sign invariance."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import unicodedata


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def index(rows):
    table = {row["id"]: row for row in rows}
    if len(table) != len(rows):
        raise ValueError("duplicate ID")
    return table


def score(keys, outputs):
    keys, outputs = index(keys), index(outputs)
    if outputs.keys() - keys.keys():
        raise ValueError("unexpected ID")
    metrics, grids, worlds, forms = (
        defaultdict(Counter),
        defaultdict(dict),
        defaultdict(list),
        defaultdict(dict),
    )
    for ident, k in keys.items():
        text = outputs.get(ident, {}).get("answer", "")
        line = next((x.strip() for x in text.splitlines() if x.strip()), "")
        prediction = unicodedata.normalize("NFC", line).casefold().strip(' «»".!')
        right = prediction == k["label"]
        group, lang, form, target = k["group_id"], k["language"], k["form"], k["target"]
        for bucket in (
            "all",
            lang,
            form,
            k["verdict"],
            f"{form}/{k['verdict']}",
            f"depth/{k['matched_depth']}",
        ):
            metrics[bucket].update(rows=1, correct=right, missing=ident not in outputs)
        grids[group, lang, form, target][k["relevant"], k["distractor"]] = (
            prediction,
            right,
            k["verdict"],
        )
        forms[group, lang, target, k["relevant"], k["distractor"]][form] = (
            right,
            prediction,
        )
        worlds[group].append(right)
    paired = defaultdict(Counter)
    for (_, _, form, _), cell in grids.items():
        if set(cell) != {(0, 0), (0, 1), (1, 0), (1, 1)}:
            raise ValueError("incomplete sign grid")
        for axis, comparisons in (
            ("relevant", [((0, i), (1, i)) for i in (0, 1)]),
            ("distractor", [((i, 0), (i, 1)) for i in (0, 1)]),
        ):
            for l, r in comparisons:
                a, b = cell[l], cell[r]
                kind = "flip" if a[2] != b[2] else "invariant"
                paired[f"{form}/{axis}/{kind}"].update(
                    pairs=1, both_correct=a[1] and b[1], prediction_changed=a[0] != b[0]
                )
    for arm in forms.values():
        if set(arm) != {"canonical", "alternate"}:
            raise ValueError("incomplete wording match")
        a, b = arm["canonical"], arm["alternate"]
        paired["wording"].update(
            pairs=1,
            both_correct=a[0] and b[0],
            lost=a[0] and not b[0],
            gained=b[0] and not a[0],
            prediction_changed=a[1] != b[1],
        )
    if any(len(rows) != 48 for rows in worlds.values()):
        raise ValueError("incomplete world")
    return {
        "rows": metrics,
        "pairs": paired,
        "worlds": len(worlds),
        "complete_worlds": sum(all(rows) for rows in worlds.values()),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", type=Path, required=True)
    p.add_argument("--predictions", type=Path, required=True)
    args = p.parse_args()
    print(
        json.dumps(
            score(read(args.key), read(args.predictions)), sort_keys=True, indent=2
        )
    )
