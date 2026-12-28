"""Generate bilingual conditional-probability pairs with fixed aggregate tables."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import hashlib
from itertools import product
import json
from math import gcd
from pathlib import Path
import random
import re


HERE = Path(__file__).resolve().parent
LANGUAGES = ("en", "uk")
FAMILIES = {
    "train": {
        "seed-trials": ("Seed packet trials", "Випробування пакетів насіння"),
        "test-prints": ("Test prints", "Пробні відбитки"),
        "tile-samples": ("Tile samples", "Зразки плитки"),
    },
    "held": {
        "paper-folds": ("Paper-folding samples", "Зразки зі складання паперу"),
        "lens-cards": ("Lens inspection cards", "Картки перевірки лінз"),
        "book-jackets": ("Book-jacket proofs", "Пробні книжкові обкладинки"),
    },
}


def table(n, checked, tagged, joint):
    return joint, tagged - joint, checked - joint, n - tagged - checked + joint


def tables(rng, split, rare):
    while True:
        n = rng.randint(30, 70)
        checked = rng.randint(n // 3, 3 * n // 4)
        tagged = rng.randint(max(4, n // 7), n // 3) if rare else rng.randint(n // 3, 3 * n // 4)
        if checked == tagged:
            continue
        threshold = Fraction(checked * tagged, n)
        below = list(range(max(0, checked + tagged - n) + 1, -(-threshold.numerator // threshold.denominator)))
        above = list(range(int(threshold) + 1, min(checked, tagged)))
        if not below or not above:
            continue
        low, high = (rng.choice(below), rng.choice(above))
        first, second = table(n, checked, tagged, low), table(n, checked, tagged, high)
        if split == "train":
            return first, second
        fixed = tuple(rng.randint(2, 15) for _ in range(4))
        selected_tagged = tagged + fixed[0] + fixed[1]
        selected_checked = checked + fixed[0] + fixed[2]
        independent_joint = Fraction(selected_tagged * selected_checked, n + sum(fixed))
        if selected_tagged != selected_checked and low + fixed[0] < independent_joint < high + fixed[0]:
            return first, second, fixed


def quantities(groups, include):
    both = sum(groups[i][0] for i in include)
    tagged = both + sum(groups[i][1] for i in include)
    passed = both + sum(groups[i][2] for i in include)
    total = sum(sum(groups[i]) for i in include)
    values = Fraction(both, tagged), Fraction(both, passed), Fraction(passed, total)
    return (both, tagged, passed, total), values


def enumerate_tickets(groups, include):
    """Independent small finite-population oracle, working on item attributes."""
    items = []
    for i, cells in enumerate(groups):
        for flags, count in zip(((True, True), (True, False), (False, True), (False, False)), cells, strict=True):
            items.extend((i, *flags) for _ in range(count))
    picked = [(tagged, passed) for group, tagged, passed in items if group in include]
    in_tag = [passed for tagged, passed in picked if tagged]
    in_pass = [tagged for tagged, passed in picked if passed]
    return (sum(in_pass), len(in_tag), len(in_pass), len(picked)), (
        Fraction(sum(in_tag), len(in_tag)), Fraction(sum(in_pass), len(in_pass)),
        Fraction(len(in_pass), len(picked)))


def formats(split, lang, family, codes, cells, selected):
    en = lang == "en"
    heading = FAMILIES[split][family][LANGUAGES.index(lang)]
    context = ("Every item has a tag status and a pass status. Counts are numbers of items."
               if en else "Кожен зразок або має позначку, або ні, і або пройшов перевірку, або ні. Наведено кількості зразків.")
    order = range(len(codes)) if split == "train" else reversed(range(len(codes)))
    records = []
    for i in order:
        a, b, c, d = cells[i]
        if split == "train":
            row = (f"Batch {codes[i]}: tagged pass {a}, tagged fail {b}, untagged pass {c}, untagged fail {d}."
                   if en else
                   f"Партія {codes[i]}: з позначкою пройшли {a}, не пройшли {b}; без позначки пройшли {c}, не пройшли {d}.")
        else:
            row = (f"{codes[i]} had {d} untagged failures and {c} untagged passes; "
                   f"tagged items had {b} failures and {a} passes.") if en else (
                   f"У партії {codes[i]} без позначки не пройшли {d}, а пройшли {c}; "
                   f"з позначкою не пройшли {b}, а пройшли {a}.")
        records.append(row)
    scope = (" and " if en else " і ").join(codes[i] for i in selected)
    if en:
        task = (f"Use only batch {'codes' if len(selected)>1 else 'code'} {scope}. Draw one item uniformly from the selected items."
                "\nGive three reduced fractions on separate lines: probability of a pass given a tag, "
                "probability of a tag given a pass, and probability of a pass before either condition. "
                "Then give four integers on one line: both, tagged, passed, total. Briefly explain your denominators.")
    else:
        task = (f"Використайте лише {'партії' if len(selected)>1 else 'партію'} {scope}. "
                "Навмання вибирають один зразок, усі зразки з цих партій рівноймовірні.\n"
                "Подайте три нескоротні дроби в окремих рядках: імовірність пройти перевірку за наявності позначки, "
                "імовірність мати позначку за умови проходження, імовірність пройти перевірку без додаткової умови. "
                "Далі наведіть чотири цілі числа в рядку: обидві ознаки, з позначкою, пройшли, усього. "
                "Коротко поясніть знаменники.")
    return "\n".join((heading, context, *records, task))


def parse(prompt, language, split):
    _, _, *records, scope, _ = prompt.splitlines()
    patterns = {
        ("train", "en"): r"Batch ([A-Z][2-9]): tagged pass (\d+), tagged fail (\d+), untagged pass (\d+), untagged fail (\d+)\.",
        ("train", "uk"): r"Партія ([A-Z][2-9]): з позначкою пройшли (\d+), не пройшли (\d+); без позначки пройшли (\d+), не пройшли (\d+)\.",
        ("held", "en"): r"([A-Z][2-9]) had (\d+) untagged failures and (\d+) untagged passes; tagged items had (\d+) failures and (\d+) passes\.",
        ("held", "uk"): r"У партії ([A-Z][2-9]) без позначки не пройшли (\d+), а пройшли (\d+); з позначкою не пройшли (\d+), а пройшли (\d+)\.",
    }
    found = {}
    for row in records:
        name, *counts = re.fullmatch(patterns[split, language], row).groups()
        values = tuple(map(int, counts))
        if name in found:
            raise ValueError("duplicated batch")
        found[name] = values if split == "train" else values[::-1]
    ordering = tuple(sorted(found))
    chosen = re.findall(r"[A-Z][2-9]", scope)
    return tuple(found[name] for name in ordering), tuple(ordering.index(name) for name in chosen)


def improved_row(lang, counts, values):
    matched, tagged, passed, total = counts
    if lang == "en":
        explanation = (f"The conditioned sample includes {tagged} tagged items or {passed} passing items. "
                       f"In either sample {matched} have both properties. Without conditioning there are {total} items.")
    else:
        explanation = (f"За першої умови враховуємо {tagged} зразків із позначкою, за другої — {passed} зразків, що пройшли. "
                       f"В обох випадках {matched} зразків мають обидві ознаки. Без умови враховуємо всі {total}.")
    return "\n".join((*map(str, values), " ".join(map(str, counts)), explanation))


def generate():
    rng = random.Random(736220)
    seen = set()
    for split, families in FAMILIES.items():
        count = 96 if split == "train" else 48
        for family in families:
            for i in range(count):
                while True:
                    original = tables(rng, split, rare=bool(i % 2))
                    scale = gcd(*(value for cells in original for value in cells))
                    signature = tuple(tuple(x // scale for x in cells) for cells in original)
                    if signature not in seen:
                        seen.add(signature)
                        break
                codes = tuple(sorted(rng.sample([a + n for a in "CDFHJKMNPRT" for n in "23456789"], len(original))))
                group = f"conditional-joint-{split}-{family}-{i:03d}"
                include = (0,) if split == "train" else (0, 2)
                for swapped, lang in product((0, 1), LANGUAGES):
                    cells = (original[swapped], original[1-swapped], *original[2:])
                    row_id = f"{group}-{lang}-{swapped}"
                    counts, values = quantities(cells, include)
                    prompt = formats(split, lang, family, codes, cells, include)
                    parsed, chosen = parse(prompt, lang, split)
                    if (parsed, chosen) != (cells, include) or enumerate_tickets(parsed, chosen) != (counts, values):
                        raise ValueError("visible text and independent oracle disagree")
                    key = {"id": row_id, "group_id": group, "family": family, "language": lang,
                           "swapped": swapped, "fractions": list(map(str, values)), "counts": counts,
                           "rare_stratum": bool(i % 2)}
                    yield split, {"id": row_id, "prompt": prompt}, improved_row(lang, counts, values), key


def audit(rows, split):
    pairs = defaultdict(dict)
    report = Counter()
    for row, key in rows:
        table_rows, incl = parse(row["prompt"], key["language"], split)
        counts, fractions = enumerate_tickets(table_rows, incl)
        marginals = [[sum(t), t[0]+t[1], t[0]+t[2]] for t in table_rows]
        totals = tuple(map(sum, zip(*table_rows, strict=True)))
        pairs[key["group_id"], key["language"]][key["swapped"]] = (
            marginals, totals, fractions, sorted(re.findall(r"\w+|[^\w\s]", row["prompt"])))
        if counts != key["counts"] or list(map(str, fractions)) != key["fractions"]:
            raise ValueError("key mismatches prompt")
        if fractions[0] == fractions[1]:
            raise ValueError("direction error would pass")
        only_marginals = (fractions[2], Fraction(counts[1], counts[3]))
        aggregate = quantities(table_rows, list(range(len(table_rows))))[1]
        report["independence_joint_rows"] += only_marginals == fractions[:2]
        report["ignore_batch_scope_joint_rows"] += aggregate[:2] == fractions[:2]
        report["rows"] += 1
    for a, b in (tuple(pair[i] for i in (0, 1)) for pair in pairs.values()):
        if a[:2] != b[:2] or a[3] != b[3]:
            raise ValueError("edit changed margins, aggregate table, or token bag")
        if not a[2][0] < a[2][2] < b[2][0]:
            raise ValueError("association does not flip around the selected base rate")
        if a[2][2] != b[2][2] or not all(x != y for x, y in zip(a[2][:2], b[2][:2], strict=True)):
            raise ValueError("pair lacks both directional intervention effects")
    report["same_margins_and_aggregate_pairs"] = len(pairs)
    report["aggregate_only_joint_ceiling"] = len(pairs)
    report["aggregate_only_complete_pairs"] = 0
    report["reverse_direction_joint_rows"] = 0
    report["worlds"] = len(pairs) // 2
    return report


def write(path, rows):
    payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
    path.write_bytes(gzip.compress(payload.encode(), mtime=0))


def build(out):
    banks, audits = defaultdict(list), defaultdict(list)
    for split, row, response, key in generate():
        audits[split].append((row, key))
        if split == "train":
            banks["train"].append({**row, "response": response, "group_id": key["group_id"],
                                   "language": key["language"], "topic": "probability", "source_family": key["family"]})
        else:
            banks["held-input"].append(row)
            banks["held-key"].append(key)
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, rows in banks.items():
        path = out / f"{name}.jsonl.gz"
        write(path, rows)
        files[path.name] = {"rows": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    metadata = {"id": "conditional-joint-20261228", "license": "CC0-1.0", "seed": 736220,
                "source": "Original civilian finite-population examples", "files": files,
                "audit": {split: audit(rows, split) for split, rows in audits.items()},
                "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(metadata, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)
