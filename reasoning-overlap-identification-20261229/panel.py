"""Build paired conditional probability bounds over partially known 2×2 tables."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import hashlib
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
SEED = 9329
PER_CELL = 8
KINDS = ("one_possible", "integer_excluded", "noninteger")
QUERIES = ("joint", "given_a", "given_union")
TEXT = {
    "en": (
        (
            "At a library, each returned book may have a bookmark (A), a note (B), both, or neither.",
            "At a fair, each jar might have a blue sticker (A), a paper tag (B), both, or neither.",
            "At a studio, each sample may have a border (A), a dot (B), both, or neither.",
        ),
        "Total objects: {n}. With A: {a}. With B: {b}.",
        "A note marked active is binding. Ignore the archived note.",
        ("active", "archived"),
        "{status}: The number with both is at most {k}.",
        "{status}: The number with both is at least {k}.",
        {
            "joint": "An object is drawn uniformly from all objects. What is the probability it has both marks?",
            "given_a": "An object is drawn uniformly from those with A. What is the probability it also has B?",
            "given_union": "An object is drawn uniformly from those with A or B or both. What is the probability it has both?",
        },
        "Give exactly three lines. First, the least and greatest possible probabilities as fractions, separated by a space. Second, the corresponding two numbers of objects with both marks, in the same order. Third, write yes if A and B can be independent in a table consistent with the active note, or no otherwise. Here independence means that the probability of both, over all objects, equals the product of the two probabilities over all objects.",
    ),
    "uk": (
        (
            "Серед повернених до бібліотеки книжок трапляються книжки із закладкою (A), запискою (B), обома або без жодної.",
            "На ярмарку на банці може бути синя наліпка (A), паперова бірка (B), обидві або жодної.",
            "У майстерні на зразку може бути рамка (A), крапка (B), обидві або жодної.",
        ),
        "Усього предметів: {n}. З ознакою A: {a}. З ознакою B: {b}.",
        "Чинною є лише активна примітка. Архівну примітку ігноруйте.",
        ("активна", "архівна"),
        "{status}: Кількість предметів з обома ознаками щонайбільше {k}.",
        "{status}: Кількість предметів з обома ознаками щонайменше {k}.",
        {
            "joint": "Випадково й рівноймовірно вибирають один з усіх предметів. Яка ймовірність, що він має обидві ознаки?",
            "given_a": "Випадково й рівноймовірно вибирають один із предметів з ознакою A. Яка ймовірність, що він також має ознаку B?",
            "given_union": "Випадково й рівноймовірно вибирають один із предметів, що мають A, B або обидві ознаки. Яка ймовірність, що він має обидві ознаки?",
        },
        "Дайте рівно три рядки. У першому — найменша й найбільша можливі ймовірності звичайними дробами через пробіл. У другому — відповідні дві кількості предметів з обома ознаками в тому самому порядку. У третьому напишіть yes, якщо A і B можуть бути незалежними в таблиці, яка задовольняє активну примітку, або no в іншому разі. Незалежність означає, що ймовірність обох ознак серед усіх предметів дорівнює добутку двох імовірностей серед усіх предметів.",
    ),
}


def probability(n, a, b, k, query):
    return Fraction(k, {"joint": n, "given_a": a, "given_union": a + b - k}[query])


def answer(n, a, b, low_note, high_note, high_active, query):
    low, high = max(0, a + b - n), min(a, b)
    if high_active:
        low = max(low, high_note)
    else:
        high = min(high, low_note)
    if low > high:
        raise ValueError("inconsistent note")
    independent = (a * b) % n == 0 and low <= a * b // n <= high
    return (
        [str(probability(n, a, b, k, query)) for k in (low, high)],
        [low, high],
        independent,
    )


def parse_and_enumerate(prompt, language):
    lines = prompt.splitlines()
    n, a, b = map(int, re.findall(r"[0-9]+", lines[1]))
    t = TEXT[language]
    upper, lower = None, None
    for line in lines[3:5]:
        (value,) = map(int, re.findall(r"[0-9]+", line))
        if line == t[4].format(status=t[3][0], k=value):
            upper = value
        if line == t[5].format(status=t[3][0], k=value):
            lower = value
    if (upper is None) == (lower is None):
        raise ValueError("prompt does not select one note")
    query = next(q for q in QUERIES if lines[5] == t[6][q])
    outcomes = []
    for both in range(n + 1):
        cells = (both, a - both, b - both, n - a - b + both)
        if (
            min(cells) < 0
            or (upper is not None and both > upper)
            or (lower is not None and both < lower)
        ):
            continue
        visible = (
            sum(cells)
            if query == "joint"
            else cells[0] + cells[1] if query == "given_a" else sum(cells[:3])
        )
        outcomes.append(
            (Fraction(both, visible), both, cells[0] * cells[3] == cells[1] * cells[2])
        )
    return (
        [str(min(outcomes)[0]), str(max(outcomes)[0])],
        [min(r[1] for r in outcomes), max(r[1] for r in outcomes)],
        any(r[2] for r in outcomes),
    )


def sample():
    rng = random.Random(SEED)
    used = set()
    counts = Counter()
    for _ in range(75_000):
        n = rng.randrange(16, 51)
        a, b = (rng.randrange(5, n - 4) for _ in range(2))
        low, high = max(0, a + b - n), min(a, b)
        if high - low < 4 or (n, min(a, b), max(a, b)) in used:
            continue
        l, u = sorted(rng.sample(range(low + 1, high), 2))
        # Swapping the active status preserves disjoint, non-singleton bounds.
        if (a * b) % n:
            kind = "noninteger"
        elif l < a * b // n < u:
            kind = "integer_excluded"
        else:
            kind = "one_possible"
        options = [q for q in QUERIES if counts[q, kind] < PER_CELL]
        if not options:
            continue
        query = rng.choice(options)
        slot = counts[query, kind]
        counts[query, kind] += 1
        used.add((n, min(a, b), max(a, b)))
        yield n, a, b, l, u, query, kind, slot % 3, slot // 2 % 2, slot % 2
        if all(counts[q, c] == PER_CELL for q in QUERIES for c in KINDS):
            return
    raise ValueError(f"incomplete design {counts}")


def build(out):
    pairs = []
    for i, (n, a, b, l, u, query, kind, scene, order, flip) in enumerate(sample()):
        for lang, t in TEXT.items():
            for arm in (0, 1):
                high_active = bool(arm ^ flip)
                notes = [
                    t[4].format(status=t[3][int(high_active)], k=l),
                    t[5].format(status=t[3][int(not high_active)], k=u),
                ]
                if order:
                    notes.reverse()
                prompt = "\n".join(
                    (
                        t[0][scene],
                        t[1].format(n=n, a=a, b=b),
                        t[2],
                        *notes,
                        t[6][query],
                        t[7],
                    )
                )
                expected = answer(n, a, b, l, u, high_active, query)
                if expected != parse_and_enumerate(prompt, lang):
                    raise ValueError("independent table enumerator disagrees")
                ident = hashlib.sha256(
                    ("overlap-identification/" + prompt).encode()
                ).hexdigest()
                pairs.append(
                    (
                        {"id": ident, "prompt": prompt},
                        {
                            "id": ident,
                            "world_id": f"overlap-{i:03d}",
                            "language": lang,
                            "arm": arm,
                            "query": query,
                            "compatibility_cell": kind,
                            "active_bound": "lower" if high_active else "upper",
                            "range": expected[0],
                            "overlap": expected[1],
                            "independent": expected[2],
                            "margins": [n, a, b],
                        },
                    )
                )
    if len({p["id"] for p, _ in pairs}) != len(pairs):
        raise ValueError("duplicate rendered prompt")
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    ordered = sorted(pairs, key=lambda pair: pair[0]["id"])
    for idx, name in enumerate(("held-input.jsonl.gz", "held-key.jsonl.gz")):
        blob = gzip.compress(
            "".join(
                json.dumps(row[idx], sort_keys=True, ensure_ascii=False) + "\n"
                for row in ordered
            ).encode(),
            mtime=0,
        )
        (out / name).write_bytes(blob)
        files[name] = {"rows": len(ordered), "sha256": hashlib.sha256(blob).hexdigest()}
    manifest = {
        "seed": SEED,
        "license": "CC0-1.0",
        "source": "Original bilingual finite-object scenarios",
        "split": "held_only",
        "worlds": len(pairs) // 4,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


def read(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return list(map(json.loads, stream))


def fields(text, key):
    lines = text.strip().splitlines()
    if len(lines) != 3:
        return False, False, False
    f, o = map(str.split, lines[:2])
    fractions = (
        len(f) == 2
        and all(re.fullmatch(r"[0-9]{1,12}/[1-9][0-9]{0,11}", s) for s in f)
        and list(map(Fraction, f)) == list(map(Fraction, key["range"]))
    )
    overlaps = (
        len(o) == 2
        and all(re.fullmatch(r"0|[1-9][0-9]{0,4}", s) for s in o)
        and list(map(int, o)) == key["overlap"]
    )
    return (
        fractions,
        overlaps,
        lines[2].strip() == ("yes" if key["independent"] else "no"),
    )


def score(keys, predictions):
    ids = {r["id"] for r in keys}
    ans = {p["id"]: p["answer"] for p in predictions}
    if (
        len(predictions) != len(ans)
        or ans.keys() - ids
        or any(not isinstance(v, str) for v in ans.values())
    ):
        raise ValueError("duplicate/unknown prediction id or invalid answer")
    groups, pairs, worlds = defaultdict(Counter), defaultdict(list), defaultdict(list)
    for k in keys:
        slot = (
            k["language"],
            k["query"],
            k["compatibility_cell"],
        )
        a, b, c = fields(ans.get(k["id"], ""), k)
        groups[slot].update(
            rows=1,
            range=a,
            witnesses=b,
            independence=c,
            complete=a and b and c,
            missing=k["id"] not in ans,
        )
        pairs[slot, k["world_id"]].append(a and b and c)
    for (slot, world), members in pairs.items():
        if len(members) != 2:
            raise ValueError("invalid pair key")
        groups[slot].update(pairs=1, both_complete=all(members))
        worlds[world].append(all(members))
    if any(len(members) != 2 for members in worlds.values()):
        raise ValueError("invalid bilingual key")
    return {
        "results": {"/".join(k): v for k, v in sorted(groups.items())},
        "worlds": len(worlds),
        "worlds_complete": sum(all(v) for v in worlds.values()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="mode", required=True)
    sub.add_parser("build").add_argument("--out", type=Path, default=HERE / "data")
    scoring = sub.add_parser("score")
    scoring.add_argument("--key", type=Path, required=True)
    scoring.add_argument("--predictions", type=Path, required=True)
    args = cli.parse_args()
    if args.mode == "build":
        build(args.out)
    else:
        print(
            json.dumps(
                score(read(args.key), read(args.predictions)), indent=2, sort_keys=True
            )
        )
