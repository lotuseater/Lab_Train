"""Score bilingual verdicts, evidence certificates, and complete contrast worlds."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re

from build import ATOM, LABELS


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def certificate(line, key):
    if key["verdict"] == "unknown":
        items = re.split(r",\s*", line.strip())
        if not all(re.fullmatch(rf"[1-9][0-9]*={ATOM}", item) for item in items):
            return False
        supplied = dict(item.split("=") for item in items)
        missing = key["exit_missing"]
        return (len(supplied) == len(items) and supplied.keys() == missing.keys()
                and all(code in missing[rule] for rule, code in supplied.items()))
    if not re.fullmatch(r"[1-9][0-9]*(?:,\s*[1-9][0-9]*)*", line.strip()):
        return False
    numbers = list(map(int, line.split(",")))
    if len(numbers) != len(set(numbers)):
        return False
    reached = set(key["facts"])
    for n in numbers:
        if n > len(key["rules"]):
            return False
        premises, result = key["rules"][n-1]
        if not set(premises) <= reached:
            return False
        reached.add(result)
    target = ("-" if key["verdict"] == "false" else "") + key["query"]
    return target in reached


def index(rows):
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate ID")
    return result


def score(keys, predictions):
    keys, outputs = index(keys), index(predictions)
    if outputs.keys() - keys.keys():
        raise ValueError("unexpected output ID")
    diagnostics, worlds, cells = defaultdict(Counter), defaultdict(dict), defaultdict(dict)
    for ident, key in keys.items():
        response = outputs.get(ident, {}).get("answer", "")
        rows = [line.strip() for line in response.splitlines() if line.strip()]
        verdict = rows[0].casefold().strip('«»".!') if rows else ""
        right = verdict == LABELS[key["language"]][key["verdict"]]
        checked = len(rows) >= 2 and certificate(rows[1], key)
        explanation = len(rows) > 2
        for name in ("all", key["language"], key["family"], f"verdict/{key['verdict']}"):
            diagnostics[name].update({"rows": 1, "verdict": right,
                                      "joint_verdict_certificate": right and checked,
                                      "prose_present": explanation, "missing": ident not in outputs})
        correct = right and checked
        worlds[key["group_id"]][ident] = correct
        cells[key["group_id"], key["language"]][tuple(key["cell"])] = correct
    pairs = defaultdict(Counter)
    for grid in cells.values():
        for (branch, fact, swap, sign), correct in grid.items():
            if swap == 0:
                pairs["operand"].update({"pairs": 1, "complete": correct and grid[branch, fact, 1, sign]})
            if branch == 0:
                pairs["branch"].update({"pairs": 1, "complete": correct and grid[1, fact, swap, sign]})
    return {"rows": diagnostics, "pairs": pairs, "worlds": len(worlds),
            "complete_worlds": sum(all(rows.values()) for rows in worlds.values())}


def example(key):
    if key["verdict"] == "unknown":
        line = ", ".join(f"{rule}={codes[0]}" for rule, codes in key["exit_missing"].items())
    else:
        line = ", ".join(map(str, key["reference_proof"]))
    return LABELS[key["language"]][key["verdict"]] + "\n" + line


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(score(read(args.key), read(args.predictions)), indent=2, sort_keys=True))
