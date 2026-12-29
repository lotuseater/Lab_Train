"""Score frozen #351 predictions by independently certified merge requirements."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from panel import HERE, clean_replies, compare, load, score, VERDICTS

LEDGER = HERE.parent / "reasoning-formal-curve-20261225/training-shortcuts/data/rule-merge-ledger.jsonl.gz"
LEDGER_PIN = "194c45b0433d7abc04e4c0750bfa1864dd652e8f433de22541b6ff816bb991e9"
KEY_PINS = {
    "pilot": "400bb19aff0b9a5537bc07e7edfa96c620eef5003611bdfe12fecf3fd030bbb0",
    "confirmation": "71d5fd7d32fc7454d81b2fdcee9425f8a9b0359fb42381684ce6f3e104a9a622",
}
CLASSES = ("specific-merge-required", "alternative-merge-required", "merge-not-certified")


def strata(split, keys, ledger):
    worlds = defaultdict(list)
    for row in keys:
        worlds[row["world_id"]].append(row)
    intact_en = {}
    for world, rows in worlds.items():
        if {(r["language"], r["intact"]) for r in rows} != {
            ("en", True), ("en", False), ("uk", True), ("uk", False)
        } or len(rows) != 4:
            raise ValueError(f"incomplete held world: {world}")
        intact_en[world] = next(r for r in rows if r["intact"] and r["language"] == "en")
    seen = {}
    for cert in ledger:
        if cert["source"] != f"deep/{split}" or cert["answer"] == "unknown":
            continue
        world = cert["world_id"]
        original = intact_en.get(world)
        if (world in seen or original is None or cert["id"] != original["id"]
                or cert["stated_depth"] != original["depth"]
                or cert["exact_verdict"] != original["answer"]
                or cert["answer"] != original["answer"]):
            raise ValueError(f"mismatched intact certificate: {world}")
        specific, required = cert["mandatory_branch_merges"], cert["branch_merge_class_required"]
        if type(specific) is not int or specific < 0 or type(required) is not bool or (specific and not required):
            raise ValueError(f"invalid merge distinction: {world}")
        seen[world] = CLASSES[0] if specific else CLASSES[1] if required else CLASSES[2]
    if set(seen) != set(worlds):
        raise ValueError("held worlds and merge certificates do not match")
    groups = defaultdict(list)
    for world, rows in worlds.items():
        groups[seen[world]].extend(rows)
    return groups


def evaluate(split, keys, ledger, predictions, baseline=None):
    groups = strata(split, keys, ledger)
    overall = score(keys, predictions)
    if baseline is not None:
        overall["paired_vs_baseline"] = compare(keys, baseline, predictions)
    answers = clean_replies(keys, predictions)
    by_merge = {}
    for label in CLASSES:
        rows = groups[label]
        ids = {row["id"] for row in rows}
        by_gold = defaultdict(Counter)
        for r in rows:
            reply = answers.get(r["id"])
            cell = f'{r["language"]}/depth-{r["depth"]}/{r["answer"]}'
            by_gold[cell].update(rows=1, correct=int(reply == VERDICTS[r["language"]][r["answer"]]),
                                 missing=int(r["id"] not in answers))
        outputs = [r for r in predictions if r["id"] in ids]
        view = score(rows, outputs)
        view["by_language_depth_gold"] = by_gold
        if baseline is not None:
            view["paired_vs_baseline"] = compare(rows, [r for r in baseline if r["id"] in ids], outputs)
        by_merge[label] = view
    return dict(split=split, overall=overall, by_merge=by_merge)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=tuple(KEY_PINS), required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    module = load("w72-tollens")
    key = HERE / "data" / f"{args.split}-key.jsonl.gz"
    if module.sha(key) != KEY_PINS[args.split] or module.sha(LEDGER) != LEDGER_PIN:
        parser.error("frozen held key or merge ledger changed")
    result = evaluate(args.split, list(module.read(key)), module.read(LEDGER),
                      list(module.read(args.predictions)),
                      list(module.read(args.baseline)) if args.baseline else None)
    result.update(held_key_sha256=KEY_PINS[args.split], merge_ledger_sha256=LEDGER_PIN)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
