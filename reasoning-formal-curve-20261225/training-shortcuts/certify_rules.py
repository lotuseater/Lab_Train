"""Certify mandatory rules with one exact deletion check per settled rule."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path

from audit import HERE, PINS, ROOT, load, pinned_train
from feature_audit import SCREEN_PIN, W72_PINS, bucket_depth
from support import HELD_PINS

FEATURE_PIN = "6978e8749a2699caaea8318b0df8258336d620bfde61ad9a886de8230468ac2c"
# These English records are one copy of each bilingual formal case.
DEEP = {
    "pilot": ("3881cfa66900467114c5f008b2dedb2c3f20ac8149055cc21c86814aa25f9b09",
              "400bb19aff0b9a5537bc07e7edfa96c620eef5003611bdfe12fecf3fd030bbb0"),
    "confirmation": ("cd1112a09cea8278129099311f32febf9e099cedab9e788df144e6a096ac7f86",
                     "71d5fd7d32fc7454d81b2fdcee9425f8a9b0359fb42381684ce6f3e104a9a622"),
}
LABELS = ("false", "true", "unknown")


def certified(module, row):
    """Return the exact original verdict and mandatory rule slot indices."""
    _, q = row["question"]
    person, trait = q["who"], q["trait"]
    fixed, rules = [], []
    for index, statement in enumerate(row["statements"]):
        clauses = module.to_cnf([statement], person)
        if statement[0] in {"r_fact", "r_not"}:
            fixed.extend(clauses)
        else:
            clause, = clauses
            rules.append((index, clause))
    all_rules = [clause for _, clause in rules]
    can_true = module.models(fixed + all_rules, [(trait, True)])
    can_false = module.models(fixed + all_rules, [(trait, False)])
    gold = {(True, False): "true", (False, True): "false",
            (True, True): "unknown", (False, False): "inconsistent"}[can_true, can_false]
    if gold != row["answer"] or gold not in {"true", "false"}:
        return gold, None
    contrary = [(trait, gold == "false")]
    necessary = [index for pos, (index, _) in enumerate(rules)
                 if module.models(fixed + all_rules[:pos] + all_rules[pos + 1:], contrary)]
    return gold, necessary


def pinned(module, path, expected):
    if module.sha(path) != expected:
        raise ValueError(f"changed input: {path}")
    return module.read(path)


def views(module):
    for split, check in W72_PINS.items():
        rows = pinned(module, ROOT / "w72" / f"{split}.jsonl.gz", check)
        yield f"w72/{split}", (r for r in rows if r["subject"] == "logic")
    yield "tollens/train", pinned_train(module)
    for name, check in HELD_PINS["w72-tollens"].items():
        yield f"tollens/{name.removesuffix('-key.jsonl.gz')}", pinned(module, module.HERE / "data" / name, check)
    source = HERE / "data/AUDIT.json"
    if module.sha(source) != SCREEN_PIN:
        raise ValueError("changed #347 manifest")
    screened = json.loads(source.read_text())["files"]
    for name, receipt in sorted(screened.items()):
        if name.startswith("logic-"):
            yield f"screened/{name.removesuffix('.jsonl.gz')}", pinned(module, HERE / "data" / name, receipt["sha256"])
    yield "feature-twins/train", pinned(module, HERE / "data/feature-twins-train.jsonl.gz", FEATURE_PIN)
    for split, (native_pin, key_pin) in DEEP.items():
        folder = ROOT.parent / "reasoning-deep-composition-20261229/data"
        records = pinned(module, folder / f"{split}-english-oracle.jsonl.gz", native_pin)
        keys = {r["id"]: r for r in pinned(module, folder / f"{split}-key.jsonl.gz", key_pin)
                if r["language"] == "en"}
        yield f"deep/{split}", (dict(row, depth=keys[row["id"]]["depth"], depth_kind="inference-rounds")
                               for row in records)


def label_summary(rows):
    counts = Counter(r["answer"] for r in rows)
    n = len(rows)
    return dict(rows=n, label_counts={label: counts[label] for label in LABELS},
                label_shares={label: counts[label] / n for label in LABELS})


def certify_view(module, source, records):
    output = []
    groups = defaultdict(list)
    for row in records:
        world = row.get("world_id")
        if world is None:
            world = f"w72/{row['seed']}/{row['split']}/{row['index']}"
        exact, necessary = certified(module, row)
        kind = row.get("depth_kind", "structural" if source.startswith("w72/") else "witness-rules")
        if (source.startswith("screened/") and row["family"] == "broken") or row.get("family") == "path-broken":
            kind = "intact-twin-witness-rules"
        depth = bucket_depth(row)
        item = dict(source=source, id=row.get("id", world), world_id=world, depth_kind=kind,
                    stated_depth=depth, answer=row["answer"], exact_verdict=exact,
                    mandatory_rules=None if necessary is None else len(necessary),
                    mandatory_statement_indices=necessary)
        if "matched_denial_id" in row:
            item["matched_denial_id"] = row["matched_denial_id"]
        output.append(item)
        if row.get("group_id"):
            groups[row["group_id"]].append(item)

    # Assign each matched contrast its settled partner's stratum. The unknown
    # member still has no certificate of its own.
    pairs = []
    for group, items in groups.items():
        decided = [r for r in items if r["mandatory_rules"] is not None]
        unknown = [r for r in items if r["answer"] == r["exact_verdict"] == "unknown"]
        if len(items) == 2 and len(decided) == len(unknown) == 1:
            d, u = decided[0], unknown[0]
            pairs.append(dict(group_id=group, world_id=d["world_id"], settled_id=d["id"],
                              unknown_id=u["id"], settled_label=d["answer"], mandatory_rules=d["mandatory_rules"]))
    return output, pairs


def summary(rows, pairs):
    by_depth, raw_bins, paired_bins, paired_worlds = (defaultdict(list), defaultdict(list),
                                                    defaultdict(Counter), defaultdict(set))
    aligned = Counter()
    for row in rows:
        by_depth[str(row["stated_depth"])].append(row)
        n = row["mandatory_rules"]
        bin_id = str(n) if n is not None else "unknown" if row["answer"] == row["exact_verdict"] else "mismatch"
        raw_bins[bin_id].append(row)
        aligned.update(rows=1, exact_agreement=int(row["answer"] == row["exact_verdict"]),
                       certified=int(n is not None))
    for pair in pairs:
        cell = f"{pair['mandatory_rules']}/{pair['settled_label']}-vs-unknown"
        paired_bins[cell].update(pairs=1, **{pair["settled_label"]: 1, "unknown": 1})
        paired_worlds[cell].add(pair["world_id"])
    comparisons = {}
    for depth, items in by_depth.items():
        decided = [r for r in items if r["mandatory_rules"] is not None]
        ratios = [Fraction(r["mandatory_rules"], r["stated_depth"]) for r in decided if r["stated_depth"]]
        comparisons[depth] = dict(label_summary(items), certified=len(decided),
                                  mean_mandatory=sum(r["mandatory_rules"] for r in decided) / len(decided)
                                  if decided else None,
                                  mean_mandatory_over_stated=float(sum(ratios) / len(ratios)) if ratios else None)
    return dict(aligned=aligned, stated_depth=comparisons,
                certified_bins={key: label_summary(items) for key, items in raw_bins.items()},
                paired_bins={key: dict(counter, unique_worlds=len(paired_worlds[key]))
                             for key, counter in paired_bins.items()})


def build(out):
    module = load("w72-tollens")
    out.mkdir(exist_ok=True, parents=True)
    output, cohorts, reports = [], [], {}
    for name, records in views(module):
        rows, pairs = certify_view(module, name, records)
        if len({r["id"] for r in rows}) != len(rows):
            raise ValueError(f"duplicate row in {name}")
        reports[name] = summary(rows, pairs)
        output.extend(rows)
        cohorts.extend(dict(pair, source=name) for pair in pairs)
    held = {r["id"]: r for r in output if r["source"] == "tollens/held"}
    path_pairs = []
    for edited in (r for r in output if r["source"] == "tollens/path-control"):
        intact = held[edited["matched_denial_id"]]
        if intact["mandatory_rules"] is None or edited["answer"] != edited["exact_verdict"] or (
                intact["world_id"] != edited["world_id"]):
            raise ValueError(f"invalid held path pair: {edited['id']}")
        path_pairs.append(dict(source="tollens/held-path-contrast", group_id=edited["id"],
                               world_id=intact["world_id"], settled_id=intact["id"], unknown_id=edited["id"],
                               settled_label=intact["answer"], mandatory_rules=intact["mandatory_rules"]))
    cohorts.extend(path_pairs)
    path_counts = Counter(str(r["mandatory_rules"]) for r in path_pairs)
    files = {"mandatory-rule-ledger.jsonl.gz": module.write(out / "mandatory-rule-ledger.jsonl.gz", output),
             "balanced-contrast-groups.jsonl.gz": module.write(out / "balanced-contrast-groups.jsonl.gz", cohorts)}
    (out / "CERTIFIED-RULES.json").write_text(json.dumps(
        dict(sources=reports, files=files, held_path_pairs_by_mandatory_rules=path_counts,
             input_pins=dict(w72=W72_PINS, train=PINS["w72-tollens"],
                             tollens_held=HELD_PINS["w72-tollens"], screened_manifest=SCREEN_PIN,
                             feature_twins=FEATURE_PIN, deep=DEEP)), sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", default=HERE / "data", type=Path)
    build(cli.parse_args().out)
