"""Independently extract balances, directions, items and the query from released text."""

import argparse
import json
from pathlib import Path
import re

from score import parse, read

INITIAL = re.compile(r"([A-Z]): (\d+) \[([^]]+)\], (\d+) \[([^]]+)\]\.")
PATTERNS = (
    re.compile(r"([A-Z]) → ([A-Z]) \| (\d+) \[([^]]+)\]\."),
    re.compile(r"Counter ([A-Z]) sent (\d+) \[([^]]+)\] to counter ([A-Z])\."),
    re.compile(r"Depot ([A-Z]) received (\d+) \[([^]]+)\] from depot ([A-Z])\."),
    re.compile(r"З пункту ([A-Z]) до пункту ([A-Z]) передали (\d+) шт\. \[([^]]+)\]\."),
    re.compile(r"Склад ([A-Z]) отримав (\d+) шт\. \[([^]]+)\] зі складу ([A-Z])\."),
)
FIELD_ORDERS = ((0, 1, 2, 3), (0, 3, 1, 2), (3, 0, 1, 2), (0, 1, 2, 3), (3, 0, 1, 2))


def read_move(text):
    for pattern, order in zip(PATTERNS, FIELD_ORDERS):
        match = pattern.fullmatch(text)
        if match:
            a, b, amount, item = (match.groups()[i] for i in order)
            return a, b, int(amount), item
    raise ValueError("unknown visible transfer grammar")


def solve(prompt):
    _, initial, moves, question = prompt.split("\n\n")
    match = re.match(r"What is the final count of \[([^]]+)\] at ([A-Z])\?", question)
    if match is None:
        match = re.match(r"Який кінцевий залишок товару \[([^]]+)\] у ([A-Z])\?", question)
    if match is None:
        raise ValueError("unrecognized question")
    item, query = match.groups()
    inventory = {}
    for line in initial.splitlines():
        owner, first, x, second, y = INITIAL.fullmatch(line).groups()
        inventory[owner, x] = int(first)
        inventory[owner, y] = int(second)
    total = inventory[query, item]
    trace = []
    for ordinal, line in enumerate(moves.splitlines(), 1):
        tag, text = line.split(". ", 1)
        if int(tag) != ordinal:
            raise ValueError("out-of-order transfer")
        owner, target, amount, kind = read_move(text)
        # Rebuild balances from visible rows and derive trace by before/after
        # differencing, independently of the generator's incidence projection.
        before = inventory[query, item]
        inventory[owner, kind] -= amount
        inventory[target, kind] += amount
        if inventory[owner, kind] < 0:
            raise ValueError("negative balance in the rendered prompt")
        trace.append(inventory[query, item] - before)
    if total + sum(trace) != inventory[query, item]:
        raise ValueError("rendered per-event trace does not telescope")
    return inventory[query, item], tuple(trace)


def verify(directory):
    count = {}
    for split in ("train", "held"):
        n = 0
        held = split == "held"
        keys = {row["id"]: row for row in read(directory / "held-key.jsonl.gz")} if held else {}
        for row in read(directory / ("held-input.jsonl.gz" if held else "train.jsonl.gz")):
            if held:
                key = keys.pop(row["id"])
                expected = key["count"], tuple(key["trace"])
            else:
                expected = parse(row["response"])
            if solve(row["prompt"]) != expected:
                raise ValueError(f"visible arithmetic disagrees with an exported response: {row['id']}")
            n += 1
        if keys:
            raise ValueError("missing held input")
        count[f"{split}_counts_and_traces_match"] = n
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    args = parser.parse_args()
    print(json.dumps(verify(args.data), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
