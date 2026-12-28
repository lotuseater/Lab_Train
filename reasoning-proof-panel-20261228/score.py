"""Score grouped free answers; load keys only after generating predictions."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path


def read_rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def first_line(text):
    if not isinstance(text, str):
        raise ValueError("prediction answer must be text")
    for line in text.splitlines():
        if line.strip():
            return line.strip().casefold().removesuffix(".")
    return ""


def score(key, predictions):
    labels = {row["id"]: row for row in key}
    if len(labels) != len(key):
        raise ValueError("duplicate key id")
    predicted = {}
    for row in predictions:
        identifier = row["id"]
        if identifier not in labels or identifier in predicted:
            raise ValueError(f"unrecognized or duplicate prediction id: {identifier}")
        predicted[identifier] = first_line(row["answer"])

    allowed = defaultdict(set)
    for row in key:
        allowed[row["language"]].add(row["answer"].casefold())

    metrics = defaultdict(Counter)
    bundles = defaultdict(dict)
    invalid = 0
    for identifier, row in labels.items():
        answer = predicted.get(identifier)
        invalid += answer is not None and answer not in allowed[row["language"]]
        right = answer == row["answer"].casefold()
        stratum = f"{row['language']}/{row['domain']}/d{row['depth']}/{row['answer']}/{row['variant']}"
        for name in ("overall", "variant/" + row["variant"], stratum):
            metrics[name].update({"rows": 1, "right": int(right)})
        if answer in allowed[row["language"]]:
            metrics[stratum]["predict:" + answer] += 1
        bundles[row["group_id"], row["language"]][row["case"], row["variant"]] = right

    paired = defaultdict(Counter)
    for (_, language), bundle in bundles.items():
        cases = sorted({case for case, _ in bundle})
        variants = sorted({variant for _, variant in bundle})
        if len(cases) != 3 or set(variants) != {"base", "adjacency", "layout", "rename"} or len(bundle) != 12:
            raise ValueError("incomplete or duplicate group in held key")
        for variant in variants:
            outcomes = [bundle[case, variant] for case in cases]
            paired[f"{language}/premise_triplet/{variant}"].update({"groups": 1, "right": int(all(outcomes))})
            if variant != "base":
                invariant = [outcome and bundle[case, "base"] for case, outcome in zip(cases, outcomes)]
                paired[f"{language}/base_with_{variant}"].update({"groups": 1, "right": int(all(invariant))})
        paired[f"{language}/all_variants"].update({"groups": 1, "right": int(all(bundle.values()))})
    return {
        "missing": len(labels) - len(predicted),
        "invalid": invalid,
        "independent_groups": len({row["group_id"] for row in key}),
        "rows": metrics,
        "groups_by_language": paired,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(score(read_rows(args.key), read_rows(args.predictions)), ensure_ascii=False,
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
