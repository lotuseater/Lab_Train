"""Check the probabilities displayed in the exported questions against their keys."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import re

from score import parse, read


def interpret(prompt):
    values = [Fraction(int(n), int(d)) for n, d in re.findall(r"\b([0-9]+)/([1-9][0-9]*)\b", prompt)]
    if len(values) in (4, 6):
        midpoint = len(values) // 2
        weights, rates = values[:midpoint], values[midpoint:]
    elif len(values) == 8:
        a, complement_a, b, complement_b, *rates = values
        if a + complement_a != 1 or b + complement_b != 1:
            raise ValueError("factor probabilities do not sum to one")
        weights = [a * b, a * complement_b, complement_a * b, complement_a * complement_b]
        if "\n- " in prompt:
            rates.reverse()
    else:
        raise ValueError("unexpected number of visible rates")
    if sum(weights) != 1 or any(not 0 <= value <= 1 for value in values):
        raise ValueError("malformed finite probability space")
    exact = sum((weight * rate for weight, rate in zip(weights, rates)), Fraction(0))
    rounding, remainder = divmod(exact.numerator * 100, exact.denominator)
    return f"{exact.numerator}/{exact.denominator}", rounding + int(2 * remainder >= exact.denominator)


def verify(data):
    train_count = held_count = 0
    for row in read(data / "train.jsonl.gz"):
        if interpret(row["prompt"]) != parse(row["response"]):
            raise ValueError(f"rendered train answer mismatch: {row['id']}")
        train_count += 1
    keys = {row["id"]: row for row in read(data / "held-key.jsonl.gz")}
    for row in read(data / "held-input.jsonl.gz"):
        key = keys.pop(row["id"])
        if interpret(row["prompt"]) != (key["fraction"], key["percent"]):
            raise ValueError(f"rendered held answer mismatch: {row['id']}")
        held_count += 1
    if keys:
        raise ValueError("held questions missing")
    return {"train_rendered_matches": train_count, "held_rendered_matches": held_count}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=Path("data"), type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.data), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
