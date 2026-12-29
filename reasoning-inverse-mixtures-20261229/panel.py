"""Exact bilingual inverse mixtures with source-disjoint training and evaluation."""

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
SEED = 9392
CELLS = ("different", "integer_gap", "equal_rates")
TEXT = {
    "en": {
        "train": (
            "A print shop combined cards from batches A and B. Some cards have a dot.",
            "There are {n} cards. The exact fractions with a dot in A and B are {p}/12 and {q}/12.",
            "{state} report: {k} cards have a dot.",
            "current",
            "old",
        ),
        "held": (
            "Two workshops, A and B, contributed pieces to a display. Some pieces are glazed.",
            "The exact glaze rates are {p} out of 12 for A and {q} out of 12 for B. The display has {n} pieces.",
            "{state} tally — {k} glazed pieces.",
            "Retained",
            "Superseded",
        ),
        "question": "Use only the current or retained tally. Both sources contributed at least one object. How many integer allocations to A and B are possible? Give the count on its own line. On a second line give the least and greatest possible size of A, separated by a space, or - if no allocation is possible.",
    },
    "uk": {
        "train": (
            "У друкарні об'єднали картки з партій A і B. На деяких картках є крапка.",
            "Усього {n} карток. Точні частки карток із крапкою у партіях A і B дорівнюють {p}/12 і {q}/12.",
            "{state} звіт: {k} карток із крапкою.",
            "чинний",
            "старий",
        ),
        "held": (
            "Дві майстерні, A і B, передали вироби на виставку. Частину виробів покрито поливою.",
            "Точна частка виробів із поливою для A становить {p} із 12, а для B — {q} із 12. На виставці {n} виробів.",
            "{state} підрахунок — {k} виробів із поливою.",
            "Підтверджений",
            "Замінений",
        ),
        "question": "Використовуйте лише чинний або підтверджений підрахунок. Кожне джерело дало щонайменше один предмет. Скільки існує цілочисельних розподілів між A і B? Першим рядком подайте кількість. Другим — найменший і найбільший можливі обсяги A через пробіл або - за відсутності розподілу.",
    },
}


def enumerate_sizes(n, p, q, k):
    return [
        a
        for a in range(1, n)
        if p * a % 12 == 0 and q * (n - a) % 12 == 0 and p * a + q * (n - a) == 12 * k
    ]


def solve(n, p, q, k):
    if p == q:
        if q * n != 12 * k:
            return []
        from math import gcd

        step = 12 // gcd(12, p)
        return list(range(step, n, step)) if n % step == 0 else []
    a = Fraction(12 * k - q * n, p - q)
    if a.denominator != 1 or not 0 < a < n:
        return []
    x = int(a)
    return [x] if (p * x) % 12 == (q * (n - x)) % 12 == 0 else []


def worlds(split, per):
    rng = random.Random(SEED + (split == "held"))
    counts = Counter()
    ranks = (2, 3, 4, 6, 8, 9, 10) if split == "train" else (1, 2, 4, 6, 8, 10, 11)
    n_values = range(24, 145, 12) if split == "train" else range(156, 253, 12)
    seen = set()
    for _ in range(100_000):
        n = rng.choice(n_values)
        p, q = rng.choices(ranks, k=2)
        domain = (n, p, q)
        if domain in seen:
            continue
        group = rng.choice(CELLS)
        if (group == "equal_rates") != (p == q) or counts[group] >= per:
            continue
        # Compute the fixed-rate equality and independently check rendered values later.
        successes = [k for k in range(1, n) if solve(n, p, q, k)]
        impossible = [k for k in range(1, n) if not solve(n, p, q, k)]
        if group == "different":
            if len(successes) < 2:
                continue
            totals = rng.sample(successes, 2)
        else:
            if not successes:
                continue
            if group == "integer_gap":
                # Keep the algebraic size inside the positive range. Reject only
                # for an integer population / integer marked-count violation.
                impossible = [
                    k for k in impossible if 0 < Fraction(12 * k - q * n, p - q) < n
                ]
            if not impossible:
                continue
            totals = [rng.choice(successes), rng.choice(impossible)]
        if counts[group] % 2:
            totals.reverse()
        order = counts[group] // 2 % 2
        seen.update((domain, (n, q, p)))
        counts[group] += 1
        yield n, p, q, totals, group, order
        if len(counts) == len(CELLS) and min(counts.values()) == per:
            return
    raise ValueError(f"insufficient unique worlds {counts}")


def render(lang, split, n, p, q, totals, active, order):
    setting, facts, note, valid, stale = TEXT[lang][split]
    notes = [
        note.format(state=valid if idx == active else stale, k=k)
        for idx, k in enumerate(totals)
    ]
    return "\n".join(
        (
            setting,
            facts.format(n=n, p=p, q=q),
            *notes[:: 1 if order == 0 else -1],
            TEXT[lang]["question"],
        )
    )


def visible(prompt, lang, split):
    _, facts, a, b, _ = prompt.splitlines()
    numbers = list(map(int, re.findall(r"[0-9]+", facts)))
    if split == "train":
        n, p, d1, q, d2 = numbers
    else:
        p, d1, q, d2, n = numbers
    if d1 != 12 or d2 != 12:
        raise ValueError("unexpected rate denominator")
    (chosen,) = [line for line in (a, b) if line.startswith(TEXT[lang][split][3])]
    (k,) = map(int, re.findall(r"[0-9]+", chosen))
    return enumerate_sizes(n, p, q, k)


def target(sizes):
    return f"{len(sizes)}\n{sizes[0]} {sizes[-1]}" if sizes else "0\n-"


def worked(lang, n, p, q, k, sizes):
    if not sizes and p == q:
        en = f"Both rates are {p}/12, so the number marked must be {p}×{n}/12, not {k}."
        uk = f"Обидві частки дорівнюють {p}/12. Отже, позначених мало б бути {p}×{n}/12, а не {k}."
    elif not sizes:
        x = Fraction(12 * k - q * n, p - q)
        en = f"The equation is {p}x + {q}({n}−x) = {12*k}, giving x = {x}. The sizes and the marked counts in each source must all be integers. This candidate fails that requirement."
        uk = f"Рівняння {p}x + {q}({n}−x) = {12*k} дає x = {x}. Розміри партій і кількості позначених у кожній партії мають бути цілими. Цей розподіл не задовольняє вимогу."
    elif p == q:
        step = sizes[0]
        en = f"The equal rates make the stated tally hold for every split. To keep both sources' marked counts integral, A must be a positive multiple of {step} below {n}."
        uk = f"За рівних часток цей підрахунок виконується для будь-якого поділу. Щоб кількості позначених в обох партіях були цілими, розмір A має бути додатним числом, кратним {step}, і меншим за {n}."
    else:
        x = sizes[0]
        en = f"The equation {p}x + {q}({n}−x) = {12*k} fixes A at {x} and B at {n-x}. The marked counts are {p*x//12} and {q*(n-x)//12}, which sum to {k}."
        uk = f"Рівняння {p}x + {q}({n}−x) = {12*k} визначає розміри A і B: {x} і {n-x}. Позначених у партіях відповідно {p*x//12} і {q*(n-x)//12}; разом {k}."
    return en if lang == "en" else uk


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for split, per in (("train", 48), ("held", 24)):
        prompts, keys = [], []
        for idx, (n, p, q, totals, group, order) in enumerate(worlds(split, per)):
            for lang in TEXT:
                for arm, k in enumerate(totals):
                    prompt = render(lang, split, n, p, q, totals, arm, order)
                    sizes = solve(n, p, q, k)
                    if sizes != visible(prompt, lang, split):
                        raise ValueError("independent visible enumeration mismatch")
                    ident = hashlib.sha256(
                        ("inverse-mixtures/" + prompt).encode()
                    ).hexdigest()
                    row = {"id": ident, "prompt": prompt}
                    key = {
                        "id": ident,
                        "group_id": f"mixture-{split}-{idx:03d}",
                        "language": lang,
                        "arm": arm,
                        "case": group,
                        "expected": target(sizes),
                    }
                    if split == "train":
                        # Keep the exact response contract; derivations are a separate field.
                        row.update(
                            response=target(sizes),
                            worked=worked(lang, n, p, q, k, sizes),
                            topic="probability",
                            language=lang,
                            group_id=key["group_id"],
                        )
                    prompts.append(row)
                    keys.append(key)
        banks = (
            [(split + ".jsonl.gz", prompts)]
            if split == "train"
            else [("held-input.jsonl.gz", prompts), ("held-key.jsonl.gz", keys)]
        )
        for name, data in banks:
            payload = gzip.compress(
                "".join(
                    json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n"
                    for r in sorted(data, key=lambda r: r["id"])
                ).encode(),
                mtime=0,
            )
            (out / name).write_bytes(payload)
            files[name] = {
                "rows": len(data),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
    manifest = {
        "seed": SEED,
        "license": "CC0-1.0",
        "source": "Original bilingual finite batch stories",
        "worlds": {"train": 144, "held": 72},
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


def read(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return list(map(json.loads, stream))


def score(keys, predictions):
    by_id = {r["id"]: r["answer"] for r in predictions}
    if (
        len(by_id) != len(predictions)
        or by_id.keys() - {r["id"] for r in keys}
        or any(not isinstance(s, str) for s in by_id.values())
    ):
        raise ValueError("duplicate/unknown prediction id or invalid answer")
    counts, pairs, worlds = defaultdict(Counter), defaultdict(list), defaultdict(list)
    for key in keys:
        group = key["language"], key["case"]
        guess = [
            " ".join(line.split())
            for line in by_id.get(key["id"], "").strip().splitlines()
        ]
        expected = key["expected"].splitlines()
        a, b = (
            (guess[0] == expected[0], guess[1] == expected[1])
            if len(guess) == 2
            else (False, False)
        )
        counts[group].update(
            rows=1, count=a, extrema=b, complete=a and b, missing=key["id"] not in by_id
        )
        pairs[group, key["group_id"]].append(a and b)
    for (group, world), p in pairs.items():
        if len(p) != 2:
            raise ValueError("malformed held pair")
        counts[group].update(pairs=1, both_complete=all(p))
        worlds[world].append(all(p))
    if any(len(p) != 2 for p in worlds.values()):
        raise ValueError("malformed bilingual key")
    return {
        "groups": {"/".join(k): v for k, v in sorted(counts.items())},
        "worlds": len(worlds),
        "worlds_complete": sum(all(p) for p in worlds.values()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("build").add_argument("--out", type=Path, default=HERE / "data")
    s = sub.add_parser("score")
    s.add_argument("--key", type=Path, required=True)
    s.add_argument("--predictions", type=Path, required=True)
    a = cli.parse_args()
    if a.command == "build":
        build(a.out)
    else:
        print(
            json.dumps(
                score(read(a.key), read(a.predictions)), indent=2, sort_keys=True
            )
        )
