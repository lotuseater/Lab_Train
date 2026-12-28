"""Reconcile two blind calibration packets with pinned authored annotations."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from build import FORMS, HERE, digest


def read_bytes(content):
    return [json.loads(line) for line in content.splitlines()]


def indexed(rows):
    keyed = {r["id"]: r for r in rows}
    if len(keyed) != len(rows):
        raise ValueError("duplicate ID")
    return keyed


def bits(grade):
    marks = grade["criteria"]
    critical = grade["critical_error"]
    if (not isinstance(marks, list) or len(marks) != 3
            or any(type(mark) is not bool for mark in marks) or type(critical) is not bool):
        raise ValueError("expected three criterion booleans and one critical_error boolean")
    return (*marks, critical)


def accepted(marks):
    return all(marks[:3]) and not marks[3]


def grade_form(data, form, judgments):
    record = json.loads((data/"MANIFEST.json").read_text())
    material = {}
    for kind in ("cards", "key"):
        name = f"{kind}-{form}.jsonl"
        src = (data/name).read_bytes()
        pin = record["files"][name]
        if digest(src) != pin["sha256"]:
            raise ValueError(f"packet or key changed: {name}")
        material[kind] = indexed(read_bytes(src))
    cards, keys = (material[n] for n in ("cards", "key"))
    ratings = indexed(judgments)
    if cards.keys() != keys.keys() or ratings.keys() != keys.keys():
        raise ValueError("ratings must contain exactly one row per card in this form")
    report = {}
    results, worlds = defaultdict(Counter), defaultdict(list)
    for identifier, key in keys.items():
        case, language, variant = (key[k] for k in ("case", "language", "variant"))
        if key["form"] != form or cards[identifier]["language"] != language:
            raise ValueError("bad key binding")
        judgment, true = bits(ratings[identifier]), bits(key["expected"])
        report[case, language, variant] = judgment
        worlds[case].append(judgment == true)
        for name in ("all", language, key["family"], variant):
            results[name].update({
                "cards": 1, "exact_annotation": judgment == true,
                "primary_decision_correct": accepted(judgment) == accepted(true),
                "correct_mark_count": sum(g == w for g, w in zip(judgment, true, strict=True)),
                "false_pass": accepted(judgment) and not accepted(true),
                "false_fail": accepted(true) and not accepted(judgment),
                "contradiction_found": true[-1] and judgment[-1],
                "false_contradiction": not true[-1] and judgment[-1],
            })
    results["worlds"].update({"situations": len(worlds),
                              "all_annotations_correct": sum(all(v) for v in worlds.values())})
    return results, report


def concordance(first, second):
    if first.keys() != second.keys():
        raise ValueError("forms cover different semantic rows")
    agreement = defaultdict(Counter)
    world_ok = defaultdict(list)
    for key, marks in first.items():
        case, lang, _ = key
        other = second[key]
        for name in ("all", lang):
            agreement[name].update({
                "cards": 1, "primary_agrees": accepted(marks) == accepted(other),
                "all_marks_agree": marks == other,
                "critical_error_agrees": marks[-1] == other[-1],
                **{f"criterion_{i+1}_agrees": marks[i] == other[i] for i in range(3)},
            })
        world_ok[case].append(marks == other)
    return {"cards": agreement, "worlds": len(world_ok),
            "worlds_with_all_marks_in_agreement": sum(all(a) for a in world_ok.values())}


def score(data, first, second=None):
    a, one = grade_form(data, "a", first)
    report = {"reviewer_a": a}
    if second is not None:
        b, two = grade_form(data, "b", second)
        report.update({"reviewer_b": b, "between_reviewers": concordance(one, two)})
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=HERE/"data")
    p.add_argument("--a", required=True, type=Path)
    p.add_argument("--b", type=Path)
    args = p.parse_args()
    print(json.dumps(score(args.data, read_bytes(args.a.read_bytes()),
                           read_bytes(args.b.read_bytes()) if args.b else None), indent=2, sort_keys=True))
