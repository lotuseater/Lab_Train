"""Bilingual exact-scope ledgers with cancellation and later reinstatement."""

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
SEED = 77247722
WORLDS = {"train": 24, "held": 12}
SETTINGS = {
    "train": (
        ("Community rehearsal expenses", "Витрати на репетицію громади"),
        (
            "Library furniture reimbursements",
            "Відшкодування витрат на меблі для бібліотеки",
        ),
    ),
    "held": (
        ("Workshop course refund list", "Перелік відшкодувань за курс майстерні"),
        ("Garden club stall accounts", "Розрахунки за ятки садового клубу"),
    ),
}
AMOUNT = {
    ("train", "en"): r"([A-Z]\d+) has value (\d+) credits\.",
    ("train", "uk"): r"Сума за ([A-Z]\d+) становить (\d+) кредитів\.",
    ("held", "en"): r"Amount (\d+) belongs to ([A-Z]\d+)\.",
    ("held", "uk"): r"Сума (\d+) належить запису ([A-Z]\d+)\.",
}
NOTICE = {
    ("train", "en"): r"(D\d+) at issue (\d+): (include|exclude) ([A-Z]\d+)\.",
    ("train", "uk"): r"(D\d+), випуск (\d+): (включити|виключити) ([A-Z]\d+)\.",
    ("held", "en"): r"Issue (\d+) gives (D\d+) for ([A-Z]\d+): (keep in|leave out)\.",
    (
        "held",
        "uk",
    ): r"Випуск (\d+) встановлює (D\d+) для ([A-Z]\d+): (залишити у списку|вилучити зі списку)\.",
}
QUERY = {
    "en": r"At issue (\d+), consider ([A-Z]\d+) and ([A-Z]\d+)\.",
    "uk": r"Станом на випуск (\d+) розгляньте ([A-Z]\d+) та ([A-Z]\d+)\.",
}


def reference(values, notices, cut, ids):
    live = {ident: (-1, None, False) for ident in ids}
    for ident, time, notice, keep in notices:
        if ident in live and live[ident][0] < time <= cut:
            live[ident] = time, notice, keep
    if any(row[1] is None for row in live.values()):
        raise ValueError("missing initial directive")
    chosen = [ident for ident in ids if live[ident][2]]
    return (
        chosen,
        sum(values[ident] for ident in chosen),
        [live[ident][1] for ident in ids],
    )


def render(split, lang, world, values, notices, order, cut, ids):
    en = lang == "en"
    text = [SETTINGS[split][world % 2][0 if en else 1]]
    for ident, amount in values.items():
        if split == "train":
            line = (
                f"{ident} has value {amount} credits."
                if en
                else f"Сума за {ident} становить {amount} кредитів."
            )
        else:
            line = (
                f"Amount {amount} belongs to {ident}."
                if en
                else f"Сума {amount} належить запису {ident}."
            )
        text.append(line)
    for i in order:
        ident, time, notice, keep = notices[i]
        if split == "train":
            action = (
                ("include" if keep else "exclude")
                if en
                else ("включити" if keep else "виключити")
            )
            line = (
                f"{notice} at issue {time}: {action} {ident}."
                if en
                else f"{notice}, випуск {time}: {action} {ident}."
            )
        else:
            action = (
                ("keep in" if keep else "leave out")
                if en
                else ("залишити у списку" if keep else "вилучити зі списку")
            )
            line = (
                f"Issue {time} gives {notice} for {ident}: {action}."
                if en
                else f"Випуск {time} встановлює {notice} для {ident}: {action}."
            )
        text.append(line)
    rule = (
        "For each of the two requested IDs, follow the latest directive at or before the cutoff. A later inclusion can "
        "restore an excluded ID. Return three lines: included IDs in query order (or -), total (0 if none), and the "
        "two controlling directive IDs in query order, including any exclusion."
        if en
        else "Для кожного з двох потрібних ID виконайте останнє рішення до межі включно. Пізніше включення може "
        "повернути виключений ID. Подайте три рядки: включені ID в порядку запиту (або риска), "
        "підсумок (0, якщо жодного) і два чинні ID рішень у порядку запиту, зокрема ID виключення."
    )
    a, b = ids
    question = (
        f"At issue {cut}, consider {a} and {b}."
        if en
        else f"Станом на випуск {cut} розгляньте {a} та {b}."
    )
    return "\n".join([*text, rule, question])


def read_facts(prompt, split, lang):
    _, *lines, _, question = prompt.splitlines()
    cut, *ids = re.fullmatch(QUERY[lang], question).groups()
    values, notices = {}, []
    for n, line in enumerate(lines, start=1):
        balance = re.fullmatch(AMOUNT[split, lang], line)
        if balance:
            ident, value = (
                balance.groups() if split == "train" else balance.groups()[::-1]
            )
            values[ident] = int(value)
            continue
        fields = re.fullmatch(NOTICE[split, lang], line).groups()
        directive, issue, act, ident = (
            fields if split == "train" else (fields[1], fields[0], fields[3], fields[2])
        )
        notices.append(
            (
                ident,
                int(issue),
                directive,
                act in ("include", "включити", "keep in", "залишити у списку"),
                n,
            )
        )
    return values, notices, int(cut), ids


def sql_oracle(prompt, split, lang):
    values, notices, cut, ids = read_facts(prompt, split, lang)
    kept, supports = [], []
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE notices(id, issue INTEGER, directive, active)")
        db.executemany("INSERT INTO notices VALUES (?,?,?,?)", [n[:4] for n in notices])
        for ident in ids:
            directive, active = db.execute(
                "SELECT directive,active FROM notices WHERE id=? AND issue<=? ORDER BY issue DESC LIMIT 1",
                (ident, cut),
            ).fetchone()
            supports.append(directive)
            if active:
                kept.append(ident)
    return kept, sum(values[i] for i in kept), supports


def generate(split, rng):
    for w in range(WORLDS[split]):
        a, b, *extra = [
            f"{'H' if split=='train' else 'V'}{i}" for i in rng.sample(range(10, 90), 3)
        ]
        ids = (a, b) if w % 2 else (b, a)
        values = dict(
            zip(
                [a, b] + (extra if split == "held" else []),
                rng.sample(range(13, 140), 3),
            )
        )
        time = rng.randint(11, 39)
        directive_ids = [f"D{x}" for x in rng.sample(range(11, 90), 8)]
        prior = [
            (a, time, directive_ids[0], True),
            (b, time, directive_ids[1], True),
            (a, time + 3, directive_ids[2], False),
            (b, time + 3, directive_ids[3], True),
        ]
        if split == "held":
            prior.extend(
                (extra[0], time + k, directive_ids[i], k == 0)
                for k, i in ((0, 6), (6, 7))
            )
        order = rng.sample(range(len(prior) + 2), len(prior) + 2)
        group = f"scope-reinstate-{split}-{w:03d}"
        for final_a, final_b in product((False, True), repeat=2):
            notices = [
                *prior,
                (a, time + 6, directive_ids[4], final_a),
                (b, time + 6, directive_ids[5], final_b),
            ]
            for lang, (phase, offset) in product(("en", "uk"), enumerate((1, 4, 7))):
                cutoff = time + offset
                prompt = render(split, lang, w, values, notices, order, cutoff, ids)
                kept, total, support = reference(values, notices, cutoff, ids)
                if sql_oracle(prompt, split, lang) != (kept, total, support):
                    raise ValueError("rendered SQL oracle disagrees")
                ident = f"{group}-{lang}-{int(final_a)}{int(final_b)}-{phase}"
                key = {
                    "id": ident,
                    "group_id": group,
                    "language": lang,
                    "final": [final_a, final_b],
                    "phase": phase,
                    "included": kept,
                    "total": total,
                    "support": support,
                    "reinstated_id": a,
                }
                answer = f"{' '.join(kept) or '-'}\n{total}\n{' '.join(support)}"
                yield {"id": ident, "prompt": prompt}, key, answer


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    exports = defaultdict(list)
    counts = defaultdict(Counter)
    rng = random.Random(SEED)
    for split in WORLDS:
        for row, key, response in generate(split, rng):
            counts[split][str(len(key["included"]))] += 1
            if split == "train":
                exports["train"].append(
                    {
                        **row,
                        "response": response,
                        "group_id": key["group_id"],
                        "language": key["language"],
                        "topic": "reasoning",
                        "source_family": "scope-reinstatement",
                    }
                )
            else:
                exports["held-input"].append(row)
                exports["held-key"].append(key)
    files = {}
    for name, rows in exports.items():
        zipped = gzip.compress(
            "".join(
                json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                for row in rows
            ).encode(),
            mtime=0,
        )
        path = out / f"{name}.jsonl.gz"
        path.write_bytes(zipped)
        files[path.name] = {
            "sha256": hashlib.sha256(zipped).hexdigest(),
            "rows": len(rows),
        }
    manifest = {
        "license": "CC0-1.0",
        "source": "Original bilingual reimbursement directives",
        "seed": SEED,
        "worlds": WORLDS,
        "included_counts": counts,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)
