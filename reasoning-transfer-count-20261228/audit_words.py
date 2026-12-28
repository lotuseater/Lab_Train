"""Bind the historical count rows and audit two independent integer ledgers."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import runpy
from statistics import mean

_coverage = runpy.run_path(str(Path(__file__).resolve().parent.parent
                              / "reasoning-probability-coverage-20261228/audit.py"))
require = _coverage["require"]
bank_rows = _coverage["bank_rows"]
read_pinned = _coverage["read_pinned"]
bind = _coverage["bind"]


def ledger(row):
    question, query = row["question"]
    require(question == "q_count", "unexpected integer question")
    target = query["who"]
    # Target-relative names identify complete event sequences across renaming.
    roles = {target: 0}
    balances, offsets, events = {}, [], []
    for operation, fields in row["statements"]:
        owner, amount = fields["who"], fields["n"]
        require(type(amount) is int and amount >= 0, "invalid count")
        role = roles.setdefault(owner, len(roles))
        if operation == "c_start":
            require(owner not in balances and fields["items"] == query["items"], "invalid start")
            balances[owner] = amount
            events.append((operation, role, amount))
            if owner == target:
                offsets.append(("start", amount))
        else:
            require(owner in balances, "owner is missing a starting balance")
            if operation == "c_give":
                other = fields["other"]
                require(other in balances and other != owner, "invalid transfer endpoint")
                other_role = roles.setdefault(other, len(roles))
                events.append((operation, role, other_role, amount))
                balances[owner] -= amount
                balances[other] += amount
                if target == owner:
                    offsets.append(("transfer", -amount))
                elif target == other:
                    offsets.append(("transfer", amount))
            elif operation in ("c_find", "c_lose"):
                change = amount if operation == "c_find" else -amount
                events.append((operation, role, amount))
                balances[owner] += change
                if owner == target:
                    offsets.append(("external", change))
            else:
                raise ValueError(f"unexpected count event {operation}")
            require(balances[owner] >= 0, "negative physical inventory")
    projected = sum(amount for _, amount in offsets)
    require(re.fullmatch(r"(0|[1-9][0-9]*)", row["answer"]) and balances[target] == projected == int(row["answer"]),
            "ledger, independent target projection and recorded answer disagree")
    count_only = sum(amount for kind, amount in offsets if kind != "transfer")
    inverted = count_only - sum(amount for kind, amount in offsets if kind == "transfer")
    # More permissive computational overlap: preserve only the signed target
    # terms. This is separate from matching the full ordered ledger program.
    return tuple(events), tuple(sorted(offsets)), {
        "answer": projected, "ignore_transfers": count_only, "reverse_transfers": inverted,
        "transfer_events": sum(event[0] == "c_give" for event in events),
        "target_transfers": sum(kind == "transfer" for kind, _ in offsets),
        "steps": len(events) - len(balances),
    }


def summarize(rows):
    if not rows:
        return {"rows": 0}
    counts = {
        name: sum(row[name] for row in rows)
        for name in ("free_original_right", "free_glued_right", "tf_normal_right", "tf_disconnected_right",
                     "train_matching_ordered_ledger", "train_matching_target_arithmetic", "ignore_transfers_right",
                     "reverse_transfers_right", "parent_tf_complete_read")
    }
    return {
        **counts, "rows": len(rows),
        "tf_repaired": sum(row["tf_normal_right"] and not row["tf_disconnected_right"] for row in rows),
        "tf_harmed": sum(not row["tf_normal_right"] and row["tf_disconnected_right"] for row in rows),
        "tf_mean_nll_disconnected": round(mean(row["tf_nll_disconnected"] for row in rows), 6),
        "tf_mean_nll_normal": round(mean(row["tf_nll_normal"] for row in rows), 6),
    }


def audit(train, words, raw_free, raw_parent):
    free, parent, free_rows, ordered_digest = bind(raw_free, raw_parent, words)
    orders, projections = set(), set()
    depth_counts = Counter()
    for row in train:
        if row["subject"] != "counts":
            continue
        ordered, projection, example = ledger(row)
        orders.add(ordered)
        projections.add(projection)
        depth_counts[example["steps"]] += 1
    arms = free["eval_rows"]["words"]
    formal = parent["eval_rows"]["words"]["normal"]["parse"]
    result = []
    slot_errors = defaultdict(Counter)
    for row, paired in zip(words, free_rows):
        if row["subject"] != "counts":
            continue
        ordered, projection, example = ledger(row)
        idx = row["index"]
        bits = formal["statements"][idx]
        require(len(bits) == len(row["statements"]) and set(bits) <= {"0", "1"}
                and formal["question"][idx] in {"0", "1"}, "malformed formal read")
        mismatches = []
        for ordinal, ((operation, _), correct) in enumerate(zip(row["statements"], bits)):
            slot_errors[operation].update({"rows": 1, "wrong": int(correct == "0")})
            if correct == "0":
                mismatches.append({"statement_index": ordinal, "operation": operation})
        result.append({
            "parent_tf_statement_mismatches": mismatches,
            **example, "index": idx,
            "train_matching_ordered_ledger": ordered in orders,
            "train_matching_target_arithmetic": projection in projections,
            "ignore_transfers_right": example["ignore_transfers"] == example["answer"],
            "reverse_transfers_right": example["reverse_transfers"] == example["answer"],
            "free_original_right": paired["original"]["right"], "free_glued_right": paired["glued"]["right"],
            "tf_normal_right": arms["normal"]["right"][idx] == "1",
            "tf_disconnected_right": arms["disconnected"]["right"][idx] == "1",
            "tf_nll_normal": arms["normal"]["answer_nll"][idx],
            "tf_nll_disconnected": arms["disconnected"]["answer_nll"][idx],
            "parent_tf_complete_read": formal["question"][idx] == "1" and set(bits) == {"1"},
        })
    require(len(result) == 85, "unexpected number of count rows")
    return {
        "schema": "lab_train.historical_transfer_count.v1",
        "input_sha256": {name: _coverage["PINS"][name] for name in ("train", "words", "free_receipt", "training_receipt")},
        "ordered_prompt_answer_sha256": ordered_digest,
        "train_count_rows_by_steps": depth_counts,
        "distinct_train_ordered_ledgers": len(orders),
        "distinct_train_target_arithmetic": len(projections),
        "overall": summarize(result),
        "parent_tf_errors_by_statement_kind": slot_errors,
        "by_number_of_steps": {n: summarize([row for row in result if row["steps"] == n]) for n in sorted(depth_counts)},
        "by_target_transfer_count": {n: summarize([row for row in result if row["target_transfers"] == n])
                                     for n in sorted({row["target_transfers"] for row in result})},
        "by_parent_tf_complete_read": {
            str(complete).lower(): summarize([row for row in result if row["parent_tf_complete_read"] == complete])
            for complete in (True, False)
        },
        "rows": result,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("train", "words", "free-receipt", "training-receipt"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    report = audit(bank_rows(args.train, "train"), bank_rows(args.words, "words"),
                   read_pinned(args.free_receipt, "free_receipt"), read_pinned(args.training_receipt, "training_receipt"))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
