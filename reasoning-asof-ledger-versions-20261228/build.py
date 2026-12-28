"""Create bilingual ledger questions about revisions, withdrawals and conflicts."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re
import sqlite3

HERE = Path(__file__).resolve().parent
SEED = 76287613
WORLD_COUNTS = {"train": 36, "held": 18}
MODES = ("correction", "withdrawal", "conflict")
LABELS = {
    "en": {"known": "known", "withdrawn": "withdrawn", "conflict": "conflict"},
    "uk": {"known": "відомо", "withdrawn": "відкликано", "conflict": "суперечність"},
}
SETTINGS = {
    "train": (
        ("Music school refunds", "Повернення коштів у музичній школі"),
        ("Sports club reimbursements", "Відшкодування витрат у спортивному клубі"),
    ),
    "held": (
        ("Craft fair fee adjustments", "Уточнення внесків за участь у ярмарку"),
        (
            "Community play travel claims",
            "Відшкодування проїзду учасників аматорської вистави",
        ),
    ),
}
PATTERNS = {
    ("train", "en"): r"(R\d+) issue (\d+): (\d+) credits, (active|withdrawn)\.",
    ("train", "uk"): r"(R\d+), випуск (\d+): (\d+) кредитів, (чинний|відкликаний)\.",
    (
        "held",
        "en",
    ): r"Entry (R\d+) in bulletin (\d+) lists (\d+) credits and is marked (active|withdrawn)\.",
    (
        "held",
        "uk",
    ): r"Запис (R\d+) у бюлетені (\d+) має суму (\d+) кредитів і позначку «(чинний|відкликаний)»\.",
}
QUERY = {
    (
        "train",
        "en",
    ): r"By issue (\d+), inclusive, what is the amount for (R\d+)(?: plus (R\d+))?\?",
    ("train", "uk"): r"До випуску (\d+) включно, яка сума за (R\d+)(?: і (R\d+))?\?",
    (
        "held",
        "en",
    ): r"At bulletin (\d+), inclusive, find the amount for (R\d+)(?: and (R\d+) together)?\.",
    (
        "held",
        "uk",
    ): r"Станом на бюлетень (\d+) включно визначте суму за (R\d+)(?: та (R\d+))?\.",
}


def reference(history, cutoff, required):
    selected = []
    for ident in required:
        current = [
            (issue, value, active)
            for record, issue, value, active in history
            if record == ident and issue <= cutoff
        ]
        latest = max(issue for issue, _, _ in current)
        candidates = {
            (value if active else None, active)
            for issue, value, active in current
            if issue == latest
        }
        if len(candidates) != 1:
            return "conflict", None, []
        value, active = candidates.pop()
        if not active:
            return "withdrawn", None, []
        selected.append((ident, latest, value))
    return (
        "known",
        sum(value for _, _, value in selected),
        sorted(f"{ident}@{issue}" for ident, issue, _ in selected),
    )


def render(history, cutoff, required, split, lang, family):
    en = lang == "en"
    lines = [SETTINGS[split][family][0 if en else 1]]
    for ident, issue, amount, active in history:
        state = (
            ("active" if active else "withdrawn")
            if en
            else ("чинний" if active else "відкликаний")
        )
        if split == "train":
            line = (
                f"{ident} issue {issue}: {amount} credits, {state}."
                if en
                else f"{ident}, випуск {issue}: {amount} кредитів, {state}."
            )
        else:
            line = (
                f"Entry {ident} in bulletin {issue} lists {amount} credits and is marked {state}."
                if en
                else f"Запис {ident} у бюлетені {issue} має суму {amount} кредитів і позначку «{state}»."
            )
        lines.append(line)
    instruction = (
        "For each requested ID, use its latest issue at or before the cutoff. Identical copies count once. "
        "If the latest issue contains conflicting active amounts or statuses, report conflict; if it withdraws a required ID, report withdrawn. "
        "Write known, withdrawn, or conflict on line one. Then give the amount or -, and the support as ID@issue or -, on separate lines."
        if en
        else "Для кожного потрібного ID беріть останній випуск до зазначеної межі включно. Однакові копії рахуйте один раз. "
        "За розбіжності чинних сум або станів в останньому випуску вкажіть суперечність. Якщо потрібний запис відкликано, напишіть відкликано. "
        "У першому рядку подайте стан: відомо, відкликано або суперечність. Далі окремими рядками подайте суму або риску та записи у форматі ID@випуск або риску."
    )
    if split == "train":
        query = (
            f"By issue {cutoff}, inclusive, what is the amount for {' plus '.join(required)}?"
            if en
            else f"До випуску {cutoff} включно, яка сума за {' і '.join(required)}?"
        )
    else:
        names = " and ".join(required)
        together = " together" if len(required) == 2 else ""
        query = (
            f"At bulletin {cutoff}, inclusive, find the amount for {names}{together}."
            if en
            else f"Станом на бюлетень {cutoff} включно визначте суму за {' та '.join(required)}."
        )
    return "\n".join([*lines, instruction, query])


def sql_oracle(prompt, split, lang):
    _, *lines, _, question = prompt.splitlines()
    cutoff, *required = re.fullmatch(QUERY[split, lang], question).groups()
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE TABLE log(id, issue INTEGER, amount INTEGER, active INTEGER)"
        )
        for line in lines:
            ident, issue, amount, state = re.fullmatch(
                PATTERNS[split, lang], line
            ).groups()
            db.execute(
                "INSERT INTO log VALUES (?, ?, ?, ?)",
                (ident, int(issue), int(amount), int(state in ("active", "чинний"))),
            )
        total, supports = 0, []
        for ident in filter(None, required):
            chosen = db.execute(
                """SELECT DISTINCT issue, active, CASE WHEN active THEN amount END FROM log
                   WHERE id=? AND issue=(SELECT MAX(issue) FROM log WHERE id=? AND issue<=?)""",
                (ident, ident, int(cutoff)),
            ).fetchall()
            if len(chosen) > 1:
                return "conflict", None, []
            if not chosen:
                raise ValueError("missing required reference")
            issue, active, amount = chosen[0]
            if not active:
                return "withdrawn", None, []
            supports.append(f"{ident}@{issue}")
            total += amount
    return "known", total, sorted(supports)


def generated(split, rng):
    for w in range(WORLD_COUNTS[split]):
        ids = [
            f"R{i}"
            for i in rng.sample(range(11, 45) if split == "train" else range(51, 90), 3)
        ]
        target, other, unrelated = ids
        first = rng.randint(1, 6)
        later = first + rng.randint(2, 5)
        a, b, c, d, e = rng.sample(range(11, 181), 5)
        base = [
            (target, first, a, True),
            (other, first, b, True),
            (unrelated, first, c, True),
        ]
        if split == "held":
            base.append((unrelated, later, e, True))
        count = len(base) + 2
        order = rng.sample(range(count), count)
        group = f"asof-ledger-{split}-{w:03d}"
        for mode in MODES:
            primary = (target, later, d, mode != "withdrawal")
            secondary = (target, later, e, True) if mode == "conflict" else primary
            history = [*base, primary, secondary]
            history = [history[i] for i in order]
            for lang, (time, cutoff), required in product(
                LABELS,
                (("early", first), ("late", later)),
                ((target,), (target, other)),
            ):
                prompt = render(history, cutoff, required, split, lang, w % 2)
                gold = reference(history, cutoff, required)
                if sql_oracle(prompt, split, lang) != gold:
                    raise ValueError("visible SQL does not match reference")
                state, total, support = gold
                op = "one" if len(required) == 1 else "sum"
                ident = f"{group}-{lang}-{mode}-{time}-{op}"
                key = {
                    "id": ident,
                    "group_id": group,
                    "language": lang,
                    "mode": mode,
                    "time": time,
                    "operation": op,
                    "state": state,
                    "amount": total,
                    "support": support,
                }
                response = f"{LABELS[lang][state]}\n{total if total is not None else '-'}\n{' '.join(support) or '-'}"
                yield {"id": ident, "prompt": prompt}, key, response


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    exports = defaultdict(list)
    census = defaultdict(Counter)
    for split in WORLD_COUNTS:
        for row, key, response in generated(split, rng):
            census[split][key["state"]] += 1
            if split == "train":
                exports["train"].append(
                    {
                        **row,
                        "response": response,
                        "language": key["language"],
                        "group_id": key["group_id"],
                        "topic": "reasoning",
                        "source_family": "asof-ledger",
                    }
                )
            else:
                exports["held-input"].append(row)
                exports["held-key"].append(key)
    files = {}
    for name, rows in exports.items():
        data = gzip.compress(
            "".join(
                json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                for row in rows
            ).encode(),
            mtime=0,
        )
        path = out / f"{name}.jsonl.gz"
        path.write_bytes(data)
        files[path.name] = {
            "rows": len(rows),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    manifest = {
        "license": "CC0-1.0",
        "seed": SEED,
        "source": "Original civilian reimbursement records",
        "worlds": WORLD_COUNTS,
        "states": census,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)
