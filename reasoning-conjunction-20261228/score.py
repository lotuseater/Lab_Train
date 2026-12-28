"""Score free answers on signed conjunctions, including both decisive pairs."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path


def read_rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def first_line(answer):
    if not isinstance(answer, str):
        return ""
    for line in answer.splitlines():
        if line.strip():
            value = line.strip().removesuffix(".")
            if value[:1] + value[-1:] in ('""', "«»", "“”"):
                value = value[1:-1]
            return value.casefold()
    return ""


def score(key, predictions):
    labels = {row["id"]: row for row in key}
    if len(key) != len(labels):
        raise ValueError("duplicate key ID")
    received = {}
    for prediction in predictions:
        identifier = prediction["id"]
        if identifier in received or identifier not in labels:
            raise ValueError(f"unexpected or duplicate prediction ID: {identifier}")
        received[identifier] = first_line(prediction["answer"])

    bundles = defaultdict(dict)
    rows, pairs, triplets, invariance = (defaultdict(Counter) for _ in range(4))
    vocab = defaultdict(set)
    for item in key:
        vocab[item["language"]].add(item["answer"].casefold())
    for identifier, item in labels.items():
        lang, variant = item["language"], item["variant"]
        outcome = received.get(identifier)
        right = outcome == item["answer"].casefold()
        cell = f"{lang}/d{item['design_depth']}/{variant}/{item['label']}"
        for name in ("overall", cell):
            rows[name].update({
                "rows": 1, "right": int(right),
                "missing": int(outcome is None),
                "unrecognized": int(outcome is not None and outcome not in vocab[lang]),
                "determinate_to_unknown": int(item["label"] != "unknown" and outcome in ("unknown", "невідомо")),
            })
        bundle = bundles[item["group_id"], lang, variant]
        if item["label"] in bundle:
            raise ValueError("duplicate group verdict in key")
        bundle[item["label"]] = (right, item["changed_slot_vs_unknown"])

    complete_worlds = defaultdict(list)
    for (group, lang, variant), bundle in bundles.items():
        if set(bundle) != {"true", "false", "unknown"}:
            raise ValueError("group must contain every verdict exactly once")
        triplet = all(right for right, _ in bundle.values())
        triplets[f"{lang}/{variant}"].update({"triplets": 1, "all_right": int(triplet)})
        complete_worlds[group].append(triplet)
        for label in ("true", "false"):
            right, slot = bundle[label]
            if slot not in (2, 3):
                raise ValueError("missing decisive slot in key")
            both = right and bundle["unknown"][0]
            pairs[f"{lang}/{variant}/{label}/slot{slot}"].update({"pairs": 1, "both_right": int(both)})
        if variant != "base":
            base = bundles.get((group, lang, "base"))
            if base is None:
                raise ValueError("missing base render")
            all_right = triplet and all(right for right, _ in base.values())
            invariance[f"{lang}/base_with_{variant}"].update({"groups": 1, "all_right": int(all_right)})

    if any(len(records) != 6 for records in complete_worlds.values()):
        raise ValueError("every world must have both languages and all three renderings")
    return {
        "rows": rows, "pairs": pairs, "triplets": triplets, "invariance": invariance,
        "independent_worlds": len(complete_worlds),
        "all_variants_and_languages_correct": sum(all(records) for records in complete_worlds.values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()
    result = score(list(read_rows(args.key)), read_rows(args.predictions))
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
