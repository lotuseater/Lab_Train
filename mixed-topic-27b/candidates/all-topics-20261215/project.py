#!/usr/bin/env python3
"""Recompute dose.json from the pinned training release and the Lab's actual sampler."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


def project(root, reader, ftpack, plan):
    digest = sha256()
    fields = ("topic", "language", "case_id")
    index, remaining, cases_available = {}, {}, {}
    with (root / "train.jsonl").open(encoding="utf-8") as lines:
        for line in lines:
            row = json.loads(line)
            tag, language, case = (row.get(k, "") for k in fields)
            index[row["id"]] = tag
            remaining[row["id"]] = (language, case)
            if case:
                cases_available.setdefault(tag, set()).add(case)
    counts = Counter(index.values())
    weights = plan["topic_weights"]
    pack = ftpack.Pack(str(root / "packed"))
    stream = reader.RecordRows(pack.split("train"), index, plan["topics"].split(","),
                               weights, seed=plan["seed"], count=2 * plan["updates"])
    cases = defaultdict(Counter)
    represented = defaultdict(set)
    languages = defaultdict(Counter)
    draws, targets, steps, seen, coefficients = Counter(), Counter(), {}, set(), Counter()
    checkpoint = defaultdict(list)
    for i, refs in enumerate(stream.rows, 1):
        denominator = sum(ref.targets for ref in refs)
        for ref in refs:
            ident = ref.id
            seen.add(ident)
            topic = index[ident]
            language, case = remaining[ident]
            draws[topic] += 1
            targets[topic] += ref.targets
            # RowMeanBatchedUpdate assigns each of two complete rows half the step weight.
            coefficients[topic] += ref.targets / denominator
            languages[topic][language] += 1
            digest.update((ident + "\n").encode())
            if case:
                cases[topic][case] += 1
                represented[topic, language].add(case)
            if draws[topic] == counts[topic]:
                steps[topic] = (i + 1) // 2
        if i % 600 == 0:
            for topic in weights:
                checkpoint[topic].append(draws[topic])
    if (digest.hexdigest() != plan["ordered_draws_sha256"] or draws != plan["projected_draws"]
            or targets != plan["projected_assistant_tokens"]):
        raise ValueError("sampler projection changed, check reader and release")
    topics = {}
    for topic, weight in weights.items():
        record = dict(weight=weight, available=counts[topic], draws=draws[topic],
                      coverage=round(draws[topic] / counts[topic], 3), targets=targets[topic],
                      target_percent=round(100 * targets[topic] / sum(targets.values()), 2),
                      row_mean_weight_percent=round(100 * coefficients[topic] / len(stream.rows), 3),
                      draws_at_checkpoint=checkpoint[topic], languages=languages[topic])
        if topic in steps:
            record["exhausted_by_step"] = steps[topic]
        if topic in cases:
            record.update(cases_drawn=len(cases[topic]), cases_available=len(cases_available[topic]),
                          cases_both_languages=len(represented[topic, "en"] & represented[topic, "uk"]),
                          max_case_draws=max(cases[topic].values()))
        topics[topic] = record
    return dict(ordered_draws_sha256=digest.hexdigest(), total_draws=sum(draws.values()),
                total_targets=sum(targets.values()), unique_ids=len(seen), topics=topics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    lab = args.lab.resolve()
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(lab / "tools/ft-format/python"),
                    str(lab / "tools/lab-jobs/blocks/kinds/direct27b/code")]
    import handoff
    import pack_input
    import ftpack
    with tempfile.TemporaryDirectory(prefix="edu27-check-") as tmp:
        from contextlib import redirect_stdout
        with redirect_stdout(sys.stderr):
            doc = handoff.verify(lab, handoff.HERE / "release", Path(tmp), args.sha256)
        print(json.dumps(project(Path(tmp), pack_input, ftpack, doc["plan"]), indent=2))


if __name__ == "__main__":
    main()
