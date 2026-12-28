"""Score human adjudications and paired retention without matching prose strings."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path


def read(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def observations(keys, grades):
    table = {row["id"]: row for row in grades}
    ids = {row["id"] for row in keys}
    if len(table) != len(grades) or table.keys() - ids:
        raise ValueError("duplicate or unexpected adjudication ID")
    result = {}
    for ident, row in table.items():
        values, critical = row["criteria"], row["critical_error"]
        if (
            len(values) != 3
            or any(type(x) is not bool for x in values)
            or type(critical) is not bool
        ):
            raise ValueError(f"invalid adjudication: {ident}")
        result[ident] = (values, critical)
    return result


def score(keys, grades, baseline=None):
    if len({row["id"] for row in keys}) != len(keys):
        raise ValueError("duplicate score key ID")
    target = observations(keys, grades)
    old = observations(keys, baseline) if baseline is not None else None
    rows, pairs, worlds, changes = (
        defaultdict(Counter),
        defaultdict(dict),
        defaultdict(list),
        defaultdict(Counter),
    )
    for key in keys:
        ident, group, lang = key["id"], key["group_id"], key["language"]
        values, critical = target.get(ident, ([False] * 3, False))
        right = all(values) and not critical
        cell = pairs[group, lang]
        if key["arm"] in cell:
            raise ValueError("duplicate arm")
        cell[key["arm"]] = right
        for scope in ("all", lang):
            rows[scope].update(
                rows=1,
                complete=right,
                default=values[0],
                exception=values[1],
                unchanged=values[2],
                critical=critical,
                missing=ident not in target,
            )
        if old is None:
            earlier = None
        else:
            previous, previous_critical = old.get(ident, ([False] * 3, False))
            earlier = all(previous) and not previous_critical
            for scope in ("all", lang):
                changes[scope].update(
                    rows=1,
                    lost=earlier and not right,
                    gained=right and not earlier,
                    exception_lost=previous[1] and not values[1],
                    exception_gained=values[1] and not previous[1],
                    missing_before=ident not in old,
                    missing_after=ident not in target,
                )
        worlds[group].append((lang, key["arm"], right, earlier))
    by_language = defaultdict(Counter)
    for (_, lang), pair in pairs.items():
        if set(pair) != {"a", "b"}:
            raise ValueError("incomplete pair key")
        by_language[lang].update(pairs=1, both_complete=all(pair.values()))
    world_counts = Counter()
    for cells in worlds.values():
        if {(lang, arm) for lang, arm, _, _ in cells} != {
            ("en", "a"),
            ("en", "b"),
            ("uk", "a"),
            ("uk", "b"),
        }:
            raise ValueError("incomplete bilingual world")
        right = all(row[2] for row in cells)
        earlier = all(row[3] for row in cells) if old is not None else None
        world_counts.update(worlds=1, complete=right)
        if earlier is not None:
            world_counts.update(
                baseline_complete=earlier,
                lost=earlier and not right,
                gained=right and not earlier,
            )
    return {
        "rows": rows,
        "pairs": by_language,
        "worlds": world_counts,
        "paired_changes": changes,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", type=Path, required=True)
    p.add_argument("--grades", type=Path, required=True)
    p.add_argument("--baseline", type=Path)
    args = p.parse_args()
    result = score(
        read(args.key),
        read(args.grades),
        read(args.baseline) if args.baseline else None,
    )
    print(json.dumps(result, sort_keys=True, indent=2))
