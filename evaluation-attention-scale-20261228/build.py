"""Build a fixed bilingual attention screening panel, one prompt per generated world."""

import argparse
from collections import Counter
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
SEED = 80118013
PER_CELL = 256
FAMILIES = ("balance", "overlap", "allocation", "transfer")
LANGUAGES = ("en", "uk")
# Each pair changes the order of the roles or quantities. Every visible data
# line records exactly one tuple; style changes are independent of the answer.
LINES = {
    ("balance", "en"): (
        "Bin {a} gained {n} counters.",
        "{n} counters were added to bin {a}.",
        "Bin {a} lost {n} counters.",
        "{n} counters were removed from bin {a}.",
    ),
    ("balance", "uk"): (
        "У коробку {a} додали {n} фішок.",
        "{n} фішок поклали в коробку {a}.",
        "З коробки {a} забрали {n} фішок.",
        "{n} фішок вийняли з коробки {a}.",
    ),
    ("overlap", "en"): (
        "Room {a} is free from hour {n} through hour {m}.",
        "From hour {n} through hour {m}, room {a} is free.",
    ),
    ("overlap", "uk"): (
        "Кімната {a} вільна з години {n} до години {m} включно.",
        "З години {n} до години {m} включно можна зайняти кімнату {a}.",
    ),
    ("allocation", "en"): (
        "Workshop {a} lists workshop {b} as a paid supplier.",
        "Workshop {b} is listed as a paid supplier by workshop {a}.",
    ),
    ("allocation", "uk"): (
        "Майстерня {a} внесла майстерню {b} до списку оплачених постачальників.",
        "Майстерню {b} внесено до списку оплачених постачальників майстерні {a}.",
    ),
    ("transfer", "en"): (
        "Club {a} sent {n} tickets to club {b}.",
        "Club {b} received {n} tickets from club {a}.",
    ),
    ("transfer", "uk"): (
        "Гурток {a} передав {n} квитків гуртку {b}.",
        "Гурток {b} отримав {n} квитків від гуртка {a}.",
    ),
}
QUESTIONS = {
    ("balance", "en"): "What is the net change in the number of counters in bin {a}?",
    (
        "balance",
        "uk",
    ): "На скільки змінилася кількість фішок у коробці {a}? Зменшення запишіть від’ємним числом.",
    (
        "overlap",
        "en",
    ): "How many whole-number hours are common to rooms {a} and {b}, counting both endpoints?",
    (
        "overlap",
        "uk",
    ): "Скільки цілих годин одночасно вільні кімнати {a} та {b}, з урахуванням обох меж?",
    (
        "allocation",
        "en",
    ): "How many distinct workshops are on the paid supplier lists of both {a} and {b}?",
    (
        "allocation",
        "uk",
    ): "Скільки різних майстерень є у списках оплачених постачальників обох майстерень, {a} і {b}?",
    (
        "transfer",
        "en",
    ): "How many more tickets did club {a} receive than it sent? Give a negative number if it sent more.",
    (
        "transfer",
        "uk",
    ): "На скільки більше квитків отримав гурток {a}, ніж передав? Якщо передав більше, запишіть від’ємне число.",
}
INSTRUCTIONS = {
    "en": "Answer with a single integer.",
    "uk": "Дайте відповідь одним цілим числом.",
}
FIELDS = {
    "a": r"[A-Z]{2}[0-9]{2}",
    "b": r"[A-Z]{2}[0-9]{2}",
    "n": r"[0-9]+",
    "m": r"[0-9]+",
}


def match(template, line):
    pattern = re.sub(
        r"\\\{(\w+)\\\}", lambda m: f"(?P<{m[1]}>{FIELDS[m[1]]})", re.escape(template)
    )
    found = re.fullmatch(pattern, line)
    return found.groupdict() if found else None


def visible_record(prompt, family, lang):
    *lines, question, instruction = prompt.splitlines()
    query = match(QUESTIONS[family, lang], question)
    if query is None or instruction != INSTRUCTIONS[lang]:
        raise ValueError("unrecognized question")
    normalized = []
    for line in lines:
        for i, template in enumerate(LINES[family, lang]):
            rec = match(template, line)
            if rec is not None:
                a = rec["a"]
                if family == "balance":
                    row = a, int(rec["n"]) * (1 if i < 2 else -1)
                elif family == "overlap":
                    row = a, int(rec["n"]), int(rec["m"])
                elif family == "allocation":
                    row = a, rec["b"]
                else:
                    row = a, rec["b"], int(rec["n"])
                normalized.append(row)
                break
        else:
            raise ValueError(f"unrecognized record in {family}/{lang}")
    return tuple(query.values()), normalized


def answer_from_record(family, query, rows):
    """An independent evaluation of the visible tuples by small finite counts."""
    if family == "balance":
        units = Counter()
        for name, delta in rows:
            for _ in range(abs(delta)):
                units[name] += 1 if delta > 0 else -1
        return units[query[0]]
    if family == "overlap":
        present = Counter()
        for name, lo, hi in rows:
            if name in query:
                present.update(range(lo, hi + 1))
        return sum(count == 2 for count in present.values())
    if family == "allocation":
        memberships = Counter(member for name, member in set(rows) if name in query)
        return sum(count == 2 for count in memberships.values())
    units = Counter()
    for sender, receiver, count in rows:
        for _ in range(count):
            units[sender] -= 1
            units[receiver] += 1
    return units[query[0]]


def situation(rng, family, names, long):
    a, b, c, d, e, f, *other = names
    if family == "balance":
        changes = [
            rng.choice((-1, 1)) * rng.randint(1, 18) for _ in range(5 if long else 3)
        ]
        records = [(a, n) for n in changes]
        records.extend(
            (other[i], rng.choice((-1, 1)) * rng.randint(1, 18))
            for i in range(10 if long else 3)
        )
        return (a,), records, sum(changes)
    if family == "overlap":
        starts = rng.sample(range(1, 23), len(names))
        windows = {
            name: (start, min(24, start + rng.randint(1, 10)))
            for name, start in zip(names, starts)
        }
        selected = (a, b, *other[: 12 if long else 4])
        low = max(windows[a][0], windows[b][0])
        high = min(windows[a][1], windows[b][1])
        return (
            (a, b),
            [(name, *windows[name]) for name in selected],
            max(0, high - low + 1),
        )
    if family == "allocation":
        pool = (c, d, e, f, *other)
        left = rng.sample(pool, 4 if long else 2)
        right = rng.sample(pool, 4 if long else 2)
        records = [(a, value) for value in left] + [(b, value) for value in right]
        records += [tuple(rng.sample(pool, 2)) for _ in range(6 if long else 2)]
        return (a, b), records, len({x for x in left if x in right})
    incoming = [
        (name, a, rng.randint(1, 18))
        for name in rng.sample(names[1:], 3 if long else 2)
    ]
    outgoing = [
        (a, name, rng.randint(1, 18))
        for name in rng.sample(names[1:], 3 if long else 2)
    ]
    unrelated = [
        (*rng.sample(names[1:], 2), rng.randint(1, 18)) for _ in range(9 if long else 2)
    ]
    return (
        (a,),
        incoming + outgoing + unrelated,
        sum(n for _, _, n in incoming) - sum(n for _, _, n in outgoing),
    )


def render(family, lang, query, rows, rng):
    lines = []
    style = rng.randrange(2)
    for row in rows:
        if family == "balance":
            a, n = row
            data = {"a": a, "n": abs(n)}
            choice = style + (2 if n < 0 else 0)
        else:
            fields = {"overlap": "anm", "allocation": "ab", "transfer": "abn"}[family]
            data = dict(zip(fields, row, strict=True))
            choice = style
        lines.append(LINES[family, lang][choice].format(**data))
        style ^= rng.randrange(2)
    q = dict(zip("ab", query))
    return "\n".join([*lines, QUESTIONS[family, lang].format(**q), INSTRUCTIONS[lang]])


def worlds():
    rng = random.Random(SEED)
    entries = []
    for family, lang, length in product(FAMILIES, LANGUAGES, ("short", "long")):
        for _ in range(PER_CELL):
            names = [
                f"{rng.choice('JQXZ')}{rng.choice('CKMP')}{n}"
                for n in rng.sample(range(11, 99), 18)
            ]
            q, expected, answer = situation(rng, family, names, length == "long")
            rng.shuffle(expected)
            prompt = render(family, lang, q, expected, rng)
            query, observed = visible_record(prompt, family, lang)
            if (query, observed, answer_from_record(family, query, observed)) != (
                q,
                expected,
                answer,
            ):
                raise ValueError("rendered record or independent computation disagrees")
            ident = hashlib.sha256(
                ("attention-screen-8011:" + prompt).encode()
            ).hexdigest()
            entries.append(
                (
                    {"id": ident, "prompt": prompt},
                    {
                        "id": ident,
                        "world_id": ident,
                        "family": family,
                        "language": lang,
                        "length": length,
                        "answer": str(answer),
                        "record": {"query": q, "facts": sorted(expected)},
                    },
                )
            )
    if len({row["id"] for row, _ in entries}) != len(entries):
        raise ValueError("duplicate generated worlds")
    return sorted(entries, key=lambda pair: pair[0]["id"])


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    entries = worlds()
    manifest = {
        "license": "CC0-1.0",
        "source": "Original English and Ukrainian screening worlds",
        "split": "held_only_screen",
        "seed": SEED,
        "rows_per_cell": PER_CELL,
        "worlds": len(entries),
        "files": {},
    }
    for index, name in enumerate(("held-input.jsonl.gz", "held-key.jsonl.gz")):
        text = "".join(
            json.dumps(pair[index], ensure_ascii=False, sort_keys=True) + "\n"
            for pair in entries
        )
        blob = gzip.compress(text.encode(), mtime=0)
        (out / name).write_bytes(blob)
        manifest["files"][name] = {
            "sha256": hashlib.sha256(blob).hexdigest(),
            "rows": len(entries),
        }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HERE / "data")
    build(cli.parse_args().out)
