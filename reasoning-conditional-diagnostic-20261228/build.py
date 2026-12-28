"""Build development contrasts for unequal batch sampling and directional conditioning."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import hashlib
from itertools import product
import json
from math import lcm
from pathlib import Path
import random
import re


HERE = Path(__file__).resolve().parent
FAMILIES = {
    "glaze-runs": ("Glaze inspection", "Перевірка поливи", 2),
    "canvas-runs": ("Canvas sample review", "Перевірка зразків полотна", 2),
    "wood-runs": ("Wood sample inspection", "Перевірка зразків деревини", 3),
    "poster-runs": ("Poster proof review", "Перевірка пробних плакатів", 3),
}
LANGUAGES = ("en", "uk")


def cells(n, tagged, passed, joint, scale=1):
    return tuple(scale*x for x in (joint, tagged-joint, passed-joint, n-tagged-passed+joint))


def measures(weighted, chosen):
    active = [weighted[i] for i in chosen]
    unit = lcm(*(sum(table) for _, table in active))
    weighted_table = tuple(map(sum, zip(*(
        tuple(weight * (unit // sum(table)) * x for x in table)
        for weight, table in active), strict=True)))
    return support(weighted_table, unit)


def support(table, unit):
    yes, tagged_only, passed_only, neither = table
    tagged = yes + tagged_only
    passed = yes + passed_only
    total = sum(table)
    values = (Fraction(yes, tagged), Fraction(yes, passed), Fraction(passed, total))
    return (unit, yes, tagged, passed, total), values


def enumerate_draws(weighted, chosen):
    """Enumerate each eligible ticket and equally likely item on a common sheet."""
    # Search for the first common multiple independently of the direct LCM calculation.
    sizes = [sum(weighted[i][1]) for i in chosen]
    unit = next(k for k in range(max(sizes), sizes[0] * sizes[1] * (sizes[2] if len(sizes) == 3 else 1) + 1)
                if all(k % size == 0 for size in sizes))
    sample = []
    for i in chosen:
        weight, table = weighted[i]
        items = [flags for flags, count in zip(
            ((True, True), (True, False), (False, True), (False, False)), table, strict=True)
                 for _ in range(count)]
        for _ in range(weight):
            sample.extend(items[k % len(items)] for k in range(unit))
    given_tag = [passed for tag, passed in sample if tag]
    given_pass = [tag for tag, passed in sample if passed]
    counts = (unit, sum(given_tag), len(given_tag), len(given_pass), len(sample))
    return counts, (Fraction(sum(given_tag), len(given_tag)), Fraction(sum(given_pass), len(given_pass)),
                    Fraction(len(given_pass), len(sample)))


def draw_world(rng, n_active, rare):
    while True:
        n = rng.choice((24, 30, 36, 40, 42, 48))
        tagged = rng.randint(n//6, n//4) if rare else rng.randint(n//3, n//2)
        passed = rng.randint(n//3, 2*n//3)
        middle, remainder = divmod(tagged*passed, n)
        if tagged == passed or remainder:
            continue
        radius = min(middle-1, tagged-middle-1, passed-middle-1, n-tagged-passed+middle-1)
        if radius <= 0:
            continue
        gap = rng.randint(1, radius)
        scales = rng.sample((1, 2, 3, 4), n_active)
        base = [
            cells(n, tagged, passed, middle-gap, scales[0]),
            cells(n, tagged, passed, middle+gap, scales[1]),
        ]
        if n_active == 3:
            base.append(cells(n, tagged, passed, middle, scales[2]))
        base.append(tuple(rng.randint(2, 22) for _ in range(4)))
        weights = rng.sample(range(1, 10), len(base))
        arms = (weights, [weights[1], weights[0], *weights[2:]])
        chosen = tuple(range(n_active))
        uniform = support(tuple(map(sum, zip(*base[:n_active], strict=True))), 0)[1]
        for w in arms:
            if measures(list(zip(w, base, strict=True)), chosen)[1][:2] == uniform[:2]:
                break
        else:
            return base, arms


def render(lang, family, codes, entries, active_names, order):
    i = LANGUAGES.index(lang)
    title = FAMILIES[family][i]
    lines = []
    for j in order:
        weight, (first, second, third, fourth) = entries[j]
        code = codes[j]
        tickets_en = "ticket" if weight == 1 else "tickets"
        tickets_uk = "квиток" if weight == 1 else "квитки" if weight <= 4 else "квитків"
        line = (
            f"{code} has {weight} {tickets_en}. Tagged: {first} pass, {second} fail. Untagged: {third} pass, {fourth} fail."
            if lang == "en" else
            f"{code} має {weight} {tickets_uk}. З позначкою: {first} пройшли, {second} не пройшли. "
            f"Без позначки: {third} пройшли, {fourth} не пройшли.")
        lines.append(line)
    names = ", ".join(active_names)
    if lang == "en":
        stages = (f"Eligible batches: {names}. Pool only their tickets. Draw a ticket uniformly, then draw an item "
                  "uniformly from that ticket's batch.")
        ask = ("Write three reduced fractions on separate lines: pass given tagged; tagged given pass; pass without "
               "conditioning. On line four give five integers. First give L, the least common multiple of eligible "
               "batch sizes. Then give weighted counts of both, tagged, passed and total. To count, give each ticket "
               "L equally likely slots and distribute the slots evenly across its batch items. On line five list the eligible batch codes. Then explain briefly.")
    else:
        stages = (f"Допущені партії: {names}. Змішайте лише їхні квитки. Спершу навмання виберіть квиток, "
                  "потім із відповідної партії навмання виберіть зразок. На кожному етапі варіанти рівноймовірні.")
        ask = ("Запишіть три нескоротні дроби окремими рядками: пройти за наявності позначки, мати позначку "
               "за умови проходження, пройти без додаткової умови. У четвертому рядку подайте п’ять цілих чисел. "
               "Спочатку L — найменше спільне кратне розмірів допущених партій. Далі зважені кількості: обидві "
               "ознаки, з позначкою, пройшли, усього. Для підрахунку дайте кожному квитку L рівноймовірних місць "
               "і поділіть їх порівну між зразками його партії. У п’ятому рядку перелічіть коди допущених партій. Далі коротко поясніть.")
    return "\n".join((title, *lines, stages, ask))


def parse(prompt, lang):
    _, *records, scope, _ = prompt.splitlines()
    code = r"([A-Z][2-9])"
    pattern = (
        rf"{code} has (\d+) tickets?\. Tagged: (\d+) pass, (\d+) fail\. Untagged: (\d+) pass, (\d+) fail\."
        if lang == "en" else
        rf"{code} має (\d+) (?:квиток|квитки|квитків)\. З позначкою: (\d+) пройшли, (\d+) не пройшли\. "
        r"Без позначки: (\d+) пройшли, (\d+) не пройшли\.")
    data = {}
    for row in records:
        match = re.fullmatch(pattern, row)
        if not match or match[1] in data:
            raise ValueError("malformed or repeated batch")
        w, *table = map(int, match.groups()[1:])
        data[match[1]] = (w, tuple(table))
    codes = sorted(data)
    eligible = tuple(codes.index(x) for x in re.findall(code, scope))
    if len(eligible) not in (2, 3) or len(set(eligible)) != len(eligible) or len(data) != len(eligible) + 1:
        raise ValueError("malformed sampling scope")
    return [data[x] for x in codes], eligible


def generate():
    rng = random.Random(737946)
    seen = set()
    for family, (_, _, size) in FAMILIES.items():
        for i in range(24):
            while True:
                tables, arms = draw_world(rng, size, rare=bool(i%2))
                signature = tuple(tables[:size]), tuple(sorted(arms[0][:2])), tuple(arms[0][2:size])
                if signature not in seen:
                    seen.add(signature)
                    break
            name = f"conditional-diagnostic-{family}-{i:02d}"
            codes = sorted(rng.sample([a+n for a in "CFGJKMNPRT" for n in "23456789"], len(tables)))
            eligible = tuple(range(size))
            order = rng.sample(range(len(codes)), len(codes))
            for arm, lang in product((0, 1), LANGUAGES):
                entries = list(zip(arms[arm], tables, strict=True))
                prompt = render(lang, family, codes, entries, [codes[j] for j in eligible], order)
                rebuilt, chosen = parse(prompt, lang)
                expected = measures(entries, eligible)
                if (rebuilt, chosen) != (entries, eligible) or enumerate_draws(rebuilt, chosen) != expected:
                    raise ValueError("visible text and independent oracle disagree")
                counts, probabilities = expected
                ident = f"{name}-{lang}-{arm}"
                key = {"id": ident, "group_id": name, "family": family, "language": lang, "swapped": arm,
                       "fractions": list(map(str, probabilities)), "counts": counts, "eligible_batches": size, "selected_codes": [codes[j] for j in eligible],
                       "rare_stratum": bool(i%2)}
                yield {"id": ident, "prompt": prompt}, key


def audit(rows):
    audit_counts = Counter()
    pairs = defaultdict(dict)
    for row, key in rows:
        parsed, chosen = parse(row["prompt"], key["language"])
        fractions = tuple(map(Fraction, key["fractions"]))
        raw = tuple(map(sum, zip(*(parsed[j][1] for j in chosen), strict=True)))
        uniform_items = support(raw, 0)[1]
        equal_batch = measures([(1, t) for _, t in parsed], chosen)[1]
        all_draws = measures(parsed, tuple(range(len(parsed))))[1]
        audit_counts.update({
            "rows": 1,
            "uniform_item_joint_rows": uniform_items[:2] == fractions[:2],
            "all_batches_joint_rows": all_draws[:2] == fractions[:2],
            "equal_batch_joint_rows": equal_batch[:2] == fractions[:2],
            "swapped_conditionals_joint_rows": fractions[0] == fractions[1],
        })
        _, _, tagged, _, total = key["counts"]
        pairs[key["group_id"], key["language"]][key["swapped"]] = (
            raw, fractions, Fraction(tagged, total), sorted(re.findall(r"\w+|[^\w\s]", row["prompt"])))
    for pair in pairs.values():
        a, b = pair[0], pair[1]
        if a[0] != b[0] or a[2:] != b[2:] or a[1][2] != b[1][2]:
            raise ValueError("swap changed a controlled feature")
        if not (min(a[1][0], b[1][0]) < a[1][2] < max(a[1][0], b[1][0])
                and a[1][1] != b[1][1]):
            raise ValueError("pair failed to reverse association and directional targets")
    audit_counts.update({"worlds": len(pairs)//2, "pairs": len(pairs),
                         "raw_table_only_max_joint_rows": len(pairs), "raw_table_only_complete_pairs": 0})
    return audit_counts


def build(out):
    rows = list(generate())
    report = audit(rows)
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for kind, index in (("input", 0), ("key", 1)):
        path = out / f"dev-{kind}.jsonl.gz"
        payload = "".join(json.dumps(pair[index], sort_keys=True, ensure_ascii=False) + "\n" for pair in rows)
        path.write_bytes(gzip.compress(payload.encode(), mtime=0))
        files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {"id": "conditional-diagnostic-20261228", "split": "development-only", "license": "CC0-1.0",
                "source": "original civilian finite-population examples", "seed": 737946,
                "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "files": files, "audit": report}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)
