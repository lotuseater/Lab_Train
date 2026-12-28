"""Score common-arm predictions with paired uncertainty by world."""

import argparse
from collections import defaultdict
import gzip
import json
import math
from pathlib import Path
from random import Random
import re
from statistics import median, quantiles

BOOTSTRAP_REPLICATES = 10000
BOOTSTRAP_SEED = 8011
TELEMETRY = ("prompt_tokens", "generated_tokens", "elapsed_ms")


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream]
    indexed = {row["id"]: row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"duplicate IDs in {path}")
    return indexed


def classify(keys, predictions):
    if predictions.keys() != keys.keys():
        raise ValueError("predictions must contain exactly the held IDs")
    for ident, key in keys.items():
        row = predictions[ident]
        text = row["answer"].strip()
        answer = (
            bool(re.fullmatch(r"-?(?:0|[1-9][0-9]*)", text)) and text == key["answer"]
        )
        record = row.get("record")
        if record is not None and (
            not isinstance(record, dict)
            or record.keys() != {"query", "facts"}
            or not isinstance(record["query"], list)
            or not isinstance(record["facts"], list)
        ):
            raise ValueError(f"invalid record schema on {ident}")
        correct_record = (
            None
            if record is None
            else (
                record["query"] == key["record"]["query"]
                and sorted(map(json.dumps, record["facts"]))
                == sorted(map(json.dumps, key["record"]["facts"]))
            )
        )
        telemetry = {}
        for field in TELEMETRY:
            if field in row:
                value = row[field]
                if (
                    type(value) not in (int, float)
                    or not math.isfinite(value)
                    or value < 0
                ):
                    raise ValueError(f"invalid {field} on {ident}")
                telemetry[field] = value
        yield ident, answer, correct_record, telemetry


def paired(left, right):
    """The panel has one row per world, so the bootstrap samples row deltas."""
    n = len(left)
    wins = sum(a and not b for a, b in zip(left, right, strict=True))
    losses = sum(b and not a for a, b in zip(left, right, strict=True))
    discordant = wins + losses
    rng = Random(BOOTSTRAP_SEED)
    draws = []
    for _ in range(BOOTSTRAP_REPLICATES):
        contested = rng.binomialvariate(n, discordant / n)
        good = rng.binomialvariate(contested, wins / discordant) if contested else 0
        draws.append(100 * (2 * good - contested) / n)
    cuts = quantiles(draws, n=40, method="inclusive")
    tail = sum(math.comb(discordant, k) for k in range(min(wins, losses) + 1))
    p_log10 = min(0.0, math.log10(2 * tail) - discordant * math.log10(2))
    p_value = min(1.0, 2 * tail / (1 << discordant))
    return {
        "wins": wins,
        "losses": losses,
        "delta_pp": 100 * (wins - losses) / n,
        "paired_ci95_pp": [cuts[0], cuts[-1]],
        "mcnemar_exact_p": p_value or None,
        "mcnemar_exact_log10_p": p_log10,
    }


def score(keys, arms):
    if len({key["world_id"] for key in keys.values()}) != len(keys):
        raise ValueError("this scorer expects a single prompt per world")
    groups = defaultdict(list)
    for ident, key in keys.items():
        family, language, length = (
            key[name] for name in ("family", "language", "length")
        )
        for bucket in (
            "all",
            f"family/{family}",
            f"language/{language}",
            f"length/{length}",
            f"cell/{family}/{language}/{length}",
        ):
            groups[bucket].append(ident)
    results = {
        arm: {
            ident: (answer, record, time)
            for ident, answer, record, time in classify(keys, rows)
        }
        for arm, rows in arms.items()
    }
    report = {}
    for bucket, ids in groups.items():
        stats = {}
        for arm, rows in results.items():
            answer, record, time = zip(*(rows[i] for i in ids), strict=True)
            seen_record = sum(v is not None for v in record)
            if seen_record not in (0, len(ids)):
                raise ValueError(f"incomplete record predictions for {arm}/{bucket}")
            stats[arm] = {
                "free_correct": sum(answer),
                "record_correct": (
                    sum(v is True for v in record) if seen_record else None
                ),
                "record_and_free_correct": (
                    sum(a and r is True for a, r in zip(answer, record))
                    if seen_record
                    else None
                ),
            }
            for field in TELEMETRY:
                values = [row[field] for row in time if field in row]
                if values:
                    stats[arm][field] = {
                        "rows": len(values),
                        "median": median(values),
                        "total": sum(values),
                    }
        cell = {"worlds": len(ids), "arms": stats}
        if len(arms) == 2:
            candidate, reference = results.values()
            cell["free_paired"] = paired(
                [candidate[i][0] for i in ids], [reference[i][0] for i in ids]
            )
            if all(results[arm][ids[0]][1] is not None for arm in results):
                cell["record_paired"] = paired(
                    [candidate[i][1] for i in ids], [reference[i][1] for i in ids]
                )
        report[bucket] = cell
    return {
        "bootstrap_seed": BOOTSTRAP_SEED,
        "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        "groups": report,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--key", type=Path, required=True)
    cli.add_argument("--predictions", type=Path, required=True)
    cli.add_argument("--reference", type=Path)
    args = cli.parse_args()
    arms = {"candidate": read(args.predictions)}
    if args.reference:
        arms["reference"] = read(args.reference)
    print(json.dumps(score(read(args.key), arms), sort_keys=True, indent=2))
