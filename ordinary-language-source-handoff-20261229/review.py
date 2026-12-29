"""Blind complete prose responses and aggregate adjudicated retention."""

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path

from build import HERE, read, write


def table(rows):
    indexed = {row["id"]: row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError("duplicate row ID")
    return indexed


def prepare(inputs, keys, runs, salt):
    prompts, rubric = table(inputs), table(keys)
    if prompts.keys() != rubric.keys():
        raise ValueError("key and inputs do not align")
    if not salt or len(runs) < 2:
        raise ValueError("use a private salt and at least two checkpoint outputs")
    cards, mapping = [], []
    for label, records in runs.items():
        answers = table(records)
        if answers.keys() - prompts.keys():
            raise ValueError("output IDs differ from panel")
        for ident, prompt in prompts.items():
            answer = answers.get(ident)
            raw = answer["answer"] if answer is not None else ""
            if not isinstance(raw, str):
                raise ValueError("answer must be the complete raw string")
            blind = hashlib.sha256(
                json.dumps([salt, label, ident]).encode()
            ).hexdigest()
            cards.append(
                {
                    "id": blind,
                    "prompt": prompt["prompt"],
                    "response": raw,
                    "criteria": rubric[ident]["criteria"],
                }
            )
            mapping.append(
                {
                    "id": blind,
                    "row_id": ident,
                    "run": label,
                    "received": answer is not None,
                    "stop_reason": (
                        answer.get("stop_reason") if answer is not None else None
                    ),
                }
            )
    return tuple(sorted(rows, key=lambda r: r["id"]) for rows in (cards, mapping))


def aggregate(
    keys, mapping, grades, criterion_names=("verified", "unverified", "instruction")
):
    reserved = {
        "rows",
        "complete",
        "critical",
        "missing",
        "default",
        "exception",
        "unchanged",
    }
    if (
        len(criterion_names) != 3
        or len(set(criterion_names)) != 3
        or reserved.intersection(criterion_names)
    ):
        raise ValueError("provide three distinct, nonreserved criterion names")
    references = table(mapping)
    adjudicated = table(grades)
    if adjudicated.keys() - references.keys():
        raise ValueError("unknown review card ID")

    path = HERE.parent / "ordinary-language-exceptions-20261228/score.py"
    spec = importlib.util.spec_from_file_location("ordinary_exception_score", path)
    scorer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scorer)
    result = {}
    for label in sorted({row["run"] for row in mapping}):
        mapped = [row for row in mapping if row["run"] == label]
        received = [row for row in mapped if row["received"]]
        grades_for_run = [
            {**adjudicated[row["id"]], "id": row["row_id"]}
            for row in received
            if row["id"] in adjudicated
        ]
        if {row["row_id"] for row in mapped} != {row["id"] for row in keys} or len(
            mapped
        ) != len(keys):
            raise ValueError("incomplete run mapping")
        mode_reports = {}
        for mode in ("all", *sorted({row["mode"] for row in keys})):
            subset = [row for row in keys if mode == "all" or row["mode"] == mode]
            ids = {row["id"] for row in subset}
            report = scorer.score(
                subset, [row for row in grades_for_run if row["id"] in ids]
            )
            for counts in report["rows"].values():
                for old, new in zip(
                    ("default", "exception", "unchanged"), criterion_names, strict=True
                ):
                    counts[new] = counts.pop(old)
            mode_reports[mode] = {
                k: v for k, v in report.items() if k != "paired_changes"
            }
        result[label] = {
            "results": mode_reports,
            "missing_outputs": len(mapped) - len(received),
            "missing_received_adjudications": len(received) - len(grades_for_run),
            "stop_reasons": Counter(
                row["stop_reason"] or "unspecified" for row in received
            ),
        }
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    card = sub.add_parser("prepare")
    for name in ("input", "key", "salt-file", "cards", "mapping"):
        card.add_argument("--" + name, type=Path, required=True)
    card.add_argument(
        "--run", action="append", nargs=2, metavar=("LABEL", "JSONL"), required=True
    )
    score = sub.add_parser("score")
    for name in ("key", "mapping", "grades"):
        score.add_argument("--" + name, type=Path, required=True)
    score.add_argument(
        "--criterion-names", nargs=3, default=("verified", "unverified", "instruction")
    )
    args = cli.parse_args()
    if args.action == "prepare":
        if args.cards.resolve() == args.mapping.resolve() or len(dict(args.run)) != len(
            args.run
        ):
            cli.error("use distinct output paths and unique run names")
        cards, mapping = prepare(
            read(args.input),
            read(args.key),
            {label: read(Path(path)) for label, path in args.run},
            args.salt_file.read_text().strip(),
        )
        write(args.mapping, mapping)
        write(args.cards, cards)
    else:
        print(
            json.dumps(
                aggregate(
                    read(args.key),
                    read(args.mapping),
                    read(args.grades),
                    args.criterion_names,
                ),
                indent=2,
                sort_keys=True,
            )
        )
