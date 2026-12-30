"""Count exact exposure under the pinned absolute-slot-v2 axis sampler."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import zipfile

MASK = (1 << 64) - 1
PIN = "ed5fb2711cdf984f29ac4cfe068c09d23320e662d7ead665632957145ddb7cbe"


def draw(seed, slot):
    z = (seed * 0x9E3779B97F4A7C15 + slot + 0x5851F42D4C957F2D) & MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)


def dose(rows, seed, updates, slots):
    drawn = [rows[draw(seed, i) % len(rows)] for i in range(1, updates * slots, 2)]
    unique = {row["id"]: row for row in drawn}.values()
    pairs = Counter(r["pair_id"] for r in unique)
    cells = Counter((r["group_id"], r["task"], r["language"]) for r in unique)
    family_tasks = Counter(f for f, _ in {(f, t) for f, t, _ in cells})
    return {
        "draws": len(drawn), "rows": len(unique), "families": len(family_tasks),
        "language_draws": Counter(r["language"] for r in drawn),
        "task_draws": Counter(r["task"] for r in drawn),
        "unique_images": len({r["image"] for r in unique}),
        "complete_pairs": sum(n == 2 for n in pairs.values()),
        "complete_pair_families": len({r["group_id"] for r in unique if pairs[r["pair_id"]] == 2}),
        "families_all_six_tasks": sum(n == 6 for n in family_tasks.values()),
        "families_all_task_language_cells": sum(
            sum(f == other for other, _, _ in cells) == 12 for f in family_tasks
        ),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--seed", type=int, default=0)
    cli.add_argument("--slots", type=int, default=2)
    args = cli.parse_args()
    if args.slots < 2 or args.slots % 2:
        cli.error("axis_mix requires positive even slot count")
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != PIN:
        cli.error("axis archive does not match #376")
    with zipfile.ZipFile(args.archive) as stream:
        rows = list(map(json.loads, stream.read("train/rows.jsonl").splitlines()))
    rows.sort(key=lambda r: (r["pair_id"], r["id"][-1]))
    if len(rows) != 2880 or len({r["id"] for r in rows}) != len(rows):
        cli.error("invalid chart bank")
    result = {u: dose(rows, args.seed, u, args.slots) for u in (200, 300, 500, 2000)}
    if args.seed == 0 and args.slots == 2:
        assert [(r["rows"], r["families"]) for r in result.values()] == [
            (193, 97), (288, 107), (459, 117), (1433, 120)
        ]
    print(json.dumps({"pin": PIN, "seed": args.seed, "slots": args.slots, "planned": result},
                     sort_keys=True, indent=2))
