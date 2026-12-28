"""Grade shared-cutoff ledgers and estimate cutoff/scope shortcut ceilings."""

import argparse
from collections import Counter, defaultdict
import gzip
from itertools import combinations
import json
from pathlib import Path
import re
import unicodedata

from build import LABELS, parse_prompt, reduce_rows, response


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def index(rows):
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate ID")
    return result


def split_fields(line):
    return [field.strip() for field in line.split("|")]


def numeric(field, expected):
    if expected is None:
        return field in ("-", "—")
    return bool(re.fullmatch(r"[0-9]{1,8}", field)) and int(field) == expected


def score(keys, predictions):
    keys, outputs = index(keys), index(predictions)
    if outputs.keys() - keys.keys():
        raise ValueError("unexpected prediction")
    metrics, temporal, scope, worlds = (
        defaultdict(Counter),
        defaultdict(dict),
        defaultdict(dict),
        defaultdict(list),
    )
    for ident, key in keys.items():
        answer = outputs.get(ident, {}).get("answer", "")
        lines = [
            unicodedata.normalize("NFC", x.strip()).casefold()
            for x in answer.splitlines()
            if x.strip()
        ]
        states, results, total, ids = (lines + [""] * 4)[:4]
        states = split_fields(states)
        amounts = split_fields(results)
        support = split_fields(ids)
        correct_state = states == [LABELS[key["language"]][s] for s in key["states"]]
        correct_operands = len(amounts) == len(key["amounts"]) and all(
            numeric(a, b) for a, b in zip(amounts, key["amounts"], strict=True)
        )
        correct_total = numeric(total, key["total"])
        correct_support = len(support) == len(key["support"]) and all(
            x in ("-", "—") if expected is None else x == expected.casefold()
            for x, expected in zip(support, key["support"], strict=True)
        )
        future_support = any(
            int(issue) > key["cutoff"]
            for issue in re.findall(r"\b[a-z]\d+@(\d+)\b", ids)
        )
        exact = correct_state and correct_operands and correct_total and correct_support
        for bucket in (
            "all",
            key["language"],
            key["scope"],
            f"cutoff/{key['time']}",
            key["mode"],
        ):
            metrics[bucket].update(
                rows=1,
                state=correct_state,
                operands=correct_operands,
                total=correct_total,
                support=correct_support,
                complete=exact,
                future_support=future_support,
                missing=ident not in outputs,
            )
        tag = key["group_id"], key["language"], key["swap"], key["mode"]
        gold = (key["states"], key["amounts"], key["total"], key["support"])
        temporal[tag, key["scope"]][key["time"]] = (gold, exact)
        scope[tag, key["time"]][key["scope"]] = exact
        worlds[key["group_id"]].append(exact)
    pairs = defaultdict(Counter)
    for cell in temporal.values():
        if set(cell) != {0, 1, 2}:
            raise ValueError("incomplete temporal group")
        for i, j in combinations(range(3), 2):
            a, b = cell[i], cell[j]
            bucket = "changed" if a[0] != b[0] else "invariant"
            pairs[bucket].update(pairs=1, both_correct=a[1] and b[1])
    if any(set(c) != {"both", "only_a", "only_b"} for c in scope.values()) or any(
        len(r) != 108 for r in worlds.values()
    ):
        raise ValueError("incomplete scope or world")
    return {
        "rows": metrics,
        "cutoff_pairs": pairs,
        "scope_triplets": len(scope),
        "complete_scope_triplets": sum(all(c.values()) for c in scope.values()),
        "worlds": len(worlds),
        "complete_worlds": sum(all(rows) for rows in worlds.values()),
    }


def shortcuts(keys, prompts):
    labels = index(keys)
    cases = defaultdict(list)
    for row in prompts:
        k = labels[row["id"]]
        lang = k["language"]
        entries, cutoff, required = parse_prompt(row["prompt"], "held", lang)
        latest = max(issue for _, issue, _, _ in entries)
        current = reduce_rows(entries, cutoff, required[:1])
        other = reduce_rows(entries, latest, required[1:])
        operands = current[1] + other[1]
        mixed = (
            current[0] + other[0],
            operands,
            sum(operands) if None not in operands else None,
            current[3] + other[3],
        )
        guesses = {
            "strict_equality": reduce_rows(
                [entry for entry in entries if entry[1] == cutoff], cutoff, required
            ),
            "latest_all": reduce_rows(entries, latest, required),
            "mixed_cutoff": mixed,
        }
        for name, value in guesses.items():
            cases[name].append({"id": row["id"], "answer": response(value, lang)})
    return {name: score(keys, values) for name, values in cases.items()}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", type=Path, required=True)
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--predictions", type=Path)
    modes.add_argument("--shortcut-input", type=Path)
    args = p.parse_args()
    keys = read(args.key)
    result = (
        score(keys, read(args.predictions))
        if args.predictions
        else shortcuts(keys, read(args.shortcut_input))
    )
    print(json.dumps(result, sort_keys=True, indent=2))
