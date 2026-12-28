"""Score true/false/unknown and paired reply-polarity invariance."""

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
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate ID")
    return result


def score(keys, predictions):
    keys, outputs = index(keys), index(predictions)
    if outputs.keys() - keys.keys():
        raise ValueError("unexpected ID")
    rows, cells, worlds = defaultdict(Counter), defaultdict(dict), defaultdict(list)
    for ident, key in keys.items():
        answer = outputs.get(ident, {}).get("answer", "")
        first = next((line.strip() for line in answer.splitlines() if line.strip()), "")
        label = unicodedata.normalize("NFC", first).casefold().strip(' «»".!')
        correct = label == key["label"]
        for bucket in (
            "all",
            key["language"],
            key["verdict"],
            f"depth/{key['matched_depth']}",
        ):
            rows[bucket].update(rows=1, correct=correct, missing=ident not in outputs)
        group = key["group_id"], key["language"], key["target"]
        cells[group][key["swap"], key["echo"]] = (correct, label, key["verdict"])
        worlds[key["group_id"]].append(correct)
    pairs = defaultdict(Counter)
    for cell in cells.values():
        if set(cell) != {(0, 0), (0, 1), (1, 0), (1, 1)}:
            raise ValueError("incomplete intervention grid")
        for arm, left, right in [
            *[("reply_echo", (i, 0), (i, 1)) for i in (0, 1)],
            *[("rule_sign", (0, i), (1, i)) for i in (0, 1)],
        ]:
            a, b = cell[left], cell[right]
            kind = "flip" if a[2] != b[2] else "invariant"
            pairs[f"{arm}/{kind}"].update(
                pairs=1, both_correct=a[0] and b[0], output_changed=a[1] != b[1]
            )
    if any(len(values) != 24 for values in worlds.values()):
        raise ValueError("incomplete world")
    return {
        "rows": rows,
        "pairs": pairs,
        "worlds": len(worlds),
        "complete_worlds": sum(all(rows) for rows in worlds.values()),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", type=Path, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--predictions", type=Path)
    mode.add_argument("--reply-only", action="store_true")
    a = p.parse_args()
    keys = read(a.key)
    predictions = (
        [{"id": k["id"], "answer": k["reply_only"]} for k in keys]
        if a.reply_only
        else read(a.predictions)
    )
    print(json.dumps(score(keys, predictions), sort_keys=True, indent=2))
