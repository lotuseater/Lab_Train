"""Read matched whole-string log scores for the eleven chance answers."""

import argparse
from collections import defaultdict
from fractions import Fraction
import json
import math
from pathlib import Path

from build import HERE, read, rounded, sha

KEY_PIN = "7f129d9efc824401cc6eefe21bef6ab51c49e1cb0f36a68fc5d91623bfd44818"
PROMPT_PIN = "e3131669914898737f6d4b4ba6245d869f9dceaf14a38b7c20e15abc4262669c"
PERCENTAGES = tuple(range(0, 101, 10))
CANDIDATES = tuple(f"{p} percent" for p in PERCENTAGES)


def normalized_scores(values):
    if not isinstance(values, dict) or set(values) != set(CANDIDATES):
        raise ValueError("expected exactly the 11 named candidate strings")
    scores = []
    for name in CANDIDATES:
        raw = values[name]
        if raw is None:
            scores.append(-math.inf)
        elif type(raw) in (int, float) and math.isfinite(raw) and raw <= 0:
            scores.append(float(raw))
        else:
            raise ValueError(f"invalid whole-string log probability for {name}")
    peak = max(scores)
    if not math.isfinite(peak):
        raise ValueError("all candidates have zero mass")
    weights = [math.exp(s - peak) for s in scores]
    total = math.fsum(weights)
    best = scores.index(peak)
    return [w / total for w in weights], best, scores.count(peak) > 1


def join(keys, predictions):
    index = {r["id"]: r for r in keys}
    seen = {}
    for row in predictions:
        ident = row["id"]
        if ident not in index or ident in seen:
            raise ValueError(f"unexpected or duplicate held ID: {ident}")
        try:
            seen[ident] = normalized_scores(row["log_scores"])
        except (KeyError, ValueError) as err:
            raise ValueError(f"{ident}: {err}") from err
    detail = {}
    for ident, row in index.items():
        p = Fraction(row["exact"])
        gold = rounded(p)
        if row["answer"] != f"{gold} percent":
            raise ValueError(f"rounded key disagrees with exact chance: {ident}")
        if ident not in seen:
            continue
        weights, best, tie = seen[ident]
        mean = math.fsum(a * b for a, b in zip(PERCENTAGES, weights, strict=True))
        argmax = PERCENTAGES[best]
        detail[ident] = dict(expected_percent=mean, exact_percent=float(p * 100),
                             abs_error_pp=abs(mean - float(p * 100)), gold_percent=gold,
                             normalized_probabilities=weights,
                             argmax_percent=argmax, argmax_tie=tie,
                             argmax_abs_error_pp=abs(argmax - gold))
    return detail


def mean(values):
    values = list(values)
    return math.fsum(values) / len(values) if values else None


def score(keys, predictions, baseline=None, include_rows=False):
    scored = join(keys, predictions)
    other = join(keys, baseline) if baseline is not None else None
    strata = defaultdict(list)
    for row in keys:
        family, depth = row["family"], row["depth"]
        for name in ("all", family, f"{family}/depth-{depth}"):
            strata[name].append(row)

    cells = {}
    for name, group in strata.items():
        available = [scored[r["id"]] for r in group if r["id"] in scored]
        wrong = [r for r in available if r["argmax_abs_error_pp"]]
        one_off = sum(r["argmax_abs_error_pp"] == 10 for r in wrong)
        cells[name] = dict(
            rows=len(group), scored=len(available), missing=len(group) - len(available),
            exact_argmax=len(available) - len(wrong), wrong_argmax=len(wrong),
            tied_argmax=sum(r["argmax_tie"] for r in available),
            wrong_one_step=one_off, wrong_one_step_share=one_off / len(wrong) if wrong else None,
            mean_expected_error_pp=mean(r["abs_error_pp"] for r in available),
            mean_gold_rounding_error_pp=mean(abs(r["gold_percent"] - r["exact_percent"]) for r in available),
            mean_argmax_rounded_error_pp=mean(r["argmax_abs_error_pp"] for r in available),
        )
        if other is not None:
            ids = [r["id"] for r in group if r["id"] in scored and r["id"] in other]
            cells[name]["matched_baseline"] = dict(
                rows=len(ids), unmatched=len(group) - len(ids),
                candidate_minus_baseline_mae_pp=mean(
                    scored[i]["abs_error_pp"] - other[i]["abs_error_pp"] for i in ids),
                candidate_exact=sum(scored[i]["argmax_abs_error_pp"] == 0 for i in ids),
                baseline_exact=sum(other[i]["argmax_abs_error_pp"] == 0 for i in ids),
            )
    result = dict(cells=cells)
    if include_rows:
        result["per_row"] = scored
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("candidates", help="Print the exact candidate strings and held input pin")
    scorer = sub.add_parser("score")
    scorer.add_argument("--predictions", required=True, type=Path)
    scorer.add_argument("--baseline", type=Path)
    scorer.add_argument("--completion-boundary", choices=("eos", "none"), required=True)
    scorer.add_argument("--include-rows", action="store_true")
    args = cli.parse_args()
    if args.command == "candidates":
        print(json.dumps(dict(candidates=CANDIDATES, held_input_sha256=PROMPT_PIN), indent=2))
        return
    key = HERE / "data/held-key.jsonl.gz"
    if sha(key) != KEY_PIN:
        cli.error("changed #332 held key")
    report = score(list(read(key)), read(args.predictions),
                   read(args.baseline) if args.baseline else None, args.include_rows)
    report.update(completion_boundary=args.completion_boundary, held_key_sha256=KEY_PIN,
                  candidate_strings=CANDIDATES)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
