"""Build a bilingual development bank with fixed evidence and variable query targets."""

from collections import Counter, defaultdict
from itertools import product
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
SEED = 7510254
LABELS = {
    "en": {"true": "true", "false": "false", "unknown": "unknown"},
    "uk": {"true": "істина", "false": "хиба", "unknown": "невідомо"},
}
SETTINGS = (
    {
        "en": "Library. Count the returned books.",
        "uk": "Бібліотека. Підрахуйте повернені книжки.",
    },
    {
        "en": "Workshop. Count the finished signs.",
        "uk": "Майстерня. Підрахуйте виготовлені таблички.",
    },
    {
        "en": "Exhibition. Count the printed tickets.",
        "uk": "Виставка. Підрахуйте надруковані квитки.",
    },
)
ENTITIES = "ABC"


def rows_for_world(rng, world):
    lo = rng.randint(0, 3)
    hi = lo + rng.randint(2, 6)
    threshold = rng.randint(18, 34)
    # All three targets have two known contributions and one equally bounded blank.
    totals = [
        threshold - lo + rng.randint(0, 4),
        threshold - hi - rng.randint(1, 4),
        threshold - rng.randint(lo + 1, hi),
    ]
    rng.shuffle(totals)
    entries = {}
    for entity, total in zip(ENTITIES, totals, strict=True):
        first = rng.randint(2, total - 2)
        entries[entity] = (first, total - first)
    order = tuple(rng.sample(list(ENTITIES), 3))
    for layout, displayed in enumerate((order, order[::-1])):
        for lang in LABELS:
            en = lang == "en"
            heading = SETTINGS[world % len(SETTINGS)][lang]
            context = (
                f"Each counter has three shifts. The blank third shift can be any whole number from {lo} to {hi}, inclusive."
                if en
                else f"Кожен пункт має три зміни. Для третьої зміни без запису можливе будь-яке ціле число від {lo} до {hi} включно."
            )
            evidence = [heading, context]
            for name in displayed:
                a, b = entries[name]
                evidence.append(
                    f"{name}: first shift {a}, second shift {b}, third shift blank."
                    if en
                    else f"{name}: перша зміна {a}, друга зміна {b}, третя зміна без запису."
                )
            evidence.append(
                "Write true if the claim follows, false if it is ruled out, or unknown if both are possible."
                if en
                else "Напишіть істина, якщо твердження випливає, хиба, якщо його спростовано, або невідомо, якщо можливі обидва варіанти."
            )
            for target in ENTITIES:
                query = (
                    f"Claim: the total for {target} is at least {threshold}."
                    if en
                    else f"Твердження: загальна кількість у пункті {target} становить щонайменше {threshold}."
                )
                prompt = "\n".join([*evidence, query])
                result = interval_verdict(*entries[target], lo, hi, threshold)
                if literal_verdict(prompt, lang) != result:
                    raise ValueError("interval and enumerated completion disagree")
                group = f"query-ledger-{world:03d}"
                ident = f"{group}-{layout}-{lang}-{target}"
                yield {"id": ident, "prompt": prompt}, {
                    "id": ident,
                    "group_id": group,
                    "language": lang,
                    "layout": layout,
                    "target": target,
                    "verdict": result,
                    "label": LABELS[lang][result],
                }


def interval_verdict(a, b, lo, hi, threshold):
    if a + b + lo >= threshold:
        return "true"
    if a + b + hi < threshold:
        return "false"
    return "unknown"


def literal_verdict(prompt, lang):
    """Reparse all visible entries and enumerate every assignment to the blanks."""
    lines = prompt.splitlines()
    if len(lines) != 7:
        raise ValueError("wrong context length")
    en = lang == "en"
    lo, hi = map(int, re.findall(r"\d+", lines[1]))
    pattern = (
        r"([ABC]): first shift (\d+), second shift (\d+), third shift blank\."
        if en
        else r"([ABC]): перша зміна (\d+), друга зміна (\d+), третя зміна без запису\."
    )
    entries = {}
    for line in lines[2:5]:
        name, first, second = re.fullmatch(pattern, line).groups()
        entries[name] = int(first), int(second)
    if set(entries) != set(ENTITIES):
        raise ValueError("incomplete evidence")
    query = (
        r"Claim: the total for ([ABC]) is at least (\d+)\."
        if en
        else r"Твердження: загальна кількість у пункті ([ABC]) становить щонайменше (\d+)\."
    )
    target, threshold = re.fullmatch(query, lines[-1]).groups()
    observed = set()
    for assignment in product(range(lo, hi + 1), repeat=3):
        completed = {
            name: sum(entries[name]) + blank
            for name, blank in zip(ENTITIES, assignment, strict=True)
        }
        observed.add(completed[target] >= int(threshold))
    return {
        frozenset((True,)): "true",
        frozenset((False,)): "false",
        frozenset((True, False)): "unknown",
    }[frozenset(observed)]


def build(out):
    rng = random.Random(SEED)
    inputs, keys = [], []
    groups = defaultdict(list)
    for world in range(72):
        for row, key in rows_for_world(rng, world):
            inputs.append(row)
            keys.append(key)
            groups[key["group_id"], key["language"], key["layout"]].append((row, key))
    for group in groups.values():
        masked = {
            re.sub(r"\b[ABC]\b", "_", row["prompt"].splitlines()[-1])
            for row, _ in group
        }
        prefixes = {row["prompt"].rsplit("\n", 1)[0] for row, _ in group}
        if (
            len(masked) != 1
            or len(prefixes) != 1
            or {key["verdict"] for _, key in group} != set(LABELS["en"])
        ):
            raise ValueError("query-only triplet broken")
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "license": "CC0-1.0",
        "seed": SEED,
        "source": "Original civilian bookkeeping tasks",
        "rows": len(keys),
        "worlds": 72,
        "triplets": len(groups),
        "verdicts": Counter(k["verdict"] for k in keys),
        "files": {},
    }
    for name, rows in (("dev-input.jsonl.gz", inputs), ("dev-key.jsonl.gz", keys)):
        payload = "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
        )
        data = gzip.compress(payload.encode(), mtime=0)
        (out / name).write_bytes(data)
        manifest["files"][name] = hashlib.sha256(data).hexdigest()
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)
