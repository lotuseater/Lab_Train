"""Generate matched partial-allocation problems and score exact bounds plus witnesses."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
SEED = 9078
PER_CELL = 12
LABELS = ("false", "unknown", "true")
TEXT = {
    "en": (
        (
            "A library sorted books from two donations, A and B, into four shelves.",
            "A workshop sorted tiles from two deliveries, A and B, into four bins.",
            "A school sorted entries from two clubs, A and B, into four folders.",
        ),
        "Every item is counted once. The sheet gives the total from both sources at each place and the most each place could contain from each source.",
        "Overall, source A supplied {n} items.",
        "Place | total | A at most | B at most",
        "Consider places {x} and {y} together. Must they contain at least {threshold} items from A?",
        "Give exactly four lines. First, give the smallest and largest possible combined count, in that order. Second, write true if the claim holds in every allocation, false if it holds in none, or unknown otherwise. Third and fourth, give an allocation achieving the smallest and the largest count respectively, listing the four A counts in table order. Separate integers by spaces.",
    ),
    "uk": (
        (
            "У бібліотеці книжки з двох пожертв, A та B, розклали на чотирьох полицях.",
            "У майстерні плитку з двох поставок, A та B, розклали в чотири контейнери.",
            "У школі роботи двох гуртків, A та B, розклали в чотири папки.",
        ),
        "Кожен предмет пораховано один раз. У таблиці наведено загальну кількість предметів з обох джерел у кожному місці та найбільшу можливу кількість із кожного джерела окремо.",
        "Загалом із джерела A надійшло {n} предметів.",
        "Місце | разом | максимум з A | максимум з B",
        "Розгляньте місця {x} і {y} разом. Чи обов'язково в них є щонайменше {threshold} предметів із джерела A?",
        "Дайте відповідь рівно в чотирьох рядках. Спочатку запишіть найменшу й найбільшу можливу сумарну кількість у такому порядку. Далі напишіть true, якщо твердження справджується за кожного розподілу, false, якщо за жодного, або unknown в інших випадках. У третьому й четвертому рядках наведіть по одному розподілу для мінімуму й максимуму відповідно, вказавши чотири кількості з джерела A в порядку таблиці. Цілі числа розділяйте пробілами.",
    ),
}


def bounds(records, target, total):
    lower = [max(0, n - b) for n, a, b in records]
    upper = [min(n, a) for n, a, b in records]
    if any(l > h for l, h in zip(lower, upper, strict=True)) or not sum(
        lower
    ) <= total <= sum(upper):
        return None
    inside = set(target)
    return (
        max(
            sum(lower[i] for i in inside),
            total - sum(upper[i] for i in range(4) if i not in inside),
        ),
        min(
            sum(upper[i] for i in inside),
            total - sum(lower[i] for i in range(4) if i not in inside),
        ),
    )


def enumerate_from_prompt(prompt):
    lines = prompt.splitlines()
    (total,) = map(int, re.findall(r"[0-9]+", lines[2]))
    records = []
    for line in lines[4:8]:
        m = re.fullmatch(r"([KLMN]) \| ([0-9]+) \| ([0-9]+) \| ([0-9]+)", line)
        if not m or m[1] != "KLMN"[len(records)]:
            raise ValueError("unexpected table row")
        records.append(tuple(map(int, m.groups()[1:])))
    target = tuple("KLMN".index(x) for x in re.findall(r"\b[KLMN]\b", lines[8]))
    (threshold,) = map(int, re.findall(r"[0-9]+", lines[8]))
    results = set()
    for allocation in product(*(range(n + 1) for n, _, _ in records)):
        if feasible(allocation, records, total):
            results.add(sum(allocation[i] for i in target))
    if not results:
        raise ValueError("rendered problem is inconsistent")
    return (min(results), max(results)), target, threshold


def feasible(allocation, records, total):
    return (
        len(allocation) == 4
        and sum(allocation) == total
        and all(
            0 <= x <= min(n, a) and n - x <= b
            for x, (n, a, b) in zip(allocation, records, strict=True)
        )
    )


def classify(extremes, threshold):
    low, high = extremes
    if low >= threshold:
        return "true"
    if high < threshold:
        return "false"
    return "unknown"


def sample():
    rng = random.Random(SEED)
    types = tuple(tuple(sorted(cell)) for cell in combinations(LABELS, 2))
    cells = tuple(product((1, 2), types))
    found = Counter()
    used = set()
    for _ in range(70_000):
        records = [
            (n, rng.randrange(2, n + 1), rng.randrange(2, n + 1))
            for n in [rng.randrange(4, 10) for _ in range(4)]
        ]
        total = rng.randrange(5, 21)
        first, second, third, fourth = rng.sample(range(4), 4)
        target = sorted((first, second))
        column = rng.choice((1, 2))
        if records[first][column] == records[third][column]:
            continue
        swap = list(records)
        for i, j in ((first, third), (third, first)):
            item = list(records[i])
            item[column] = records[j][column]
            swap[i] = tuple(item)
        a, b = (bounds(rows, target, total) for rows in (records, swap))
        if a is None or b is None or a == b:
            continue
        # Match the label transition while ruling out repeated latent tables under
        # renaming within the queried or remaining places.
        key = (
            total,
            tuple(sorted(records[i] for i in target)),
            tuple(sorted(records[i] for i in (third, fourth))),
        )
        altered = (
            total,
            tuple(sorted(swap[i] for i in target)),
            tuple(sorted(swap[i] for i in (third, fourth))),
        )
        if key in used or altered in used:
            continue
        candidates = []
        for cutoff in range(1, 19):
            labels = tuple(sorted((classify(a, cutoff), classify(b, cutoff))))
            cell = column, labels
            if cell in cells and found[cell] < PER_CELL:
                candidates.append((cutoff, cell))
        if not candidates:
            continue
        threshold, cell = rng.choice(candidates)
        scene = found[cell] % 3
        labels = cell[1]
        # Each label appears equally often first within every scene.
        if classify(a, threshold) != labels[found[cell] // 3 % 2]:
            records, swap = swap, records
        found[cell] += 1
        used.update((key, altered))
        yield records, swap, target, total, threshold, scene, labels, "AB"[column - 1]
        if all(found[k] == PER_CELL for k in cells):
            return
    raise ValueError(f"incomplete design: {found}")


def build(out):
    pairs = []
    for index, (a, b, target, total, threshold, scene, cell, source) in enumerate(
        sample()
    ):
        for language, t in TEXT.items():
            for arm, records in enumerate((a, b)):
                prompt = "\n".join(
                    (
                        t[0][scene],
                        t[1],
                        t[2].format(n=total),
                        t[3],
                        *(
                            f"{label} | {n} | {u} | {v}"
                            for label, (n, u, v) in zip("KLMN", records, strict=True)
                        ),
                        t[4].format(
                            x="KLMN"[target[0]],
                            y="KLMN"[target[1]],
                            threshold=threshold,
                        ),
                        t[5],
                    )
                )
                expected = bounds(records, target, total)
                if enumerate_from_prompt(prompt) != (
                    expected,
                    tuple(target),
                    threshold,
                ):
                    raise ValueError("independent enumeration disagrees with bounds")
                ident = hashlib.sha256(
                    ("allocation-bounds/" + prompt).encode()
                ).hexdigest()
                pairs.append(
                    (
                        {"id": ident, "prompt": prompt},
                        {
                            "id": ident,
                            "world_id": f"world-{index:03d}",
                            "language": language,
                            "arm": arm,
                            "transition": "-".join(cell),
                            "swapped_source": source,
                            "range": expected,
                            "label": classify(expected, threshold),
                            "records": records,
                            "target": target,
                            "threshold": threshold,
                            "total": total,
                        },
                    )
                )
    if len({a["id"] for a, _ in pairs}) != len(pairs):
        raise ValueError("duplicate input")
    out.mkdir(parents=True, exist_ok=True)
    ordered = sorted(pairs, key=lambda pair: pair[0]["id"])
    files = {}
    for i, name in enumerate(("held-input.jsonl.gz", "held-key.jsonl.gz")):
        payload = gzip.compress(
            "".join(
                json.dumps(r[i], ensure_ascii=False, sort_keys=True) + "\n"
                for r in ordered
            ).encode(),
            mtime=0,
        )
        (out / name).write_bytes(payload)
        files[name] = {
            "rows": len(ordered),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    manifest = {
        "seed": SEED,
        "license": "CC0-1.0",
        "source": "Original bilingual allocation scenarios",
        "split": "held_only",
        "worlds": len(pairs) // 4,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


def read(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as handle:
        return list(map(json.loads, handle))


def numbers(line, arity):
    words = line.split()
    if len(words) != arity or not all(
        re.fullmatch(r"(?:0|[1-9][0-9]{0,5})", s) for s in words
    ):
        return None
    return list(map(int, words))


def score_fields(raw, key):
    lines = raw.strip().splitlines()
    if len(lines) != 4:
        return (False,) * 4

    def witness(line, extremum):
        allocation = numbers(line, 4)
        return (
            allocation is not None
            and feasible(allocation, key["records"], key["total"])
            and sum(allocation[i] for i in key["target"]) == extremum
        )

    low, high = key["range"]
    return (
        numbers(lines[0], 2) == [low, high],
        lines[1].strip() == key["label"],
        witness(lines[2], low),
        witness(lines[3], high),
    )


def score(keys, predictions):
    ids = {r["id"] for r in keys}
    answers = {row["id"]: row["answer"] for row in predictions}
    if (
        len(answers) != len(predictions)
        or answers.keys() - ids
        or any(not isinstance(v, str) for v in answers.values())
    ):
        raise ValueError("duplicate/unknown prediction id or invalid answer")
    by_group, pairs, worlds = defaultdict(Counter), defaultdict(list), defaultdict(list)
    for key in keys:
        slot = key["language"], key["swapped_source"], key["transition"]
        fields = score_fields(answers.get(key["id"], ""), key)
        by_group[slot].update(
            rows=1,
            range=fields[0],
            label=fields[1],
            min_witness=fields[2],
            max_witness=fields[3],
            complete=all(fields),
            missing=key["id"] not in answers,
        )
        pairs[slot, key["world_id"]].append(all(fields))
    for (slot, world), values in pairs.items():
        if len(values) != 2:
            raise ValueError("invalid pair key")
        by_group[slot].update(pairs=1, both_complete=all(values))
        worlds[world].append(all(values))
    if any(len(v) != 2 for v in worlds.values()):
        raise ValueError("invalid bilingual key")
    return {
        "results": {"/".join(k): v for k, v in sorted(by_group.items())},
        "worlds": len(worlds),
        "worlds_complete": sum(all(v) for v in worlds.values()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="mode", required=True)
    sub.add_parser("build").add_argument("--out", type=Path, default=HERE / "data")
    scorer = sub.add_parser("score")
    scorer.add_argument("--key", type=Path, required=True)
    scorer.add_argument("--predictions", type=Path, required=True)
    args = cli.parse_args()
    if args.mode == "build":
        build(args.out)
    else:
        print(
            json.dumps(
                score(read(args.key), read(args.predictions)), indent=2, sort_keys=True
            )
        )
