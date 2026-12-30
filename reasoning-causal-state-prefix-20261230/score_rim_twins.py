"""Score matched RiM carry interventions emitted by Native #5732."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from score_rim import composite, fraction, load_index, load_keys, phase, tsv

KINDS = {
    "changed": ("twin-foil", "twin-follows"),
    "same-state": ("twin-sham",),
    "identical-prefix": ("twin-identical",),
    "unpaired": (),
}


def variant(key):
    return key.get("variant", key.get("edit"))


def load_foils(lines, index):
    """Refuse a mismatched donor before interpreting any model scores."""
    foils = {}
    for row in lines:
        i = composite(row)
        kind = row["kind"]
        if i not in index or i in foils or kind not in KINDS:
            raise ValueError(f"invalid or duplicate foil: {i}")
        donor = None if row["donor_row"] == "-" else (i[0], int(row["donor_row"]))
        if (donor is None) != (kind == "unpaired") or (donor is not None and donor not in index):
            raise ValueError(f"bad donor: {i}")
        foils[i] = donor, kind
    if index.keys() != foils.keys():
        raise ValueError("foil index and prefix index have different coverage")
    slots = {}
    for i, (key, sentence) in index.items():
        slot = (i[0], key["world_id"], key["lang"], key.get("domain", "counts"), sentence)
        side = variant(key)
        if side not in ("base", "edit") or (slot, side) in slots:
            raise ValueError(f"duplicate or invalid twin identity: {i}")
        slots[slot, side] = i
    for i, (donor, kind) in foils.items():
        key, sentence = index[i]
        slot = (i[0], key["world_id"], key["lang"], key.get("domain", "counts"), sentence)
        expected = slots.get((slot, "edit" if variant(key) == "base" else "base"))
        if expected != donor:
            raise ValueError(f"foil is not the exact opposite variant: {i}")
        if donor is None:
            continue
        if foils[donor] != (i, kind):
            raise ValueError(f"foil must be reciprocal: {i}")
        region = phase(sentence, key["edited_sentence"], key.get("reset_sentence"))
        expected_kind = {"before_edit": "identical-prefix", "changed": "changed", "after_reset": "same-state"}[region]
        same_gold = key["state"][sentence-1] == index[donor][0]["state"][sentence-1]
        if kind != expected_kind or same_gold == (kind == "changed"):
            raise ValueError(f"foil kind disagrees with the gold state or intervention: {i}")
    return foils


def load_outcomes(lines, foils, arm, metric):
    required = {i: {"own", *KINDS[kind]} for i, (_, kind) in foils.items()}
    outcomes = defaultdict(dict)
    for row in lines:
        name = row["arm"]
        if name == arm:
            rung = "own"
        elif name.startswith(arm + "/twin-"):
            rung = name.split("/", 1)[1]
        else:
            continue
        i = composite(row)
        if i not in required or rung not in required[i] or rung in outcomes[i] or row[metric] not in {"0", "1"}:
            raise ValueError(f"unexpected, malformed or duplicate {name} score for {i}")
        outcomes[i][rung] = row[metric] == "1"
    for i, targets in required.items():
        if outcomes[i].keys() != targets:
            raise ValueError(f"incomplete foil scores for {i}")
    return outcomes


# Emit denominators even when a clean-pair subset is empty.
METRICS = {
    "changed": ("own_exact", "own_after_swap", "donor_after_swap", "donor_only_after_swap",
                "clean_pair_donor_after_swap", "clean_pair_own_drop",
                "reciprocal_donor_follow", "clean_reciprocal_donor_follow"),
    "same-state": ("own_exact", "own_after_swap", "clean_own_drop"),
    "identical-prefix": ("own_exact", "own_after_swap", "changed_exact_flag"),
    "unpaired": ("own_exact",),
}


def summarize(index, foils, outcomes):
    tables = defaultdict(lambda: (defaultdict(list), set(), 0))
    for i, (donor, kind) in foils.items():
        key, _ = index[i]
        label = (i[0], key["lang"], key.get("domain", "counts"), key["length_band"],
                 key.get("condition", "persistent"), key.get("initial_stock", "n/a"), kind)
        scores, worlds, n = tables[label]
        worlds.add(key["world_id"])
        tables[label] = scores, worlds, n + 1
        row = outcomes[i]
        scores["own_exact"].append(row["own"])
        if kind == "unpaired":
            continue
        if kind == "changed":
            other = outcomes[donor]
            follows, retains = row["twin-follows"], row["twin-foil"]
            scores["own_after_swap"].append(retains)
            scores["donor_after_swap"].append(follows)
            scores["donor_only_after_swap"].append(follows and not retains)
            clean = row["own"] and other["own"]
            if clean:
                scores["clean_pair_donor_after_swap"].append(follows)
                scores["clean_pair_own_drop"].append(not retains)
            if i < donor:
                both = follows and other["twin-follows"]
                scores["reciprocal_donor_follow"].append(both)
                if clean:
                    scores["clean_reciprocal_donor_follow"].append(both)
        else:
            swapped = row[KINDS[kind][0]]
            scores["own_after_swap"].append(swapped)
            if kind == "identical-prefix":
                scores["changed_exact_flag"].append(swapped != row["own"])
            elif row["own"]:
                scores["clean_own_drop"].append(not swapped)
    return [
        dict(split=split, lang=lang, domain=domain, length_band=length,
             condition=condition, initial_stock=stock, kind=kind, directed_rows=n, worlds=len(worlds),
             metrics={name: fraction(scores[name]) for name in METRICS[kind]})
        for (split, lang, domain, length, condition, stock, kind), (scores, worlds, n)
        in sorted(tables.items())
    ]


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("prefix", help="experiment_rim_host --out prefix")
    cli.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument("--arm", choices=("loop", "loop-raw"), default="loop")
    cli.add_argument("--teacher-forced", action="store_true")
    args = cli.parse_args()
    entries = list(tsv(Path(args.prefix + ".prefix.tsv")))
    keys = {name: load_keys(args.repo, name) for name in sorted({row["split"] for row in entries})}
    index = load_index(entries, keys)
    foils = load_foils(tsv(Path(args.prefix + ".foil.tsv")), index)
    metric = "result_exact" if args.teacher_forced else "free_exact"
    scores = load_outcomes(tsv(Path(args.prefix + ".rows.tsv")), foils, args.arm, metric)
    print(json.dumps({"arm": args.arm, "metric": metric, "strata": summarize(index, foils, scores)}, indent=2))


if __name__ == "__main__":
    main()
