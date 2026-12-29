"""Build bilingual paired rate comparisons and score complete raw answers."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
SEED = 901529
QUOTAS = {("flip", sign): 24 for sign in ("A", "B", "=")}
QUOTAS.update({("stable", sign): 12 for sign in ("A", "B")})
RATE_BASE = 20
SCENES = {
    "en": (
        (
            "Two library printers were tested on text and picture pages. Each entry is the number printed correctly out of the number tried.",
            ("Text pages", "Picture pages"),
        ),
        (
            "Two school workshop teams packed small and large kits. Each entry is the number packed correctly out of the number checked.",
            ("Small kits", "Large kits"),
        ),
        (
            "Two archive scanners handled flat and folded sheets. Each entry is the number captured clearly out of the number scanned.",
            ("Flat sheets", "Folded sheets"),
        ),
        (
            "Two garden plots were used with beans and peas. Each entry is the number that sprouted out of the number planted.",
            ("Beans", "Peas"),
        ),
    ),
    "uk": (
        (
            "У бібліотеці два принтери випробували на текстових сторінках і сторінках із зображеннями. У кожній клітинці зазначено кількість вдало надрукованих сторінок із загальної кількості спроб.",
            ("Текстові сторінки", "Сторінки із зображеннями"),
        ),
        (
            "У шкільній майстерні дві команди пакували малі й великі набори. У кожній клітинці зазначено кількість правильно запакованих наборів із загальної кількості перевірених.",
            ("Малі набори", "Великі набори"),
        ),
        (
            "В архіві два сканери обробляли рівні та зігнуті аркуші. У кожній клітинці зазначено кількість чітко відсканованих аркушів із загальної кількості оброблених.",
            ("Рівні аркуші", "Зігнуті аркуші"),
        ),
        (
            "На двох ділянках посадили квасолю й горох. У кожній клітинці зазначено кількість насінин, що проросли, із загальної кількості висіяних.",
            ("Квасоля", "Горох"),
        ),
    ),
}
INSTRUCTIONS = {
    "en": "Compare A and B twice: first using all observations as recorded, then counting the two categories equally for each side by averaging their two category rates. Reply on exactly three lines. On line 1 give the two overall rates as fractions, A then B. On line 2 give the two equally weighted rates as fractions, A then B. On line 3 give the winners in the same order (overall, equally weighted), using A, B or = for a tie. Separate entries by spaces.",
    "uk": "Порівняйте A і B двічі: спочатку за всіма наявними спостереженнями, а потім надайте обом категоріям однакову вагу, усереднивши дві частки для кожної колонки. Відповідайте рівно трьома рядками. У першому подайте дві загальні частки звичайними дробами, спочатку для A, потім для B. У другому подайте дві частки за однакової ваги категорій, також дробами для A і B. У третьому подайте переможців у тому самому порядку (загальна частка, частка за однакової ваги): A, B або = у разі нічиєї. Розділяйте записи пробілами.",
}
ROW = r"[^|]+ \| ([0-9]+)/([0-9]+) \| ([0-9]+)/([0-9]+)"


def winner(a, b):
    if a == b:
        return "="
    return "A" if a > b else "B"


def pooled_cross(a, b, low, high):
    return (a[0] * low + a[1] * high) - (b[0] * high + b[1] * low)


def worlds():
    rng = random.Random(SEED)
    candidates = list(product(range(3, 18), repeat=4))
    rng.shuffle(candidates)
    seen = Counter()
    profiles = set()
    for numbers in candidates:
        a, b = numbers[:2], numbers[2:]
        if len({a, b}) != 2 or max(a[0], b[0]) >= min(a[1], b[1]):
            continue
        profile = tuple(sorted((a, b)))
        sign = winner(sum(a), sum(b))
        if profile in profiles:
            continue
        low, high = rng.choice(((1, 3), (2, 5), (2, 7), (3, 8)))
        cross = pooled_cross(a, b, low, high) * pooled_cross(a, b, high, low)
        if not cross:
            continue
        behavior = "flip" if cross < 0 else "stable"
        cell = behavior, sign
        if cell not in QUOTAS or seen[cell] >= QUOTAS[cell]:
            continue
        sizes = []
        for left, right in ((low, high), (high, low)):
            counts = (a[0] * left, a[1] * right, b[0] * right, b[1] * left)
            sizes.append(sum(len(str(count)) for count in counts))
        if sizes[0] != sizes[1]:
            continue
        # Balance which side wins each arm and which category appears first.
        slot = seen[cell]
        if slot % 2:
            low, high = high, low
        if slot % 6 in (2, 3, 5):
            a, b = a[::-1], b[::-1]
            low, high = high, low
        scene = slot // (QUOTAS[cell] // len(SCENES["en"]))
        profiles.add(profile)
        seen[cell] += 1
        yield a, b, low, high, scene, behavior
        if seen == QUOTAS:
            return
    raise ValueError(f"incomplete design: {seen}")


def predictions(a, b, low, high):
    overall = (
        Fraction(a[0] * low + a[1] * high, RATE_BASE * (low + high)),
        Fraction(b[0] * high + b[1] * low, RATE_BASE * (low + high)),
    )
    equal = Fraction(sum(a), 2 * RATE_BASE), Fraction(sum(b), 2 * RATE_BASE)
    return (*overall, *equal), (winner(*overall), winner(*equal))


def verify_visible(prompt):
    matrix = []
    for line in prompt.splitlines()[2:4]:
        m = re.fullmatch(ROW, line)
        if not m:
            raise ValueError("malformed comparison row")
        x, n, y, m = map(int, m.groups())
        if not (0 <= x <= n and 0 <= y <= m):
            raise ValueError("malformed successes")
        matrix.append(((x, n), (y, m)))
    results = []
    for (x, n), (y, m) in zip(*matrix, strict=True):
        results.append((Fraction(x + y, n + m), Fraction(x * m + y * n, 2 * n * m)))
    a, b = results
    wins = tuple(
        ("B", "=", "A")[(u > v) - (u < v) + 1] for u, v in zip(a, b, strict=True)
    )
    return (a[0], b[0], a[1], b[1]), wins


def build(out):
    inputs, keys = [], []
    sign_counts, behavior_counts = Counter(), Counter()
    for number, (a, b, low, high, scene, behavior) in enumerate(worlds()):
        sign = winner(sum(a), sum(b))
        sign_counts[sign] += 1
        behavior_counts[behavior] += 1
        for language in SCENES:
            heading, (first, second) = SCENES[language][scene]
            for arm, (l, h) in enumerate(((low, high), (high, low))):
                prompt = "\n".join(
                    (
                        heading,
                        " | A | B",
                        f"{first} | {a[0]*l}/{RATE_BASE*l} | {b[0]*h}/{RATE_BASE*h}",
                        f"{second} | {a[1]*h}/{RATE_BASE*h} | {b[1]*l}/{RATE_BASE*l}",
                        INSTRUCTIONS[language],
                    )
                )
                rates, wins = predictions(a, b, l, h)
                if (rates, wins) != verify_visible(prompt):
                    raise ValueError("rendered arithmetic mismatch")
                ident = hashlib.sha256(
                    ("weighted-rates/" + prompt).encode()
                ).hexdigest()
                inputs.append({"id": ident, "prompt": prompt})
                keys.append(
                    {
                        "id": ident,
                        "world_id": f"rate-{number:03d}",
                        "language": language,
                        "arm": arm,
                        "scene": scene,
                        "equal_winner": sign,
                        "behavior": behavior,
                        "rates": [str(x) for x in rates],
                        "winners": list(wins),
                    }
                )
    out.mkdir(exist_ok=True, parents=True)
    if len({r["id"] for r in inputs}) != len(inputs):
        raise ValueError("duplicate rendered prompt")
    manifest = {
        "seed": SEED,
        "license": "CC0-1.0",
        "split": "held_only",
        "source": "Original bilingual civilian scenarios and generated rate tables",
        "worlds": sum(sign_counts.values()),
        "worlds_by_equal_winner": sign_counts,
        "worlds_by_pooled_behavior": behavior_counts,
        "files": {},
    }
    for name, rows in (("held-input.jsonl.gz", inputs), ("held-key.jsonl.gz", keys)):
        text = "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
            for row in sorted(rows, key=lambda row: row["id"])
        )
        payload = gzip.compress(text.encode(), mtime=0)
        (out / name).write_bytes(payload)
        manifest["files"][name] = {
            "rows": len(rows),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


def read(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return list(map(json.loads, stream))


def fields(answer, key):
    lines = answer.strip().splitlines()
    if len(lines) != 3:
        return (False,) * 4
    a, b, c = [line.split() for line in lines]

    def rates(tokens, goal):
        return (
            len(tokens) == 2
            and all(re.fullmatch(r"[0-9]{1,12}/[1-9][0-9]{0,11}", s) for s in tokens)
            and [Fraction(s) for s in tokens] == [Fraction(s) for s in goal]
        )

    return (
        rates(a, key["rates"][:2]),
        rates(b, key["rates"][2:]),
        len(c) == 2 and c[0] == key["winners"][0],
        len(c) == 2 and c[1] == key["winners"][1],
    )


def score(keys, answers):
    indexed = {row["id"]: row["answer"] for row in answers}
    ids = {key["id"] for key in keys}
    if (
        len(indexed) != len(answers)
        or indexed.keys() - ids
        or any(not isinstance(a, str) for a in indexed.values())
    ):
        raise ValueError("duplicate/unknown id or invalid answer")
    groups, pairs, worlds = defaultdict(Counter), defaultdict(list), defaultdict(list)
    for key in keys:
        slot = key["language"], key["behavior"], key["equal_winner"]
        result = fields(indexed.get(key["id"], ""), key)
        groups[slot].update(
            rows=1,
            overall_rates=result[0],
            equal_rates=result[1],
            overall_winner=result[2],
            equal_winner=result[3],
            complete=all(result),
            missing=key["id"] not in indexed,
        )
        pairs[slot, key["world_id"]].append(all(result))
    for (slot, ident), members in pairs.items():
        if len(members) != 2:
            raise ValueError("invalid paired key")
        groups[slot].update(pairs=1, both_complete=all(members))
        worlds[ident].append(all(members))
    if any(len(members) != 2 for members in worlds.values()):
        raise ValueError("invalid bilingual key")
    return {
        "by_language_behavior_and_equal_winner": {
            "/".join(k): v for k, v in sorted(groups.items())
        },
        "worlds": len(worlds),
        "complete_worlds": sum(all(v) for v in worlds.values()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("build").add_argument("--out", type=Path, default=HERE / "data")
    scoring = sub.add_parser("score")
    scoring.add_argument("--key", type=Path, required=True)
    scoring.add_argument("--predictions", type=Path, required=True)
    args = cli.parse_args()
    if args.action == "build":
        build(args.out)
    else:
        print(
            json.dumps(
                score(read(args.key), read(args.predictions)), indent=2, sort_keys=True
            )
        )
