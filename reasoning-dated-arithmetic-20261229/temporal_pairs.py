"""Read both endpoints of each dated cutoff pair on frozen #330 or #331."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from panel import HERE, parse, read

PANELS = {
    "330": ("data", "bfedf3c9bedcc9a8c6538606f2694e687ad79d5b64c867eb9b55e7b72fd9f3a7"),
    "331": ("restoration", "57c413cdb9cbdffbca1bd22211c40a3f2f2d5cc5d6d21fa86e12b03ee81928ea"),
}
AXES = ("observed", "effective")
MISSING = (None, None, None)


def target(row):
    return row["equations"], row["evidence"], row["answer"]


def pairs(keys):
    groups = defaultdict(dict)
    for r in keys:
        slot = r["observed"], r["effective"]
        group = (r["world_id"], r["language"], r["arm"], r.get("load"), r.get("position"))
        if slot in groups[group]:
            raise ValueError(f"duplicate cutoff slot for {group}: {slot}")
        groups[group][slot] = r
    for group, rows in groups.items():
        observed, effective = [sorted({slot[i] for slot in rows}) for i in range(2)]
        if len(observed) != 2 or len(effective) != 2 or set(rows) != set(product(observed, effective)):
            raise ValueError(f"invalid cutoff grid for {group}")
        for value in effective:
            yield "observed", rows[observed[0], value], rows[observed[1], value]
        for value in observed:
            yield "effective", rows[value, effective[0]], rows[value, effective[1]]


def index_replies(index, rows):
    responses = {}
    for value in rows:
        ident, text = value["id"], value["answer"]
        if ident not in index or ident in responses or not isinstance(text, str):
            raise ValueError(f"invalid raw reply: {ident}")
        row = index[ident]
        responses[ident] = parse(text, row["language"], len(row["equations"]))
    return responses


def report(keys, arm_replies, asof, replay_orders=None):
    if asof not in arm_replies:
        raise ValueError("an as-of arm is required")
    index = {r["id"]: r for r in keys}
    if len(index) != len(keys):
        raise ValueError("duplicate held IDs")
    by_arm = {name: index_replies(index, replies) for name, replies in arm_replies.items()}
    metrics = {name: defaultdict(Counter) for name in by_arm}
    contrasts = {name: defaultdict(Counter) for name in by_arm if name != asof}
    later_copy = defaultdict(Counter)
    for axis, earlier, later in pairs(keys):
        a, b = earlier["id"], later["id"]
        first, second = target(earlier), target(later)
        if earlier["answer"] != later["answer"]:
            change = "changed-answer"
        elif first != second:
            change = "changed-work-or-support"
        else:
            change = "unchanged"
        cells = ["all", axis, f"{axis}/{change}", f"{axis}/{change}/{earlier['language']}",
                 f"{axis}/mode/{earlier['mode']}"]
        if "load" in earlier:
            cells.append(f"{axis}/load/{earlier['load']}/query/{earlier['position']}")

        complete, observed = {}, {}
        for name, responses in by_arm.items():
            before, after = responses.get(a, MISSING), responses.get(b, MISSING)
            full_before, full_after = before == first, after == second
            numeric_before, numeric_after = before[2] == first[2], after[2] == second[2]
            both_submitted = a in responses and b in responses
            complete[name] = full_before and full_after
            observed[name] = both_submitted
            for cell in cells:
                metrics[name][cell].update(
                    pairs=1, both_submitted=both_submitted,
                    earlier_submitted=a in responses, later_submitted=b in responses,
                    earlier_answer=numeric_before, later_answer=numeric_after,
                    both_answers=numeric_before and numeric_after,
                    earlier_full=full_before, later_full=full_after, both_full=complete[name],
                    earlier_matches_wrong_later_answer=first[2] != second[2] and before[2] == second[2],
                    earlier_matches_wrong_later_full=first != second and before == second,
                )
        for name, comparator in contrasts.items():
            for cell in cells:
                tally = comparator[cell]
                tally["pairs"] += 1
                if not (observed[asof] and observed[name]):
                    tally["unmatched"] += 1
                    continue
                pattern = ("both" if complete[asof] and complete[name] else "asof_only"
                           if complete[asof] else "comparison_only" if complete[name] else "neither")
                tally[pattern] += 1
                tally["matched"] += 1
        for cell in cells:
            later_copy[cell].update(pairs=1, both_answers=first[2] == second[2], both_full=first == second)

    return dict(asof=asof,
                arms={name: dict(replay_order=(replay_orders or {}).get(name), cells=cells)
                      for name, cells in metrics.items()},
                comparison_vs_asof=contrasts, later_copy_baseline=later_copy)


def assignments(parser, values, option):
    items = {}
    for value in values:
        name, _, claim = value.partition("=")
        if not name or not claim or name in items:
            parser.error(f"{option} needs distinct NAME=VALUE entries")
        items[name] = claim
    return items


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--panel", choices=tuple(PANELS), required=True)
    cli.add_argument("--arm", action="append", required=True, metavar="NAME=RAW_JSONL")
    cli.add_argument("--asof", required=True, help="Name of the verified as-of arm from --arm")
    cli.add_argument("--replay-order", action="append", default=[], metavar="NAME=DESCRIPTION")
    args = cli.parse_args()
    files = assignments(cli, args.arm, "--arm")
    orders = assignments(cli, args.replay_order, "--replay-order")
    if args.asof not in files or set(orders) - set(files):
        cli.error("--asof and replay order names must be declared in --arm")
    path, pin = PANELS[args.panel]
    key = HERE / path / "held-key.jsonl.gz"
    if sha256(key.read_bytes()).hexdigest() != pin:
        cli.error("unexpected frozen held key digest")
    result = report(read(key), {name: read(Path(file)) for name, file in files.items()}, args.asof, orders)
    print(json.dumps(dict(result, panel=args.panel, held_key_sha256=pin), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
