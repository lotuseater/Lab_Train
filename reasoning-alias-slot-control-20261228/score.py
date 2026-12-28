"""Score full single-payment answers, paired slot choices and withdrawal controls."""

import argparse
from collections import Counter, defaultdict
import gzip
from itertools import combinations
import json
from pathlib import Path
import re
import unicodedata

from build import BASE, ROLES


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def index(rows):
    result = {row["id"]: row for row in rows}
    if len(rows) != len(result):
        raise ValueError("duplicate ID")
    return result


def encode(result, lang):
    status, amount, support = result
    return f"{BASE.LABELS[lang][status]}\n{amount if amount is not None else '-'}\n{' '.join(support) or '-'}"


def score(rows, predictions):
    keys, outputs = index(rows), index(predictions)
    if outputs.keys() - keys.keys():
        raise ValueError("unexpected prediction ID")
    strata, cells, worlds = defaultdict(Counter), defaultdict(dict), defaultdict(list)
    for ident, key in keys.items():
        answer = outputs.get(ident, {}).get("answer", "")
        lines = [
            unicodedata.normalize("NFC", line.strip()).casefold()
            for line in answer.splitlines()
            if line.strip()
        ]
        status, amount, evidence = (lines + [""] * 3)[:3]
        lang = key["language"]
        state_correct = status == BASE.LABELS[lang][key["status"]]
        value_correct = (
            amount in ("-", "—")
            if key["amount"] is None
            else bool(re.fullmatch(r"[0-9]{1,8}", amount))
            and int(amount) == key["amount"]
        )
        support_correct = (
            evidence in ("-", "—")
            if not key["support"]
            else evidence.split() == [pay.casefold() for pay in key["support"]]
        )
        exact = state_correct and value_correct and support_correct
        for name in ("all", lang, key["role"], f"slot/{key['slot']}", key["status"]):
            strata[name].update(
                rows=1,
                status=state_correct,
                amount=value_correct,
                support=support_correct,
                complete=exact,
                missing=ident not in outputs,
            )
        cell = cells[key["group_id"], lang, key["role"]]
        coord = key["link_withdrawn"], key["withdrawn_slot"], key["slot"]
        if coord in cell:
            raise ValueError("duplicate coordinate")
        cell[coord] = exact, (key["status"], key["amount"], tuple(key["support"]))
        worlds[key["group_id"]].append(exact)
    expected = {
        (link, down, slot)
        for link in (False, True)
        for down in (0, 1, 2)
        for slot in (1, 2)
    }
    pairs = defaultdict(Counter)
    for (_, _, role), cell in cells.items():
        if role not in ROLES or set(cell) != expected:
            raise ValueError("incomplete role grid")
        for left, right in combinations(sorted(cell), 2):
            differing = [i for i in range(3) if left[i] != right[i]]
            if len(differing) != 1 or (differing == [1] and left[1] != 0):
                continue
            axis = ("link", "amount", "slot")[differing[0]]
            a, b = cell[left], cell[right]
            kind = "changed" if a[1] != b[1] else "invariant"
            for name in (f"{axis}/{kind}", f"{role}/{axis}/{kind}"):
                pairs[name].update(pairs=1, both_complete=a[0] and b[0])
    if any(len(items) != 96 for items in worlds.values()):
        raise ValueError("incomplete world")
    return {
        "rows": strata,
        "pairs": pairs,
        "worlds": len(worlds),
        "complete_worlds": sum(all(items) for items in worlds.values()),
    }


def shortcut_audit(prompts, rows):
    keys = index(rows)
    audit = {}
    for size in (1, 2, 3):
        for combo in combinations(("slot", "link", "amount"), size):
            output = []
            for row in prompts:
                lines = row["prompt"].splitlines()
                if "slot" in combo:
                    lines[-1] = re.sub(r"\b2\b", "1", lines[-1])
                for i in range(2, len(lines) - 2):
                    feature = (
                        "link"
                        if lines[i].startswith(("Alias ", "Псевдонім "))
                        else "amount"
                    )
                    if feature in combo:
                        lines[i] = re.sub(r"\bN\b", "Y", lines[i])
                lang = keys[row["id"]]["language"]
                result = BASE.parse("\n".join(lines), "held", lang)
                output.append({"id": row["id"], "answer": encode(result, lang)})
            stats = score(rows, output)
            audit["+".join(combo)] = {
                "rows": stats["rows"]["all"]["rows"],
                "complete": stats["rows"]["all"]["complete"],
                "complete_worlds": stats["complete_worlds"],
                "changed_pairs": {
                    k: v
                    for k, v in stats["pairs"].items()
                    if k.count("/") == 1 and k.endswith("/changed")
                },
            }
    return audit


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", type=Path, required=True)
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--predictions", type=Path)
    modes.add_argument("--shortcut-input", type=Path)
    args = p.parse_args()
    keys = read(args.key)
    report = (
        score(keys, read(args.predictions))
        if args.predictions
        else shortcut_audit(read(args.shortcut_input), keys)
    )
    print(json.dumps(report, indent=2, sort_keys=True))
