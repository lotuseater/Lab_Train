"""Build the independent large-integer v2 held panel."""
import argparse
import hashlib
import json
from pathlib import Path
import random

HOME = Path(__file__).resolve().parent
SEED = 1318902
BANDS = (40, 44, 49, 53)
SUFFIX_BASE = 10_000
BUCKETS = ((4, 8), (10, 18), (22, 34), (48, 74))
QUESTIONS = {
    "en": {"cmp": "Compare the first value to the second. Return -1 for less, 0 for equal, or 1 for greater.",
           "add": "Give the exact sum of the first and second values.",
           "sub": "Subtract the second value from the first and give the exact result."},
    "uk": {"cmp": "Порівняйте перше значення з другим. Поверніть -1 для меншого, 0 для рівного або 1 для більшого.",
           "add": "Подайте точну суму першого і другого значень.",
           "sub": "Відніміть друге значення від першого й подайте точний результат."},
}


def rendered(lang, style, op, a, b):
    if lang == "en":
        labels = ("Left cell", "Right cell") if style else ("First entry", "Second entry")
        missing = "unrecorded"
        reply = "Reply with one decimal integer or the word unknown if the answer cannot be determined."
    else:
        labels = ("Ліва клітинка", "Права клітинка") if style else ("Перший запис", "Другий запис")
        missing = "не записано"
        reply = "Відповідь має містити одне десяткове ціле число або слово unknown, якщо значення визначити неможливо."
    return f"{labels[0]}: {a}. {labels[1]}: {missing if b is None else b}.\n{QUESTIONS[lang][op]}\n{reply}"


def worlds():
    rng = random.Random(SEED)
    used = set()
    for band in BANDS:
        ulp = 1 << (band - 23)
        for bucket, (low, high) in enumerate(BUCKETS):
            for index in range(8):
                while True:
                    center = (1 << band) + ulp * rng.randrange(2, (1 << 23) - 2)
                    # Anchor just inside one rounding edge. Equal-length displacements
                    # go inward for the alias arm and outward for the nonalias arm.
                    edge = rng.choice((-1, 1))
                    margin = rng.randrange(1, ulp // 100 + 2)
                    gap = SUFFIX_BASE * rng.randrange(
                        max(1, (ulp * low + 100 * SUFFIX_BASE - 1) // (100 * SUFFIX_BASE)),
                        max(2, ulp * high // (100 * SUFFIX_BASE) + 1))
                    anchor = center + edge * (ulp // 2 - margin)
                    nearby, across = anchor - edge * gap, anchor + edge * gap
                    # Keep the three magnitudes in the same decimal width.
                    if len({len(str(v)) for v in (anchor, nearby, across)}) == 1 and not (
                            {anchor, nearby, across} & used):
                        used.update((anchor, nearby, across))
                        break
                world = f"intv2-{rng.getrandbits(64):016x}"
                yield world, band, bucket, index % 2, gap, anchor, nearby, across


def scenarios(x, y, negative_compare):
    sign = -1 if negative_compare else 1
    return (("cmp", sign*x, sign*y), ("cmp", sign*y, sign*x), ("cmp", sign*y, sign*y),
            ("cmp", sign*y, None), ("add", x, -y), ("add", -x, y), ("add", y, x),
            ("add", -x, -y), ("add", y, None), ("sub", x, y), ("sub", y, x),
            ("sub", x, -y), ("sub", -y, x), ("sub", -y, None))


def rows():
    rng = random.Random(SEED + 1)
    entries = []
    for world, band, bucket, style, gap, x, nearby, across in worlds():
        for alias, y in ((True, nearby), (False, across)):
            for position, (op, a, b) in enumerate(scenarios(x, y, style)):
                if b is None:
                    gold = "unknown"
                elif op == "add":
                    gold = str(a + b)
                elif op == "sub":
                    gold = str(a - b)
                else:
                    gold = str((a > b) - (a < b))
                for lang in QUESTIONS:
                    identifier = f"iv2-{rng.getrandbits(96):024x}"
                    entries.append(({"id": identifier, "prompt": rendered(lang, style, op, a, b)},
                                    dict(id=identifier, cluster=world, band=band, gap_bucket=bucket,
                                         gap=gap, source_alias=alias, source_pair=[x, y], lang=lang,
                                         style=style, variant=position, op=op, answer=gold)))
    rng.shuffle(entries)
    return entries


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    entries = rows()
    manifest = dict(split="held", license="CC0-1.0", seed=SEED, rows=len(entries), clusters=128, files={})
    for index, kind in enumerate(("input", "key")):
        name = f"held-{kind}.jsonl"
        payload = "".join(json.dumps(pair[index], ensure_ascii=False, sort_keys=True) + "\n" for pair in entries).encode()
        (out / name).write_bytes(payload)
        manifest["files"][name] = hashlib.sha256(payload).hexdigest()
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HOME / "data")
    build(cli.parse_args().out)
