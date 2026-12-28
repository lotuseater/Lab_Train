"""Score state, value and exact revision support with matched cutoff pairs."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re
import unicodedata

from build import LABELS, sql_oracle


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def index(rows):
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate ID")
    return result


def encode(result, lang):
    state, amount, support = result
    return f"{LABELS[lang][state]}\n{amount if amount is not None else '-'}\n{' '.join(support) or '-'}"


def grade(k, answer):
    lines = [
        unicodedata.normalize("NFC", line.strip()).casefold()
        for line in answer.splitlines()
        if line.strip()
    ]
    label, amount, support = (lines + [""] * 3)[:3]
    state = label == LABELS[k["language"]][k["state"]]
    value = (
        amount in ("-", "—")
        if k["amount"] is None
        else bool(re.fullmatch(r"[0-9]{1,8}", amount)) and int(amount) == k["amount"]
    )
    evidence = (
        support in ("-", "—")
        if not k["support"]
        else sorted(support.split()) == sorted(x.casefold() for x in k["support"])
    )
    return state, value, evidence


def score(keys, outputs):
    keys, outputs = index(keys), index(outputs)
    if outputs.keys() - keys.keys():
        raise ValueError("unexpected ID")
    strata, cells, worlds = defaultdict(Counter), defaultdict(dict), defaultdict(list)
    for ident, k in keys.items():
        state, value, evidence = grade(k, outputs.get(ident, {}).get("answer", ""))
        exact = state and value and evidence
        for name in ("all", k["language"], k["mode"], k["time"], k["operation"]):
            strata[name].update(
                rows=1,
                state=state,
                amount=value,
                support=evidence,
                complete=exact,
                missing=ident not in outputs,
            )
        cell = cells[k["group_id"], k["language"], k["mode"], k["operation"]]
        if k["time"] in cell:
            raise ValueError("duplicate time")
        cell[k["time"]] = exact
        worlds[k["group_id"]].append(exact)
    pairs = defaultdict(Counter)
    for (_, _, mode, _), cell in cells.items():
        if set(cell) != {"early", "late"}:
            raise ValueError("unmatched cutoff")
        for bucket in ("all", mode):
            pairs[bucket].update(pairs=1, both_correct=all(cell.values()))
    if any(len(values) != 24 for values in worlds.values()):
        raise ValueError("incomplete world")
    return {
        "rows": strata,
        "cutoff_pairs": pairs,
        "worlds": len(worlds),
        "complete_worlds": sum(all(v) for v in worlds.values()),
    }


def controls(keys, prompts):
    prompts = index(prompts)
    cells = defaultdict(dict)
    for k in keys:
        cells[k["group_id"], k["language"], k["mode"], k["operation"]][k["time"]] = k
    out = {}
    for cutoff in ("early", "late"):
        outputs = []
        for cell in cells.values():
            gold = cell[cutoff]
            guessed = sql_oracle(
                prompts[gold["id"]]["prompt"], "held", gold["language"]
            )
            outputs.extend(
                {"id": k["id"], "answer": encode(guessed, k["language"])}
                for k in cell.values()
            )
        out[f"always_{cutoff}"] = score(keys, outputs)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", type=Path, required=True)
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--predictions", type=Path)
    modes.add_argument("--cutoff-controls", type=Path)
    args = p.parse_args()
    keys = read(args.key)
    result = (
        score(keys, read(args.predictions))
        if args.predictions
        else controls(keys, read(args.cutoff_controls))
    )
    print(json.dumps(result, indent=2, sort_keys=True))
