"""Score exact original-plus-swap outcomes from one evaluator endpoint."""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path

FLAGS = ("answer_exact", "focus_sign_exact", "focus_roles_exact", "focus_slot_exact")


def read(path, ids):
    result = {}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        key = row["id"]
        if key in result or key not in ids:
            raise ValueError(f"unknown or duplicate result ID: {key}")
        if any(type(row[k]) is not bool for k in FLAGS):
            raise ValueError(f"{key}: scores must be booleans")
        result[key] = row
    if result.keys() != ids:
        raise ValueError(f"expected {len(ids)} scores, received {len(result)}")
    return result


def summarize(keys, a, b):
    groups = defaultdict(list)
    for key in keys:
        groups["all"].append(key)
        groups[f'{key["wording"]["language"]}/{key["sign"]}/{key["style"]}'].append(key)
    result = {}
    for label, rows in groups.items():
        metrics = {}
        for flag in FLAGS:
            by_world = defaultdict(list)
            original = swapped = pairs = 0
            for key in rows:
                x, y = a[key["original_id"]][flag], b[key["id"]][flag]
                original += x
                swapped += y
                pairs += x and y
                by_world[key["world_id"]].append(x and y)
            metrics[flag] = {"original_exact": original, "swapped_exact": swapped,
                             "complete_pair_exact": pairs,
                             "complete_world_exact": sum(all(p) for p in by_world.values())}
        result[label] = {"pairs": len(rows), "worlds": len({r["world_id"] for r in rows}), "exact": metrics}
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original_output", type=Path)
    cli.add_argument("swapped_output", type=Path)
    args = cli.parse_args()
    data = Path(__file__).resolve().parent / "data"
    keys = [json.loads(raw) for lang in ("en", "uk")
            for raw in gzip.decompress((data / f"held_{lang}.jsonl.gz").read_bytes()).splitlines()]
    original = read(args.original_output, {k["original_id"] for k in keys})
    swapped = read(args.swapped_output, {k["id"] for k in keys})
    print(json.dumps(summarize(keys, original, swapped), indent=2, sort_keys=True))
