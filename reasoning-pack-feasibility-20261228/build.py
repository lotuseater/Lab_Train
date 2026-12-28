"""Generate bounded integer pack choices with matched availability swaps."""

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
LANGS = ("en", "uk")
FAMILIES = {
    "train": (
        ("Paper workshop", "Паперова майстерня"),
        ("Plant label order", "Замовлення етикеток для рослин"),
        ("Craft supply shelf", "Полиця матеріалів для гуртка"),
    ),
    "held": (
        ("Bead sorting kit", "Набір для сортування намистин"),
        ("Library bookmark order", "Замовлення закладок для бібліотеки"),
        ("Tile sample display", "Вітрина зі зразками плитки"),
    ),
}
STRATA = ("feasibility", "price", "plans")


def scan(choices, lo, hi):
    result = []
    for counts in product(*(range(cap + 1) for _, _, cap in choices)):
        qty = sum(n * s for n, (s, _, _) in zip(counts, choices, strict=True))
        if lo <= qty <= hi:
            result.append(
                (
                    sum(n * p for n, (_, p, _) in zip(counts, choices, strict=True)),
                    counts,
                )
            )
    return result


def brute(choices, lo, hi):
    feasible = scan(choices, lo, hi)
    if not feasible:
        return None, []
    price = min(x[0] for x in feasible)
    return price, sorted(plan for value, plan in feasible if value == price)


def dynamic(choices, lo, hi):
    """Bounded-knapsack recurrence, retaining all minimizing paths per quantity."""
    states = {0: (0, [()])}
    for size, price, cap in choices:
        next_states = {}
        for amount, (total, paths) in states.items():
            for count in range(cap + 1):
                target = amount + count * size
                if target > hi:
                    break
                cost = total + count * price
                previous = next_states.get(target)
                if previous is None or cost < previous[0]:
                    next_states[target] = (cost, [p + (count,) for p in paths])
                elif previous[0] == cost:
                    previous[1].extend(p + (count,) for p in paths)
        states = next_states
    finals = [record for total, record in states.items() if total >= lo]
    if not finals:
        return None, []
    best = min(record[0] for record in finals)
    return best, sorted(
        plan for cost, paths in finals if cost == best for plan in paths
    )


def sample(rng, n, mode):
    sizes = rng.sample(range(3, 13), n)
    prices = [rng.randint(3, 29) for _ in sizes]
    if mode == "plans":
        common = rng.randint(2, 4)
        prices = [s * common for s in sizes]
    limits = rng.sample(range(1, 6), 2) + ([rng.randint(1, 4)] if n == 3 else [])
    lo = rng.randint(8, 55)
    hi = lo + rng.choice((0, 0, 1, 2, 4, 7))
    a = tuple(zip(sizes, prices, limits, strict=True))
    b = tuple(zip(sizes, prices, [limits[1], limits[0], *limits[2:]], strict=True))
    left, right = brute(a, lo, hi), brute(b, lo, hi)
    if (left[0] is None) != (right[0] is None):
        kind = "feasibility"
    elif left[0] != right[0]:
        kind = "price"
    elif left[1] != right[1]:
        kind = "plans"
    else:
        kind = "invariant"
    return a, b, lo, hi, kind


def render(lang, split, family, choices, lo, hi):
    en = lang == "en"
    title = FAMILIES[split][family][LANGS.index(lang)]
    rows = []
    for i, (s, p, c) in enumerate(choices):
        code = "ABC"[i]
        if split == "train":
            line = (
                f"Pack {code}: {s} items, {p} credits, limit {c} packs."
                if en
                else f"Набір {code}: кількість предметів {s}, ціна {p}, ліміт наборів {c}."
            )
        else:
            line = (
                f"{code} has stock {c}; its pack costs {p} credits and contains {s} items."
                if en
                else f"Для {code} є {c} наборів; ціна набору {p}, предметів у наборі {s}."
            )
        rows.append(line)
    if en:
        window = f"Acceptable total: {lo} to {hi} items, inclusive."
        task = (
            "Buy whole packs only. Minimize the total price in credits. On line one give the minimum price "
            "or - if impossible. On line two give the number of optimal plans, or 0 if impossible. On line three "
            "give any optimal plan as counts in A, B order, or -. Briefly explain."
        )
    else:
        window = f"Допустима загальна кількість: від {lo} до {hi} предметів включно."
        task = (
            "Купуйте лише цілі набори. Мінімізуйте загальну ціну. У першому рядку напишіть найменшу ціну "
            "або риску, якщо розв’язку немає. У другому — кількість оптимальних планів або 0. "
            "У третьому — будь-який оптимальний план: кількості в порядку A, B. "
            "Якщо розв’язку немає, поставте риску. Коротко поясніть."
        )
    if split == "held":
        task = (
            "Choose sealed packs within the stated range at the lowest total cost. "
            "Report three lines: bill, count of cheapest selections, and any cheapest selection as A B C counts. "
            "If no selection qualifies, use -, 0, - on those lines. Add a short reason."
            if en
            else "Доберіть цілі пакунки в заданих межах із найменшими витратами. "
            "Запишіть у трьох рядках вартість, число найдешевших варіантів і кількості A B C для одного з них. "
            "За відсутності допустимого варіанта запишіть риску, 0 і риску. Стисло обґрунтуйте."
        )
    return "\n".join((title, *rows, window, task))


def parse(prompt, split, lang):
    _, *rows, window, _ = prompt.splitlines()
    patterns = {
        (
            "train",
            "en",
        ): r"Pack ([AB]): (\d+) items, (\d+) credits, limit (\d+) packs\.",
        (
            "train",
            "uk",
        ): r"Набір ([AB]): кількість предметів (\d+), ціна (\d+), ліміт наборів (\d+)\.",
        (
            "held",
            "en",
        ): r"([ABC]) has stock (\d+); its pack costs (\d+) credits and contains (\d+) items\.",
        (
            "held",
            "uk",
        ): r"Для ([ABC]) є (\d+) наборів; ціна набору (\d+), предметів у наборі (\d+)\.",
    }
    found = []
    for i, row in enumerate(rows):
        key, *raw = re.fullmatch(patterns[split, lang], row).groups()
        if key != "ABC"[i]:
            raise ValueError("bad pack order")
        v = tuple(map(int, raw))
        found.append(v if split == "train" else v[::-1])
    lo, hi = map(int, re.findall(r"\d+", window))
    return tuple(found), lo, hi


def response(price, plans, choices, lo, hi, lang):
    if price is None:
        tail = (
            "No whole-pack combination meets both bounds with the available stock."
            if lang == "en"
            else "Жодна комбінація цілих наборів із наявного запасу не дає кількість у заданих межах."
        )
        return f"-\n0\n-\n{tail}"
    plan = plans[0]
    quantity = " + ".join(
        f"{n}×{s}" for n, (s, _, _) in zip(plan, choices, strict=True)
    )
    bill = " + ".join(f"{n}×{p}" for n, (_, p, _) in zip(plan, choices, strict=True))
    total = sum(n * s for n, (s, _, _) in zip(plan, choices, strict=True))
    tail = (
        f"The plan gives {quantity} = {total} items, within {lo}–{hi}, and costs {bill} = {price}."
        if lang == "en"
        else f"План дає {quantity} = {total} предметів у межах {lo}–{hi}. Ціна: {bill} = {price}."
    )
    if len(choices) == 2:
        # For each fixed A count the cheapest feasible B count is the smallest.
        minima = {}
        (size_a, price_a, cap_a), (size_b, price_b, cap_b) = choices
        for a_count in range(cap_a + 1):
            b_count = max(0, (lo - a_count * size_a + size_b - 1) // size_b)
            if b_count <= cap_b and a_count * size_a + b_count * size_b <= hi:
                minima[a_count] = a_count * price_a + b_count * price_b
        if min(minima.values()) != price or sum(
            cost == price for cost in minima.values()
        ) != len(plans):
            raise ValueError("worked comparison disagrees with oracle")
        comparison = ", ".join(f"{count}→{cost}" for count, cost in minima.items())
        tail += (
            (
                " Minimum bill by feasible A count: "
                if lang == "en"
                else " Мінімальна ціна за кожної допустимої кількості A: "
            )
            + comparison
            + "."
        )
    return "\n".join((str(price), str(len(plans)), " ".join(map(str, plans[0])), tail))


def generate():
    rng = random.Random(74847476)
    seen = set()
    for split in FAMILIES:
        n = 2 if split == "train" else 3
        for family in range(3):
            for i in range(64 if split == "train" else 32):
                mode = STRATA[i % 3]
                while True:
                    a, b, lo, hi, kind = sample(rng, n, mode)
                    signature = tuple(sorted((a, b))), lo, hi
                    if kind == mode and signature not in seen:
                        seen.add(signature)
                        break
                group = f"pack-feasibility-{split}-{family}-{i:03d}"
                for arm, lang in product((0, 1), LANGS):
                    chosen = (a, b)[arm]
                    prompt = render(lang, split, family, chosen, lo, hi)
                    readback = parse(prompt, split, lang)
                    best, plans = brute(chosen, lo, hi)
                    if readback != (chosen, lo, hi) or dynamic(*readback) != (
                        best,
                        plans,
                    ):
                        raise ValueError("text or dynamic oracle mismatch")
                    ident = f"{group}-{lang}-{arm}"
                    yield split, {"id": ident, "prompt": prompt}, response(
                        best, plans, chosen, lo, hi, lang
                    ), {
                        "id": ident,
                        "group_id": group,
                        "language": lang,
                        "mode": mode,
                        "swapped": arm,
                        "minimum_cost": best,
                        "optimal_plans": [list(x) for x in plans],
                    }


def audit(rows, split):
    stats, pairs = Counter(), defaultdict(dict)
    for r, k in rows:
        choices, lo, hi = parse(r["prompt"], split, k["language"])
        gold = k["minimum_cost"], [tuple(p) for p in k["optimal_plans"]]
        no_stock = brute(tuple((s, p, hi // s) for s, p, _ in choices), lo, hi)
        no_upper = brute(choices, lo, sum(s * cap for s, _, cap in choices))
        candidates = scan(choices, lo, hi)
        unit_pick = None
        if candidates:
            cheapest = min(
                range(len(choices)),
                key=lambda i: Fraction(choices[i][1], choices[i][0]),
            )
            unit_pick = min(candidates, key=lambda cp: (-cp[1][cheapest], cp[0], cp[1]))
        correct_greedy = (unit_pick is None and gold[0] is None) or (
            unit_pick is not None
            and unit_pick[0] == gold[0]
            and unit_pick[1] in gold[1]
        )
        stats.update(
            {
                "rows": 1,
                "empty": gold[0] is None,
                "tied": len(gold[1]) > 1,
                "ignore_stock_complete": no_stock == gold,
                "ignore_upper_complete": no_upper == gold,
                "cheapest_unit_price_cost_and_plan": correct_greedy,
            }
        )
        pairs[k["group_id"], k["language"], k["mode"]][k["swapped"]] = (
            gold,
            Counter(re.findall(r"\w+|[^\w\s]", r["prompt"])),
        )
    for (_, _, mode), pair in pairs.items():
        a, b = pair[0], pair[1]
        if a[0] == b[0] or a[1] != b[1]:
            raise ValueError("matched swap failed")
        stats[f"pairs/{mode}"] += 1
        left, right = a[0], b[0]
        stats["pairs_allow_identical_complete_answer"] += (
            left[0] == right[0]
            and len(left[1]) == len(right[1])
            and bool(set(left[1]) & set(right[1]))
        )
    stats["worlds"] = len(pairs) // 2
    return stats


def build(out):
    files, benchmarks, rows = {}, defaultdict(list), defaultdict(list)
    for split, prompt, worked, key in generate():
        benchmarks[split].append((prompt, key))
        if split == "train":
            rows["train"].append(
                {
                    **prompt,
                    "response": worked,
                    "language": key["language"],
                    "group_id": key["group_id"],
                    "topic": "mathematics",
                    "source_family": "pack-feasibility",
                }
            )
        else:
            rows["held-input"].append(prompt)
            rows["held-key"].append(key)
    out.mkdir(exist_ok=True, parents=True)
    for name, items in rows.items():
        path = out / f"{name}.jsonl.gz"
        data = "".join(
            json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n" for row in items
        )
        path.write_bytes(gzip.compress(data.encode(), mtime=0))
        files[path.name] = {
            "rows": len(items),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    manifest = {
        "id": "pack-feasibility-20261228",
        "license": "CC0-1.0",
        "seed": 74847476,
        "source": "Original civilian purchasing tasks",
        "files": files,
        "audit": {split: audit(items, split) for split, items in benchmarks.items()},
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)
