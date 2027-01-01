"""Replace only the #439 history slots with independently generated revision pairs."""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import random

BASE_SHA = "38a892497bf70a3389e3f1cf59f1254f9484392a8adf679a3eaafa00a2abfcb8"
FAMILIES = ("replace", "double", "restore", "rotate")
WIDTH = 6
LANG = {
    "en": {
        "heading": ("Read the inventory log in order.",
                    "Workshop log, oldest entry first."),
        "order": "Bin order: {labels}.",
        "open": "Opening counts: {values}.",
        "replace": "Replace the counts with: {values}.",
        "double": "Double every count.",
        "restore": "Restore all opening counts.",
        "rotate": "Shift counts one bin forward, wrapping last to first.",
        "add": "Add to the counts: {values}.",
        "final": "Add the final arrivals: {values}.",
        "query": ("Final counts for {labels}, in order and comma-separated?",
                  "List final counts for {labels}, in order, with commas."),
    },
    "uk": {
        "heading": ("Читайте записи обліку запасів по черзі.",
                    "Журнал майстерні, від першого запису до останнього."),
        "order": "Порядок контейнерів: {labels}.",
        "open": "Початкові залишки: {values}.",
        "replace": "Замініть залишки на: {values}.",
        "double": "Подвойте всі залишки.",
        "restore": "Відновіть початкові залишки.",
        "rotate": "Зсуньте залишки на один контейнер уперед, останній — у перший.",
        "add": "Додайте до залишків: {values}.",
        "final": "Додайте останні надходження: {values}.",
        "query": ("Кінцеві залишки для {labels} у цьому порядку, через кому?",
                  "Запишіть кінцеві залишки для {labels} у цьому порядку через кому."),
    },
}


def pair(lang, family, number):
    words = LANG[lang]
    rng = random.Random(f"memory-revision-v1/{lang}/{family}/{number}")
    labels = rng.sample([p + q for p in "BCDFGKLMNPRSTVZ" for q in "AEIOU"], WIDTH)
    order = rng.sample(range(WIDTH), WIDTH)
    opening = [rng.randint(119, 340) for _ in labels]
    replacement = [rng.randint(119, 340) for _ in labels]
    arrivals = [rng.randint(4, 29) for _ in labels]

    def change(values):
        if family == "replace":
            return replacement.copy()
        if family == "double":
            return [v * 2 for v in values]
        if family == "restore":
            return opening.copy()
        return values[-1:] + values[:-1]

    def add(values, deltas):
        return [a + b for a, b in zip(values, deltas, strict=True)]

    while True:
        delta = [rng.randint(46, 139) for _ in labels]
        late_increase = add(change(opening), delta)
        early_increase = change(add(opening, delta))
        if all(a != b for a, b in zip(late_increase, early_increase, strict=True)):
            break

    style = rng.randrange(2)
    join = lambda values: ", ".join(map(str, values))
    header = (words["heading"][style], words["order"].format(labels=join(labels)),
              words["open"].format(values=join(opening)))
    operations = words[family].format(values=join(replacement)), words["add"].format(values=join(delta))
    final = words["final"].format(values=join(arrivals))
    query = words["query"][style].format(labels=join(labels[i] for i in order))
    group = f"mem-revision-v1-{lang}-{family}-{number:03}"
    rows = []
    for view, ops, values in ((0, operations, late_increase), (1, operations[::-1], early_increase)):
        totals = add(values, arrivals)
        rows.append({"id": f"{group}-{view}", "group_id": group, "language": lang,
                     "topic": f"memory-history-revision-{family}", "prompt": "\n".join((*header, *ops, final, query)),
                     "response": join(totals[i] for i in order)})
    return rows


def main(args):
    blob = args.base.read_bytes()
    if hashlib.sha256(blob).hexdigest() != BASE_SHA:
        raise ValueError("base bank checksum mismatch")
    baseline = list(map(json.loads, gzip.decompress(blob).splitlines()))
    replacements = defaultdict(list)
    for lang in LANG:
        for family in FAMILIES:
            for n in range(50):
                replacements[lang].extend(pair(lang, family, n))
    used = defaultdict(int)
    for i, row in enumerate(baseline):
        if row["topic"].startswith("memory-history-"):
            lang = row["language"]
            baseline[i] = replacements[lang][used[lang]]
            used[lang] += 1
    if len(baseline) != 3200 or dict(used) != {"en": 400, "uk": 400}:
        raise ValueError("unexpected original bank shape")
    raw = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in baseline).encode()
    args.out.write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base", type=Path)
    cli.add_argument("out", type=Path)
    main(cli.parse_args())
