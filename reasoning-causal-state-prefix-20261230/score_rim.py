"""Score complete bilingual RiM prefix-state twin trajectories."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path

PACKS = {
    "counts-held": "reasoning-count-causal-prefix-20261230",
    "state-held": "reasoning-causal-state-prefix-20261230",
}


def tsv(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def composite(row):
    return row["split"], int(row["row"])


def load_keys(root, split):
    data = root / PACKS[split] / "data"
    manifest = json.loads((data / "MANIFEST.json").read_bytes())

    def pinned(name):
        payload = (data / name).read_bytes()
        pin = manifest["files"][name]
        if hashlib.sha256(payload).hexdigest() != pin["sha256"]:
            raise ValueError(f"digest mismatch: {data / name}")
        lines = gzip.decompress(payload).splitlines()
        if len(lines) != pin["rows"]:
            raise ValueError(f"row count mismatch: {data / name}")
        return map(json.loads, lines)

    result = {}
    for key, writer in zip(pinned("held-key.jsonl.gz"), pinned("held-writer-input.jsonl.gz"), strict=True):
        if key["id"] in result or any(key[field] != writer[field] for field in ("id", "world_id", "lang")):
            raise ValueError(f"duplicate or misaligned key ID: {key['id']}")
        key["sentence_ends"] = writer["sentence_ends"]
        if len(key["sentence_ends"]) != len(key["state"]):
            raise ValueError(f"writer boundaries and state length disagree: {key['id']}")
        result[key["id"]] = key
    return result


def load_index(rows, keys):
    result, seen = {}, set()
    for row in rows:
        where = composite(row)
        dataset, _ = where
        state = keys[dataset].get(row["id"])
        sentence = int(row["sentence"])
        variant = row["id"], sentence
        if (where in result or variant in seen or state is None or
                row["world_id"] != state["world_id"] or row["lang"] != state["lang"] or
                row["domain"] != state.get("domain", "counts") or
                not 1 <= sentence <= len(state["state"]) or
                int(row["byte_end"]) != state["sentence_ends"][sentence - 1]):
            raise ValueError(f"invalid or duplicate prefix index row: {where}")
        result[where] = state, sentence
        seen.add(variant)
    if not result:
        raise ValueError("no prefix index rows")
    return result


def load_scores(rows, index, arms, field):
    scores = {arm: {} for arm in arms}
    for row in rows:
        arm = row["arm"]
        if arm not in scores:
            continue
        where = composite(row)
        if where not in index or where in scores[arm] or row[field] not in ("0", "1"):
            raise ValueError(f"invalid or duplicate {arm} score at {where}")
        scores[arm][where] = row[field] == "1"
    for arm, values in scores.items():
        if values.keys() != index.keys():
            raise ValueError(f"{arm} has {len(values)} scores for {len(index)} indexed rows")
    return scores


def fraction(flags):
    return {"exact": sum(flags), "total": len(flags)}


def group_keys(keys):
    groups = defaultdict(dict)
    for split, rows in keys.items():
        for row in rows.values():
            key = split, row["world_id"], row["lang"], row.get("domain", "counts")
            arm = row.get("variant", row.get("edit"))
            if arm not in ("base", "edit") or arm in groups[key]:
                raise ValueError(f"invalid twin key: {key}")
            groups[key][arm] = row
    return groups


def phase(sentence, edited, reset):
    if sentence < edited:
        return "before_edit"
    if reset is not None and sentence >= reset:
        return "after_reset"
    return "changed"


def summarize(groups, index, score):
    observed = defaultdict(dict)
    for where, passed in score.items():
        row, sentence = index[where]
        observed[row["id"]][sentence] = passed
    summaries = defaultdict(lambda: {"worlds": [], "worlds_seen": 0, "worlds_expected": 0,
                                     "paired": defaultdict(list), "single": defaultdict(list)})
    for (split, world, lang, domain), variants in groups.items():
        if variants.keys() != {"base", "edit"}:
            raise ValueError(f"incomplete source twins: {world}/{lang}")
        base, edit = variants["base"], variants["edit"]
        n = len(base["state"])
        changed = base["edited_sentence"]
        reset = base.get("reset_sentence")
        if n != len(edit["state"]) or changed != edit["edited_sentence"] or reset != edit.get("reset_sentence"):
            raise ValueError(f"source twins disagree on boundaries: {world}/{lang}")
        tally = summaries[split, lang, domain, base["length_band"], base.get("condition", "persistent"),
                          base.get("initial_stock", "n/a")]
        tally["worlds_expected"] += 1
        a, b = observed[base["id"]], observed[edit["id"]]
        if a or b:
            tally["worlds_seen"] += 1
        if len(a) == len(b) == n:
            tally["worlds"].append(all(a.values()) and all(b.values()))
        for sentence in sorted(a.keys() & b.keys()):
            value = a[sentence] and b[sentence]
            tally["paired"][phase(sentence, changed, reset)].append(value)
            if sentence == n:
                tally["paired"]["final"].append(value)
        for row, scores in ((base, a), (edit, b)):
            # Counts includes the opening sentence in events; #373 stores it separately.
            shift = 1 if domain == "counts" else 2
            for i, (op, *_) in enumerate(row["events"], shift):
                if op == "idle" and i in scores:
                    tally["single"]["no_op"].append(scores[i])
    report = []
    for (split, lang, domain, length, condition, stock), item in sorted(summaries.items()):
        report.append({"split": split, "lang": lang, "domain": domain, "length_band": length,
                       "condition": condition, "initial_stock": stock, "worlds_seen": item["worlds_seen"],
                       "worlds_expected": item["worlds_expected"], "strict_worlds": fraction(item["worlds"]),
                       "paired_prefixes": {name: fraction(item["paired"][name])
                                           for name in ("before_edit", "changed", "after_reset", "final")},
                       "single_no_op": fraction(item["single"]["no_op"])})
    return report


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("prefix", help="experiment_rim_host --out prefix, before .prefix.tsv and .rows.tsv")
    cli.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument("--arm", action="append", required=True)
    cli.add_argument("--teacher-forced", action="store_true", help="score result_exact instead of free_exact")
    args = cli.parse_args()
    indices = list(tsv(Path(args.prefix + ".prefix.tsv")))
    keys = {split: load_keys(args.repo, split) for split in sorted({row["split"] for row in indices})}
    index = load_index(indices, keys)
    field = "result_exact" if args.teacher_forced else "free_exact"
    arms = load_scores(tsv(Path(args.prefix + ".rows.tsv")), index, args.arm, field)
    groups = group_keys(keys)
    print(json.dumps({"metric": field, "arms": {arm: summarize(groups, index, scores)
                                              for arm, scores in arms.items()}}, indent=2))


if __name__ == "__main__":
    main()
