"""Grade status, amount, payment evidence and matched withdrawal contrasts."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re
import unicodedata

from build import LABELS, parse


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def indexed(rows):
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate ID")
    return result


def encode(status, amount, ids, language):
    return f"{LABELS[language][status]}\n{amount if amount is not None else '-'}\n{' '.join(ids) or '-'}"


def score(keys, predictions):
    keys, obs = indexed(keys), indexed(predictions)
    if obs.keys() - keys.keys():
        raise ValueError("unexpected ID")
    metrics, grids, worlds = defaultdict(Counter), defaultdict(dict), defaultdict(list)
    for ident, key in keys.items():
        answer = obs.get(ident, {}).get("answer", "")
        lines = [
            unicodedata.normalize("NFC", x.strip()).casefold()
            for x in answer.splitlines()
            if x.strip()
        ]
        state, value, evidence = (lines + [""] * 3)[:3]
        status = state == LABELS[key["language"]][key["status"]]
        amount = (
            value in ("-", "—")
            if key["amount"] is None
            else bool(re.fullmatch(r"[0-9]{1,8}", value))
            and int(value) == key["amount"]
        )
        support = (
            evidence in ("-", "—")
            if not key["support"]
            else sorted(evidence.split())
            == sorted(x.casefold() for x in key["support"])
        )
        correct = status and amount and support
        for bucket in ("all", key["language"], key["task"], key["status"]):
            metrics[bucket].update(
                rows=1,
                status=status,
                amount=amount,
                support=support,
                complete=correct,
                missing=ident not in obs,
            )
        grids[key["group_id"], key["language"], key["task"]][
            key["link_withdrawn"], key["amount_withdrawn"]
        ] = (correct, key["status"], key["amount"], key["support"])
        worlds[key["group_id"]].append(correct)
    pairs = defaultdict(Counter)
    for (_, _, task), cell in grids.items():
        if set(cell) != {(0, 0), (0, 1), (1, 0), (1, 1)}:
            raise ValueError("incomplete grid")
        for name, indices in (
            ("link", [((0, i), (1, i)) for i in range(2)]),
            ("amount", [((i, 0), (i, 1)) for i in range(2)]),
        ):
            for a, b in indices:
                left, right = cell[a], cell[b]
                change = "changed" if left[1:] != right[1:] else "invariant"
                pairs[f"{name}/{change}"].update(
                    pairs=1, both_complete=left[0] and right[0]
                )
                pairs[f"{task}/{name}/{change}"].update(
                    pairs=1, both_complete=left[0] and right[0]
                )
    if any(len(rows) != 40 for rows in worlds.values()):
        raise ValueError("incomplete world")
    return {
        "rows": metrics,
        "pairs": pairs,
        "worlds": len(worlds),
        "complete_worlds": sum(all(rows) for rows in worlds.values()),
    }


def ignore_withdrawals(inputs, keys):
    labels = indexed(keys)
    predictions = []
    for row in inputs:
        lines = row["prompt"].splitlines()
        lines[2:-2] = [re.sub(r"\bN\b", "Y", line) for line in lines[2:-2]]
        lang = labels[row["id"]]["language"]
        status, amount, ids = parse("\n".join(lines), "held", lang)
        predictions.append(
            {"id": row["id"], "answer": encode(status, amount, ids, lang)}
        )
    return score(keys, predictions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--predictions", type=Path)
    source.add_argument("--ignore-withdrawals", type=Path)
    args = parser.parse_args()
    keys = read(args.key)
    result = (
        score(keys, read(args.predictions))
        if args.predictions
        else ignore_withdrawals(read(args.ignore_withdrawals), keys)
    )
    print(json.dumps(result, sort_keys=True, indent=2))
