"""Annotate rule certificates with independently derived branch merges."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from audit import HERE, load
from certify_rules import pinned, views

CERTIFICATE_PIN = "a1d144958f179c95d3b72b2b8c2e9d78528650492435598ac02a1234d4bb3294"


def branch_merges(row):
    """Find conjunctions whose two derived inputs can be proved independently."""
    person = row["question"][1]["who"]
    seeds = {f["trait"] for slot, f in row["statements"] if slot == "r_fact" and f["who"] == person}
    positives = []
    for index, (slot, attrs) in enumerate(row["statements"]):
        if slot == "r_if":
            positives.append((index, (attrs["trait"],), attrs["trait2"]))
        elif slot == "r_and":
            positives.append((index, (attrs["trait"], attrs["trait2"]), attrs["trait3"]))

    def closure(excluded, blocked=None):
        found = seeds - {blocked}
        while True:
            added = {head for i, premises, head in positives
                     if i != excluded and head != blocked and all(p in found for p in premises)} - found
            if not added:
                return found
            found.update(added)

    found = {}
    for index, premises, _ in positives:
        if len(premises) != 2:
            continue
        a, b = premises
        without = closure(index)
        if not {a, b} <= without:
            category = "not-forward-grounded"
        elif a in seeds or b in seeds:
            category = "fact-premise"
        elif a in closure(index, b) and b in closure(index, a):
            category = "branch-merge"
        else:
            category = "dependent-premises"
        found[index] = category
    return found


def classify(module, row, cert):
    necessary = cert["mandatory_statement_indices"]
    if necessary is None:
        return dict(mandatory_branch_merges=None, mandatory_conjunctions=None,
                    branch_merge_class_required=None)
    tags = branch_merges(row)
    branches = {i for i, kind in tags.items() if kind == "branch-merge"}
    counts = Counter(tags[i] for i in necessary if i in tags)
    query = row["question"][1]
    edited = [statement for i, statement in enumerate(row["statements"]) if i not in branches]
    required = bool(branches) and module.verdict(edited, query["who"], query["trait"]) != cert["exact_verdict"]
    return dict(mandatory_branch_merges=counts["branch-merge"], mandatory_conjunctions=sum(counts.values()),
                mandatory_conjunction_types=dict(counts), branch_merge_class_required=required,
                mandatory_branch_merge_indices=sorted(branches.intersection(necessary)))


def build(out):
    module = load("w72-tollens")
    source = HERE / "data/CERTIFIED-RULES.json"
    if module.sha(source) != CERTIFICATE_PIN:
        raise ValueError("changed certified rules receipt")
    manifest = json.loads(source.read_text())["files"]
    led = "mandatory-rule-ledger.jsonl.gz"
    cohorts = "balanced-contrast-groups.jsonl.gz"
    certs = {(r["source"], r["id"]): r for r in pinned(module, HERE / "data" / led, manifest[led]["sha256"])}
    annotated, summaries = {}, defaultdict(lambda: defaultdict(Counter))
    for name, rows in views(module):
        for row in rows:
            ident = row.get("id") or f"w72/{row['seed']}/{row['split']}/{row['index']}"
            cert = certs[name, ident]
            details = classify(module, row, cert)
            record = dict(cert, **details)
            annotated[name, ident] = record
            if details["mandatory_branch_merges"] is not None:
                depth = str(cert["stated_depth"])
                for cell in ("all", depth):
                    summaries[name][cell].update(
                        settled=1, mandatory_rules=cert["mandatory_rules"],
                        mandatory_conjunctions=details["mandatory_conjunctions"],
                        mandatory_branch_merges=details["mandatory_branch_merges"],
                        rows_with_mandatory_branch_merge=int(details["mandatory_branch_merges"] > 0),
                        rows_requiring_merge_class=int(details["branch_merge_class_required"]))
    if set(annotated) != set(certs):
        raise ValueError("merge annotation did not cover all certificates")
    contrast = []
    for pair in pinned(module, HERE / "data" / cohorts, manifest[cohorts]["sha256"]):
        source = "tollens/held" if pair["source"] == "tollens/held-path-contrast" else pair["source"]
        intact = annotated[source, pair["settled_id"]]
        contrast.append(dict(pair, mandatory_branch_merges=intact["mandatory_branch_merges"],
                             branch_merge_class_required=intact["branch_merge_class_required"]))
    out.mkdir(exist_ok=True, parents=True)
    files = {"rule-merge-ledger.jsonl.gz": module.write(out / "rule-merge-ledger.jsonl.gz", list(annotated.values())),
             "rule-merge-contrasts.jsonl.gz": module.write(out / "rule-merge-contrasts.jsonl.gz", contrast)}
    train, held = (json.loads((HERE / "data/CERTIFIED-RULES.json").read_text())["sources"][k]["stated_depth"]
                   for k in ("w72/train", "w72/held_all"))
    held_depths = [value for key, value in held.items() if int(key) >= 4 and value["certified"]]
    d_count = sum(r["certified"] for r in held_depths)
    answers = dict(w72_train_unknown_bins={k: train[k] for k in ("1", "5")},
                   w72_held_depth_ge_4=dict(rows=sum(r["rows"] for r in held_depths), certified=d_count,
                       mean_mandatory_over_stated=sum(r["certified"] * r["mean_mandatory_over_stated"]
                                                      for r in held_depths) / d_count))
    (out / "MERGE-READOUT.json").write_text(json.dumps(
        dict(parent_receipt_sha256=CERTIFICATE_PIN, sources=summaries, followup=answers, files=files),
        indent=2, sort_keys=True) + "\n")


def score(rows, predictions):
    index = {r["id"]: r for r in rows}
    answers = {}
    for r in predictions:
        if r["id"] not in index or r["id"] in answers or not isinstance(r["answer"], str):
            raise ValueError(f"invalid raw reply: {r['id']}")
        raw = r["answer"].strip().casefold()
        answers[r["id"]] = raw.removesuffix(".") if re.fullmatch(r"(true|false|unknown)\.?", raw) else None
    result = defaultdict(Counter)
    for row in rows:
        reply = answers.get(row["id"])
        n = row["mandatory_rules"]
        merges = row["mandatory_branch_merges"]
        gold = row["answer"]
        cells = (f"mandatory/{n}/gold/{gold}", f"branch-merges/{merges}/gold/{gold}",
                 f"merge-class/{row['branch_merge_class_required']}/gold/{gold}")
        for name in cells:
            result[name].update(rows=1, correct=int(reply == gold), missing=int(row["id"] not in answers),
                                wrong_unknown=int(reply == "unknown" and gold != "unknown"))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "data")
    readout = sub.add_parser("score")
    readout.add_argument("--source", required=True)
    readout.add_argument("--predictions", required=True, type=Path)
    args = cli.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        module = load("w72-tollens")
        ledger = "rule-merge-ledger.jsonl.gz"
        manifest = json.loads((HERE / "data/MERGE-READOUT.json").read_text())["files"]
        rows = [r for r in pinned(module, HERE / "data" / ledger, manifest[ledger]["sha256"])
                if r["source"] == args.source]
        if not rows:
            cli.error("unknown source identifier")
        print(json.dumps(score(rows, module.read(args.predictions)), indent=2, sort_keys=True))
