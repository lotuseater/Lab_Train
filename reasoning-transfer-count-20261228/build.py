"""Generate bilingual inventory arithmetic with crossed direction and item edits."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re
import string

LANGUAGES = ("en", "uk")
DOMAINS = {
    "library": {"en": ("bookmarks", "bookplates"), "uk": ("закладки", "екслібриси")},
    "workshop": {"en": ("straps", "washers"), "uk": ("ремінці", "шайби")},
    "garden": {"en": ("pots", "seed trays"), "uk": ("горщики", "касети для розсади")},
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def world(rng, held):
    names = rng.sample(tuple(string.ascii_uppercase), 4 if held else 3)
    a, b, c, *rest = names
    d = rest[0] if rest else c
    starts = {name: (rng.randint(45, 75), rng.randint(45, 75)) for name in names}
    x, y, w = rng.sample(range(2, 12), 3)
    z = rng.choice([n for n in range(2, 12) if n not in (x, y, w) and abs(y - n) != 2 * x])
    direction, selected, nuisance = (rng.randrange(2) for _ in range(3))
    fixed = [(b, a, 1, rng.randint(1, 9)), (c, b, 1, rng.randint(1, 9))]
    if held:
        fixed.extend(((d, b, 0, rng.randint(1, 9)), (b, a, 0, rng.randint(1, 9))))
    order = list(range(4 + len(fixed)))
    rng.shuffle(order)
    start_order = names.copy()
    rng.shuffle(start_order)

    def events(give, item, spare):
        main_pair = (a, b) if give ^ direction else (b, a)
        spare_pair = (b, d) if spare ^ nuisance else (d, b)
        swap = item ^ selected
        moves = [(*main_pair, 0, x), (c, a, swap, y), (c, a, 1 - swap, z), (*spare_pair, 0, w), *fixed]
        return [moves[index] for index in order]

    return a, starts, start_order, events


def ledger(starts, query, moves):
    inventory = {who: list(values) for who, values in starts.items()}
    for owner, target, item, quantity in moves:
        if owner == target or quantity < 1:
            raise ValueError("invalid transfer")
        inventory[owner][item] -= quantity
        inventory[target][item] += quantity
        if inventory[owner][item] < 0:
            raise ValueError("negative inventory")
    for item in range(2):
        if sum(value[item] for value in inventory.values()) != sum(value[item] for value in starts.values()):
            raise ValueError("transfer violated conservation")
    trace = tuple(quantity * (int(target == query) - int(owner == query)) if item == 0 else 0
                  for owner, target, item, quantity in moves)
    count = inventory[query][0]
    if count != starts[query][0] + sum(trace):
        raise ValueError("independent query projection disagrees")
    return count, trace


def render(domain, language, held, layout, query, starts, start_order, moves):
    en = language == "en"
    items = DOMAINS[domain][language]
    if held:
        heading = ("A hub moves sealed stock between four depots. The record lists every transfer."
                   if en else "Між чотирма складами переміщують товари. У журналі наведено всі передачі.")
    else:
        heading = ("Three counters keep stock. Below are their starting balances and transfers."
                   if en else "У трьох пунктах зберігають товари. Нижче наведено початкові залишки й передачі.")
    initial = [f"{owner}: {starts[owner][0]} [{items[0]}], {starts[owner][1]} [{items[1]}]." for owner in start_order]
    transfers = []
    for index, (owner, target, item, amount) in enumerate(moves, 1):
        named = items[item]
        if layout:
            text = f"{owner} → {target} | {amount} [{named}]."
        elif en and held:
            text = f"Depot {target} received {amount} [{named}] from depot {owner}."
        elif en:
            text = f"Counter {owner} sent {amount} [{named}] to counter {target}."
        elif held:
            text = f"Склад {target} отримав {amount} шт. [{named}] зі складу {owner}."
        else:
            text = f"З пункту {owner} до пункту {target} передали {amount} шт. [{named}]."
        transfers.append(f"{index}. {text}")
    question = (f"What is the final count of [{items[0]}] at {query}? Write the integer on line one. "
                "On line two, list the signed changes due to transfers in order, one number per transfer. Use 0 for no change."
                if en else f"Який кінцевий залишок товару [{items[0]}] у {query}? На першому рядку напишіть ціле число. "
                "На другому перелічіть зміни зі знаками в порядку передач, по одному числу на передачу. "
                "Якщо залишок не змінився, напишіть 0.")
    return "\n\n".join((heading, "\n".join(initial), "\n".join(transfers), question))


def response(language, query, starts, count, trace):
    rendered = " ".join(f"{value:+}" if value > 0 else str(value) for value in trace)
    equation = str(starts[query][0]) + "".join(f" {'+' if n > 0 else '−'} {abs(n)}" for n in trace if n)
    line = f"Starting stock and relevant changes: {equation} = {count}." if language == "en" else (
        f"Початковий залишок і відповідні зміни: {equation} = {count}."
    )
    return f"{count}\n{rendered}\n{line}"


def bag(prompt):
    return tuple(sorted(Counter(re.findall(r"[^\W_]+", prompt.casefold())).items()))


def write(out, name, rows):
    payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()
    path = out / name
    with path.open("wb") as file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as archive:
            archive.write(payload)
    return {"rows": len(rows), "sha256_gzip": digest(path.read_bytes()), "sha256_uncompressed": digest(payload)}


def build(out, seed, train, held):
    out.mkdir(parents=True, exist_ok=True)
    files, groups, seen, seen_ids = {}, {}, set(), set()
    for split, quantity in (("train", train), ("held", held)):
        is_held = split == "held"
        rows, keys, stats = [], [], Counter()
        for domain, number in product(DOMAINS, range(quantity)):
            group = f"transfer28-{split}-{domain}-{number:03}"
            rng = random.Random(int(digest(f"{seed}/{group}".encode()), 16))
            query, starts, start_order, moves = world(rng, is_held)
            cells = {}
            for flags in product((0, 1), repeat=3):
                operations = moves(*flags)
                value, trace = ledger(starts, query, operations)
                cells[flags] = value, trace, operations
            if len({data[0] for data in cells.values()}) != 4:
                raise ValueError("direction/item factorial must have four different answers")
            for flags, (value, trace, _) in cells.items():
                for axis in range(3):
                    other = (*flags[:axis], 1 - flags[axis], *flags[axis + 1:])
                    other_value, other_trace, _ = cells[other]
                    if (value == other_value) != (axis == 2) or (trace == other_trace) != (axis == 2):
                        raise ValueError("counterfactual label or trace invariant is wrong")

            stats["groups"] += 1
            stats["typed_ledger_checks"] += 8
            direction_only = defaultdict(Counter)
            item_only = defaultdict(Counter)
            for value, _, operations in cells.values():
                direction_only[tuple((a, b, n) for a, b, _, n in operations)][value] += 1
                item_only[tuple((min(a, b), max(a, b), k, n) for a, b, k, n in operations)][value] += 1
            for axis, equivalence in (("item_blind", direction_only), ("direction_blind", item_only)):
                optimum = sum(max(classes.values()) for classes in equivalence.values())
                if optimum != 4 or any(len(classes) < 2 for classes in equivalence.values()):
                    raise ValueError("feature-conditional shortcut ceiling changed")
                stats[f"{axis}_ceiling_typed"] += optimum
            for lang, layout in product(LANGUAGES, (False, True) if is_held else (False,)):
                signature = None
                statistics = Counter()
                for flags, (value, trace, operations) in cells.items():
                    prompt = render(domain, lang, is_held, layout, query, starts, start_order, operations)
                    current = bag(prompt)
                    if signature is not None and current != signature:
                        raise ValueError("word and number bag changed")
                    signature = current
                    key = "transfer28-" + digest(f"{group}/{lang}/{layout}/{flags}".encode())[:24]
                    normalized = " ".join(prompt.casefold().split())
                    if normalized in seen or key in seen_ids:
                        raise ValueError("duplicate input")
                    seen.add(normalized)
                    seen_ids.add(key)
                    statistics[value] += 1
                    stats["rows"] += 1
                    if is_held:
                        rows.append({"id": key, "prompt": prompt})
                        keys.append({"id": key, "group_id": group, "language": lang, "domain": domain,
                                     "variant": "layout" if layout else "base", "cell": flags, "count": value,
                                     "trace": trace})
                    else:
                        rows.append({"id": key, "group_id": group, "language": lang, "domain": domain,
                                     "prompt": prompt, "response": response(lang, query, starts, value, trace)})
                if sorted(statistics.values()) != [2, 2, 2, 2]:
                    raise ValueError("unbalanced word-bag cell")
                stats["bag_ceiling_rows"] += max(statistics.values())
        rows.sort(key=lambda row: row["id"])
        if is_held:
            keys.sort(key=lambda row: row["id"])
            files["held-input.jsonl.gz"] = write(out, "held-input.jsonl.gz", rows)
            files["held-key.jsonl.gz"] = write(out, "held-key.jsonl.gz", keys)
        else:
            files["train.jsonl.gz"] = write(out, "train.jsonl.gz", rows)
        groups[split] = stats
    manifest = {
        "schema": "lab_train.transfer_count_control.v1",
        "seed": seed, "groups_per_domain": {"train": train, "held": held},
        "licence": "CC0-1.0", "provenance": "Original civilian stock inventories and bilingual templates.",
        "source_sha256": {"build.py": digest(Path(__file__).read_bytes())}, "counts": groups, "files": files,
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=2026122805)
    parser.add_argument("--train", type=int, default=48)
    parser.add_argument("--held", type=int, default=16)
    args = parser.parse_args()
    if min(args.train, args.held) < 1:
        parser.error("group counts must be positive")
    build(args.out, args.seed, args.train, args.held)


if __name__ == "__main__":
    main()
