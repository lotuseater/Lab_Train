"""Offline held-only stress test. Keep this separate from the direction score."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from build import LABELS, TEXT, match, parsed_verdict
from score import index, read

ROOT = Path(__file__).resolve().parent / "data"
PINS = {
    "input": "46b935773dd4e2881e49cab11fca4cc7fc69db22cdb69ffc531a6a9094cdfdc2",
    "key": "14fb2590060b7b7e2bd6d3eb8b94b885227e6b213b8bf04227d87f24695085ea",
}


def source(name):
    path = ROOT / f"held-{name}.jsonl.gz"
    if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[name]:
        raise ValueError("unexpected held file")
    return index(read(path))


def inspect(prompt):
    """Read the rule and the single fact on the nonqueried mark."""
    lines = prompt.splitlines()
    lang = next(lang for lang in LABELS if lines[-1] == TEXT["held", lang][5])
    t = TEXT["held", lang]
    query = match(t[3], lines[-2])
    negative = query is None
    query = query or match(t[4], lines[-2])
    body = list(enumerate(lines[1:-2], 1))
    rule, = [r for _, line in body if (r := match(t[1], line))]
    facts = [(i, f) for i, line in body if (f := match(t[2], line))]
    probe, = [f for _, f in facts if f["col"] != query["col"]]
    reverse = rule["a"] == query["col"]
    active = probe["v"] == rule["t" if reverse else "s"]
    # Deliberately ignores both readings on the queried mark.
    guess = "unknown" if active == reverse else ("true" if reverse == negative else "false")
    edits = []
    for i, fact in facts:
        if fact["col"] == query["col"] and fact["v"] != query["v"]:
            variant = lines.copy()
            variant[i] = t[2].format(**dict(fact, v=query["v"]))
            edits.append("\n".join(variant))
    return lang, guess, edits


def panel():
    inputs, keys = source("input"), source("key")
    if inputs.keys() != keys.keys() or len(inputs) != 288:
        raise ValueError("incomplete panel")
    records = {}
    for name, row in inputs.items():
        base = row["prompt"]
        lang, guess, edits = inspect(base)
        t = TEXT["held", lang]
        gold = parsed_verdict(base, t)
        if len(edits) != 2 or gold != keys[name]["verdict"] or guess != gold:
            raise ValueError("base mismatch")
        for variant, prompt in enumerate([base, *edits]):
            verdict = parsed_verdict(prompt, t)
            if variant and (sum(a != b for a, b in zip(base, prompt, strict=True)) != 1
                            or inspect(prompt)[1] != guess or verdict == "unknown"):
                raise ValueError("bad witness")
            ident = hashlib.sha256(prompt.encode()).hexdigest()
            if ident in records:
                raise ValueError("duplicate prompt")
            records[ident] = (prompt, name, variant, LABELS[lang][verdict])
    return records


def score(records, predictions):
    outputs = index(predictions)
    if outputs.keys() != records.keys():
        raise ValueError("prediction ID mismatch")
    triples = {}
    for ident, (_, name, variant, label) in records.items():
        answer = outputs[ident]["answer"]
        first = next((s.strip() for s in answer.splitlines() if s.strip()), "")
        triples.setdefault(name, {})[variant] = (label, first.casefold().strip(' «»"!.') == label)
    counts = Counter()
    for group in triples.values():
        label, ok = group[0]
        counts["base_correct"] += ok
        counts["all_three_correct"] += all(right for _, right in group.values())
        for i in (1, 2):
            target, right = group[i]
            kind = "flip" if target != label else "invariant"
            counts[kind] += 1
            counts[kind + "_both_correct"] += ok and right
    return dict(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--export", type=Path)
    mode.add_argument("--predictions", type=Path)
    mode.add_argument("--shortcut", action="store_true")
    args = parser.parse_args()
    records = panel()
    if args.export:
        with args.export.open("x", encoding="utf-8") as out:
            for ident, (prompt, *_) in sorted(records.items()):
                print(json.dumps(dict(id=ident, prompt=prompt), ensure_ascii=False), file=out)
    else:
        if args.shortcut:
            predictions = []
            for ident, (prompt, *_) in records.items():
                lang, guess, _ = inspect(prompt)
                predictions.append(dict(id=ident, answer=LABELS[lang][guess]))
        else:
            predictions = read(args.predictions)
        print(json.dumps(score(records, predictions), sort_keys=True))
