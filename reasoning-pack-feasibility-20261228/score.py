"""Grade feasibility, minimum cost, tie count and any valid optimal plan."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def index(rows):
    keyed = {r["id"]: r for r in rows}
    if len(keyed) != len(rows):
        raise ValueError("duplicate ID")
    return keyed


def integer(text):
    return int(text) if re.fullmatch(r"\d{1,7}", text) else None


def score(keys, predictions):
    keys, obs = index(keys), index(predictions)
    if obs.keys() - keys.keys():
        raise ValueError("unexpected prediction ID")
    result, pairs, worlds = defaultdict(Counter), defaultdict(dict), defaultdict(list)
    for ident, k in keys.items():
        text = obs.get(ident, {}).get("answer", "")
        rows = [line.strip() for line in text.splitlines() if line.strip()]
        cost, count, plan = (rows + [""] * 3)[:3]
        requested = k["minimum_cost"]
        parsed = integer(cost)
        no_cost = cost in {"-", "—"}
        feasibility = no_cost if requested is None else parsed is not None
        price = no_cost if requested is None else parsed == requested
        tie_count = integer(count) == len(k["optimal_plans"])
        plan_items = [integer(x) for x in re.split(r"[,\s]+", plan)]
        valid = (
            plan in {"-", "—"}
            if requested is None
            else plan_items in k["optimal_plans"]
        )
        correct = price and tie_count and valid
        for name in (
            "all",
            k["language"],
            k["mode"],
            "infeasible" if requested is None else "feasible",
        ):
            result[name].update(
                {
                    "rows": 1,
                    "feasibility": feasibility,
                    "minimum_price": price,
                    "tie_count": tie_count,
                    "optimal_plan": valid,
                    "complete": correct,
                    "prose_present": len(rows) > 3,
                    "missing": ident not in obs,
                }
            )
        pairs[k["group_id"], k["language"]][k["swapped"]] = correct
        worlds[k["group_id"]].append(correct)
    if any(set(cell) != {0, 1} for cell in pairs.values()) or any(
        len(cell) != 4 for cell in worlds.values()
    ):
        raise ValueError("incomplete evaluation grouping")
    return {
        "rows": result,
        "pairs": len(pairs),
        "both_complete": sum(all(x.values()) for x in pairs.values()),
        "worlds": len(worlds),
        "complete_worlds": sum(all(x) for x in worlds.values()),
    }


def example(key):
    price = key["minimum_cost"]
    plan = key["optimal_plans"]
    return "\n".join(
        (
            str(price) if price is not None else "-",
            str(len(plan)),
            " ".join(map(str, plan[0])) if plan else "-",
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", type=Path, required=True)
    p.add_argument("--predictions", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(score(read(a.key), read(a.predictions)), indent=2, sort_keys=True))
