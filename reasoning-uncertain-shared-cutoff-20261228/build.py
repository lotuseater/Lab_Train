"""Bilingual finite probability problems over one random shared ledger cutoff."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from fractions import Fraction
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re
import sqlite3

HERE = Path(__file__).resolve().parent
SEED = 76887676
WORLDS = {"train": 24, "held": 12}
KINDS = (
    "impossible_pair",
    "observed_pair",
    "impossible_sum",
    "observed_sum",
    "unavailable",
    "last_value",
)
SETTINGS = {
    "train": (
        ("Garden tool reimbursements", "Відшкодування витрат на садові інструменти"),
        ("Choir transport expense notes", "Відомість транспортних витрат хору"),
    ),
    "held": (
        ("Repair workshop cash records", "Касові записи ремонтної майстерні"),
        ("Local craft market credits", "Кредити місцевого ярмарку ремесел"),
    ),
}
MARKERS = {"en": ("Cutoff draw: ", "Missing"), "uk": ("Жеребкування межі: ", "немає")}
ENTRY = {
    ("train", "en"): r"([A-Z]\d+) at time (\d+): (\d+) credits \(([AN])\)\.",
    ("train", "uk"): r"([A-Z]\d+) у момент (\d+): (\d+) кредитів \(([AN])\)\.",
    (
        "held",
        "en",
    ): r"At (\d+) the ledger lists ([A-Z]\d+) as ([AN]) with (\d+) credits\.",
    (
        "held",
        "uk",
    ): r"У момент (\d+) запис ([A-Z]\d+) має стан ([AN]) і суму (\d+) кредитів\.",
}
QUERIES = {
    ("en", "pair"): "What is the probability that {a} shows {x} and {b} shows {y}?",
    ("uk", "pair"): "Яка ймовірність, що для {a} значення {x}, а для {b} значення {y}?",
    ("en", "sum"): "What is the probability that the sum of {a} and {b} is {x}?",
    ("uk", "sum"): "Яка ймовірність, що сума за {a} та {b} дорівнює {x}?",
    (
        "en",
        "missing",
    ): "What is the probability that the total for {a} and {b} is unavailable?",
    ("uk", "missing"): "Яка ймовірність, що підсумок за {a} і {b} недоступний?",
    ("en", "last"): "What is the probability that {b} shows {y}?",
    ("uk", "last"): "Яка ймовірність, що для {b} значення {y}?",
}


def expression(template):
    pattern = re.escape(template)
    for field, value in {
        "a": r"([A-Z]\d+)",
        "b": r"([A-Z]\d+)",
        "x": r"(\d+|Missing|немає)",
        "y": r"(\d+|Missing|немає)",
    }.items():
        pattern = pattern.replace(re.escape("{" + field + "}"), value)
    return re.compile(pattern)


QUERY_PATTERNS = {key: expression(value) for key, value in QUERIES.items()}


def matches(query, a, b):
    kind, x, y = query
    if kind == "pair":
        return (a, b) == (x, y)
    if kind == "sum":
        return a is not None and b is not None and a + b == x
    if kind == "missing":
        return a is None or b is None
    return b == y


def render(split, lang, world, entries, choices, weights, ids, query):
    en = lang == "en"
    lines = [SETTINGS[split][world % 2][0 if en else 1]]
    for ident, t, value, active in entries:
        code = "A" if active else "N"
        if split == "train":
            record = (
                f"{ident} at time {t}: {value} credits ({code})."
                if en
                else f"{ident} у момент {t}: {value} кредитів ({code})."
            )
        else:
            record = (
                f"At {t} the ledger lists {ident} as {code} with {value} credits."
                if en
                else f"У момент {t} запис {ident} має стан {code} і суму {value} кредитів."
            )
        lines.append(record)
    spec = ", ".join(f"{t}={w}" for t, w in zip(choices, weights, strict=True))
    lines.append(MARKERS[lang][0] + spec + ".")
    lines.append(
        "Draw one cutoff, with probabilities proportional to the listed weights, and apply it to both records. "
        "Use the latest entry at or before that cutoff. A is active. N withdraws it. A sum is unavailable if either value is missing. "
        "Give the probability in lowest terms as numerator/denominator, including 0/1 or 1/1."
        if en
        else "Виберіть одну часову межу з імовірностями, пропорційними вказаним вагам, і застосуйте її до обох записів. "
        "Беріть останню версію до цієї межі включно. A означає чинний запис, N — відкликання. Сума недоступна, якщо бракує хоча б одного значення. "
        "Подайте скорочений дріб у форматі чисельник/знаменник, зокрема 0/1 або 1/1."
    )
    kind, x, y = query
    lines.append(
        QUERIES[lang, kind].format(
            a=ids[0],
            b=ids[1],
            x=MARKERS[lang][1] if x is None else x,
            y=MARKERS[lang][1] if y is None else y,
        )
    )
    return "\n".join(lines)


def parse_query(question, lang):
    for kind in ("pair", "sum", "missing", "last"):
        match = QUERY_PATTERNS[lang, kind].fullmatch(question)
        if not match:
            continue
        parts = match.groups()
        if kind == "pair":
            a, x, b, y = parts
            return (a, b), (
                kind,
                int(x) if x.isdigit() else None,
                int(y) if y.isdigit() else None,
            )
        if kind == "sum":
            a, b, x = parts
            return (a, b), (kind, int(x), None)
        if kind == "missing":
            return parts, (kind, None, None)
        b, y = parts
        return (None, b), (kind, None, int(y) if y.isdigit() else None)
    raise ValueError("unknown question")


def sql_read(prompt, split, lang):
    _, *entries, draw, _, question = prompt.splitlines()
    marker = MARKERS[lang][0]
    if not draw.startswith(marker):
        raise ValueError("draw missing")
    weighted = [
        tuple(map(int, item.split("="))) for item in draw[len(marker) : -1].split(", ")
    ]
    ids, query = parse_query(question, lang)
    distribution = Counter()
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE ledger(id, time INTEGER, value INTEGER, status)")
        for line in entries:
            parts = re.fullmatch(ENTRY[split, lang], line).groups()
            ident, t, value, code = (
                parts if split == "train" else (parts[1], parts[0], parts[3], parts[2])
            )
            db.execute(
                "INSERT INTO ledger VALUES (?,?,?,?)", (ident, int(t), int(value), code)
            )
        for cutoff, weight in weighted:
            pair = []
            for ident in ids:
                row = db.execute(
                    "SELECT value,status FROM ledger WHERE id=? AND time<=? ORDER BY time DESC LIMIT 1",
                    (ident, cutoff),
                ).fetchone()
                pair.append(row[0] if row and row[1] == "A" else None)
            distribution[tuple(pair)] += weight
    total = sum(distribution.values())
    prob = Fraction(
        sum(w for pair, w in distribution.items() if matches(query, *pair)), total
    )
    return prob, query


def independent(snapshots, weights, query):
    left, right = Counter(), Counter()
    for (a, b), w in zip(snapshots, weights, strict=True):
        left[a] += w
        right[b] += w
    n = sum(weights)
    return Fraction(
        sum(
            x * y
            for (a, x), (b, y) in product(left.items(), right.items())
            if matches(query, a, b)
        ),
        n * n,
    )


def generate(split, rng):
    for world in range(WORLDS[split]):
        id_a, id_b, distractor = [
            f"{'M' if split=='train' else 'W'}{n}" for n in rng.sample(range(11, 90), 3)
        ]
        t = rng.randint(8, 47)
        a0, a1, b0, b1, d = (
            rng.sample(range(8, 90), 5)
            if split == "train"
            else rng.sample(range(19, 151), 5)
        )
        while len({a0 + b0, a0 + b1, a1 + b0, a1 + b1}) != 4:
            a0, a1, b0, b1, d = rng.sample(range(19, 151), 5)
        choices = (
            [t + 1, t + 4, t + 8] if split == "train" else [t + 1, t + 4, t + 5, t + 8]
        )
        weights = [rng.randint(1, 6) for _ in choices]
        group = f"uncertain-cutoff-{split}-{world:03d}"
        for withdrawn in (False, True):
            entries = [
                (id_a, t, a0, True),
                (id_b, t, b0, True),
                (id_a, t + 3, a1, not withdrawn),
                (id_b, t + 7, b1, True),
            ]
            if split == "held":
                entries.append((distractor, t + 11, d, True))
            rng.shuffle(entries)
            next_a = None if withdrawn else a1
            middle = [(next_a, b0)] * (len(choices) - 2)
            snapshots = [(a0, b0), *middle, (next_a, b1)]
            queries = (
                ("pair", a0, b1),
                ("pair", next_a, b0),
                ("sum", a0 + b1, None),
                ("sum", a0 + b0 if withdrawn else a1 + b1, None),
                ("missing", None, None),
                ("last", None, b1),
            )
            for lang, (kind, query) in product(
                MARKERS, zip(KINDS, queries, strict=True)
            ):
                prompt = render(
                    split, lang, world, entries, choices, weights, (id_a, id_b), query
                )
                expected = Fraction(
                    sum(
                        w
                        for pair, w in zip(snapshots, weights, strict=True)
                        if matches(query, *pair)
                    ),
                    sum(weights),
                )
                got, parsed = sql_read(prompt, split, lang)
                if got != expected or parsed != query:
                    raise ValueError(
                        "visible SQL does not match direct snapshot oracle"
                    )
                wrong = independent(snapshots, weights, query)
                ident = f"{group}-{lang}-{int(withdrawn)}-{kind}"
                key = {
                    "id": ident,
                    "group_id": group,
                    "language": lang,
                    "kind": kind,
                    "withdrawal": withdrawn,
                    "probability": [expected.numerator, expected.denominator],
                    "independent_probability": [wrong.numerator, wrong.denominator],
                }
                yield {
                    "id": ident,
                    "prompt": prompt,
                }, key, f"{expected.numerator}/{expected.denominator}"


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    exports = defaultdict(list)
    census = defaultdict(Counter)
    rng = random.Random(SEED)
    for split in WORLDS:
        for prompt, key, answer in generate(split, rng):
            census[split]["zero" if key["probability"][0] == 0 else "nonzero"] += 1
            if split == "train":
                exports["train"].append(
                    {
                        **prompt,
                        "response": answer,
                        "group_id": key["group_id"],
                        "language": key["language"],
                        "topic": "probability",
                        "source_family": "uncertain-shared-cutoff",
                    }
                )
            else:
                exports["held-input"].append(prompt)
                exports["held-key"].append(key)
    files = {}
    for name, rows in exports.items():
        blob = gzip.compress(
            "".join(
                json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                for row in rows
            ).encode(),
            mtime=0,
        )
        path = out / f"{name}.jsonl.gz"
        path.write_bytes(blob)
        files[path.name] = {
            "sha256": hashlib.sha256(blob).hexdigest(),
            "rows": len(rows),
        }
    manifest = {
        "license": "CC0-1.0",
        "seed": SEED,
        "source": "Original bilingual probability ledger tasks",
        "worlds": WORLDS,
        "census": census,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)
