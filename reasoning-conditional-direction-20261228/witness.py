"""Offline held-only stress test. Keep this separate from the direction score."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from random import Random
from statistics import quantiles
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


def triple_counts(records, predictions):
    outputs = index(predictions)
    if outputs.keys() != records.keys():
        raise ValueError("prediction ID mismatch")
    triples = {}
    for ident, (_, name, variant, label) in records.items():
        answer = outputs[ident]["answer"]
        first = next((s.strip() for s in answer.splitlines() if s.strip()), "")
        triples.setdefault(name, {})[variant] = (label, first.casefold().strip(' «»"!.') == label)
    for name, variants in triples.items():
        label, base_correct = variants[0]
        counts = Counter(
            base_correct=base_correct,
            all_three_correct=all(right for _, right in variants.values()),
        )
        for i in (1, 2):
            target, right = variants[i]
            kind = "flip" if target != label else "invariant"
            counts[kind] += 1
            counts[kind + "_both_correct"] += base_correct and right
        yield name, counts


def score(records, predictions):
    counts = Counter()
    for _, triple in triple_counts(records, predictions):
        counts.update(triple)
    return dict(counts)


METRICS = {
    "base": "base_correct",
    "flip": "flip_both_correct",
    "invariant": "invariant_both_correct",
    "complete_triplet": "all_three_correct",
}
BOOTSTRAP_SEED = 7978
BOOTSTRAP_REPLICATES = 10_000


def compare(records, candidate, reference):
    """Compare complete paired predictions, resampling whole bilingual worlds."""
    keys = source("key")
    world_sizes = Counter(key["group_id"] for key in keys.values())
    if len(world_sizes) != 18 or set(world_sizes.values()) != {16}:
        raise ValueError("unexpected frozen witness world sizes")

    def by_world(predictions):
        counts = defaultdict(Counter)
        for name, triple in triple_counts(records, predictions):
            world = keys[name]["group_id"]
            counts[world].update(triple)
            counts[world]["triplets"] += 1
        if {world: c["triplets"] for world, c in counts.items()} != world_sizes:
            raise ValueError("incomplete witness worlds")
        return counts

    left, right = by_world(candidate), by_world(reference)
    worlds = sorted(world_sizes)
    cluster_deltas = {metric: [] for metric in METRICS}
    summary = {}
    for metric, correct in METRICS.items():
        denominator = metric if metric in ("flip", "invariant") else "triplets"
        for world in worlds:
            n = left[world][denominator]
            if n <= 0 or right[world][denominator] != n:
                raise ValueError(f"invalid paired denominator: {world}/{metric}")
            cluster_deltas[metric].append((left[world][correct] - right[world][correct], n))
        total = sum(n for _, n in cluster_deltas[metric])
        a = sum(left[w][correct] for w in worlds)
        b = sum(right[w][correct] for w in worlds)
        summary[metric] = {
            "candidate": {"correct": a, "total": total},
            "reference": {"correct": b, "total": total},
            "delta_percentage_points": 100 * (a - b) / total,
        }

    rng = Random(BOOTSTRAP_SEED)
    samples = {metric: [] for metric in METRICS}
    for _ in range(BOOTSTRAP_REPLICATES):
        draw = rng.choices(range(len(worlds)), k=len(worlds))
        for metric, pairs in cluster_deltas.items():
            gain = sum(pairs[i][0] for i in draw)
            total = sum(pairs[i][1] for i in draw)
            samples[metric].append(100 * gain / total)
    for metric, values in samples.items():
        cuts = quantiles(values, n=40, method="inclusive")
        summary[metric]["paired_world_ci95_percentage_points"] = [cuts[0], cuts[-1]]
    return {
        "worlds": len(worlds),
        "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "metrics": summary,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--export", type=Path)
    mode.add_argument("--predictions", type=Path)
    mode.add_argument("--shortcut", action="store_true")
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    if args.reference and not args.predictions:
        parser.error("--reference requires --predictions")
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
        report = (compare(records, predictions, read(args.reference))
                  if args.reference else score(records, predictions))
        print(json.dumps(report, sort_keys=True))
