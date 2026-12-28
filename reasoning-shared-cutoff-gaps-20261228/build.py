"""Civilian ledger tasks with a common cutoff between publications."""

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
SEED = 76707676
WORLDS = {"train": 24, "held": 12}
MODES = ("correction", "withdrawal", "conflict")
LABELS = {
    "en": {
        "known": "known",
        "withdrawn": "withdrawn",
        "conflict": "conflict",
        "missing": "missing",
    },
    "uk": {
        "known": "відомо",
        "withdrawn": "відкликано",
        "conflict": "суперечність",
        "missing": "немає запису",
    },
}
SETTINGS = {
    "train": (
        ("School play expense register", "Реєстр витрат шкільної вистави"),
        ("Neighbourhood centre refunds", "Повернення коштів у центрі громади"),
    ),
    "held": (
        ("Dress rehearsal claims", "Витрати на генеральну репетицію"),
        ("Local seed fair settlements", "Розрахунки місцевого ярмарку насіння"),
    ),
}
ENTRY = {
    ("train", "en"): r"([A-Z]\d+), issue (\d+): (\d+) credits \(([AN])\)\.",
    ("train", "uk"): r"([A-Z]\d+), випуск (\d+): (\d+) кредитів \(([AN])\)\.",
    ("held", "en"): r"Bulletin (\d+) lists ([A-Z]\d+) as ([AN]), with (\d+) credits\.",
    (
        "held",
        "uk",
    ): r"У бюлетені (\d+) зазначено ([A-Z]\d+): стан ([AN]), сума (\d+) кредитів\.",
}
QUERY = {
    "en": r"Cutoff (\d+): consider ([A-Z]\d+) and ([A-Z]\d+)\.(?: Exclude ([A-Z]\d+)\.)?",
    "uk": r"Межа (\d+): розгляньте ([A-Z]\d+) і ([A-Z]\d+)\.(?: Виключіть ([A-Z]\d+)\.)?",
}


def reduce_rows(history, cutoff, required):
    states, amounts, supports = [], [], []
    for ident in required:
        records = [
            (issue, value, active)
            for name, issue, value, active in history
            if name == ident and issue <= cutoff
        ]
        if not records:
            state, value, support = "missing", None, None
        else:
            latest = max(issue for issue, _, _ in records)
            distinct = {
                (value if active else None, active)
                for issue, value, active in records
                if issue == latest
            }
            if len(distinct) > 1:
                state, value, support = "conflict", None, None
            else:
                value, active = distinct.pop()
                state, support = (
                    ("known", f"{ident}@{latest}") if active else ("withdrawn", None)
                )
        states.append(state)
        amounts.append(value)
        supports.append(support)
    total = sum(amounts) if None not in amounts else None
    return states, amounts, total, supports


def parse_prompt(prompt, split, lang):
    _, *lines, _, question = prompt.splitlines()
    cutoff, a, b, excluded = re.fullmatch(QUERY[lang], question).groups()
    if excluded is not None and excluded not in (a, b):
        raise ValueError("excluded ID not named")
    required = [ident for ident in (a, b) if ident != excluded]
    entries = []
    for line in lines:
        fields = re.fullmatch(ENTRY[split, lang], line).groups()
        ident, issue, value, status = (
            fields if split == "train" else (fields[1], fields[0], fields[3], fields[2])
        )
        entries.append((ident, int(issue), int(value), status == "A"))
    return entries, int(cutoff), required


def sql_answer(prompt, split, lang):
    entries, cutoff, required = parse_prompt(prompt, split, lang)
    states, amounts, supports = [], [], []
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE TABLE events(id TEXT, issue INTEGER, amount INTEGER, active INTEGER)"
        )
        db.executemany("INSERT INTO events VALUES (?,?,?,?)", entries)
        for ident in required:
            rows = db.execute(
                """SELECT DISTINCT issue, CASE WHEN active THEN amount ELSE NULL END
                   FROM events WHERE id=? AND issue=(
                   SELECT MAX(issue) FROM events WHERE id=? AND issue<=?)""",
                (ident, ident, cutoff),
            ).fetchall()
            if not rows:
                state, amount, support = "missing", None, None
            elif len(rows) > 1:
                state, amount, support = "conflict", None, None
            else:
                issue, amount = rows[0]
                state, support = (
                    ("known", f"{ident}@{issue}")
                    if amount is not None
                    else ("withdrawn", None)
                )
            states.append(state)
            amounts.append(amount)
            supports.append(support)
    return states, amounts, sum(amounts) if None not in amounts else None, supports


def render(history, cutoff, a, b, excluded, split, lang, family):
    en = lang == "en"
    lines = [SETTINGS[split][family][0 if en else 1]]
    for ident, issue, value, active in history:
        mark = "A" if active else "N"
        if split == "train":
            line = (
                f"{ident}, issue {issue}: {value} credits ({mark})."
                if en
                else f"{ident}, випуск {issue}: {value} кредитів ({mark})."
            )
        else:
            line = (
                f"Bulletin {issue} lists {ident} as {mark}, with {value} credits."
                if en
                else f"У бюлетені {issue} зазначено {ident}: стан {mark}, сума {value} кредитів."
            )
        lines.append(line)
    instruction = (
        "A is active; N withdraws an entry. Apply one inclusive cutoff to every requested ID and take its latest eligible "
        "publication. Count identical copies once. Conflicting newest amounts give conflict; no eligible publication gives missing. Omit an excluded ID from every line. In the requested order, write "
        "the statuses (known, withdrawn, conflict, missing) separated by |, then the amounts or - separated by |. "
        "On line three give their total or - if any amount is unavailable. On line four give ID@issue or - separated by |."
        if en
        else "A означає чинний запис, N — відкликання. Для всіх потрібних ID застосуйте одну межу включно й оберіть останню "
        "доступну публікацію. Однакові копії рахуйте раз. Якщо останні суми розходяться, вкажіть суперечність; якщо публікації немає, вкажіть немає запису. Виключений ID пропустіть у всіх рядках. У порядку запиту "
        "подайте стани (відомо, відкликано, суперечність, немає запису) через |, далі суми або риски через |. "
        "У третьому рядку подайте підсумок або риску, якщо бракує суми. У четвертому — ID@випуск або риски через |."
    )
    query = (
        f"Cutoff {cutoff}: consider {a} and {b}."
        if en
        else f"Межа {cutoff}: розгляньте {a} і {b}."
    )
    if excluded:
        query += f" Exclude {excluded}." if en else f" Виключіть {excluded}."
    return "\n".join([*lines, instruction, query])


def response(result, lang):
    states, amounts, total, supports = result
    return "\n".join(
        (
            " | ".join(LABELS[lang][s] for s in states),
            " | ".join(str(x) if x is not None else "-" for x in amounts),
            str(total) if total is not None else "-",
            " | ".join(x or "-" for x in supports),
        )
    )


def rows(split, rng):
    for world in range(WORLDS[split]):
        a, b, decoy = [
            f"{'J' if split=='train' else 'K'}{i}" for i in rng.sample(range(10, 90), 3)
        ]
        absolute = rng.randint(10, 28)
        baseline_a, baseline_b, new_a, new_b, disagree, irrelevant = rng.sample(
            range(10, 195), 6
        )
        has_b_history = world % 3 != 0
        base = [(a, absolute, baseline_a, True)]
        if has_b_history:
            base.append((b, absolute, baseline_b, True))
        if split == "held":
            base.append((decoy, absolute + 9, irrelevant, True))
        permutation = rng.sample(range(len(base) + 3), len(base) + 3)
        group = f"shared-gap-{split}-{world:03d}"
        for swap, mode in product((0, 1), MODES):
            t_a, t_b = (
                (absolute + 3, absolute + 6)
                if not swap
                else (absolute + 6, absolute + 3)
            )
            revised = (a, t_a, new_a, mode != "withdrawal")
            extra = (a, t_a, disagree, True) if mode == "conflict" else revised
            unordered = [*base, revised, extra, (b, t_b, new_b, True)]
            history = [unordered[i] for i in permutation]
            for lang, (time, offset), (scope, excluded) in product(
                LABELS,
                enumerate((1, 4, 7)),
                (("both", None), ("only_a", b), ("only_b", a)),
            ):
                cutoff = absolute + offset
                required = [ident for ident in (a, b) if ident != excluded]
                if cutoff in {issue for _, issue, _, _ in history}:
                    raise ValueError("cutoff must lie between publications")
                prompt = render(history, cutoff, a, b, excluded, split, lang, world % 2)
                expected = reduce_rows(history, cutoff, required)
                if sql_answer(prompt, split, lang) != expected:
                    raise ValueError("independent SQL disagrees with visible query")
                states, amounts, total, supports = expected
                ident = f"{group}-{lang}-{swap}-{mode}-{time}-{scope}"
                key = {
                    "id": ident,
                    "group_id": group,
                    "language": lang,
                    "swap": swap,
                    "mode": mode,
                    "time": time,
                    "scope": scope,
                    "cutoff": cutoff,
                    "states": states,
                    "amounts": amounts,
                    "total": total,
                    "support": supports,
                }
                yield {"id": ident, "prompt": prompt}, key, response(expected, lang)


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    exports = defaultdict(list)
    census = defaultdict(Counter)
    rng = random.Random(SEED)
    for split in WORLDS:
        for prompt, key, answer in rows(split, rng):
            census[split].update(key["states"])
            if split == "train":
                exports["train"].append(
                    {
                        **prompt,
                        "response": answer,
                        "language": key["language"],
                        "group_id": key["group_id"],
                        "topic": "reasoning",
                        "source_family": "shared-cutoff-gaps",
                    }
                )
            else:
                exports["held-input"].append(prompt)
                exports["held-key"].append(key)
    files = {}
    for name, data in exports.items():
        blob = gzip.compress(
            "".join(
                json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                for row in data
            ).encode(),
            mtime=0,
        )
        path = out / f"{name}.jsonl.gz"
        path.write_bytes(blob)
        files[path.name] = {
            "rows": len(data),
            "sha256": hashlib.sha256(blob).hexdigest(),
        }
    manifest = {
        "license": "CC0-1.0",
        "seed": SEED,
        "source": "Original bilingual civilian expense records",
        "worlds": WORLDS,
        "operand_states": census,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)
