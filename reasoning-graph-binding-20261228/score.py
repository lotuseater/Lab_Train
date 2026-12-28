"""Score a complete graph-binding grid and its individual interventions."""

import argparse
from collections import Counter, defaultdict
import gzip
from itertools import product
import json
from pathlib import Path


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def first_line(text):
    if isinstance(text, str):
        for line in text.splitlines():
            if line.strip():
                value = line.strip().removesuffix(".")
                if value[:1] + value[-1:] in ('""', "«»", "“”"):
                    value = value[1:-1]
                return value.casefold()
    return ""


def score(key_rows, predictions):
    keys = {row["id"]: row for row in key_rows}
    if len(keys) != len(key_rows):
        raise ValueError("duplicate key ID")
    recognized = {"en": {"true", "false", "unknown"}, "uk": {"так", "ні", "невідомо"}}
    outputs = {}
    for row in predictions:
        identifier = row["id"]
        if identifier in outputs or identifier not in keys:
            raise ValueError(f"unexpected or duplicate prediction: {identifier}")
        outputs[identifier] = first_line(row["answer"])
    counts = defaultdict(Counter)
    grids = defaultdict(dict)
    for identifier, key in keys.items():
        language, variant = key["language"], key["variant"]
        value = outputs.get(identifier)
        correct = value == key["answer"].casefold()
        for slice_name in ("overall", f"{language}/{variant}/d{key['design_depth']}/{key['label']}"):
            counts[slice_name].update({"rows": 1, "right": int(correct), "missing": int(value is None),
                                       "invalid": int(value is not None and value not in recognized[language])})
        cell = tuple(key["cell"])
        grid = grids[key["group_id"], language, variant]
        if cell in grid:
            raise ValueError("repeated cell in a held grid")
        grid[cell] = (correct, key["label"])

    changes = defaultdict(Counter)
    worlds = defaultdict(list)
    axes = ("first_measurement", "second_measurement", "first_guard_binding", "second_guard_binding", "signed_exit_binding")
    for (group, language, variant), grid in grids.items():
        if set(grid) != set(product((0, 1), repeat=5)):
            raise ValueError("incomplete graph-binding grid")
        worlds[group].append(all(correct for correct, _ in grid.values()))
        for cell, (correct, label) in grid.items():
            for axis, name in enumerate(axes):
                if cell[axis] != 0:
                    continue
                paired = cell[:axis] + (1,) + cell[axis + 1:]
                other_correct, other_label = grid[paired]
                kind = "changes_label" if label != other_label else "same_label"
                changes[f"{language}/{variant}/{name}/{kind}"].update({
                    "pairs": 1, "both_right": int(correct and other_correct)
                })
        if variant == "layout":
            base = grids.get((group, language, "base"))
            if base is None or set(base) != set(grid):
                raise ValueError("missing base for layout match")
            if any(grid[cell][1] != base[cell][1] for cell in grid):
                raise ValueError("layout and distractor transformation changed the answer")
            changes[f"{language}/layout_with_distractor/same_label"].update({
                "pairs": len(grid), "both_right": sum(grid[cell][0] and base[cell][0] for cell in grid),
            })
    if any(len(complete) != 4 for complete in worlds.values()):
        raise ValueError("each world requires both languages and renderings")
    return {"rows": counts, "matched_pairs": changes, "worlds": len(worlds),
            "complete_worlds": sum(all(complete) for complete in worlds.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(score(list(read(args.key)), read(args.predictions)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
