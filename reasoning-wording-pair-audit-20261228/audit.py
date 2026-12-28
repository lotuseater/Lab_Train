"""Audit controlled comparison units for frozen formal wording banks."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path


def bank(path):
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        rows = list(map(json.loads, stream))
    lookup = index(rows)
    if not lookup:
        raise ValueError("empty wording bank")
    for row in lookup.values():
        surface(row)
    return checksum, lookup


def index(rows):
    result = {}
    for row in rows:
        split, seed, ordinal = (row[field] for field in ("split", "seed", "index"))
        ident = split, seed, ordinal
        if (
            not isinstance(split, str)
            or not split
            or type(seed) is not int
            or type(ordinal) is not int
            or ordinal < 0
            or ident in result
        ):
            raise ValueError("invalid or duplicate split/seed/index")
        result[ident] = row
    return result


def surface(row):
    raw = row["prompt"].encode()
    ends = row["statement_ends"]
    question = row["question_end"]
    boundary = [0, *ends, question]
    if (
        len(ends) != len(row["statements"])
        or not ends
        or not all(type(x) is int for x in boundary)
        or not all(a < b for a, b in zip(boundary, boundary[1:]))
        or question > len(raw)
    ):
        raise ValueError(f"invalid UTF-8 boundary inventory: {row['index']}")
    for a, b in zip(boundary, boundary[1:]):
        raw[a:b].decode()
    raw[question:].decode()
    return raw, ends, question


def paired_rows(left, right):
    if left.keys() != right.keys():
        raise ValueError("banks have different row inventories")
    for ident, a in sorted(left.items()):
        b = right[ident]
        fields = (
            "split",
            "seed",
            "subject",
            "statements",
            "question",
            "answer",
            "formal",
        )
        if any(a[field] != b[field] for field in fields):
            raise ValueError(f"semantic identity differs at index {ident}")
        pa, ae, qa = surface(a)
        pb, be, qb = surface(b)
        local = []
        for i, (x, y) in enumerate(zip(ae, be, strict=True)):
            start_a = ae[i - 1] if i else 0
            start_b = be[i - 1] if i else 0
            clause = pa[start_a:x].strip() == pb[start_b:y].strip()
            prefix = pa[:x] == pb[:y]
            if prefix and not clause:
                raise ValueError(f"inconsistent aligned prefixes at {ident}/{i}")
            local.append((a["statements"][i][0], clause, prefix))
        yield ident, a["subject"], local, pa == pb, pa[ae[-1] : qa].strip() == pb[
            be[-1] : qb
        ].strip()


def receipt(path, checksum, rows):
    payload = json.loads(path.read_text())
    if payload["bank_sha256"] != checksum:
        raise ValueError("receipt is bound to a different wording bank")
    result = index(payload["rows"])
    if result.keys() != rows.keys():
        raise ValueError("incomplete or unexpected receipt row inventory")
    for ident, obs in result.items():
        flags = obs["statement_correct"]
        if (
            not isinstance(flags, list)
            or len(flags) != len(rows[ident]["statements"])
            or any(type(x) is not bool for x in flags)
            or type(obs["problem_correct"]) is not bool
        ):
            raise ValueError(f"invalid correctness flags at index {ident}")
    return result


def compare(left, right, left_receipt=None, right_receipt=None):
    digest_a, bank_a = left
    digest_b, bank_b = right
    if (left_receipt is None) != (right_receipt is None):
        raise ValueError("both receipts are required for outcomes")
    structural, statements, questions = (
        Counter(),
        defaultdict(Counter),
        defaultdict(Counter),
    )
    outcomes, frame_outcomes = defaultdict(Counter), defaultdict(Counter)
    for ident, subject, local, exact_prompt, exact_question in paired_rows(
        bank_a, bank_b
    ):
        structural.update(
            problems=1,
            exact_prompts=exact_prompt,
            exact_question_surface=exact_question,
            statements=len(local),
            exact_statement_surface=sum(x[1] for x in local),
            exact_statement_prefix=sum(x[2] for x in local),
        )
        questions[subject].update(
            problems=1,
            exact_prompts=exact_prompt,
            exact_question_surface=exact_question,
        )
        if left_receipt is not None:
            ao, bo = left_receipt[ident], right_receipt[ident]
            group = "exact_prompt" if exact_prompt else "different_prompt"
            tally(outcomes[group], ao["problem_correct"], bo["problem_correct"])
        for i, (slot, clause, prefix) in enumerate(local):
            statements[slot].update(
                statements=1, exact_surface=clause, exact_prefix=prefix
            )
            if left_receipt is not None:
                match = (
                    "exact_prefix"
                    if prefix
                    else "local_only" if clause else "different_surface"
                )
                a, b = ao["statement_correct"][i], bo["statement_correct"][i]
                tally(frame_outcomes[match], a, b)
                tally(frame_outcomes[f"{match}/{slot}"], a, b)
    report = {
        "left_sha256": digest_a,
        "right_sha256": digest_b,
        "structure": structural,
        "statements_by_slot": statements,
        "problems_by_subject": questions,
    }
    if left_receipt is not None:
        report.update(problem_outcomes=outcomes, statement_outcomes=frame_outcomes)
    return report


def tally(bucket, a, b):
    bucket.update(
        pairs=1,
        left_only=a and not b,
        right_only=b and not a,
        both=a and b,
        neither=not a and not b,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--left", type=Path, required=True)
    parser.add_argument("--right", type=Path, required=True)
    parser.add_argument("--left-receipt", type=Path)
    parser.add_argument("--right-receipt", type=Path)
    args = parser.parse_args()
    left, right = bank(args.left), bank(args.right)
    a = receipt(args.left_receipt, *left) if args.left_receipt else None
    b = receipt(args.right_receipt, *right) if args.right_receipt else None
    print(json.dumps(compare(left, right, a, b), sort_keys=True, indent=2))
