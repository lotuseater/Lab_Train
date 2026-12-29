"""Count unique training support and score held answers by depth."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path

from audit import HERE, chance_shortcuts, least_rules, load, pinned_train

SCREEN_PIN = "7076f6fe6d1a5f513b039cf5491a65efb3fdde4ccb4d379426aa9e8839854873"
HELD_PINS = {
    "w72-tollens": {
        "held-key.jsonl.gz": "9ef42f0f3d4b86d317eab4fc9d8043af1387dfafc60ff093d9fa3dbba4a570a2",
        "path-control-key.jsonl.gz": "527291c467c58975f68a8b9d8d54bc0d88a0573cc2c495503815940589f46c3a",
    },
    "w72-chance-evidence": {
        "held-key.jsonl.gz": "7f129d9efc824401cc6eefe21bef6ab51c49e1cb0f36a68fc5d91623bfd44818",
    },
}


def pinned_held(module):
    for filename, expected in HELD_PINS[module.HERE.name].items():
        path = module.HERE / "data" / filename
        if module.sha(path) != expected:
            raise ValueError(f"held input changed: {path}")
        yield from module.read(path)


def cells(rows, chance):
    buckets = defaultdict(list)
    for row in rows:
        family = row["family"] if chance else "logic"
        buckets[f"{family}/depth-{row['depth']}"].append(row)
    return buckets


def counts(rows):
    groups, worlds = defaultdict(int), set()
    for r in rows:
        groups[r["group_id"]] += 1
        worlds.update(r["source_worlds"] if "source_worlds" in r else (r["world_id"],))
    sizes = Counter(str(size) for size in groups.values())
    return dict(rows=len(rows), groups=len(groups), unique_source_worlds=len(worlds),
                rows_per_group=sizes)


def inventory():
    logic, chance = load("w72-tollens"), load("w72-chance-evidence")
    split = {}
    for name, module in (("logic", logic), ("chance", chance)):
        split[name + "/original"] = list(pinned_train(module))
        split[name + "/held"] = list(pinned_held(module))
    audit = HERE / "data/AUDIT.json"
    if logic.sha(audit) != SCREEN_PIN:
        raise ValueError("changed #347 manifest")
    for filename, record in json.loads(audit.read_text())["files"].items():
        path = HERE / "data" / filename
        module = logic if filename.startswith("logic-") else chance
        if module.sha(path) != record["sha256"]:
            raise ValueError(f"screened shard changed: {filename}")
        key = "logic/screened" if module is logic else "chance/screened"
        split.setdefault(key, []).extend(module.read(path))

    census, ce_rows = {}, []
    for name, rows in split.items():
        is_chance = name.startswith("chance/")
        by_depth = cells(rows, is_chance)
        census[name] = dict(all=counts(rows), by_depth={cell: counts(items) for cell, items in by_depth.items()})
        if not name.endswith("/held"):
            for cell, items in by_depth.items():
                for r in items:
                    ce_rows.append(dict(id=r["id"], prompt=r["prompt"], response=r["answer"],
                                        group_id=r["group_id"], topic=f"{name}/{cell}"))

    logic_floor = defaultdict(Counter)
    for row in split["logic/held"]:
        denied = row["family"] == "denied"
        if row["family"] not in {"denied", "affirmed", "path-broken"}:
            raise ValueError(f"unexpected held logic family: {row['family']}")
        shallow_correct = not denied or least_rules(logic, row) <= 1
        last_sign = "false" if row["statements"][-1][0] == "r_not" else "unknown"
        logic_floor[f"depth-{row['depth']}/{row['family']}"].update(
            rows=1, any_one_rule=int(shallow_correct), last_sign=int(last_sign == row["answer"]))

    chance_floor, surviving = chance_held_screen(chance, split["chance/held"])
    return dict(census=census, held_shortcuts=dict(logic=logic_floor, chance=chance_floor,
                chance_clean={cell: counts(rows) for cell, rows in surviving.items()})), ce_rows


def chance_held_screen(chance, keys):
    held_chains = {chain.identity: chain for chain in chance.chains("held_all")}
    chance_floor, pass_group = defaultdict(Counter), defaultdict(list)
    for row in keys:
        family, depth = row["family"], row["depth"]
        graph = [held_chains[identity] for identity in row["source_worlds"]]
        query = row["question"][1]["x"]
        branch = next(i for i, chain in enumerate(graph) if query in chain.nodes)
        exact, choices, fewer = chance_shortcuts(chance, graph[branch], row["state_polarities"][branch], family)
        if exact != Fraction(row["exact"]):
            raise ValueError(f"held posterior differs: {row['id']}")
        hits = {k for k, v in choices.items() if v is not None and chance.rounded(v) == chance.rounded(exact)}
        screened = not hits & (fewer | {"no_observation", "forward_only"})
        cell = f"{family}/depth-{depth}"
        chance_floor[cell].update(rows=1, fewer_rule_match=int(bool(hits & fewer)), no_screened_match=int(screened),
                                  relevant_branch_only=int(family == "independent-roots"))
        if family != "independent-roots":
            pass_group[cell, row["group_id"]].append(row if screened else None)
    surviving = defaultdict(list)
    for (cell, _), group in pass_group.items():
        if len(group) != 2:
            raise ValueError("incomplete held chance pair")
        if all(group):
            surviving[cell].extend(group)
    return chance_floor, surviving


def macro(results, field_numerator, field_denominator):
    rates = [r[field_numerator] / r[field_denominator] for r in results
             if r[field_denominator]]
    return dict(depths=len(rates), mean=sum(rates) / len(rates) if rates else None)


def depth_report(module, keys, predictions):
    # Reuse the published raw reply parsers, including duplicate/unknown ID checks.
    overall = module.score(keys, predictions)
    supplied = {r["id"]: r for r in predictions}
    chance = module.HERE.name == "w72-chance-evidence"
    strata = defaultdict(dict)
    for cell, rows in cells(keys, chance).items():
        family, depth = cell.split("/")
        report = module.score(rows, [supplied[r["id"]] for r in rows if r["id"] in supplied])
        strata[family][depth] = {"support": counts(rows), **report}
    by_family = {}
    for family, depths in strata.items():
        leaf = list(depths.values())
        summary = {"row_accuracy": macro([r["rows"]["all"] for r in leaf], "correct", "rows")}
        if chance:
            summary["complete_groups"] = macro([r["groups"][family] for r in leaf], "complete", "groups")
        else:
            for name in ("sign_pairs", "path_pairs"):
                summary[name] = macro([r[name] for r in leaf], "complete", "pairs")
        by_family[family] = dict(depths=depths, macro_depth=summary)
    return dict(overall=overall, by_family=by_family)


def score_depth(bank, predictions):
    module = load(bank)
    keys = list(pinned_held(module))
    report = depth_report(module, keys, predictions)
    if bank == "w72-chance-evidence":
        _, surviving = chance_held_screen(module, keys)
        screened_keys = [r for rows in surviving.values() for r in rows]
        ids = {r["id"] for r in screened_keys}
        report["held_screened"] = depth_report(module, screened_keys,
                                               [r for r in predictions if r["id"] in ids])
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("inventory")
    audit.add_argument("--ce-fixtures", type=Path)
    scoring = sub.add_parser("score")
    scoring.add_argument("--bank", choices=tuple(HELD_PINS), required=True)
    scoring.add_argument("--predictions", type=Path, required=True)
    args = cli.parse_args()
    if args.command == "inventory":
        result, fixtures = inventory()
        if args.ce_fixtures:
            with args.ce_fixtures.open("w", encoding="utf-8") as stream:
                for row in fixtures:
                    stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    else:
        result = score_depth(args.bank, list(load(args.bank).read(args.predictions)))
    print(json.dumps(result, sort_keys=True, indent=2))
