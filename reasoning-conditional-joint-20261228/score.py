"""Score three probability roles and supporting counts, then aggregate by world."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import json
from pathlib import Path
import re


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def index(rows):
    keyed = {item["id"]: item for item in rows}
    if len(keyed) != len(rows):
        raise ValueError("duplicate ID")
    return keyed


def parse_fraction(line):
    if not re.fullmatch(r"[0-9]{1,6}/[1-9][0-9]{0,5}", line):
        return None
    value = Fraction(line)
    return str(value) if str(value) == line else None


def score(keys, predictions):
    keys, preds = index(keys), index(predictions)
    if preds.keys() - keys.keys():
        raise ValueError("unexpected prediction ID")
    cells, stats = defaultdict(dict), defaultdict(Counter)
    for ident, key in keys.items():
        answer = preds.get(ident, {}).get("answer", "")
        rows = [line.strip() for line in answer.splitlines() if line.strip()]
        fractions = [parse_fraction(line) for line in (rows + [""] * 3)[:3]]
        written_counts = rows[3].split() if len(rows) >= 4 else []
        roles = [value == gold for value, gold in zip(fractions, key["fractions"], strict=True)]
        count_right = written_counts == list(map(str, key["counts"]))
        lang = key["language"]
        for name in ("all", lang, key["family"], "rare" if key["rare_stratum"] else "regular"):
            stats[name].update({"rows": 1, "pass_given_tag": roles[0], "tag_given_pass": roles[1],
                                "pass_base_rate": roles[2], "count_trace": count_right,
                                "both_conditionals": all(roles[:2]), "complete": all(roles) and count_right,
                                "prose_present": len(rows) > 4, "missing": ident not in preds})
        code = (lang, key["swapped"])
        group = cells[key["group_id"]]
        if code in group:
            raise ValueError("duplicate counterfactual")
        group[code] = all(roles[:2]), all(roles) and count_right
    worlds, pairs = Counter(), Counter()
    for group in cells.values():
        if set(group) != {(lang, swap) for lang in ("en", "uk") for swap in (0, 1)}:
            raise ValueError("incomplete bilingual world")
        for lang in ("en", "uk"):
            a, b = (group[lang, swap] for swap in (0, 1))
            pairs.update({"pairs": 1, "both_conditionals_in_both_arms": a[0] and b[0],
                          "both_complete": a[1] and b[1]})
        worlds.update({"worlds": 1, "all_conditionals_correct": all(c[0] for c in group.values()),
                       "complete": all(c[1] for c in group.values())})
    return {"rows": stats, "pairs": pairs, "worlds": worlds}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(score(read(args.key), read(args.predictions)), sort_keys=True, indent=2))
