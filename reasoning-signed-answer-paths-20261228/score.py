"""Measure finite completed-path class mass without renormalizing away other outputs."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path

from build import HERE, LABELS, load_panel, sha


def load_bound(data):
    manifest = json.loads((data/"MANIFEST.json").read_bytes())
    material = {}
    for name, digest in manifest["files"].items():
        raw = (data/name).read_bytes()
        if sha(raw) != digest:
            raise ValueError(f"fixture digest mismatch: {name}")
        material[name] = raw
    panel, pins = load_panel()
    if pins != manifest["panel"]:
        raise ValueError("frozen panel provenance differs")
    prompts = {r["id"]: r for r in map(json.loads, gzip.decompress(material["prompts.jsonl.gz"]).splitlines())}
    return manifest, json.loads(material["trees.json"]), prompts, {r["id"]:r for r in panel["dev-key.jsonl.gz"]}


def log_sum(logs):
    largest = max(logs)
    return largest + math.log(sum(math.exp(x-largest) for x in logs))


def score_path(nodes, edge_logp, gold):
    if len(edge_logp) != len(nodes)-1:
        raise ValueError("wrong edge count")
    cumulative = [0.0]
    sibling_logs, class_logs = defaultdict(list), defaultdict(list)
    canonical = None
    for i, (node, value) in enumerate(zip(nodes[1:], edge_logp, strict=True), 1):
        parent = node["parent"]
        if type(value) not in (float, int) or not math.isfinite(value) or value > 0:
            raise ValueError("edge values must be finite nonpositive log probabilities")
        if not 0 <= parent < i:
            raise ValueError("invalid trie layout")
        sibling_logs[parent].append(value)
        result = cumulative[parent] + value
        cumulative.append(result)
        if "label" in node:
            class_logs[node["label"]].append(result)
            if node["label"] == gold and node["canonical"]:
                canonical = result
    if any(log_sum(values) > math.log1p(1e-6) for values in sibling_logs.values()):
        raise ValueError("sibling transition mass exceeds one")
    totals = {label: log_sum(values) for label, values in class_logs.items()}
    coverage_log = log_sum(list(totals.values()))
    if coverage_log > math.log1p(1e-6) or canonical is None:
        raise ValueError("invalid coverage or missing canonical path")
    best = max(totals.values())
    winners = [label for label, value in totals.items() if value == best]
    return {
        "candidate_class_nll": -totals[gold],
        "canonical_surface_given_class_nll": totals[gold] - canonical,
        "canonical_full_nll": -canonical,
        "covered_mass": math.exp(min(coverage_log, 0.0)),
        "other_mass": -math.expm1(min(coverage_log, 0.0)),
        "gold_class_mass": math.exp(totals[gold]),
        "candidate_class_correct": winners == [gold],
    }


def score(data, receipt):
    manifest, trees, prompts, keys = load_bound(data)
    expected = {
        "tree_sha256": manifest["files"]["trees.json"],
        "tokenizer_sha256": manifest["tokenizer_sha256"],
        "prompts_sha256": manifest["files"]["prompts.jsonl.gz"],
        "prompt_protocol": manifest["prompt_protocol"],
    }
    if receipt["binding"] != expected:
        raise ValueError("unbound runtime receipt")
    observations = {row["id"]: row for row in receipt["rows"]}
    if len(observations) != len(receipt["rows"]) or observations.keys() != prompts.keys():
        raise ValueError("expected exactly one row per frozen prompt")
    reports, worlds, triplets = defaultdict(Counter), defaultdict(list), defaultdict(list)
    for ident, row in observations.items():
        meta, key = prompts[ident], keys[ident]
        if row["prompt_token_sha256"] != meta["prompt_token_sha256"]:
            raise ValueError("prompt tokens mismatch")
        gold, lang = key["verdict"], key["language"]
        result = score_path(trees[lang], row["edge_logp"], gold)
        for bucket in ("all", lang, gold, f"depth/{key['matched_depth']}/{gold}"):
            reports[bucket].update({"rows": 1, **result})
        hit = result["candidate_class_correct"]
        worlds[key["group_id"]].append(hit)
        triplets[(key["group_id"],lang, *key["cell"][:2])].append(hit)
    return {"metrics": {bucket: {"rows": r["rows"], **{
                k: v/r["rows"] for k,v in r.items() if k != "rows"}} for bucket,r in reports.items()},
            "worlds": len(worlds), "complete_worlds": sum(all(x) for x in worlds.values()),
            "triplets": len(triplets), "complete_triplets": sum(all(x) for x in triplets.values())}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=HERE/"data")
    p.add_argument("receipt", type=Path)
    a = p.parse_args()
    print(json.dumps(score(a.data, json.loads(a.receipt.read_bytes())), sort_keys=True, indent=2))
